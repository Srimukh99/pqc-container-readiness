# Loop 3 M8: server-side eBPF observation

**Question.** The wire results say which key-exchange group each server picks. This step asks why: what the server
process itself tells its TLS library. Two independent eBPF tools watch the server from inside, and a third checks the
handshakes it captures against the probes. Nothing is changed in the server.

**Same rules as every other Loop 3 measurement.**
- Same images, pinned by digest.
- Same C0/C2 recipes: no recipe sets key-exchange groups.
- Same `--internal` network with no published ports.
- Same frozen probes: P1, P3, P6.

**What is different.** Each server is started, and the libraries its TLS process maps are read. Observers are attached
to those files and the container is restarted, so its start-up configuration calls happen under observation. Then the
probes run.

## Observers

| # | Tool | What it records | Pin |
|---|---|---|---|
| 1 | bpftrace v0.23.3, `harness/ebpf/groups.bt.tmpl` | `SSL_CTX_ctrl`/`SSL_ctrl` group calls (cmd 92 lists, cmd 91 NID arrays, cmd 4 legacy `set_tmp_ecdh`), `SSL_CONF_cmd` directives, `EC_KEY_new_by_curve_name`, config files loaded. Each call is tagged by origin: inside `SSL_CTX_new` = the library's own default, inside `SSL_CONF_cmd` = config, else the application. Events are tagged by pid namespace; other containers' events are dropped. | observer image built from `synthetic/ebpf` (Alpine) |
| 2 | Cilium Tetragon v1.7.0 | The same group and `SSL_CONF` calls through a generated TracingPolicy on the same library file. This is a separate eBPF implementation; events are filtered by container ID. | `quay.io/cilium/tetragon@sha256:deda51c3f88e4d26b4d76c99ea207f2b05f9e40c210e0f04a37ca632ab7bf527` |
| 3 | eCapture v2.12.1 | OpenSSL hooks (`tls`) or Go `crypto/tls` hooks (`gotls`), with a pcapng capture on the target's host-side veth. Only the groups in the captured ServerHellos are derived from it. | `gojue/ecapture@sha256:1cec6b9cc0932f18162e09e128b051e4385a5471a27be46184262a7972dfb80c` |

**Inspektor Gadget was tried and dropped.** Its `trace_ssl` gadget (ig v0.59.1) could not start its container
collection inside Docker Desktop's VM: fanotify could not monitor the VM's `runc`. The attempt is logged in
`logs/ig-debug*.txt` on the lab machine. Tetragon fills the "established tool" slot.

## Safety
- **Privileges stay with the observers.** Only the observer containers run privileged, with the host pid namespace.
  The targets keep every restriction in `docker_ops.guard_run_args`.
- **No application data is read.** Observers 1 and 2 hook configuration calls only.
- **eCapture's raw files stay out of the repository.** Its pcapng embeds TLS session secrets. Those secrets belong to
  throwaway lab certificates and carry no real data. The raw files stay outside the repository (`--raw-dir` refuses
  a path inside it). Only their SHA-256 and the derived ServerHello groups are recorded.

## Coverage limit
Uprobes cannot see a process running under emulation (Rosetta/QEMU). Rows without a native arm64 build, which
includes most Iron Bank images, are recorded as `skipped_not_arm64`. They can be covered later on native x86 hardware
with the same scripts.

## Order of work
1. **Pilots (development):** controls, PostgreSQL 16/18, MySQL 8.4, Redis, RabbitMQ, Traefik and Consul. Results are
   in `results-ebpf-pilot*.jsonl` on the lab machine. They were used to fix the observers: origin tagging, pid
   namespace filter, Tetragon's one-string limit, veth capture, and picking the TLS process instead of PID 1.
2. **Freeze:** branch `freeze/loop3-ebpf-v1`.
3. **Sealed predictions:** `PREDICTIONS.json` (from `analysis/ebpf_predict.py`), committed before the subset run.
4. **Subset run:** `corpus/loop3/ebpf/subset.csv` (53 rows: 4 known-answer controls, 49 headline servers).
5. **Scoring:** `analysis/ebpf_summary.py` produces `SUMMARY.json` and `SUMMARY.md`.
