# DR-004: E001 freeze for the region-scoped lag variant

- **Date:** 2026-11-29
- **Status:** Accepted
- **Related:** [DR-001](DR-001-charter-and-protocol.md), [DR-002](DR-002-e001-seed-freeze.md), [DR-003](DR-003-region-scoped-lag-variant.md), [E001](../experiments/E001-historical-replay.md), [E003](../experiments/E003-region-scoped-lag.md), [freeze tuning](../experiments/E001-freeze-tuning.md)

## Context

DR-002 reserved evaluation seeds 1–10 and required a tag
`e001-frozen` before those seeds are scored, originally
contemplating the published file-level feature set. Training
iteration 1 and E002 did not support freezing that published set:
nested-CV composites never cleared a 0.15 gap on unplanted
fixtures, and published `fix_after_change_lag` spilled to siblings
when a delayed-verification plant was added.

DR-003 added a *separate* feature `fix_after_change_lag_region`
and forbade using it on seeds 1–10 without a new explicit freeze
decision — “a new tag and decision record, not `e001-frozen` as
already contemplated for the published feature set.” The published
feature set was never tagged. Kevin then chose to freeze the
region-scoped lag variant and score seeds 1–10.

This record is that freeze. The tag name `e001-frozen` is used
now, for the first time, to pin **this** instrument (the
region-lag composite and the tunables below), not the
published-only set contemplated in DR-002. DR-002 is not edited.
Seeds 1–10 remain the evaluation set and are scored once, after
the tag, under the rules in this record. This is the irreversible
step: the eval set is spent once.

Training-only numbers and the weight-selection procedure are in
[`E001-freeze-tuning.md`](../experiments/E001-freeze-tuning.md),
committed in `a8591fe98b63cf25ad259de91eb9c9122794dc46` before
this record.

## Decision

### Instrument

- Generator version **0.2.1**. Official composite: churn,
  co_change, published `fix_after_change_lag`,
  `fix_after_change_lag_region`, coverage_gap, assertion_density.
  Within-fixture z-scores; constant columns are 0; ties broken by
  `region_id`; k = 5.
- Official weights, spliced by the iteration-1 `kfold_select`
  procedure (see the freeze-tuning note):

  | Feature | Weight |
  | --- | ---: |
  | churn | 0.0 |
  | co_change | +1.0 |
  | fix_after_change_lag | 0.0 |
  | fix_after_change_lag_region | +1.0 |
  | coverage_gap | −1.0 |
  | assertion_density | −1.0 |

  Non-lag weights come from `kfold_select` on the default 0.2.1
  training family (seeds 101–130). The two lag weights come from
  `kfold_select` on the planted `0.5.0-delayed-verification-noline`
  strength-0.70 training family (same seeds). Published lag is
  retained in the feature set with a frozen weight of 0.
- Tunables file: [`config/e001_tunables.json`](../config/e001_tunables.json).
  SHA-256 of the frozen bytes:
  `c4084ee4eeda5fd449213d57a58d56fec4278fd8aca292a740280851751c092e`.
- Default (primary) `config_hash` and `core_config_hash`:
  `f3775a25f8c1ab5453e9bcc5479633d7189406e40c0f360062e153ac9690a4b8`.
  Seed-101 default cut:
  `e3762d640c2a18ca3218f05fcd4c8227b1766052`.
- Planted 0.70 (secondary) published `config_hash`:
  `aa18a5af17624b3c47249a93ad918270558d844e09d80d1eccdbf5c53a98a130`.
  Its `core_config_hash` equals the default hash above.
- The instrument and tunables live in commit
  `a8591fe98b63cf25ad259de91eb9c9122794dc46`. The annotated git
  tag `e001-frozen` is placed on the commit that first adds this
  decision record (this file and the decision index). That freeze
  commit must not change the tunables file.

### Random baseline and other tie-breaking rules

- The random baseline RNG is seeded with
  `e001-random-baseline|{seed}|{core_config_hash}`.
  `core_config_hash` is SHA-256 of the normalized generator
  config with `footprint`, `footprint_strength`, and
  `footprint_lag_steps` removed. It does **not** use the
  published `config_hash`. Footprint keys therefore cannot change
  the random draw. Default 0.2.1 has
  `core_config_hash == config_hash`, so historical default-family
  random rankings are unchanged. The planted 0.70 family shares
  the default core hash and so draws the same random ranking as
  the default family for a given seed.
- Baselines: random, churn-only, file-size-only, recency-only.
  File size is the pre-T line count. Recency is the latest pre-T
  timestamp on the region’s path. Ranking ties are broken by
  `region_id`.
- The **best baseline** is the one with the highest *mean* P@5
  across the ten evaluation seeds. If two or more tie, the
  comparator mean is that tied value (the 0.15 test is
  unchanged). The name reported is the first maximum in the
  evaluator’s scan order: random, churn_only, file_size_only,
  recency_only.

### Primary evaluation (decides E001)

Default **0.2.1** fixtures (unplanted, no footprint keys), seeds
**1–10**, official composite and tunables above, mean
precision@5.

**Pass** only if the prospector’s mean P@5 beats the best
baseline’s mean P@5 by **at least 0.15 absolute**. Otherwise the
result is a **recorded negative**. Do not change k, the margin,
the seed list, or the primary metric after scoring. Secondary
metrics and the planted check cannot override a miss.

Training on seeds 101–130 **predicts a null** here: the
unplanted family has no region-lag footprint, official-weights
mean P@5 was 0.467 versus a best baseline of 0.393 (gap +0.073),
and nested-CV signed-grid P@5 was 0.387 (gap −0.007).

### Secondary evaluation (does not decide E001)

The same seeds **1–10**, same official tunables, on the planted
family `0.5.0-delayed-verification-noline` at strength **0.70**
(`footprint_lag_steps = 3`). This is a **sensitivity /
positive-control** check. It does **not** decide E001.

Pre-stated reading:

- Gap ≥ 0.15: the frozen instrument recovered the plant on these
  held-out seeds. Sensitivity is confirmed. This is not an E001
  pass and is not evidence about real repositories.
- Gap > 0 but < 0.15: partial recovery, short of the registered
  margin on n = 10. Report it; do not treat it as an E001 pass
  or as a reason to relax the primary rule.
- Gap ≤ 0, or the prospector is indistinguishable from chance
  while training on 101–130 recovered the plant (official
  weights 0.580 vs best baseline 0.400, gap +0.180): a failed
  transfer of the positive control. File it. Still does not
  decide E001.
- A broken run (evaluator or attribution failure, unexpected
  default `config_hash` or cut, missing tag, tunables mismatch)
  is reported and stopped. It is not fixed-and-rescored.

### No changes after the tag

Once `e001-frozen` exists, the tunables, feature definitions,
weight-selection rule, random-baseline seeding, k, margin, and
seed list are frozen for this experiment. If a bug is found after
scoring, it is **filed** (a note under `negative-results/` or a
new decision record), not fixed and rescored. A change to the
instrument is a new experiment or a new decision record, not a
revision of E001. Do not amend DR-002 or this record in place to
change the decision.

### What may be claimed

- A primary pass means only that this frozen region-lag
  composite beat the best of the four baselines by at least 0.15
  mean precision@5 on ten *synthetic, unplanted* 0.2.1 histories.
  It is not a claim about real repositories, not a defect claim,
  and not evidence that real history contains delayed-verification
  lag.
- A primary miss is a recorded negative on this synthetic
  confirmatory test. It does not by itself prove the feature is
  useless on real repositories.
- A secondary recovery shows instrument sensitivity to a plant
  that was designed to be visible to `fix_after_change_lag_region`.
  The planted signal mirrors the feature. It is not evidence that
  real repositories contain that footprint.

## Alternatives

1. **Freeze and evaluate the published-only (five-feature,
   file-level lag) instrument.** Rejected. That is the DR-002
   default path, but training iteration 1 and E002 did not support
   it, and Kevin chose the region-lag variant after E003.
2. **Use a new tag name (not `e001-frozen`) for the region-lag
   freeze.** Considered, and closer to the letter of DR-003. The
   chosen tag is still `e001-frozen` because that is the name the
   evaluator already guards on and because the published-only tag
   was never created. This record states explicitly that the tag
   now pins the region-lag instrument.
3. **Retune, or change k / the 0.15 margin, after seeing eval
   residuals.** Rejected.
4. **Let the secondary planted check decide or rescue E001.**
   Rejected. The confirmatory test remains the unplanted 0.2.1
   family reserved in DR-002.

## Consequences

- Seeds 1–10 may be scored exactly once for the primary family and
  once for the secondary family, after the tag, with the evaluator,
  writing `experiments/E001-eval-results.json` and
  `experiments/E001-eval-results.md`.
- If the primary misses the 0.15 margin, file
  `negative-results/E001-eval.md` and leave the protocol unchanged
  until a new decision record.
- This branch is not merged to `main` as part of the freeze or
  the scoring run; that is a separate decision.
- If this decision is wrong, supersede it with a new record; do
  not edit this file in place to change the decision.
