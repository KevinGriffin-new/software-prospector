# E001 freeze tuning (training only, DR-004)

**TRAINING ONLY. This is not the E001 result.** Seeds **101–130**
only. Evaluation seeds 1–10 were not scored. Tag `e001-frozen` is
not created in this step. These numbers and the committed
[`config/e001_tunables.json`](../config/e001_tunables.json) are
what DR-004 freezes. Numeric sidecar:
[`E001-freeze-tuning.json`](E001-freeze-tuning.json).

Date: 2026-11-29.

## Official composite

The frozen prospector is a six-feature weighted sum of
within-fixture z-scores (constant columns become 0), ties broken
by `region_id`:

- churn
- co_change
- `fix_after_change_lag` (published, file-level, unchanged)
- `fix_after_change_lag_region` (DR-003 variant)
- coverage_gap
- assertion_density

k = 5. Weight grid `{-1, 0, 1}^6`, all-zero skipped. Tie-break is
the iteration-1 / `tune.py` rule: higher mean precision@5, then
sparser, then lexicographic on the weight tuple.

## Weight-selection procedure

The same regularised single-vector procedure as iteration 1
(`kfold_select`: pick the grid point with the best inner 5-fold
mean P@5 on the full training set of 30) was run on two families:

1. **Default 0.2.1** (unplanted, confirmatory family).
2. **Planted** `0.5.0-delayed-verification-noline` at strength
   0.70, `footprint_lag_steps = 3`.

On the unplanted family both lag features are identically zero, so
lag weights are not identified (sparsity sets them to 0). Official
frozen weights therefore **splice**:

- non-lag weights from `kfold_select` on the default 0.2.1 family;
- `fix_after_change_lag` and `fix_after_change_lag_region` weights
  from `kfold_select` on the planted strength-0.70 family.

Nested 5-fold CV (inner 5-fold weight selection, fold `i % 5`) is
reported as the honest training estimate. In-sample grid fit is
reported alongside and is not treated as confirmatory.

## Official frozen weights

| Feature | Weight | Source |
| --- | ---: | --- |
| churn | 0.0 | unplanted kfold_select |
| co_change | +1.0 | unplanted kfold_select |
| fix_after_change_lag | 0.0 | planted kfold_select |
| fix_after_change_lag_region | +1.0 | planted kfold_select |
| coverage_gap | −1.0 | unplanted kfold_select |
| assertion_density | −1.0 | unplanted kfold_select |

Non-lag coordinates match the previous published-only development
weights. Published lag is retained in the feature set with a frozen
weight of 0. Region-lag weight is +1.

SHA-256 of `config/e001_tunables.json` (bytes as committed):
`c4084ee4eeda5fd449213d57a58d56fec4278fd8aca292a740280851751c092e`.

## Training numbers (seeds 101–130)

All means are precision@5 (k=5) over 30 training seeds. Prevalence
is 0.4.

### Default 0.2.1 (unplanted) — predicts a primary null

| Method | P@5 |
| --- | ---: |
| Official frozen weights (in-sample of this vector) | 0.467 |
| In-sample signed-grid fit | 0.467 |
| Nested-CV signed grid | 0.387 |
| Nested-CV equal weights | 0.360 |
| random | 0.393 |
| recency_only | 0.393 |
| file_size_only | 0.387 |
| churn_only | 0.367 |

Official-weights minus family best baseline (random / recency tie
at 0.393): **+0.073**, does not clear 0.15. Nested-CV minus the
same baseline: **−0.007**. Training therefore **predicts a null
on the primary (unplanted) evaluation**, because this family has
no region-lag footprint (both lags are constantly 0; the +1
region-lag weight has no effect).

The `kfold_select` inner mean of 0.467 equals the in-sample figure
because that selection uses all 30 seeds. Nested CV (0.387) is the
honest regularised estimate and agrees with iteration 1.

### Planted 0.70 — training sensitivity of the frozen vector

| Method | P@5 |
| --- | ---: |
| Official frozen weights | 0.580 |
| In-sample signed-grid fit (re-fit on this family) | 0.667 |
| Nested-CV signed grid (re-fit) | 0.633 |
| Nested-CV equal weights | 0.540 |
| churn_only | 0.400 |
| random | 0.393 |
| recency_only | 0.393 |
| file_size_only | 0.387 |

Official-weights minus family best baseline (churn_only 0.400):
**+0.180**, which clears 0.15 on these training seeds. That gap is
smaller than E003’s family-specific nested-CV region-lag composite
(0.633, gap +0.233), because the frozen non-lag weights were not
re-fit to the plant (planted `kfold_select` would have set churn
and co_change to −1). Random P@5 is **0.393**, identical to the
default family: the random baseline is now seeded with
`core_config_hash`, which excludes footprint keys.

## Random baseline seeding (frozen rule)

The random baseline RNG is seeded with the string
`e001-random-baseline|{seed}|{core_config_hash}`.
`core_config_hash` is SHA-256 of the normalized generator config
with `footprint`, `footprint_strength`, and `footprint_lag_steps`
removed. It does **not** use the published `config_hash`. Default
0.2.1 has `core_config_hash == config_hash`
(`f3775a25f8c1ab5453e9bcc5479633d7189406e40c0f360062e153ac9690a4b8`),
so historical default-family random rankings are unchanged. The
planted 0.70 family has published `config_hash`
`aa18a5af17624b3c47249a93ad918270558d844e09d80d1eccdbf5c53a98a130`
and the same core hash, so it draws the same random ranking as the
default family for a given seed.

## Pins

- Generator version: **0.2.1**
- Default `config_hash` / `core_config_hash`:
  `f3775a25f8c1ab5453e9bcc5479633d7189406e40c0f360062e153ac9690a4b8`
- Seed-101 default cut (unchanged):
  `e3762d640c2a18ca3218f05fcd4c8227b1766052`
- Planted 0.70 published `config_hash`:
  `aa18a5af17624b3c47249a93ad918270558d844e09d80d1eccdbf5c53a98a130`
- Tunables SHA-256:
  `c4084ee4eeda5fd449213d57a58d56fec4278fd8aca292a740280851751c092e`

These training numbers are development evidence. They do not
replace the pre-registered test on seeds 1–10.
