# Probe toolchain: OpenSSL 3.5.x client (ML-KEM), OpenSSH >= 10 client, tshark, ssh-audit 3.9.0.
# Exact package versions are printed by verify.sh and recorded in docs/verification-log.md.
FROM debian:trixie-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends openssl openssh-client tshark python3-pip ca-certificates procps \
 && pip install --no-cache-dir --break-system-packages ssh-audit==3.9.0 \
 && rm -rf /var/lib/apt/lists/*
COPY verify.sh /usr/local/bin/verify.sh
RUN chmod +x /usr/local/bin/verify.sh
CMD ["verify.sh"]
