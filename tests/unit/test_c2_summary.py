from analysis.c2_summary import classify


def r(img, port, **sel):
    return {"image": img, "port": port, "status": "ok", "protocol": "tls",
            "tls": {p: {"selected_group": g} for p, g in sel.items()}}


def test_image_class_takes_best_endpoint():
    assert classify([r("a", 1, P1=0x1D), r("a", 2, P1=0x11EC)]) == "hybrid"
    assert classify([r("a", 1, P1=0x1D)]) == "classical_x25519"
    assert classify([r("a", 1, P1=None, P3=0x17)]) == "p256_only"
    assert classify([r("a", 1, P1=0x17)]) == "classical_other"
    assert classify([r("a", 1, P1=None, P3=None)]) == "unclassified"
