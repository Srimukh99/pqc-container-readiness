from harness.probes import tls
from harness.run_image import second_client_mode


def test_mode_follows_the_resolved_starttls_protocol():
    # A MySQL or PostgreSQL port with no row override must get the protocol's pre-TLS step, as the OpenSSL probe does.
    assert second_client_mode(3306, tls.starttls_for(3306, None)) == "mysql"
    assert second_client_mode(5432, tls.starttls_for(5432, None)) == "postgres"
    assert second_client_mode(8443, tls.starttls_for(8443, None)) == "none"
    assert second_client_mode(5432, tls.starttls_for(5432, "5432=none")) == "none"
