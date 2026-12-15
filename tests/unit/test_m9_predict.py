from analysis.m9_predict import predict_facts
from harness.static import Facts


def result(config="", go=None, ref="server:1"):
    facts = Facts(system_openssl="3.5.0", configs={"etc/ssl/openssl.cnf": config},
                  go_binaries=go or {})
    return predict_facts(facts, ref, "server", ["/entrypoint.sh"])


def test_policy():
    policy = "default_properties = fips=yes"
    assert result(policy)["v2"] is False
    assert result(policy)["library"] is True
    assert result("# " + policy)["v2"] is True
    assert result(policy + "\nGroups = X25519MLKEM768")["v2"] is True


def test_go():
    assert result("Groups = P-256", {"bin/server": "1.24.1"})["v2"] is True
    assert result("", {"bin/server": "1.23.1"})["v2"] is False
    assert result("Groups = P-256", {"bin/helper": "1.24.1"})["v2"] is False


def test_app():
    assert result(ref="postgres:18")["v2"] is False
    assert result(ref="postgres:latest")["v2"] is None
