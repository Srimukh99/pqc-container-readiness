"""Loop 3 M8: server-side eBPF observation of the same targets, recipes and probes.

For one corpus row: start the target exactly as run_corpus does (same guarded run args, internal network, no
published ports), read which libssl/libcrypto (or static binary) the server process maps, attach observers to
those files, restart the container so its start-up configuration calls happen under observation, then run the
frozen probes (P1, P3, P6) and record what each observer saw next to the wire result.

Observers (privileged, --pid=host, in the Docker VM; the target itself keeps every lab restriction):
  bpftrace  -- harness/ebpf/groups.bt.tmpl: group-configuration calls, SSL_CONF directives, config files loaded
  tetragon  -- optional (--tetragon-image): Cilium Tetragon with a generated TracingPolicy on the same library
               file (SSL_CTX_ctrl group calls, SSL_CONF_cmd), an independent eBPF implementation of observer 1
  ig        -- optional (--ig-image): Inspektor Gadget's trace_ssl gadget, filtered to the target container; only
               operation and library counts are kept (never buffers)
  ecapture  -- optional (--ecapture-image): pcapng on the network's bridge plus TLS secrets from the library's
               hooks; only the negotiated group is derived from it. Raw files stay outside the repository.
Usage: python -m harness.ebpf_observe --corpus CSV --out JSONL --raw-dir DIR [--ecapture-image IMG] [--limit N]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import re
import subprocess
import time
import uuid
from pathlib import Path

from harness import docker_ops as d
from harness.run_corpus import ensure_certs, expand_run_args
from harness.run_image import DEFAULT_PROBE_IMAGE, REPO, _harness_sha, _probe_tls, discovery_command, discovery_ports, \
    parse_discovery, ports_to_probe

OBSERVER_IMAGE = "pqcr-ebpf:test"
TEMPLATE = REPO / "harness" / "ebpf" / "groups.bt.tmpl"
PROFILES = ("P1", "P3", "P6")
LIB_RE = re.compile(r"\s(/\S*lib(ssl|crypto)[\w.-]*\.so[\w.]*)$")
NID_NAMES = {1034: "X25519", 1035: "X448", 415: "prime256v1", 715: "secp384r1", 716: "secp521r1"}
PRIV = ["--privileged", "--pid=host", "-v", "/sys/kernel/debug:/sys/kernel/debug", "-v", "/sys/fs/bpf:/sys/fs/bpf"]


def mapped_libs(maps_text: str) -> dict[str, str]:
    """{'ssl': path, 'crypto': path} from /proc/PID/maps (first mapping of each wins)."""
    libs: dict[str, str] = {}
    for line in maps_text.splitlines():
        m = LIB_RE.search(line)
        if m and m.group(2) not in libs:
            libs[m.group(2)] = m.group(1)
    return libs


def parse_procs(text: str) -> list[dict]:
    """Observer survey 'P pid exe' / 'L lib' / 'G n' lines -> [{pid, exe, libs, go}] in container process order."""
    procs = []
    for line in text.splitlines():
        tag, _, rest = line.partition(" ")
        if tag == "P":
            pid, _, exe = rest.partition(" ")
            procs.append({"pid": int(pid), "exe": exe.strip(), "libs": {}, "go": False})
        elif tag == "L" and procs:
            m = LIB_RE.search(" " + rest.strip())
            if m and m.group(2) not in procs[-1]["libs"]:
                procs[-1]["libs"][m.group(2)] = m.group(1)
        elif tag == "G" and procs:
            procs[-1]["go"] = rest.strip() not in ("", "0")
    return procs


def pick_tls_process(procs: list[dict]) -> dict | None:
    """The process that does TLS: the first that maps libssl, else the first Go binary, else the first process
    (an init or wrapper such as dumb-init or a shell may be PID 1 of the container)."""
    for test in (lambda p: "ssl" in p["libs"], lambda p: p["go"], lambda p: True):
        for p in procs:
            if test(p):
                return p
    return None


SURVEY = ("for p in {pids}; do [ -e /proc/$p/exe ] || continue; e=$(readlink /proc/$p/exe); echo \"P $p $e\"; "
          "grep -oE '/[^ ]*lib(ssl|crypto)[^ ]*[.]so[^ ]*' /proc/$p/maps 2>/dev/null | sort -u | sed 's/^/L /'; "
          "echo \"G $(readelf -S /proc/$p/root$e 2>/dev/null | grep -c go.buildinfo)\"; done")


def survey(cid: str) -> list[dict]:
    pids = _sh("docker", "top", cid, "-eo", "pid").stdout.split()[1:]
    if not pids:
        return []
    out = _sh("docker", "run", "--rm", *PRIV, OBSERVER_IMAGE, "sh", "-c", SURVEY.format(pids=" ".join(pids))).stdout
    return parse_procs(out)


def render(template: str, pid: int, libs: dict[str, str], exe: str) -> str:
    """Fill the frozen template. A server with OpenSSL linked statically (no libssl mapping) is probed on its own
    binary; missing symbols are skipped by bpftrace (missing_probes = warn) and reported as unobservable."""
    ssl = f"/proc/{pid}/root{libs.get('ssl', exe)}"
    crypto = f"/proc/{pid}/root{libs.get('crypto', libs.get('ssl', exe))}"
    return template.replace("{LIBSSL}", ssl).replace("{LIBCRYPTO}", crypto)


def _unescape_buf(s: str) -> bytes:
    return bytes(int(h, 16) for h in re.findall(r"\\x([0-9a-fA-F]{2})", s))


def parse_events(text: str) -> list[dict]:
    """bpftrace output lines 'EV\\tkind[@origin]\\tpid\\tcomm\\tvalue' -> dicts; NID arrays decoded to names.
    origin: 'conf' (inside SSL_CONF_cmd), 'lib' (inside SSL_CTX_new: the library's own default), '' (the app)."""
    evs = []
    for line in text.splitlines():
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 5 or parts[0] != "EV":
            continue
        kind, _, origin = parts[1].partition("@")
        pid, _, ns = parts[2].partition("/")
        comm, val = parts[3], "\t".join(parts[4:])
        ev = {"kind": kind, "origin": origin, "pid": int(pid) if pid.isdigit() else pid,
              "pidns": int(ns) if ns.isdigit() else None, "comm": comm, "value": val}
        if kind.endswith("_groups_nids"):
            n_str, _, raw = val.partition(" ")
            raw_bytes = _unescape_buf(raw)
            n = min(int(n_str) if n_str.lstrip("-").isdigit() else 0, len(raw_bytes) // 4)
            nids = [int.from_bytes(raw_bytes[4 * i:4 * i + 4], "little", signed=True) for i in range(n)]
            ev["nids"] = nids
            ev["value"] = ":".join(NID_NAMES.get(x, str(x)) for x in nids)
        if kind == "ec_key_curve" and val.isdigit():
            ev["value"] = NID_NAMES.get(int(val), val)
        evs.append(ev)
    return evs


GROUP_KINDS = ("ctx_groups_list", "ssl_groups_list", "ctx_groups_nids", "ssl_groups_nids")


def only_target(evs: list[dict], pidns: int | None) -> tuple[list[dict], int]:
    """Keep the target container's events. Uprobes are bound to the library file, and image layers can share that
    file, so another container started from the same base layer would fire them too; its pid namespace differs."""
    if pidns is None:
        return evs, 0
    keep = [e for e in evs if e["pidns"] in (None, pidns)]
    return keep, len(evs) - len(keep)


def summarize_events(evs: list[dict]) -> dict:
    """Who chose the key-exchange groups. groups_set_by: 'app' (the server called set1_groups/curves itself),
    'legacy_ecdh' (set_tmp_ecdh with one curve), 'config' (an SSL_CONF Groups/Curves directive, e.g. openssl.cnf),
    or 'library_default' (only the library's own default was installed)."""
    app = [e["value"] for e in evs if e["kind"] in GROUP_KINDS and not e["origin"]]
    lib = [e["value"] for e in evs if e["kind"] in GROUP_KINDS and e["origin"] == "lib"]
    conf = [e["value"] for e in evs if e["kind"] == "conf_cmd"]
    conf_groups = [c.split("=", 1)[1] for c in conf if c.split("=", 1)[0].lstrip("-").lower() in ("groups", "curves")]
    conf_groups += [e["value"] for e in evs if e["kind"] in GROUP_KINDS and e["origin"] == "conf"]
    legacy_curves, last_curve = set(), {}
    for e in evs:
        if e["kind"] == "ec_key_curve":
            last_curve[e["pid"]] = e["value"]
        elif e["kind"] == "ctx_tmp_ecdh":
            legacy_curves.add(last_curve.get(e["pid"], "unknown"))
    by = ("app" if app else "legacy_ecdh" if legacy_curves else "config" if conf_groups else
          "library_default" if lib or any(e["kind"] == "ctx_new" for e in evs) else "unobserved")
    return {
        "groups_set_by": by,
        "app_group_lists": sorted(set(app)),
        "legacy_curves": sorted(legacy_curves),
        "conf_groups": sorted(set(conf_groups)),
        "library_default_lists": sorted(set(lib)),
        "conf_directives": sorted(set(conf)),
        "config_files": sorted({e["value"] for e in evs if e["kind"] in ("conf_load", "conf_modules")}),
        "ctx_new": sum(1 for e in evs if e["kind"] == "ctx_new"),
        "ready": any(e["kind"] == "ready" for e in evs),
    }


def parse_server_hellos(text: str) -> list[dict]:
    """tshark fields (srcport, key_share group, HRR selected group) of ServerHello frames -> [{port, group, hrr}]."""
    out = []
    for line in text.splitlines():
        f = (line.split("\t") + ["", "", ""])[:3]
        if not f[0].strip():
            continue
        grp, hrr = f[1].split(",")[0].strip(), f[2].strip()
        val = grp or hrr
        out.append({"port": int(f[0].split(",")[0]), "group": int(val, 0) if val else None, "hrr": bool(hrr and not grp)})
    return out


def _sh(*args: str, timeout: int = 120, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(list(args), capture_output=True, text=True, timeout=timeout, check=check)


def _wait_listeners(probe_image: str, network: str, cid: str, ports: list[int], budget_s: int) -> dict[int, str]:
    found: dict[int, str] = {}
    deadline = time.monotonic() + budget_s
    while time.monotonic() < deadline:
        if not d.container_running(cid):
            return {}
        netns = d.listening_ports(probe_image, cid)
        now = parse_discovery(d.exec_probe(probe_image, network, discovery_command(ports_to_probe(netns, ports)), 30))
        if now and set(now) == set(found):
            return now
        found = now or found
        time.sleep(3)
    return found


def _wait_log(name: str, needle: str, budget_s: int) -> bool:
    deadline = time.monotonic() + budget_s
    while time.monotonic() < deadline:
        r = _sh("docker", "logs", name)
        if needle in r.stdout + r.stderr:
            return True
        time.sleep(1)
    return False


def _sha256(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


IG_GADGET = "trace_ssl:v0.59.1"


def tetragon_policy(name: str, lib: str) -> str:
    """TracingPolicy: group-list calls (cmd 92, string arg), NID-array/legacy calls (cmd 91/4, no string), and
    SSL_CONF directives, all on the target's own libssl file (path through /proc/PID/root, like bpftrace)."""
    return f"""apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata: {{name: "{name}"}}
spec:
  uprobes:
  - path: "{lib}"
    symbols: ["SSL_CTX_ctrl", "SSL_ctrl"]
    args:
    - {{index: 1, type: "int"}}
    - {{index: 3, type: "string"}}
    selectors:
    - matchArgs:
      - {{index: 1, operator: "Equal", values: ["92"]}}
  - path: "{lib}"
    symbols: ["SSL_CTX_ctrl"]
    args:
    - {{index: 1, type: "int"}}
    selectors:
    - matchArgs:
      - {{index: 1, operator: "Equal", values: ["4", "91"]}}
  - path: "{lib}"
    symbols: ["SSL_CONF_cmd"]
    args:
    - {{index: 2, type: "string"}}
"""


def summarize_tetragon(lines, cid: str) -> dict:
    """Tetragon JSON export -> the target container's uprobe events: group lists (cmd 92) in order, legacy/NID calls,
    SSL_CONF directives. Events of other containers (shared base-layer libraries) are dropped and counted."""
    lists, other, conf, foreign = [], [], [], 0
    for line in lines:
        if "process_uprobe" not in line:
            continue
        try:
            e = json.loads(line)["process_uprobe"]
        except (ValueError, KeyError):
            continue
        docker = (e.get("process") or {}).get("docker") or ""
        if docker and not cid.startswith(docker[:12]):
            foreign += 1
            continue
        args = [next(iter(a.values())) for a in e.get("args") or [] if a]
        sym = e.get("symbol")
        if sym == "SSL_CONF_cmd":
            conf.append(str(args[0]) if args else "")
        elif args and args[0] == 92 and len(args) > 1:
            lists.append(str(args[1]))
        elif args:
            other.append(f"{sym}:cmd{args[0]}")
    return {"group_lists_in_order": lists, "other_group_calls": other, "conf_directives": sorted(set(conf)),
            "foreign_events_dropped": foreign}


def summarize_ig(text: str) -> dict:
    """trace_ssl JSON lines -> counts by operation and by library/binary, plus the processes seen. Buffers dropped."""
    ops, libs, comms, n = {}, {}, set(), 0
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        flat = {}
        for k, v in ev.items():
            if isinstance(v, dict):
                flat.update({f"{k}.{kk}": vv for kk, vv in v.items()})
            else:
                flat[k] = v
        n += 1
        op = next((str(v) for k, v in flat.items() if k.lower().endswith("operation")), "?")
        lib = next((str(v) for k, v in flat.items() if k.lower().split(".")[-1] in ("libname", "lib", "lib_type")), "?")
        comm = next((str(v) for k, v in flat.items() if k.lower().endswith("comm")), None)
        ops[op] = ops.get(op, 0) + 1
        libs[lib] = libs.get(lib, 0) + 1
        if comm:
            comms.add(comm)
    return {"events": n, "operations": ops, "libraries": libs, "comms": sorted(comms)}


def observe(row: dict, certs: Path, raw_dir: Path, *, probe_image: str = DEFAULT_PROBE_IMAGE,
            ecapture_image: str | None = None, ig_image: str | None = None, tetragon_image: str | None = None,
            start_s: int = 60) -> dict:
    image, cond = row["image"], row.get("condition", "C0")
    run_args = expand_run_args(row.get("run_args", ""), certs)
    tag = uuid.uuid4().hex[:8]
    network, bt_name, ec_name, ig_name = f"pqcr-{tag}", f"pqcr-bt-{tag}", f"pqcr-ec-{tag}", f"pqcr-ig-{tag}"
    tg_name = f"pqcr-tg-{tag}"
    rec: dict = {"image": image, "condition": cond, "software": row.get("software"),
                 "started_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                 "harness_sha": _harness_sha(), "observer_image": f"{OBSERVER_IMAGE}@{d.image_identity(OBSERVER_IMAGE)[1]}",
                 "template_sha256": hashlib.sha256(TEMPLATE.read_bytes()).hexdigest()}
    cid = None
    try:
        d.pull_if_missing(image, "linux/arm64")
        plat = d.local_platform(image)
        rec["platform"] = plat
        if plat != "linux/arm64":
            rec["status"] = "skipped_not_arm64"   # uprobes cannot see an emulated (Rosetta/QEMU) process
            return rec
        rec["digest"] = d.image_identity(image)[0]
        ports = discovery_ports(d.exposed_ports(image), row.get("starttls") or None)
        d.create_network(network)
        cid = d.run_target(image, "linux/arm64", network, run_args, certs)
        if not _wait_listeners(probe_image, network, cid, ports, start_s):
            rec["status"] = "no_listener_first_start"
            return rec
        procs = survey(cid)
        tp = pick_tls_process(procs)
        if tp is None:
            rec["status"] = "no_process"
            return rec
        pid, exe, libs, go = tp["pid"], tp["exe"], tp["libs"], tp["go"]
        rec.update(libs_mapped=libs, exe=exe, openssl_static=not libs, go_binary=go,
                   processes=[{"exe": p["exe"], "libs": p["libs"], "go": p["go"]} for p in procs][:12])
        hooked = "ssl" in libs   # bpftrace and Tetragon hook libssl; without it they have nothing to observe
        if hooked:
            script = render(TEMPLATE.read_text(), pid, libs, exe)
            _sh("docker", "run", "-d", "--name", bt_name, *PRIV, OBSERVER_IMAGE, "bpftrace", "-e", script, check=True)
            if not _wait_log(bt_name, "EV\tready", 60):
                rec["status"] = "observer_not_ready"
                rec["observer_log"] = (_sh("docker", "logs", bt_name).stderr or "")[-1500:]
                return rec
        if tetragon_image and "ssl" in libs:
            (raw_dir / f"{tag}-policy.yaml").write_text(tetragon_policy(f"pqcr-{tag}", f"/proc/{pid}/root{libs['ssl']}"))
            _sh("docker", "run", "-d", "--name", tg_name, "--pid=host", "--cgroupns=host", "--privileged",
                "-v", "/sys/kernel/btf/vmlinux:/var/lib/tetragon/btf", "-v", f"{raw_dir}:/pol", tetragon_image,
                "/usr/bin/tetragon", "--tracing-policy", f"/pol/{tag}-policy.yaml",
                "--export-filename", f"/pol/{tag}-tetragon.json")
            if not _wait_log(tg_name, "Added TracingPolicy with success", 90):
                rec["tetragon_error"] = (_sh("docker", "logs", tg_name).stdout + _sh("docker", "logs", tg_name).stderr)[-600:]
        if ig_image:
            cname = d._docker("inspect", "--format", "{{.Name}}", cid).strip().lstrip("/")
            _sh("docker", "run", "-d", "--name", ig_name, "--privileged", "--pid=host", "-v", "/:/host",
                "-v", "/run/docker.sock:/run/docker.sock", "-v", "pqcr-ig-store:/var/lib/ig", ig_image,
                "run", IG_GADGET, "-c", cname, "-o", "json")
            _wait_log(ig_name, "{", 5)
            time.sleep(20)   # gadget pull/attach on first use
        d._docker("restart", "-t", "10", cid)     # start-up configuration now happens under observation
        found = _wait_listeners(probe_image, network, cid, ports, start_s)
        tp2 = pick_tls_process(survey(cid)) or {"pid": 0}
        pid2 = tp2["pid"]
        ns_link = _sh("docker", "run", "--rm", *PRIV, OBSERVER_IMAGE, "readlink", f"/proc/{pid2}/ns/pid").stdout
        m = re.search(r"\[(\d+)\]", ns_link)
        target_ns = int(m.group(1)) if m else None
        rec["target_pidns"] = target_ns
        mod = None
        if ecapture_image and found:
            # Containers on one bridge talk at layer 2, past the bridge device's own hooks: capture on the target's
            # host-side veth (its peer index is the target's eth0 iflink), found after the restart recreated it.
            iflink = _sh("docker", "run", "--rm", *PRIV, OBSERVER_IMAGE, "cat",
                         f"/proc/{pid2}/root/sys/class/net/eth0/iflink").stdout.strip()
            veth = _sh("docker", "run", "--rm", "--network", "host", OBSERVER_IMAGE, "sh", "-c",
                       f"for i in /sys/class/net/*; do [ \"$(cat $i/ifindex)\" = \"{iflink}\" ] && basename $i; done"
                       ).stdout.strip()
            lib2 = libs.get("ssl")
            mod = (["tls", f"--libssl=/proc/{pid2}/root{lib2}"] if lib2 else
                   ["gotls", f"--elfpath=/proc/{pid2}/root{exe}"])   # not Go: eCapture fails and says so
        if ecapture_image and found and mod:
            _sh("docker", "run", "-d", "--name", ec_name, *PRIV, "--network", "host", "-v", f"{raw_dir}:/raw",
                ecapture_image, *mod, "-m", "pcap", "-i", veth or "eth0", f"--pcapfile=/raw/{tag}.pcapng")
            rec["ecapture_iface"] = veth
            _wait_log(ec_name, "probe started successfully", 30)
        base = dict(image=image, platform="linux/arm64", condition=cond, probe_image=probe_image,
                    started_at=rec["started_at"], harness_sha=rec["harness_sha"], digest=rec["digest"])
        wire = []
        for port, banner in sorted(found.items()):
            if banner.startswith("SSH-"):
                continue
            r = _probe_tls(probe_image, network, port, 10, base, row.get("starttls") or None, PROFILES)
            wire.append({"port": port, "status": r.status,
                         "selected": {k: (o.selected_group if o.completed else None) for k, o in (r.tls or {}).items()}})
        rec["wire"] = wire
        time.sleep(2)
        if hooked:
            _sh("docker", "stop", "-t", "5", bt_name)
            out = _sh("docker", "logs", bt_name)
            evs, foreign = only_target(parse_events(out.stdout), target_ns)
            rec["foreign_events_dropped"] = foreign
            rec["events"] = evs[:400]
            rec["observed"] = summarize_events(evs)
            rec["observer_warnings"] = sorted({l.strip() for l in out.stderr.splitlines() if "WARNING" in l})[:20]
        else:
            rec["observed"] = {"groups_set_by": "unobserved",
                               "reason": "no libssl mapped (TLS in the binary)" + (" - Go" if go else "")}
        if ecapture_image and mod:
            _sh("docker", "stop", "-t", "5", ec_name)
            pc = raw_dir / f"{tag}.pcapng"
            sh = _sh("docker", "run", "--rm", "-v", f"{raw_dir}:/raw", "--entrypoint", "tshark", probe_image,
                     "-r", f"/raw/{pc.name}", "-Y", "tls.handshake.type == 2", "-T", "fields", "-e", "tcp.srcport",
                     "-e", "tls.handshake.extensions_key_share_group",
                     "-e", "tls.handshake.extensions_key_share_selected_group") if pc.exists() else None
            rec["ecapture"] = {"module": mod[0], "pcapng": pc.name,
                               "pcapng_sha256": _sha256(pc), "server_hello_groups": parse_server_hellos(sh.stdout if sh else ""),
                               "log_tail": _sh("docker", "logs", ec_name).stdout[-800:]}
        if tetragon_image and "ssl" in libs:
            time.sleep(3)
            _sh("docker", "stop", "-t", "5", tg_name)
            tj = raw_dir / f"{tag}-tetragon.json"
            rec["tetragon"] = {"image": tetragon_image, "export_sha256": _sha256(tj),
                               **summarize_tetragon(tj.read_text().splitlines() if tj.exists() else [], cid)}
        if ig_image:
            _sh("docker", "stop", "-t", "5", ig_name)
            igl = _sh("docker", "logs", ig_name)
            rec["ig"] = {"gadget": IG_GADGET, **summarize_ig(igl.stdout), "stderr_tail": igl.stderr[-400:]}
        rec["status"] = "observed" if found else "no_listener_after_restart"
        return rec
    except (d.DockerError, subprocess.SubprocessError, ValueError) as e:
        rec["status"] = "error"
        rec["error"] = str(e)[:800]
        return rec
    finally:
        for n in (bt_name, ec_name, ig_name, tg_name):
            _sh("docker", "rm", "-f", n)
        d.cleanup(cid, network, image, prune=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--raw-dir", required=True, help="outside the repository: pcapng files hold TLS secrets")
    ap.add_argument("--certs", default=str(REPO / "results" / "certs"))
    ap.add_argument("--probe-image", default=DEFAULT_PROBE_IMAGE)
    ap.add_argument("--ecapture-image")
    ap.add_argument("--ig-image")
    ap.add_argument("--tetragon-image")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    raw = Path(a.raw_dir).resolve()
    if REPO.resolve() in raw.parents or raw == REPO.resolve():
        raise SystemExit("--raw-dir must be outside the repository")
    raw.mkdir(parents=True, exist_ok=True)
    certs = ensure_certs(a.probe_image, Path(a.certs))
    done = set()
    if Path(a.out).exists():
        done = {(json.loads(l)["image"], json.loads(l)["condition"]) for l in open(a.out) if l.strip()}
    rows = list(csv.DictReader(open(a.corpus)))[: a.limit]
    for row in rows:
        if (row["image"], row.get("condition", "C0")) in done:
            continue
        rec = observe(row, certs, raw, probe_image=a.probe_image, ecapture_image=a.ecapture_image,
                      ig_image=a.ig_image, tetragon_image=a.tetragon_image)
        with open(a.out, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"{rec['image']} {rec.get('status')} {rec.get('observed', {}).get('groups_set_by')} "
              f"{rec.get('observed', {}).get('app_group_lists')} wire={[w['selected'] for w in rec.get('wire', [])]}",
              flush=True)


if __name__ == "__main__":
    main()
