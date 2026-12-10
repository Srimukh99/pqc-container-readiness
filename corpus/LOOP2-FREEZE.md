# Loop 2 freeze (2026-12-10)

The defaults table (`cbom/defaults_resolver.py`, 18 rows) and the inference rule are frozen at this commit.
They will not be edited until the loop 2 blind test is measured and scored. Changes since loop 1 (bad79f6), all
from loop 1 evidence or bug fixes: Wolfi's versioned `openssl-N.M-libssl` package name; Go modules named "envoy"
no longer count as the Envoy proxy; an InfluxDB 2 row (hard-coded NIST curves, from its source).

The blind test images will be chosen AFTER this commit, by a rule stated in `corpus/LOOP2-SELECTION.md`
(Docker Official Images by pull count), not by the authors' judgement of which images would suit the table.
