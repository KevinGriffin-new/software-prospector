# E001 training-seed analysis (not the E001 result)

**Status: TRAINING ONLY.** This document reports precision@5 on
**training seeds 101–130**. It is **not** the pre-registered E001
evaluation. Evaluation seeds **1–10 have not been scored**. The git
tag `e001-frozen` has **not** been created. Do not treat the numbers
below as a confirmation or falsification of E001.

Tunables written to [`config/e001_tunables.json`](../config/e001_tunables.json)
were fit only on seeds 101–130. Numeric companion:
[`E001-training-analysis.json`](E001-training-analysis.json).

Generator version: **0.2.1** (post-T repairs are surgical so region
attribution matches labelled positives; pre-T history is unchanged
in structure from 0.2.0 aside from the recorded version string).

## Mean precision@5 on seeds 101–130

k = 5. Each fixture has 10 declared regions and 4 attributed
positives (prevalence 0.4, so a random ranking has expected P@5 =
0.4). Means are over the 30 training seeds.

| Method | Mean precision@5 | Mean effort yield (hits / reviewer-minute) |
| --- | ---: | ---: |
| **prospector** (in-sample weights) | **0.467** | 0.093 |
| random | 0.393 | 0.079 |
| recency_only | 0.393 | 0.079 |
| file_size_only | 0.387 | 0.077 |
| churn_only | 0.367 | 0.073 |

- **Best baseline (tie):** random and recency_only, both **0.393**.
- **Prospector minus best baseline:** **+0.073** (in-sample). The
  pre-registered E001 success margin is 0.15 absolute; this
  training figure is below that margin and is not an E001 result.
- **5-fold CV** within 101–130 (refit weights on 24 seeds, score the
  held-out 6, mean over folds): **0.387**. That is slightly *below*
  the training-set best baseline (0.393) and below the in-sample
  prospector (0.467). The apparent in-sample gain does **not**
  survive cross-validation. A 243-point grid over 30 small fixtures
  overfits.

Fitted weights (grid `{-1, 0, 1}` on the five E001 features,
z-scored within each fixture; all-zero skipped):

| Feature | Weight |
| --- | ---: |
| churn | 0 |
| co_change | +1 |
| fix_after_change_lag | 0 |
| coverage_gap | −1 |
| assertion_density | −1 |

`fix_after_change_lag` is zero for essentially every pre-T region in
these fixtures (useful fixes are post-T by construction), so a
non-zero weight cannot help. The tuner correctly left it at 0.

## Leakage and circularity (training family)

Family-level leakage detector on all 300 training regions (120
positives), threshold 0.85:

- **Not flagged.** Max directed AUROC `max(AUROC, 1−AUROC)` = **0.549**
  (churn / co_change).
- Churn AUROC = 0.451 (mildly *inverse* to the positive label).
- Recency AUROC ≈ 0.505 (noise). Coverage gap 0.454, size 0.471,
  assertion density ≈ 0.500, fix-after-change lag 0.500.
- Known-circular control (labels = top half by churn, size, recency)
  **fires** on seeds 101, 110, 120, and 130 (directed AUROC = 1.0 on
  seed 101). The detector is not stuck off.

Pooled leakage-style precision@5 (one ranking over 300 regions, top
5 only) is a *different* statistic from the official per-fixture
mean P@5 and is not used here for comparison.

## Honest notes (read these with the table)

1. **These are training numbers.** Weights were chosen to maximize
   mean P@5 on the same 30 seeds that are reported as in-sample
   prospector performance. CV is the more honest estimate *within
   this training family*, and it does not beat the best baseline.

2. **Decoy coupling can make churn-only look weak.** Positives are
   assigned by a seeded shuffle over region ids (independent of
   features). Decoys, and a few non-decoys, then receive extra
   file-level activity by design. The result on this family is a
   mild inverse association between churn and the useful-fix label
   (AUROC 0.451). Churn-only mean P@5 is 0.367, slightly below
   random (0.393). That is **not** strong evidence that churn is a
   useless signal in real maintenance history; the generator made
   high-churn files a bit more likely to be decoys. The tuner’s
   zero weight on churn is consistent with that construction. The
   effect is **mild**, not a collapse of the baseline.

3. **Co-change and coverage/assertion signs may also be
   construction artifacts.** `co_change` is the only feature with a
   weakly positive AUROC (0.549) and took weight +1. Negative
   weights on `coverage_gap` and `assertion_density` are a thin
   in-sample fit (directed AUROC ≈ 0.50–0.55) and should not be
   read as discovered maintenance regularities.

4. **Attribution.** After a 0.2.1 generator fix (each post-T repair
   rewrites only the defective function; earlier 0.2.0 whole-module
   rewrites had made cumulative `T..fix` diffs touch other files),
   attributed positives equal the labelled positives on all 30
   training seeds (4 of 10 regions). No multi-region overlap was
   observed. The scorer itself never opens `labels.json`.

5. **What was not done.** Seeds 1–10 were not generated for scoring
   and were not scored. `e001-frozen` was not created. The
   evaluator refuses to score those seeds until that tag exists and
   `config/e001_tunables.json` matches the tagged blob.

## How to reproduce (training only)

```bash
PYTHONPATH=src python3 -m e001_generator tune --seeds 101-130 \
  --fixtures-dir /tmp/e001-fixtures --generate --out config/e001_tunables.json
PYTHONPATH=src python3 -m e001_generator evaluate --seeds 101-130 \
  --fixtures-dir /tmp/e001-fixtures --tunables config/e001_tunables.json
```

Do not pass `--seeds 1-10` until `e001-frozen` exists.
