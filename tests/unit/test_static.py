import io
import tarfile

from harness.static import Facts, analyze_tar, go_build_version, predict, sshd_kex

ELF = b"\x7fELF" + b"\0" * 60


def tar_of(files: dict[str, bytes]) -> io.BytesIO:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for name, data in files.items():
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            t.addfile(ti, io.BytesIO(data))
    buf.seek(0)
    return buf


def libcrypto(v):
    return ELF + f"junk OpenSSL {v}  27 Oct 2026 more".encode() + b"\0" * 2000


def gobin(v):
    blob = b"\xff Go buildinf:" + bytes([8, 2]) + b"\0" * 16 + bytes([len(v)]) + v.encode()
    return ELF + b"\0" * 1500 + blob + b"\0" * 100


def test_go_build_version():
    assert go_build_version(gobin("go1.24.3")) == "1.24.3"
    assert go_build_version(ELF) is None


def test_analyze_debian_nginx_defaults():
    f = analyze_tar(tar_of({
        "usr/lib/aarch64-linux-gnu/libcrypto.so.3": libcrypto("3.5.10"),
        "var/lib/dpkg/status": b"Package: libssl3t64\nStatus: install ok installed\nVersion: 3.5.10-1~deb13u1\n\n",
        "etc/nginx/conf.d/tls.conf": b"server { listen 443 ssl; }\n",
    }))
    assert f.system_openssl == "3.5.10" and f.libssl_package == "3.5.10-1~deb13u1"
    assert predict(f, ["nginx", "-g", "daemon off;"])["tls"][0] is True


def test_classical_override_detected():
    f = analyze_tar(tar_of({
        "usr/lib/libcrypto.so.3": libcrypto("3.5.10"),
        "etc/nginx/conf.d/tls.conf": b"server { ssl_ecdh_curve X25519:prime256v1; }\n",
    }))
    label, reason = predict(f, ["nginx"])["tls"]
    assert label is False and "X25519:prime256v1" in reason


def test_nginx_auto_inherits_default():
    f = analyze_tar(tar_of({"usr/lib/libcrypto.so.3": libcrypto("3.5.10"),
                            "etc/nginx/nginx.conf": b"ssl_ecdh_curve auto;\n"}))
    assert predict(f, ["nginx"])["tls"][0] is True


def test_old_openssl_classical():
    f = analyze_tar(tar_of({"lib/libcrypto.so.3": libcrypto("3.0.22")}))
    assert predict(f, ["httpd-foreground"])["tls"][0] is False


def test_crypto_policy_groups_without_pq():
    f = analyze_tar(tar_of({
        "usr/lib64/libcrypto.so.3": libcrypto("3.5.1"),
        "etc/crypto-policies/back-ends/opensslcnf.config": b"Groups = X25519:secp256r1:X448\n",
    }))
    assert predict(f, ["nginx"])["tls"][0] is False


def test_default_modified_groups_flagged():
    f = analyze_tar(tar_of({"usr/lib/libcrypto.so.3": libcrypto("3.5.3"),
                            "etc/ssl/openssl.cnf": b"[system_default_sect]\nGroups = DEFAULT:-X448\n"}))
    label, reason = predict(f, ["nginx"])["tls"]
    assert label is True and "CVE-2026-2673" in reason


def test_go_runtime_wins_over_missing_openssl():
    f = analyze_tar(tar_of({"usr/local/bin/traefik": gobin("go1.25.4")}))
    label, reason = predict(f, ["/usr/local/bin/traefik"])["tls"]
    assert label is True and "Go 1.25.4" in reason


def test_go_old_is_classical():
    f = analyze_tar(tar_of({"app/server": gobin("go1.23.9")}))
    assert predict(f, ["/app/server"])["tls"][0] is False


def test_node_bundled_openssl():
    f = analyze_tar(tar_of({"usr/local/bin/node": libcrypto("3.5.9"), "lib/libcrypto.so.3": libcrypto("3.0.22")}))
    label, reason = predict(f, ["node", "server.js"])["tls"]
    assert label is True and "Node bundled OpenSSL 3.5.9" in reason


def test_java_25_classical():
    f = analyze_tar(tar_of({"opt/java/openjdk/release": b'JAVA_VERSION="25.0.1"\n',
                            "lib/libcrypto.so.3": libcrypto("3.5.10")}))
    assert predict(f, ["java", "-jar", "app.jar"])["tls"][0] is False


def test_sshd_version_and_dropin_first_match():
    conf = {
        "etc/ssh/sshd_config": "Include /etc/ssh/sshd_config.d/*.conf\nKexAlgorithms mlkem768x25519-sha256\n",
        "etc/ssh/sshd_config.d/10-hard.conf": "KexAlgorithms curve25519-sha256\n",
    }
    assert sshd_kex(conf)[0] == "curve25519-sha256"
    f = analyze_tar(tar_of({"usr/sbin/sshd": ELF + b"OpenSSH_10.0p2 Debian" + b"\0" * 2000,
                            **{k: v.encode() for k, v in conf.items()}}))
    assert f.openssh_server == "10.0"
    assert predict(f, ["/usr/sbin/sshd", "-D"])["ssh"][0] is False


def test_sshd_defaults_pq_from_85():
    f = Facts(openssh_server="9.2", configs={"etc/ssh/sshd_config": "Port 22\n"})
    assert predict(f, [])["ssh"][0] is True
    f = Facts(openssh_server="8.4", configs={"etc/ssh/sshd_config": "Port 22\n"})
    assert predict(f, [])["ssh"][0] is False


def test_sshd_match_block_ignored():
    conf = {"etc/ssh/sshd_config": "Port 22\nMatch User x\n KexAlgorithms curve25519-sha256\n"}
    assert sshd_kex(conf) == (None, None)


def test_sshd_append_keeps_default():
    f = Facts(openssh_server="10.0", configs={"etc/ssh/sshd_config": "KexAlgorithms +diffie-hellman-group14-sha256\n"})
    assert predict(f, [])["ssh"][0] is True
