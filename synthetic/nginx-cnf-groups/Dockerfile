# Positive control for CBOM tools: TLS groups set ONLY in openssl.cnf (system_default_sect), not in nginx.
FROM pqcr-syn/nginx-trixie:test
ARG GROUPS="X25519:secp256r1"
RUN set -e; f=/etc/ssl/openssl.cnf; \
    if grep -q '^\[system_default_sect\]' "$f"; then \
      sed -i "/^\[system_default_sect\]/a Groups = ${GROUPS}" "$f"; \
    else \
      sed -i '1i openssl_conf = openssl_init' "$f"; \
      printf '\n[openssl_init]\nssl_conf = ssl_sect\n\n[ssl_sect]\nsystem_default = system_default_sect\n\n[system_default_sect]\nGroups = %s\n' "${GROUPS}" >> "$f"; \
    fi; \
    grep -n 'Groups\|ssl_conf\|system_default' "$f"
