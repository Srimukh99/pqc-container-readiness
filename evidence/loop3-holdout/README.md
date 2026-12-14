# Loop 3 C2 holdout: sealed predictions

`predictions.jsonl` holds the static predictions (harness.restatic: libraries and configuration read from the pulled image; no container started) for all 59 images in `corpus/loop3/holdout/c2-holdout.csv`. They were committed and pushed **before any C2 handshake with these images**. `predictions.sha256` covers this file and the run list. Design and rule: `corpus/loop3/holdout/README.md`. Results will be added under `results/` and scored with `analysis/score_predictions.py`.
