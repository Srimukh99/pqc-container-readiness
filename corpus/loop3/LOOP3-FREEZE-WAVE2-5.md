# Loop 3, waves 2–5: corpus freeze (2026-12-13)

Frozen and pushed **before any prediction or handshake** on these images. The rules, seed and wave order are unchanged from the wave-1 freeze (`LOOP3-FREEZE-WAVE1.md`). Predictions are sealed in batches, and each batch is sealed before any of its images is measured.

| File | SHA-256 |
|---|---|
| `RULES.md` | `feb977ec8779f903a71c242a2ae24732e7ea8c5bf2e4fe8231a33007b3b3b083` |
| `candidates.csv` | `5e2360ca6235824369c643aa0223348602b8c5052ce278d33b7434c62a930940` |
| `wave2-5-pinned.csv` (image → tag@digest, resolved without pulling) | `91c593d5cb591d57c04138992f2fecb178cfe99b821e840e13fbe40c81b58f21` |
| `c4-wave2-5.csv` (**the run list**: 1,808 images, 1,617 products, condition C0) | `f956467ae19c6cef81a6e7630918ff15723e0118b762b96a1966742a1b81a1e5` |
| `c4-wave2-5-unavailable.csv` (273 images that could not be pinned) | `022aa6fb06c841476f8f105237bec4c04789284ec72f29c5286fe15328271161` |

- **Products:** 1,853, ranks 501–2,353, a seeded random fill stratified by federal versus enterprise. 1,617 of them have at least one downloadable image.
- **Images:** 1,808 of 2,081 pinned.
  - 154 are Iron Bank repositories with no tagged image artifact.
  - 119 were refused by the registry: restricted Iron Bank repositories, and Bitnami legacy names that were never published.
  - Helm chart artifacts (`bitnamicharts/`) were excluded before pinning, per the wave-1 erratum.
- **By source:** Iron Bank 1,587, Docker verified 107, Bitnami legacy 95, Bitnami secure 14, Chainguard 5. The Docker official images were all placed in wave 1's anchor tier.
- **Safety:** the same as wave 1. Isolated lab only, no live systems, and Iron Bank pulled under the researcher's own account.
