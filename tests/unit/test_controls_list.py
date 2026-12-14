import csv
from pathlib import Path


def test_loop3_controls_cover_each_class():
    rows = list(csv.DictReader(open(Path(__file__).parents[2] / "corpus/loop3/controls-loop3.csv")))
    notes = " ".join(r["notes"] for r in rows)
    for cls in ("hybrid", "classical X25519", "P-256 only", "late listener"):
        assert cls in notes
