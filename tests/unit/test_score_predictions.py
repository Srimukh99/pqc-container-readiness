from analysis.score_predictions import truth, score


def rec(img, sel1=None, sel3=None, status="ok", proto="tls"):
    return {"image": img, "status": status, "protocol": proto,
            "tls": {"P1": {"selected_group": sel1}, "P3": {"selected_group": sel3}}}


def test_truth_labels():
    assert truth(rec("a", 0x11EC)) is True
    assert truth(rec("a", 0x1D)) is False
    assert truth(rec("a", None, 0x17)) is False          # P-256 only: classical
    assert truth(rec("a", None, None)) is None
    assert truth(rec("a", status="exited")) is None


def test_score_against_baseline():
    recs = [rec("a", 0x11EC), rec("b", 0x1D), rec("c", 0x1D)]
    sealed = {("a", "tls"): True, ("b", "tls"): True, ("c", "tls"): False}
    s = score(recs, sealed)
    assert (s["n"], s["correct"], s["baseline_correct"]) == (3, 2, 2)
    assert s["discordant"] == (1, 1)    # predictor right & baseline wrong, baseline right & predictor wrong


def test_library_version_baseline():
    from analysis.score_predictions import library_baseline
    assert library_baseline({"system_openssl": "3.5.5", "go_binaries": {}}) is True
    assert library_baseline({"system_openssl": "3.0.16", "go_binaries": {}}) is False
    assert library_baseline({"system_openssl": None, "go_binaries": {"bin/x": "1.24.3"}}) is True
    assert library_baseline({"system_openssl": "3.0.2", "go_binaries": {"bin/x": "1.23.9"}}) is False


def test_compare_against_library_baseline_and_by_product():
    from analysis.score_predictions import compare
    def rec(img, sel, ssl):
        return {"image": img, "status": "ok", "protocol": "tls", "software": img.split(":")[0],
                "static": {"system_openssl": ssl, "go_binaries": {}}, "tls": {"P1": {"selected_group": sel}}}
    recs = [rec("a:1", 0x11EC, "3.5.0"), rec("a:2", 0x1D, "3.5.0"), rec("b:1", 0x1D, "3.0.0")]
    sealed = {("a:1", "tls"): True, ("a:2", "tls"): False, ("b:1", "tls"): False}
    s = compare(recs, sealed)
    assert s["library_baseline_correct"] == 2 and s["discordant_vs_library"] == (1, 0)
    assert s["by_product"] == {"a": {"images": 2, "all_correct": True}, "b": {"images": 1, "all_correct": True}}


def test_library_baseline_ignores_go_helpers_when_openssl_present():
    from analysis.score_predictions import library_baseline
    assert library_baseline({"system_openssl": "3.0.2", "go_binaries": {"usr/local/bin/gosu": "1.25.1"}}) is False
