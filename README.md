# Capable but Classical

This study measures whether the server software that ships in container images negotiates post-quantum (hybrid ML-KEM) key exchange out of the box. It compares a prediction from versions and configuration against live TLS and SSH handshakes, and uses those handshakes to score CBOM tools. Design: `docs/superpowers/specs/`. Plans: `docs/superpowers/plans/`.

## Run (macOS or Linux with Docker)

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install pytest
pytest                                   # unit tests, no Docker
bash synthetic/build.sh                  # build the probe image and smoke-corpus images
pytest -m integration -v                 # probe image, runner and smoke predictions
python -m harness.run_image nginx:1.27 --out results/run.jsonl
```

Every target runs on an internal Docker network with no published ports. Probing and packet capture happen inside the `pqcr-probe` container.
