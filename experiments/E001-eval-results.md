# E001 official evaluation (DR-004)

Seeds **1–10**, scored **once** after annotated tag `e001-frozen`
(`8197f8734e606f4bf1c3f740d3de1bf9b167b1d6`). Primary and
secondary families were each scored once with the evaluator.
Tunables: [`config/e001_tunables.json`](../config/e001_tunables.json)
(SHA-256
`c4084ee4eeda5fd449213d57a58d56fec4278fd8aca292a740280851751c092e`),
bytes match the tagged blob. Pre-registered rules:
[`DR-004`](../decisions/DR-004-e001-freeze-region-lag.md). Numeric
companion: [`E001-eval-results.json`](E001-eval-results.json).

Date: 2026-11-29.

**Primary verdict: recorded negative.** The region-lag composite
did not beat the best baseline by 0.15 mean precision@5 on the
unplanted 0.2.1 evaluation fixtures. Training had predicted a
null.

**Secondary reading: partial recovery.** On the planted strength
0.70 family the official weights beat the best baseline by +0.10,
which is short of 0.15. This does not decide E001.

---

## Primary (decides E001)

Default generator **0.2.1**, unplanted (no footprint keys).
`config_hash` =
`f3775a25f8c1ab5453e9bcc5479633d7189406e40c0f360062e153ac9690a4b8`.
All ten fixtures have `generator_version` 0.2.1 and four
attributed positives (attribution equals the labelled set; no
multi-region overlap reported).

Mean precision@5 over seeds 1–10:

| Method | Mean P@5 |
| --- | ---: |
| prospector (frozen region-lag composite) | 0.380 |
| recency_only (**best baseline**) | 0.460 |
| churn_only | 0.440 |
| file_size_only | 0.380 |
| random | 0.360 |

Prospector minus best baseline: **−0.080**. Required margin:
**+0.15**. **Fail.**

Paired bootstrap 95% CIs (B = 10,000, stream `e001-eval-boot`):

| Contrast | Mean | 95% CI |
| --- | ---: | --- |
| Prospector | 0.380 | [0.280, 0.480] |
| Best baseline (recency_only) | 0.460 | [0.340, 0.560] |
| Prospector − recency_only | −0.080 | [−0.240, 0.060] |
| Prospector − random | +0.020 | [−0.100, 0.160] |

The CI for the primary contrast includes 0 and is entirely below
0.15. Secondary effort-normalised yield (reported, cannot rescue
the miss): prospector 0.076 verified items per reviewer-minute
proxy versus recency_only 0.092.

Per-seed precision@5 (k=5):

| Seed | Prospector | random | churn_only | file_size_only | recency_only | Attributed positives |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 0.6 | 0.6 | 0.4 | 0.0 | 0.4 | R2, R3, R4, R5 |
| 2 | 0.2 | 0.4 | 0.6 | 0.4 | 0.6 | R2, R3, R6, R9 |
| 3 | 0.2 | 0.4 | 0.0 | 0.2 | 0.0 | R2, R6, R7, R9 |
| 4 | 0.6 | 0.2 | 0.4 | 0.4 | 0.4 | R0, R2, R3, R4 |
| 5 | 0.2 | 0.2 | 0.6 | 0.6 | 0.6 | R1, R3, R5, R6 |
| 6 | 0.6 | 0.4 | 0.6 | 0.4 | 0.6 | R0, R4, R8, R9 |
| 7 | 0.2 | 0.4 | 0.6 | 0.6 | 0.6 | R2, R3, R4, R7 |
| 8 | 0.4 | 0.2 | 0.4 | 0.4 | 0.4 | R1, R3, R7, R8 |
| 9 | 0.4 | 0.6 | 0.4 | 0.4 | 0.4 | R0, R3, R5, R8 |
| 10 | 0.4 | 0.2 | 0.4 | 0.4 | 0.6 | R1, R2, R4, R7 |

Cut commits are recorded in the JSON. Training on 101–130 had
predicted this null (official weights 0.467 vs best baseline
0.393, nested-CV 0.387). The evaluation draw is slightly worse
than that development in-sample gap: the prospector is below the
best baseline.

---

## Secondary (does not decide E001)

Planted family `0.5.0-delayed-verification-noline` at strength
0.70, `footprint_lag_steps = 3`. Published `config_hash` =
`aa18a5af17624b3c47249a93ad918270558d844e09d80d1eccdbf5c53a98a130`.
`core_config_hash` matches the default family. Random P@5 is
**0.360** on both families, as pre-registered (the random
baseline does not depend on footprint keys). `file_size_only`
stays 0.380. Attributed positives are the same four region ids
per seed as in the primary family (the plant does not change
labels).

| Method | Mean P@5 |
| --- | ---: |
| prospector (frozen region-lag composite) | 0.560 |
| churn_only (**best baseline**) | 0.460 |
| recency_only | 0.460 |
| file_size_only | 0.380 |
| random | 0.360 |

Prospector minus best baseline: **+0.100**. This is **greater
than 0 and less than 0.15**. Pre-stated reading: **partial
recovery** of the plant on these held-out seeds, short of the
registered margin. It is not an E001 pass.

Paired bootstrap 95% CIs (B = 10,000, stream `e001-eval-boot`):

| Contrast | Mean | 95% CI |
| --- | ---: | --- |
| Prospector | 0.560 | [0.440, 0.660] |
| Best baseline (churn_only) | 0.460 | [0.340, 0.560] |
| Prospector − churn_only | +0.100 | [−0.080, 0.280] |
| Prospector − recency_only | +0.100 | [−0.080, 0.280] |
| Prospector − random | +0.200 | [0.060, 0.340] |

The CI versus the best baseline includes 0 and 0.15; n = 10 is
small. Training on 101–130 had official-weights P@5 0.580 versus
churn_only 0.400 (gap +0.180). The eval prospector mean (0.560)
is close to that training figure, but the best baseline on these
ten seeds is higher (0.460), so the gap shrinks below 0.15.

Per-seed precision@5:

| Seed | Prospector | random | churn_only | file_size_only | recency_only |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.8 | 0.6 | 0.6 | 0.0 | 0.4 |
| 2 | 0.4 | 0.4 | 0.6 | 0.4 | 0.6 |
| 3 | 0.6 | 0.4 | 0.0 | 0.2 | 0.0 |
| 4 | 0.8 | 0.2 | 0.4 | 0.4 | 0.4 |
| 5 | 0.4 | 0.2 | 0.6 | 0.6 | 0.6 |
| 6 | 0.6 | 0.4 | 0.6 | 0.4 | 0.6 |
| 7 | 0.2 | 0.4 | 0.6 | 0.6 | 0.6 |
| 8 | 0.6 | 0.2 | 0.4 | 0.4 | 0.4 |
| 9 | 0.6 | 0.6 | 0.4 | 0.4 | 0.4 |
| 10 | 0.6 | 0.2 | 0.4 | 0.4 | 0.6 |

Effort-normalised yield: prospector 0.112 versus churn_only /
recency_only 0.092.

---

## Limitations (honest)

- **Synthetic only.** These fixtures are generated numerical /
  data-maintenance histories, not real repositories. A pass or a
  miss here is not evidence about fielded performance.
- **Planted signal mirrors the feature.** The secondary plant is a
  delayed-verification stamp that `fix_after_change_lag_region`
  is designed to see. Recovery, even complete, would not show
  that real history contains that footprint.
- **Small n.** Ten seeds, P@5 in steps of 0.2, wide bootstrap
  intervals. The pre-registered 0.15 test still stands; the
  intervals describe uncertainty around the observed means, they
  do not license moving the margin.
- **Unplanted family has no lag footprint.** Both lag features
  are zero on the primary fixtures, so the +1 region-lag weight
  cannot help. The confirmatory test is exactly the independent-
  label family on which training already failed to clear 0.15.
- The eval set is now spent. These seeds must not be rescored
  after a change to tunables, features, or the protocol.

## What is not claimed

No claim that real repositories contain delayed-verification lag,
that a fielded prospector would beat a baseline by 0.15, or that
a score is a defect. The primary miss is a recorded negative on
this synthetic confirmatory test. The secondary partial recovery
is instrument sensitivity only.

A negative-results entry is filed at
[`../negative-results/E001-eval.md`](../negative-results/E001-eval.md).
