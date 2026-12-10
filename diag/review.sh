#!/bin/bash
# Reviewer follow-ups: (1) RHEL-family policy files on UBI 9/10 and AL2023; (2) MySQL 9.7 / 26.10 group mechanism.
PROBE=pqcr-probe:latest
echo "===== crypto-policy back-ends"
for img in registry.access.redhat.com/ubi10/httpd-24:latest registry.access.redhat.com/ubi9/httpd-24:latest \
           pqcr-syn/nginx-ubi10:test pqcr-syn/nginx-ubi9:test pqcr-syn/nginx-al2023:test pqcr-syn/sshd-al2023:test; do
  echo "----- $img"
  docker pull -q --platform linux/arm64 "$img" >/dev/null 2>&1
  docker run --rm --entrypoint sh "$img" -c '
    grep -E "^(NAME|VERSION)=" /etc/os-release
    rpm -q crypto-policies openssl-libs openssh-server 2>/dev/null
    echo "policy: $(cat /etc/crypto-policies/config 2>/dev/null)"
    ls -l /etc/crypto-policies/back-ends/opensslcnf.config /etc/crypto-policies/back-ends/openssh*.config 2>/dev/null
    grep -iE "^(Groups|Curves)" /etc/crypto-policies/back-ends/opensslcnf.config 2>/dev/null
    grep -ihE "^ *KexAlgorithms" /etc/crypto-policies/back-ends/openssh*.config 2>/dev/null | cut -c1-300
    grep -n -iE "include|crypto-policies" /etc/pki/tls/openssl.cnf 2>/dev/null | head -5
  ' 2>&1
done

echo; echo "===== MySQL runtime"
mkdir -p results/diag-mysql-cnf
printf 'openssl_conf = d\n[d]\nssl_conf = s\n[s]\nsystem_default = g\n[g]\nGroups = X25519MLKEM768:X25519:secp256r1\n' > results/diag-mysql-cnf/hybrid.cnf
probe() {  # $1 = container id
  for g in X25519MLKEM768:X25519 X25519 secp256r1 X25519MLKEM768 secp384r1; do
    r=$(docker run --rm --network "container:$1" --entrypoint openssl $PROBE s_client -starttls mysql \
        -connect 127.0.0.1:3306 -groups "$g" -brief </dev/null 2>&1 | grep -iE "Negotiated TLS1.3 group|Temp Key|alert|error|CONNECTION" | tr '\n' ' ')
    echo "  client groups $g -> ${r:-no output}"
  done
}
for img in mysql:lts mysql:latest; do
  for mode in system hybrid-cnf; do
    echo "----- $img ($mode)"
    extra=()
    [ "$mode" = hybrid-cnf ] && extra=(-v "$PWD/results/diag-mysql-cnf:/x:ro" -e OPENSSL_CONF=/x/hybrid.cnf)
    cid=$(docker run -d --platform linux/arm64 -e MYSQL_ROOT_PASSWORD=pw "${extra[@]}" "$img")
    for i in $(seq 1 60); do
      docker exec "$cid" mysqladmin -uroot -ppw ping >/dev/null 2>&1 && break; sleep 3; done
    sleep 5
    docker exec "$cid" mysql -uroot -ppw -N -e "select @@version; show global variables where Variable_name rlike 'tls|ssl|kex|group|curve';" 2>/dev/null
    docker exec "$cid" mysql -uroot -ppw -N -e "show status where Variable_name rlike 'Ssl_(version|cipher)$|Current_tls';" 2>/dev/null
    probe "$cid"
    docker rm -f "$cid" >/dev/null
  done
done
echo "review diag complete"
