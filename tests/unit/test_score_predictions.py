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
