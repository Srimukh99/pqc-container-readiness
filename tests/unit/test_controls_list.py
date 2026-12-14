import csv
from pathlib import Path


def test_loop3_controls_cover_each_class():
    rows = list(csv.DictReader(open(Path(__file__).parents[2] / "corpus/loop3/controls-loop3.csv")))
    notes = " ".join(r["notes"] for r in rows)
    for cls in ("hybrid", "classical X25519", "P-256 only", "late listener"):
        assert cls in notes


def test_controls_have_unique_image_condition_pairs():
    rows = list(csv.DictReader(open(Path(__file__).parents[2] / "corpus/loop3/controls-loop3.csv")))
    keys = [(r["image"], r["condition"]) for r in rows]
    assert len(keys) == len(set(keys))      # the runner skips a repeated (image, condition)


def test_negative_controls_parse_and_are_unique():
    import shlex
    rows = list(csv.DictReader(open(Path(__file__).parents[2] / "corpus/loop3/controls-negative.csv")))
    assert len({(r["image"], r["condition"]) for r in rows}) == len(rows) == 5
    for r in rows:
        a = shlex.split(r["run_args"])
        assert a[0] == "--entrypoint" and "--" in a
