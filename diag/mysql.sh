#!/bin/bash
# Why does mysql:latest negotiate a hybrid group when its crypto policy lists none? Static facts only.
for img in mysql:latest mysql:lts; do
  echo "===== $img"
  docker pull -q --platform linux/arm64 "$img" >/dev/null 2>&1 || docker pull -q --platform linux/amd64 "$img" >/dev/null
  docker run --rm --entrypoint bash "$img" -c '
    cat /etc/os-release | grep -E "^(NAME|VERSION)="
    echo "--- openssl:"; openssl version 2>&1; rpm -q openssl-libs crypto-policies 2>/dev/null
    echo "--- policy:"; cat /etc/crypto-policies/config 2>/dev/null
    ls -l /etc/crypto-policies/back-ends/opensslcnf.config 2>/dev/null
    grep -iE "^(Groups|Curves)" /etc/crypto-policies/back-ends/opensslcnf.config 2>/dev/null
    echo "--- mysqld:"; mysqld --version 2>&1 | head -1
    M=$(command -v mysqld); echo "binary $M"
    echo "--- libssl linked:"; ldd "$M" 2>/dev/null | grep -iE "ssl|crypto"
    echo "--- bundled ssl libs:"; find / -xdev \( -name "libssl*.so*" -o -name "libcrypto*.so*" \) 2>/dev/null
    echo "--- OPENSSL_CONF env:"; env | grep -i openssl
    echo "--- strings: groups/config calls in mysqld"; strings "$M" 2>/dev/null | grep -E "set1_groups|OPENSSL_init_ssl|CONF_modules_load|X25519MLKEM768|tls_ciphersuites" | sort -u | head -20
  '
done
echo "mysql diag complete"
