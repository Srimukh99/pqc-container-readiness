# Loop 3, wave 1: predictions, sealed in batches

Every batch's static predictions (v2 analyzer, no handshake) are pushed here, with their SHA-256, **before** any image in that batch is measured. The measurement for a batch runs only on the images in that batch's corpus file.

| Batch | Predictions | Run list | Sealed |
|---|---|---|---|
| 1 | `predictions-batch1.jsonl` | `corpus/loop3/c4-wave1-batch1.csv` | 2026-12-13 (UTC), see `batch1.sha256` |
| 2 | `predictions-batch2.jsonl` | `corpus/loop3/c4-wave1-batch2.csv` | 2026-12-13 (UTC), see `batch2.sha256` |
| 3 | `predictions-batch3.jsonl` | `corpus/loop3/c4-wave1-batch3.csv` | 2026-12-13 (UTC), see `batch3.sha256` |

The remaining wave-1 images, whose predictions were still running when batch 2 was sealed, form batch 3. They are sealed the same way before they are measured.
