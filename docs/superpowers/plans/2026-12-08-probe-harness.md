# Probe Harness (Week 1) Implementation Plan

> **For agentic workers:** Implement this plan task by task, using subagents or inline. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a pinned probe-toolchain container and a harness that starts one target image on an isolated Docker network. The harness probes the image's TLS listeners with profiles P1, P2 and P3 and its SSH listeners with the OpenSSH 10 client and ssh-audit, reads the server-selected group (and any HelloRetryRequest) from a packet capture, and writes one JSON record per endpoint. A smoke corpus must reproduce the predicted hybrid-vs-classical outcomes.

**Architecture:** A Python 3.12 CLI (`harness/run_image.py`) on the Mac drives the `docker` CLI. The target runs on an `--internal` bridge network. All probing and capture happen inside the `pqcr-probe` container attached to the same network, so the host needs no packet capture. Parsing (tshark field output, `ssh -vv` stderr, ssh-audit JSON) lives in pure functions with fixture-based unit tests. Docker-dependent tests are marked `integration` and run only on the Mac.

**Tech Stack:**
- Python 3.12, pytest, the `docker` CLI (Docker Desktop on Apple Silicon)
- Probe image `debian:trixie` (OpenSSL 3.5.x, OpenSSH 10.0p1), tshark, ssh-audit 3.9.0 (pip)

**Spec:** `docs/superpowers/specs/2026-12-07-pqc-container-readiness-design.md` (§6.4, §9.1, §9.2)

## Global Constraints

- **Hybrid group codepoints:**
  - X25519MLKEM768 = 0x11EC (4588)
  - SecP256r1MLKEM768 = 0x11EB (4587)
  - SecP384r1MLKEM1024 = 0x11ED (4589)
  - Verify against the IANA registry in Task 1 (spec §8).
- **HelloRetryRequest detection:** ServerHello.random equals the RFC 8446 constant `cf21ad74e59a6111be1d8c021e65b891c2a211167abb8c5e079e09e2c8a8339c`.
- **Probe profiles:**
  - **P1:** groups `*X25519MLKEM768:*X25519` (two key shares)
  - **P2:** groups `X25519:X25519MLKEM768` (offers the hybrid, key share for X25519 only)
  - **P3:** groups `X25519:secp256r1`
  - Verify the key-share syntax against the OpenSSL 3.5 `SSL_CTX_set1_groups_list` man page in Task 1.
- **Headline label "PQ by default":** under C0, P1's ServerHello selects one of the three hybrid codepoints. P2's HelloRetryRequest is recorded separately (spec §9.1).
- **Target isolation:** `docker network create --internal`. The target runs with `--cap-drop ALL --memory 512m --pids-limit 256` and never publishes ports to the host.
- **Primary platform:** `linux/arm64`. `linux/amd64` is optional via `--platform` and uses timeouts ×3 (spec §9.2).
- **Pinning:** every target is recorded by the digest `docker image inspect` reports. The probe image is tagged `pqcr-probe:<git short sha>`.
- **Disk:** the harness removes the target container and network after every image. `--prune` also removes the image.
- **Commits:** plain imperative messages with no attribution trailers (user preference).

## Review Focus

1. **Target that never listens, exits immediately or crashes.** Expect a record with `status: "no_listener"` or `"exited"` within the start timeout, never a hang. Pinned in Task 4 by `test_exited_target_records_status`.
2. **Listener that isn't TLS or SSH** (HTTP on port 80, Redis), or **STARTTLS** (Postgres 5432). Expect `protocol: "unknown"`, `status: "no_tls_handshake"`, no crash, and the run continues to the next port. Pinned in Task 2 by `test_classify_non_tls_output` and in Task 4 by `test_plain_http_port_is_skipped`.
3. **Server that refuses the probe's offer** (PQ-only server under P3, or classical-only under a hypothetical PQ-only probe). Expect `selected_group: null`, `alert` recorded, and the profile marked `handshake_failed`, not an exception. Pinned in Task 2 by `test_parse_alert_only`.
4. **Self-signed or mismatched certificate.** Expect the probe to still record the negotiated group, since verification is off and only the key exchange matters. Pinned in Task 2 by `test_probe_command_disables_verification`.
5. **Slow emulated amd64 start.** Expect the timeout multiplier to apply and `platform` to be recorded. Pinned in Task 4 by `test_amd64_scales_timeouts`.

---

### Task 1: Repository scaffold and probe toolchain image

**Files:**
- Create: `pyproject.toml` (pytest config, marker `integration`), `.gitignore`, `README.md` (one-paragraph purpose, how to run)
- Create: `harness/probe-image/Dockerfile`
- Create: `harness/probe-image/verify.sh`
- Create: `docs/verification-log.md`
- Test: `tests/integration/test_probe_image.py`

**Interfaces:**
- Produces: Docker image `pqcr-probe:<sha>`, containing:
  - `openssl` (3.5.x)
  - `ssh` (OpenSSH ≥10.0)
  - `ssh-audit` 3.9.0
  - `tshark`
  - `/usr/local/bin/verify.sh`, which prints `KEY=VALUE` lines: `OPENSSL_VERSION`, `OPENSSH_VERSION`, `SSH_AUDIT_VERSION`, `TSHARK_VERSION`, `MLKEM_KEM=yes|no`

- [ ] **Step 1: Write the failing test** `test_probe_image_has_pq_toolchain`

```python
@pytest.mark.integration
def test_probe_image_has_pq_toolchain(probe_image):
    out = docker_run(probe_image, ["verify.sh"])
    kv = dict(l.split("=", 1) for l in out.splitlines() if "=" in l)
    assert kv["OPENSSL_VERSION"].startswith("3.5") or kv["OPENSSL_VERSION"].startswith("3.6")
    assert int(kv["OPENSSH_VERSION"].split(".")[0]) >= 10
    assert kv["SSH_AUDIT_VERSION"] == "3.9.0"
    assert kv["MLKEM_KEM"] == "yes"
```

`probe_image` is a session fixture in `tests/conftest.py` that runs `docker build -t pqcr-probe:test harness/probe-image`. `docker_run` is a helper that runs `docker run --rm` and returns stdout.

- [ ] **Step 2: Run it to verify it fails**

Run: `pytest -m integration tests/integration/test_probe_image.py -v`
Expected: FAIL (the Dockerfile does not exist).

- [ ] **Step 3: Implement the Dockerfile and verify.sh**
  - Base the Dockerfile on `debian:trixie` with an apt snapshot date pinned through `snapshot.debian.org`, recorded in a comment.
  - Packages: `openssl openssh-client tshark python3-pip ca-certificates`. Install `pip install --break-system-packages ssh-audit==3.9.0`.
  - `verify.sh` derives `MLKEM_KEM` from `openssl list -kem-algorithms | grep -qi ML-KEM`.

- [ ] **Step 4: Run the test to verify it passes**

Run: `pytest -m integration tests/integration/test_probe_image.py -v`
Expected: PASS.

- [ ] **Step 5: Record the verification items**

Append to `docs/verification-log.md`, with source URL and date for each:
- the IANA codepoints for the three hybrid groups
- the OpenSSL 3.5 `*` key-share syntax from `SSL_CTX_set1_curves.pod`
- the exact versions `verify.sh` printed

If any differs from Global Constraints, stop and update the constraint first.

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml .gitignore README.md harness/probe-image tests docs/verification-log.md
git commit -m "Add pinned PQ probe toolchain image"
```

### Task 2: TLS probe command and capture parser

**Files:**
- Create: `harness/probes/tls.py`
- Create: `tests/unit/test_tls.py`
- Create: `tests/fixtures/tshark/` (text fixtures)

**Interfaces:**
- Produces:
  - `PROFILES: dict[str, str]`, with keys `"P1"`, `"P2"`, `"P3"` mapping to the group strings above.
  - `probe_command(host: str, port: int, profile: str, timeout_s: int) -> list[str]`: the shell argv run inside the probe container. It starts `tshark -i eth0 -f "tcp port {port}" -w /tmp/c.pcap` in the background, runs `openssl s_client -connect host:port -groups {PROFILES[p]} -tls1_3 -brief -verify_quiet </dev/null`, stops tshark, then prints the tshark field dump of the pcap between markers `---TSHARK---` and `---END---`.
  - `TSHARK_FIELDS = ["tls.handshake.type", "tls.handshake.random", "tls.handshake.extensions_key_share_group", "tls.alert_message.desc"]`
  - `parse_capture(text: str) -> TlsObservation`
  - `@dataclass TlsObservation(selected_group: int | None, hrr: bool, hrr_group: int | None, alert: int | None, is_tls: bool)`
  - `HYBRID_GROUPS = {0x11EC, 0x11EB, 0x11ED}`

- [ ] **Step 1: Write the failing tests**

```python
def test_parse_direct_hybrid(): # fixture: ServerHello, key_share 4588, normal random
    o = parse_capture(load("direct_hybrid.txt"))
    assert (o.selected_group, o.hrr, o.is_tls) == (0x11EC, False, True)

def test_parse_hrr_then_hybrid(): # HRR random + group 4588, then second ServerHello 4588
    o = parse_capture(load("hrr_hybrid.txt"))
    assert o.hrr and o.hrr_group == 0x11EC and o.selected_group == 0x11EC

def test_parse_direct_classical():
    assert parse_capture(load("direct_x25519.txt")).selected_group == 0x001D

def test_parse_alert_only():
    o = parse_capture(load("alert_handshake_failure.txt"))
    assert o.selected_group is None and o.alert == 40

def test_classify_non_tls_output():
    assert parse_capture("---TSHARK---\n---END---").is_tls is False

def test_probe_command_disables_verification():
    cmd = " ".join(probe_command("t", 443, "P2", 10))
    assert "-groups X25519:X25519MLKEM768" in cmd and "-verify_quiet" in cmd and "-tls1_3" in cmd
```

Fixtures are tab-separated lines in `TSHARK_FIELDS` order, one per TLS record carrying the fields. Hand-write them now, and replace them with real captures in Task 5, Step 4.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `pytest tests/unit/test_tls.py -v`
Expected: FAIL (module missing).

- [ ] **Step 3: Implement `harness/probes/tls.py`**
  - The ServerHello is handshake type 2.
  - A HelloRetryRequest is a type-2 message whose random equals the RFC 8446 constant.
  - `selected_group` is the key_share group of the last non-HRR ServerHello.
  - `is_tls` is true when any TLS handshake or alert line appears.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `pytest tests/unit/test_tls.py -v`
Expected: 6 passed.

- [ ] **Step 5: Commit**

```bash
git add harness/probes/tls.py tests/unit/test_tls.py tests/fixtures/tshark
git commit -m "Add TLS probe profiles and ServerHello/HRR capture parser"
```

### Task 3: SSH probe and parsers

**Files:**
- Create: `harness/probes/ssh.py`
- Create: `tests/unit/test_ssh.py`
- Create: `tests/fixtures/ssh/`

**Interfaces:**
- Produces:
  - `ssh_command(host: str, port: int, timeout_s: int) -> list[str]`. It runs `ssh -vv -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout={t} -p {port} probe@{host} true`, then `ssh-audit -j -p {port} {host}`, with stdout and stderr separated by markers `---SSHVV---`, `---AUDIT---` and `---END---`.
  - `parse_kex_line(stderr: str) -> str | None`: extracts the algorithm from the `debug1: kex: algorithm: <name>` line.
  - `parse_audit(json_text: str) -> SshAudit`
  - `@dataclass SshAudit(banner: str | None, kex_offered: list[str], pq_offered: list[str])`
  - `PQ_SSH_KEX = {"mlkem768x25519-sha256", "sntrup761x25519-sha512", "sntrup761x25519-sha512@openssh.com", "mlkem768nistp256-sha256"}`

- [ ] **Step 1: Write the failing tests**

```python
def test_kex_mlkem():
    assert parse_kex_line(load("vv_openssh10.txt")) == "mlkem768x25519-sha256"
def test_kex_sntrup():
    assert parse_kex_line(load("vv_openssh92.txt")) == "sntrup761x25519-sha512@openssh.com"
def test_kex_missing_returns_none():
    assert parse_kex_line("ssh: connect to host t port 22: Connection refused") is None
def test_audit_pq_offered():
    a = parse_audit(load("audit_openssh10.json"))
    assert "mlkem768x25519-sha256" in a.pq_offered and a.banner.startswith("SSH-2.0-OpenSSH_10")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `pytest tests/unit/test_ssh.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement `harness/probes/ssh.py`**
  - `parse_audit` reads the ssh-audit 3.9.0 JSON keys `banner.raw` and `kex[].algorithm`.
  - If those keys differ, adjust to the real output captured in Task 5 and update the fixture.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `pytest tests/unit/test_ssh.py -v`
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add harness/probes/ssh.py tests/unit/test_ssh.py tests/fixtures/ssh
git commit -m "Add SSH KEX probe and parsers"
```

### Task 4: Single-image runner

**Files:**
- Create: `harness/docker_ops.py`
- Create: `harness/run_image.py`
- Create: `harness/record.py`
- Test: `tests/unit/test_record.py`
- Test: `tests/integration/test_run_image.py`

**Interfaces:**
- Consumes:
  - `probe_command`, `parse_capture`, `PROFILES`, `HYBRID_GROUPS` (Task 2)
  - `ssh_command`, `parse_kex_line`, `parse_audit`, `PQ_SSH_KEX` (Task 3)
- Produces:
  - `run_image(image: str, *, platform: str = "linux/arm64", condition: str = "C0", probe_image: str, start_timeout_s: int = 30, probe_timeout_s: int = 10, extra_run_args: list[str] = [], prune: bool = False) -> list[EndpointRecord]`
  - CLI: `python -m harness.run_image IMAGE [--platform] [--condition] [--prune] [--run-arg ...] --out results/run-<date>.jsonl`. Appends one JSON line per endpoint.
  - `@dataclass EndpointRecord`, with fields:
    - `image, digest, platform, condition, port, protocol ("tls"|"ssh"|"unknown")`
    - `status ("ok"|"no_listener"|"exited"|"no_tls_handshake"|"timeout")`
    - `tls: dict[str, TlsObservation] | None` (keyed by P1, P2, P3)
    - `ssh_kex: str | None, ssh_audit: SshAudit | None`
    - `pq_by_default: bool | None`
    - `probe_image, started_at, harness_sha`
  - `classify_pq_by_default(rec) -> bool | None`:
    - TLS: `tls["P1"].selected_group in HYBRID_GROUPS`
    - SSH: `ssh_kex in PQ_SSH_KEX`
    - None when status is not `"ok"`.
  - **Listener discovery:**
    - Ports come from `Config.ExposedPorts` (docker image inspect).
    - Plus a TCP connect sweep from the probe container over `22,443,8443,5432,3306,6379,5671,8883,9093` using `bash /dev/tcp`.
    - Each open port gets one SSH-banner read, and is probed as SSH if the banner starts with `SSH-`, otherwise with the TLS profiles.

- [ ] **Step 1: Write the failing unit tests (no Docker)**

```python
def test_pq_by_default_tls_uses_p1_only():
    r = rec(protocol="tls", status="ok", tls={"P1": obs(0x11EC), "P2": obs(0x001D), "P3": obs(0x001D)})
    assert classify_pq_by_default(r) is True
def test_pq_by_default_none_when_not_ok():
    assert classify_pq_by_default(rec(protocol="tls", status="timeout")) is None
def test_amd64_scales_timeouts():
    assert effective_timeouts("linux/amd64", 30, 10) == (90, 30)
def test_record_roundtrips_json():
    r = rec(protocol="ssh", status="ok", ssh_kex="mlkem768x25519-sha256")
    assert EndpointRecord.from_json(r.to_json()) == r
```

- [ ] **Step 2: Run them to verify they fail**

Run: `pytest tests/unit/test_record.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement `harness/record.py` and `harness/docker_ops.py`**
  - `record.py`: dataclasses, JSON round-trip, `classify_pq_by_default`, `effective_timeouts(platform, start, probe) -> tuple[int, int]` (×3 for amd64).
  - `docker_ops.py`, thin `subprocess` wrappers:
    - `create_network(name) -> None`
    - `run_target(image, platform, network, extra_args) -> str`
    - `inspect_digest(image) -> str`
    - `exposed_ports(image) -> list[int]`
    - `exec_probe(probe_image, network, argv, timeout_s) -> str`
    - `container_running(cid) -> bool`
    - `cleanup(cid, network, image, prune)`
  - `cleanup` always runs (try/finally).

- [ ] **Step 4: Run the unit tests to verify they pass**

Run: `pytest tests/unit/test_record.py -v`
Expected: 4 passed.

- [ ] **Step 5: Write the failing integration tests**

```python
@pytest.mark.integration
def test_exited_target_records_status(probe_image):
    recs = run_image("busybox:1.37", probe_image=probe_image, extra_run_args=["true"])
    assert [r.status for r in recs] == ["exited"]
@pytest.mark.integration
def test_plain_http_port_is_skipped(probe_image):
    recs = run_image("nginx:1.27-alpine", probe_image=probe_image)  # serves HTTP on 80 only
    assert all(r.status == "no_tls_handshake" for r in recs if r.port == 80)
```

- [ ] **Step 6: Implement `harness/run_image.py`** to make these pass. Leave no network or container behind; the test teardown asserts `docker network ls` has no `pqcr-` networks.

- [ ] **Step 7: Run the integration tests**

Run: `pytest -m integration tests/integration/test_run_image.py -v`
Expected: 2 passed, and no leftover `pqcr-` networks.

- [ ] **Step 8: Commit**

```bash
git add harness tests
git commit -m "Add isolated single-image runner with TLS/SSH probing"
```

### Task 5: Smoke corpus that reproduces predicted outcomes

**Files:**
- Create: `synthetic/nginx-bookworm/Dockerfile`, `synthetic/nginx-trixie/Dockerfile`, `synthetic/nginx-alpine321/Dockerfile`, `synthetic/nginx-alpine323/Dockerfile`, `synthetic/nginx-trixie-classical-override/Dockerfile`, `synthetic/sshd-bookworm/Dockerfile`, `synthetic/sshd-trixie/Dockerfile`, `synthetic/go124-tls/` (Dockerfile and main.go)
- Create: `synthetic/build.sh`
- Test: `tests/integration/test_smoke_corpus.py`

**Interfaces:**
- Consumes: `run_image` (Task 4)
- Produces: images `pqcr-syn/<name>:test`, each serving TLS 1.3 on 443 (self-signed cert generated at build) or SSH on 22. These are also the first cells of the spec's synthetic factorial corpus.

- [ ] **Step 1: Write the failing test**, parametrised with these predictions. The table is pre-registered: do not edit it after the first run.

| image | protocol | expect `pq_by_default` | expect P2 HRR |
|---|---|---|---|
| nginx-bookworm (OpenSSL 3.0) | tls | False | False |
| nginx-trixie (3.5) | tls | True | True |
| nginx-alpine321 (3.3) | tls | False | False |
| nginx-alpine323 (3.5) | tls | True | True |
| nginx-trixie-classical-override (`ssl_ecdh_curve X25519:prime256v1;`) | tls | False | False |
| sshd-bookworm (9.2) | ssh | True (sntrup761) | n/a |
| sshd-trixie (10.0) | ssh | True (mlkem768x25519) | n/a |
| go124-tls | tls | True | recorded, not asserted (spec: inference to measure) |

```python
@pytest.mark.integration
@pytest.mark.parametrize("name,proto,pq,hrr", SMOKE_TABLE)
def test_smoke_prediction(probe_image, built_synthetic, name, proto, pq, hrr):
    [r] = [r for r in run_image(f"pqcr-syn/{name}:test", probe_image=probe_image) if r.status == "ok"]
    assert r.protocol == proto and r.pq_by_default is pq
    if hrr is not None:
        assert r.tls["P2"].hrr is hrr
```

- [ ] **Step 2: Run it to verify it fails**

Run: `pytest -m integration tests/integration/test_smoke_corpus.py -v`
Expected: FAIL (images missing).

- [ ] **Step 3: Write the Dockerfiles and `build.sh`**
  - Pin each base by digest.
  - nginx images use distro packages with a minimal `ssl_certificate` server block and no `ssl_ecdh_curve`, except the override image.
  - sshd images: `openssh-server`, `ssh-keygen -A`, run `sshd -D -e`.
  - go124-tls: `golang:1.24` build stage → `distroless/static-debian13`, using `tls.Listen` with the default `tls.Config` plus a cert.

- [ ] **Step 4: Run the smoke test and replace the hand-written fixtures**

Run: `bash synthetic/build.sh && pytest -m integration tests/integration/test_smoke_corpus.py -v`
Expected: 8 passed.
- Copy one real tshark dump each for direct-hybrid, HRR-hybrid and classical into `tests/fixtures/tshark/`.
- Copy a real `ssh -vv` log and ssh-audit JSON into `tests/fixtures/ssh/`.
- Re-run `pytest tests/unit -v` and expect all pass.
- If a row fails, **do not edit the table**. Record the observed value in `docs/verification-log.md` as a finding, mark the test `xfail(strict=True, reason=...)`, and raise it for discussion.

- [ ] **Step 5: Commit**

```bash
git add synthetic tests docs/verification-log.md
git commit -m "Add smoke corpus reproducing predicted PQ defaults"
```

---

**Next plans (written after this one passes):**
2. Static pipeline: crane export, syft, config resolvers incl. the sshd drop-in resolver, the predictor, Table 1.
3. Corpus enumeration and pinning: Docker Hub API, strata, matched pairs, pre-registration tag.
4. CBOM tool arms and normaliser.
5. Analysis and figures.
6. Paper.
