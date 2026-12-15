"""Generate the pinned M9 candidate list without runtime data."""
import csv
import re
from pathlib import Path

from corpus.loop3.recipes import COND, m9_db, m9_java, m9_services, m9_metrics

ROOT = Path(__file__).resolve().parents[1] / "corpus/loop3/m9"


def candidates():
    with (ROOT / "images.csv").open() as f:
        for item in csv.DictReader(f):
            family, ref = item["family"], item["ref"]
            matches = [v for fn in (m9_metrics, m9_db, m9_java, m9_services)
                       if (v := fn(family, ref)) is not None]
            assert len(matches) == 1, (family, matches)
            args = matches[0]
            assert not re.search(r"groups|curves|mlkem|x25519|secp", args, re.I)
            assert re.fullmatch(r"sha256:[a-f0-9]{64}", item["digest"])
            convention = "bitnami" if "bitnami" in ref else "other" if ref.startswith("registry1.") else "upstream"
            yield [ref + "@" + item["digest"], "S8" if ref.startswith("registry1.") else "M9",
                   family, COND, args, "M9 C2-tls; convention=" + convention, ""]


if __name__ == "__main__":
    rows = list(candidates())
    assert len(rows) == 89
    assert len({r[0] for r in rows}) == 88
    assert len({r[0].split("@")[-1] for r in rows}) == 87
    assert len({r[2] for r in rows}) == 33
    with (ROOT / "c2-m9.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow("image stratum software condition run_args notes starttls".split())
        writer.writerows(rows)
