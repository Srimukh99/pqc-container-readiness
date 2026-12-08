"""Static analysis of an image filesystem (a `docker export` tar stream): versions, configs, prediction.

Nothing is executed. Facts come from library banners, package databases, binaries' build info and
config files. `predict()` applies the pre-registered four-layer model (spec 6.1) and returns, per
protocol, True (PQ by default), False (classical) or None (cannot tell), with the reason.
"""
from __future__ import annotations

import fnmatch
import io
import posixpath
import re
import tarfile
from dataclasses import asdict, dataclass, field

HYBRID_NAMES = {"x25519mlkem768", "secp256r1mlkem768", "secp384r1mlkem1024"}
PQ_SSH = {"mlkem768x25519-sha256", "mlkem768nistp256-sha256", "sntrup761x25519-sha512",
          "sntrup761x25519-sha512@openssh.com"}

MAX_READ = 300 * 1024 * 1024
_OPENSSL_BANNER = re.compile(rb"OpenSSL (\d+\.\d+\.\d+)[a-z]?(?:-[\w.+~]+)? +\d{1,2} \w{3} \d{4}")
_OPENSSH_BANNER = re.compile(rb"OpenSSH_(\d+\.\d+)(p\d+)?")
_GO_MAGIC = b"\xff Go buildinf:"
_GO_VERSION = re.compile(rb"go1\.(\d+)(?:\.(\d+))?")

CONFIG_GLOBS = [
    "etc/ssl/openssl.cnf", "usr/lib/ssl/openssl.cnf", "etc/pki/tls/openssl.cnf", "usr/local/ssl/openssl.cnf",
    "etc/ssl/openssl.cnf.d/*", "etc/pki/tls/openssl.d/*", "etc/crypto-policies/config",
    "etc/crypto-policies/back-ends/opensslcnf.config", "etc/crypto-policies/back-ends/openssh*.config",
    "etc/nginx/*.conf", "etc/nginx/*/*.conf", "etc/nginx/*/*", "usr/local/nginx/conf/*.conf",
    "etc/apache2/*.conf", "etc/apache2/*/*.conf", "etc/httpd/conf/*.conf", "etc/httpd/conf.d/*.conf",
    "usr/local/apache2/conf/*.conf", "usr/local/apache2/conf/extra/*.conf",
    "etc/haproxy/haproxy.cfg", "usr/local/etc/haproxy/haproxy.cfg",
    "etc/ssh/sshd_config", "etc/ssh/sshd_config.d/*", "config/ssh_host_keys/sshd_config", "etc/dropbear/*",
    "etc/os-release", "usr/lib/os-release",
    "*/release",  # JDK release file
]
LIB_GLOBS = ["*libcrypto.so*", "*libcrypto-*.so*"]
BIN_DIRS = ("usr/local/bin/", "usr/bin/", "usr/sbin/", "bin/", "sbin/", "app/", "opt/", "usr/local/sbin/", "ko-app/")
SSHD_GLOBS = ["usr/sbin/sshd", "usr/sbin/sshd-session", "usr/libexec/openssh/sshd-session", "usr/lib/openssh/sshd-session"]


@dataclass
class Facts:
    os_release: str = ""
    system_openssl: str | None = None          # libcrypto in a system lib dir
    openssl_banners: dict[str, str] = field(default_factory=dict)  # path -> version (incl. bundled, e.g. node)
    libssl_package: str | None = None           # dpkg/apk package version (shows backports)
    openssh_server: str | None = None
    go_binaries: dict[str, str] = field(default_factory=dict)       # path -> "1.24.3"
    java_versions: dict[str, str] = field(default_factory=dict)     # JAVA_HOME -> version
    configs: dict[str, str] = field(default_factory=dict)           # path -> text (configs only)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["configs"] = sorted(self.configs)  # keep paths only in records
        return d


def _uvarint(b: bytes, i: int) -> tuple[int, int]:
    x = s = 0
    while True:
        c = b[i]; i += 1
        x |= (c & 0x7F) << s
        if c < 0x80:
            return x, i
        s += 7


def go_build_version(data: bytes) -> str | None:
    """Go toolchain version from the buildinfo blob (Go >= 1.18 inline format), with a banner fallback."""
    k = data.find(_GO_MAGIC)
    if k >= 0 and len(data) > k + 32 and data[k + 15] & 0x2:
        n, j = _uvarint(data, k + 32)
        v = data[j:j + n].decode("ascii", "replace")
        if v.startswith("go1."):
            return v[2:].split()[0].split("-")[0]
    return None


def _wanted(path: str) -> str | None:
    if any(fnmatch.fnmatch(path, g) for g in CONFIG_GLOBS):
        return "config"
    base = posixpath.basename(path)
    if any(fnmatch.fnmatch(base, g) for g in LIB_GLOBS):
        return "lib"
    if path in SSHD_GLOBS or base in ("sshd", "sshd-session"):
        return "sshd"
    if path in ("var/lib/dpkg/status", "lib/apk/db/installed"):
        return "pkgdb"
    if path.startswith(BIN_DIRS) or base in ("node", "java"):
        return "bin"
    return None


POLICY_DIRS = ("usr/share/crypto-policies/", "etc/crypto-policies/")
NOT_GO_DIRS = ("usr/share/", "usr/lib/", "lib/", "lib64/", "usr/lib64/", "proc/", "sys/", "var/lib/")
MAX_SIDE = 256 * 1024


def _resolve_link(link: str, target: str, links: dict[str, str], side: dict[str, str]) -> str | None:
    """Follow a symlink chain inside the image (never the host), at most 8 hops. Returns file text or None."""
    cur_link, cur = link, target
    for _ in range(8):
        base = cur if cur.startswith("/") else posixpath.join("/" + posixpath.dirname(cur_link), cur)
        norm = posixpath.normpath(base).lstrip("/")
        if norm in side:
            return side[norm]
        if norm in links:
            cur_link, cur = norm, links[norm]
            continue
        return None
    return None


def analyze_tar(fileobj, follow_links: bool = False) -> Facts:
    """Stream a `docker export` tar and collect facts.

    follow_links=True enables the post-hoc second-pass collection (not pre-registered): crypto-policy
    symlinks are resolved inside the image, and executables outside the usual bin dirs are checked for Go
    build info."""
    f = Facts()
    links: dict[str, str] = {}
    side: dict[str, str] = {}
    with tarfile.open(fileobj=fileobj, mode="r|*") as tar:
        for m in tar:
            path = m.name.lstrip("./")
            if follow_links and m.issym() and (_wanted(path) == "config" or path.startswith(POLICY_DIRS)):
                links[path] = m.linkname
                continue
            if not m.isfile() or m.size > MAX_READ:
                continue
            kind = _wanted(path)
            data: bytes | None = None
            if follow_links and path.startswith(POLICY_DIRS) and m.size <= MAX_SIDE:
                data = tar.extractfile(m).read()  # a stream tar cannot be re-read, so keep it for below
                side[path] = data.decode("utf-8", "replace")
            if (kind is None and follow_links and m.mode & 0o111 and m.size >= 1024
                    and not path.startswith(NOT_GO_DIRS) and ".so" not in posixpath.basename(path)):
                kind = "bin"
            if kind is None:
                continue
            if kind == "bin" and m.size < 1024:
                continue
            if data is None:
                data = tar.extractfile(m).read()
            if kind == "config":
                if path.endswith("release") and "JAVA_VERSION" in data[:4096].decode("utf-8", "replace"):
                    mm = re.search(r'JAVA_VERSION="([^"]+)"', data.decode("utf-8", "replace"))
                    if mm:
                        f.java_versions[posixpath.dirname(path)] = mm.group(1)
                    continue
                if path.endswith("os-release"):
                    f.os_release = data.decode("utf-8", "replace")
                    continue
                f.configs[path] = data.decode("utf-8", "replace")
            elif kind == "pkgdb":
                f.libssl_package = f.libssl_package or _libssl_from_pkgdb(path, data.decode("utf-8", "replace"))
            elif kind in ("lib", "bin", "sshd"):
                if not data.startswith(b"\x7fELF"):
                    continue
                b = _OPENSSL_BANNER.search(data)
                if b:
                    f.openssl_banners[path] = b.group(1).decode()
                    if kind == "lib" and (f.system_openssl is None or path.startswith(("usr/lib", "lib"))):
                        f.system_openssl = b.group(1).decode()
                if kind == "sshd" or posixpath.basename(path) == "sshd":
                    s = _OPENSSH_BANNER.search(data)
                    if s and f.openssh_server is None:
                        f.openssh_server = s.group(1).decode()
                if kind == "bin":
                    gv = go_build_version(data)
                    if gv:
                        f.go_binaries[path] = gv
    if follow_links:
        for link, target in links.items():
            if _wanted(link) != "config" or link in f.configs:
                continue
            text = _resolve_link(link, target, links, {**side, **f.configs})
            if text is not None:
                f.configs[link] = text
    return f


def _libssl_from_pkgdb(path: str, text: str) -> str | None:
    if path.endswith("dpkg/status"):
        for block in text.split("\n\n"):
            if re.search(r"^Package: libssl3(t64)?$", block, re.M) and "Status: install ok installed" in block:
                mm = re.search(r"^Version: (\S+)", block, re.M)
                return mm.group(1) if mm else None
    else:  # apk
        for block in text.split("\n\n"):
            if re.search(r"^P:libssl\d", block, re.M):
                mm = re.search(r"^V:(\S+)", block, re.M)
                return mm.group(1) if mm else None
    return None


# ---------- config resolution ----------

def _vkey(v: str | None) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:3]) if v else ()


def join_continuations(text: str) -> str:
    """Join `\\`-continued lines. Comment lines never continue; a trailing `\\` at EOF is dropped."""
    out: list[str] = []
    buf = ""
    for line in text.splitlines():
        if not buf and line.lstrip().startswith("#"):
            out.append("")
            continue
        if line.rstrip().endswith("\\"):
            buf += (line.lstrip() if buf else line).rstrip()[:-1]
            continue
        out.append(buf + line.lstrip() if buf else line)
        buf = ""
    if buf:
        out.append(buf)
    return "\n".join(out) + "\n"


def _strip_comments(text: str) -> list[str]:
    return [l.split("#", 1)[0].rstrip() for l in text.splitlines()]


def openssl_groups(configs: dict[str, str]) -> tuple[str | None, str | None]:
    """Resolve Groups/Curves set through openssl_conf -> ssl_conf -> system_default (incl. .include).
    Returns (value, source path) or (None, None)."""
    for path, text in configs.items():
        if not ("openssl" in path and (path.endswith(".cnf") or path.endswith(".config") or "openssl.d" in path
                                       or "openssl.cnf.d" in path)):
            continue
        for line in _strip_comments(text):
            mm = re.match(r"\s*(Groups|Curves)\s*=\s*(.+)$", line, re.I)
            if mm:
                return mm.group(2).strip(), path
    return None, None


def server_curve_directives(configs: dict[str, str]) -> list[tuple[str, str, str]]:
    """(server, path, value) for nginx ssl_ecdh_curve, Apache SSLOpenSSLConfCmd Groups|Curves, HAProxy curves."""
    out = []
    for path, text in configs.items():
        for line in _strip_comments(text):
            s = line.strip()
            if m := re.search(r"(?:^|[\s{;])ssl_ecdh_curve\s+([^;]+);", s):
                out.append(("nginx", path, m.group(1).strip()))
            elif m := re.search(r"SSLOpenSSLConfCmd\s+(?:Groups|Curves)\s+(\S+)", s, re.I):
                out.append(("apache", path, m.group(1).strip().strip('"')))
            elif m := re.match(r"(?:ssl-default-bind-curves|curves)\s+(\S+)", s):
                if "haproxy" in path:
                    out.append(("haproxy", path, m.group(1)))
    return out


def sshd_kex(configs: dict[str, str]) -> tuple[str | None, str | None]:
    """First KexAlgorithms in the global section, honouring Include order (drop-ins usually first)."""
    main = configs.get("etc/ssh/sshd_config") or configs.get("config/ssh_host_keys/sshd_config")
    if main is None:
        return None, None
    order: list[tuple[str, str]] = []

    def walk(path: str, text: str) -> None:
        for line in _strip_comments(text):
            s = line.strip()
            if re.match(r"Match\s", s, re.I):
                return  # global section ends at the first Match
            if m := re.match(r"Include\s+(.+)", s, re.I):
                for pat in m.group(1).split():
                    pat = pat if pat.startswith("/") else "/etc/ssh/" + pat
                    for p in sorted(k for k in configs if fnmatch.fnmatch("/" + k, pat)):
                        walk(p, configs[p])
            elif m := re.match(r"KexAlgorithms\s+(\S+)", s, re.I):
                order.append((m.group(1), path))

    walk("etc/ssh/sshd_config", main)
    return order[0] if order else (None, None)


# ---------- prediction (pre-registered model) ----------

def _list_has_hybrid(value: str) -> bool:
    names = {n.lstrip("?*-").lower() for n in re.split(r"[:/,\s]+", value) if n}
    return bool(names & HYBRID_NAMES)


def _openssl_layer(version: str | None, groups: str | None) -> tuple[bool | None, str]:
    if not version:
        return None, "no OpenSSL library found"
    capable = _vkey(version) >= (3, 5)
    if groups is None:
        return capable, f"OpenSSL {version} default groups"
    if "default" in groups.lower():
        removed = any(n.lstrip("?").lower().startswith("-x25519mlkem768") for n in re.split(r"[:/]", groups))
        return (capable and not removed), f"OpenSSL {version}; Groups={groups} (DEFAULT-modified; CVE-2026-2673 class)"
    return (capable and _list_has_hybrid(groups)), f"OpenSSL {version}; Groups={groups}"


def _java_hybrid(v: str | None, corrected: bool) -> bool | None:
    """JEP 527 hybrid TLS: JDK 27; corrected (post-hoc) rule adds the 25.0.5 backport (Oracle 25.0.5 release notes)."""
    if not v:
        return None
    k = _vkey(v)
    if k >= (27,):
        return True
    return bool(corrected and k[:1] == (25,) and len(k) > 2 and k[2] >= 5)


def predict(facts: Facts, entrypoint: list[str], _java_corrected: bool = False) -> dict:
    """Return {'tls': (label, reason), 'ssh': (label, reason)} per spec 6.1 layers."""
    cmd = " ".join(entrypoint).lower()
    groups, gsrc = openssl_groups(facts.configs)
    directives = server_curve_directives(facts.configs)

    # runtime layer: which TLS stack serves?
    go = [p for p in facts.go_binaries if posixpath.basename(p) and posixpath.basename(p) in cmd]
    if go or (facts.go_binaries and not facts.system_openssl and not any(
            k for k in facts.openssl_banners if "node" in k)):
        path = go[0] if go else next(iter(facts.go_binaries))
        v = facts.go_binaries[path]
        tls = (_vkey(v) >= (1, 24), f"Go {v} crypto/tls default ({path})")
    elif "node" in cmd and any("node" in k for k in facts.openssl_banners):
        v = next(v for k, v in facts.openssl_banners.items() if "node" in k)
        tls = (_vkey(v) >= (3, 5), f"Node bundled OpenSSL {v}")
    elif "java" in cmd or ("catalina" in cmd) or (facts.java_versions and not facts.system_openssl):
        v = next(iter(facts.java_versions.values()), None)
        tls = (_java_hybrid(v, _java_corrected), f"Java JSSE {v} (hybrid from JDK 27; 25.0.5+ backport in v2)")
    else:
        tls = _openssl_layer(facts.system_openssl, groups)
        if gsrc:
            tls = (tls[0], tls[1] + f" [{gsrc}]")
        for server, path, value in directives:
            if value.lower() in ("auto", "default"):
                continue
            tls = (tls[0] is True and _list_has_hybrid(value) if tls[0] is not None else None,
                   tls[1] + f"; {server} {value} [{path}]")

    # SSH
    if facts.openssh_server:
        kex, ksrc = sshd_kex(facts.configs)
        base_pq = _vkey(facts.openssh_server) >= (8, 5)  # sntrup761 in default list from 8.5; client order decides
        if kex is None:
            ssh = (base_pq, f"OpenSSH {facts.openssh_server} defaults")
        elif kex[0] in "+^":
            ssh = (base_pq or (kex[0] == "^" and bool(set(kex[1:].split(",")) & PQ_SSH)),
                   f"OpenSSH {facts.openssh_server}; KexAlgorithms {kex} [{ksrc}]")
        elif kex[0] == "-":
            removed = set(kex[1:].split(","))
            ssh = (base_pq and not PQ_SSH.issubset(removed | {"mlkem768nistp256-sha256", "sntrup761x25519-sha512"}),
                   f"OpenSSH {facts.openssh_server}; KexAlgorithms {kex} [{ksrc}]")
        else:
            ssh = (bool(set(kex.split(",")) & PQ_SSH), f"OpenSSH {facts.openssh_server}; KexAlgorithms {kex} [{ksrc}]")
    else:
        ssh = (None, "no OpenSSH server")
    return {"tls": tls, "ssh": ssh}


def predict_v2(facts: Facts, entrypoint: list[str]) -> dict:
    """Post-hoc second pass (NOT pre-registered): same model as predict(), with continuation lines joined.
    Pair with analyze_tar(..., follow_links=True) for the symlink and Go-binary fixes."""
    joined = Facts(**{**asdict(facts), "configs": {p: join_continuations(t) for p, t in facts.configs.items()}})
    return predict(joined, entrypoint, _java_corrected=True)
