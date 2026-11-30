# E001 fixture generator

Version-pinned, deterministic generator of synthetic repository histories for
the Software Prospector E001 experiment. Protocol: `experiments/E001-fixture-generator-brief.md`,
`experiments/E001-historical-replay.md`, and `decisions/DR-002-e001-seed-freeze.md`.

## Run the acceptance tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Training seeds 101–130 only (except a generate-and-seal check on seed 1 that
never opens labels or scores). Evaluation seeds 1–10 are not scored. The
`e001-frozen` tag is not created here.

## Inputs and outputs

`generate(seed, config=None, out_dir=...)` writes:

- `repo/` — git history with cut commit `T`
- `manifest.json` — `generator_version`, `seed`, `config_hash`, `cut_commit`, region spans at `T`
- `labels.json` — sealed positives (defect kind, post-T artifact, fix SHA) and decoys
- `artifacts/` — deferred tests/contracts

Inspect without labels:

```bash
PYTHONPATH=src python3 -m e001_generator inspect /path/to/fixture
```

## Generative story

Modules own small numerical / data transformations (scale, clamp, sign,
percent, truncate). A **latent correctness-debt process** assigns maintenance-
worthy bugs (wrong constant, off-by-boundary, inverted comparison, unit
mismatch, silent truncation) to a subset of declared function regions. That
assignment is a seeded shuffle over region ids; it does not look at history,
churn, size, recency, coverage, or assertions.

Those bugs stay silent until after the cut `T`, when a deferred test/contract
is added (fails on the `T` tree) and a fix commit makes it pass.

A **separate activity process** adds baseline edits to random modules, plus
extra file-level bursts (growth, late touches) and slightly thinner pre-T
existence tests on *decoy* regions — and, importantly, similar bursts on a
few non-decoy regions as well — so “busy / large / recent” is not a perfect
description of either class. Decoys receive no correctness bug and no useful
post-T fix.

Ground truth is not “the regions the scorer would like.”

## Leakage detector

`e001_generator.leakage.detect` measures how predictable sealed
maintenance-worthy labels are from pre-T features alone (churn, co-change,
fix-after-change lag, coverage gap, assertion density, region size, recency).
The statistic is `max(AUROC, 1-AUROC)` over those features. A family is
flagged if that value is at least **0.85** (`LEAKAGE_AUROC_THRESHOLD`). The
threshold is meant to catch near-perfect feature-only recovery while leaving
room for a later prospector and for baselines to be beaten, not guaranteed to
win. Precision@5 of churn, file-size, and recency baselines is *reported*,
not used to accept or reject.

The same detector **must fire** on `circular_control`, which assigns labels
as the top half of regions by `(churn, size, recency)`.

Training seeds only. Evaluation seeds 1–10 are refused.

## Cut policy

The well-defined experimental cut is **after all injections and before
deferred tests/fixes**, so defects exist at `T`. Default `cut_policy` is
`end_of_history`. `commit_index` and `fraction` are accepted in config but
if they would place `T` before the last injection, `T` is clamped to that
post-injection commit (recorded in `cut_policy_note`).

## Recency

`recency` is the Unix timestamp of the most recent pre-T commit that touched
the region’s *file* (file-level, not line-range, for git robustness). Higher
means more recent. It is not a stub.

## Sealed evaluation labels

`generate()` may write fixtures for seeds 1–10. `load_labels()` refuses those
seeds unless `allow_eval=True` or `E001_ALLOW_EVAL_LABELS=1`, which is reserved
for a future post-`e001-frozen` harness. The scorer interface never opens
`labels.json`.

## Scorer, baselines, and training-only tuner

Version **0.2.1**. The prospector score is a within-fixture z-score
weighted sum of churn, co-change, fix-after-change lag, coverage gap,
and assertion density. Baselines: random (deterministic per seed),
churn-only, file-size-only, recency-only. History is taken from the
cut commit `T` only; `score_fixture` never opens `labels.json`.

```bash
PYTHONPATH=src python3 -m e001_generator score /path/to/fixture
PYTHONPATH=src python3 -m e001_generator tune --seeds 101-130 \
  --fixtures-dir /tmp/e001-fixtures --generate --out config/e001_tunables.json
PYTHONPATH=src python3 -m e001_generator evaluate --seeds 101-130 \
  --fixtures-dir /tmp/e001-fixtures
```

The tuner has a hard code guard: it refuses any seed outside 101–130.
The evaluator refuses seeds 1–10 unless git tag `e001-frozen` exists
and `config/e001_tunables.json` matches the tagged file. This package
does not create that tag.

Training-seed numbers (not the E001 result):
`experiments/E001-training-analysis.md`.
Iteration-1 training diagnosis (also not the E001 result):
`experiments/E001-iteration-1.md` and
`experiments/E001-iteration-1-results.md`.

Post-T repairs in 0.2.1 replace only the defective function. Whole-module
rewrites in 0.2.0 dropped late pre-T comments and made region attribution
over-count hits; pre-T trees are otherwise generated as before.

E002 planted delayed-verification footprint (training only, default
0.2.1 path unchanged): `experiments/E002-planted-footprint.md` and
`experiments/E002-results.md`. Request a plant with
`footprint='delayed_verification'` and `footprint_strength` in
`[0, 1]`.

E003 region-scoped lag variant and no-added-line plant (training only,
default 0.2.1 path unchanged; published lag and official tunables
unchanged): `experiments/E003-region-scoped-lag.md` and
`experiments/E003-results.md`. Binding feature policy:
`decisions/DR-003-region-scoped-lag-variant.md`. Request the E003 plant
with `footprint='delayed_verification_noline'` and `footprint_strength`
in `[0, 1]`. Feature `fix_after_change_lag_region` is a separate
variant, not a replacement of published `fix_after_change_lag`.

Official E001 composite under DR-004 adds `fix_after_change_lag_region`
alongside published lag. Frozen tunables live in `config/e001_tunables.json`.
The random baseline is seeded with `core_config_hash` (footprint keys
excluded). Freeze-time training numbers:
`experiments/E001-freeze-tuning.md`. Official evaluation on seeds 1–10
uses `python3 -m e001_generator.e001_eval` only after tag `e001-frozen`
exists and the tunables file matches the tagged blob.

