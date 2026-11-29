# E003 — region-scoped lag and a no-added-line plant (pre-registered)

**Status: pre-registered before any E003 run.** This document
states the hypothesis, the single pre-declared plant change, the
metrics, and what would count as a positive, null, or negative
result. It is **not** an E001 evaluation. It does **not** change
DR-002 or `config/e001_tunables.json`.

Work is restricted to **training seeds 101–130**. Evaluation seeds
1–10 will not be scored. The tag `e001-frozen` will not be created.
Default generator **0.2.1** (`config_hash` and seed-101 cut
`e3762d640c2a18ca3218f05fcd4c8227b1766052`) remains bit-identical
when no footprint is requested.

Binding feature-policy: [DR-003](../decisions/DR-003-region-scoped-lag-variant.md).
Results will be written after the runs in
[`E003-results.md`](E003-results.md), with a `negative-results/`
entry if the outcome is null, negative, or a failed plant.

---

## Hypothesis

E002’s null had two documented mechanisms: (1) published
`fix_after_change_lag` is file-level, so siblings inherit the
stamp; (2) the plant inserted a new line, which extended region
`size` and leaked into `file_size`.

If we (a) compute a **separate** region-scoped lag
(`fix_after_change_lag_region`, span intersection, pre-T only, as
in DR-003) and (b) plant the same delayed-verification *story*
with a **single** change — an in-place, same-length edit of an
existing line inside the region, adding **no** line and leaving
span, line count, and file byte size unchanged — then:

- region-scoped lag should recover the plant with low sibling
  spillover;
- published file-level lag should still spill to siblings;
- size, file_size, recency, and churn should *not* become
  class-informative (directed AUROC near 0.5);
- a five-feature composite that **substitutes** region-scoped lag
  for published lag should have a fair chance of a 0.15 nested-CV
  margin over the best baseline at high plant strength.

A success is still only **instrument sensitivity**, not evidence
that real repositories contain this footprint.

Only this plant change and the already-decided variant feature are
in play. A second footprint is not used.

---

## The plant (single pre-declared change)

The latent label process is unchanged (seeded shuffle, not a
function of any score). When a footprint is requested as
`footprint = "delayed_verification_noline"` with a
`footprint_strength` in `[0, 1]`:

- After official defect injections and before the existing late
  pre-T touches, each **positive** region is selected independently
  with probability `footprint_strength`.
- For a selected region, the generator performs an **in-place,
  same-length whitespace move** on one existing line **inside**
  that region’s function (for example, moving a non-indent space
  adjacent to a binary operator or comma to the end of the same
  line). The numerical body, line count, region span at T, and
  file byte size are unchanged. The commit message is
  `fix: deferred verification for <region_id>`. The deterministic
  clock is advanced by `footprint_lag_steps` hours (default 3),
  with no dummy commits, as in E002.
- Non-positives are not selected. Manifest
  `planted_footprint.region_ids` records the oracle, which the
  official scorer does not read.

This is a new labelled generator variant
**`0.5.0-delayed-verification-noline`**. The E002 plant
(`footprint = "delayed_verification"`, which inserts a line)
remains available and is not used in E003 runs. Structure, label,
and history RNGs still use the core config hash that excludes
footprint keys, so strength 0 is tree-identical to 0.2.1.

---

## Side-channel check (failed plant, not a result)

After each planted condition, report family directed AUROC of
`size`, `file_size`, `recency`, and `churn` versus the useful-fix
label. The plant **fails the side-channel check** if any of those
four has directed AUROC **≥ 0.60**, or if the leakage detector
flags the family and the max-directed feature is one of those four
(or `size`). In that case E003 is a **failed plant**: we do not
treat a prospector margin as a sensitivity result, and we do not
freeze. Lag and the oracle are *allowed* to have high AUROC; that
is the intended stamp, not a side channel.

“Near 0.5” for a pass means all four side-channel directed AUROCs
are **< 0.60**.

---

## Feature variants and composites

Both lag features are computed on every fixture from pre-T history
only:

- **Published lag** `fix_after_change_lag`: unchanged, file-level.
- **Region lag** `fix_after_change_lag_region`: a `fix:` commit
  counts only if zero-context hunks on the old (pre-T) side
  intersect the region’s span at T.

Spillover for each lag is the fraction of *non-positive* regions
with that lag > 0.

Two five-feature composites, z-scored within fixture, otherwise
identical to E001/E002:

- **Published-lag composite:** churn, co_change,
  `fix_after_change_lag`, coverage_gap, assertion_density.
- **Region-lag composite:** churn, co_change,
  `fix_after_change_lag_region`, coverage_gap, assertion_density.

The official tunables file is not used as the headline and is not
rewritten. Weights are refit per condition and judged by nested CV.

---

## Controls

- **Negative control:** default 0.2.1, and explicit
  `delayed_verification_noline` at strength 0 (same cut SHA).
  Nested-CV composites should again fail to beat the best baseline
  by 0.15. Both lags and the oracle stay at AUROC 0.5.
- **Oracle positive control:** at strength 1.0, oracle AUROC should
  be 1.0 (every positive planted) and oracle precision@5 should be
  well above 0.4 (ceiling 0.8 when there are four positives and
  k=5). If the oracle fails, stop and do not interpret margins.
- **Side-channel check:** as above.
- **Leakage detector and circular control:** still run. Circular
  control must fire. Leakage may flag on a lag feature at high
  dose; that is reported, and is not a failed plant unless the
  flag is driven by size / file_size / recency / churn.

---

## Dose-response, metrics, protocol

Conditions: strengths **0.00, 0.35, 0.70, 1.00**
(`footprint_lag_steps = 3`), plus the default 0.2.1 run.
Training seeds **101–130** only.

For each condition:

1. Mean precision@5 (k=5) for: in-sample signed grid and nested
   5-fold CV signed grid (inner 5-fold weight selection, fold
   `i % 5`) and nested-CV equal weights, for **both** composites;
   plus the four baselines (random, churn-only, file-size-only,
   recency-only).
2. Headline contrast: **nested-CV signed region-lag composite
   minus the family best baseline**. Also report the same contrast
   for the published-lag composite. Paired bootstrap 95% CIs (B =
   10,000, stream `e003-region-lag-boot`) on the in-sample
   region-lag composite minus that family best baseline, and minus
   recency-only and random.
3. Oracle-only and both lag-only mean P@5 (signed in the direction
   of family AUROC).
4. Family AUROC / directed AUROC of both lags, size, file_size,
   recency, churn; spillover rates; leakage detector; circular
   control on seeds 101, 116, 130.

---

## What counts as a result

**Failed plant.** The side-channel check fails at a planted
strength. We report the AUROCs, stop short of a sensitivity claim,
and do not freeze. This is not used as evidence for or against
region-scoped lag.

**Positive.** The side-channel check passes at that strength, the
oracle recovers the plant, and the **region-lag** nested-CV signed
composite beats the best baseline by at least **0.15** on seeds
101–130. We state the lowest such strength. If the published-lag
composite also clears 0.15, say so; if only region-lag does, that
supports the DR-003 variant (still only a planted sensitivity
result). If lag-only or the oracle already clears 0.15 and the
composite merely tracks them, describe it as recovering the plant,
not as a new five-feature discovery.

**Null.** Side-channel check passes, oracle recovers the plant, and
the region-lag nested-CV composite does **not** clear a 0.15 gap
versus the best baseline at any of the three planted strengths.

**Negative / broken.** Strength 0 or default 0.2.1 shows a surprise
0.15 nested-CV win; or default seed-101 cut / 0.2.1 `config_hash`
changes; or strength 1.0 leaves the oracle or region-lag AUROC near
0.5. Do not interpret dose-response; do not freeze.

**Ready to freeze E001?** A positive E003 result still does **not**
by itself license `e001-frozen` or scoring seeds 1–10. Those seeds
remain reserved for the *published* feature set under DR-002.
Using region-scoped lag in an E001 evaluation would need a **new
explicit freeze decision** (DR-003). A null or failed plant also
does not license a freeze.

**If this experiment is null (or a failed plant) again: stop
iterating** on further plant/feature tweaks in this series. The
next step is then a decision, not another strength grid: either
rethink the feature set / fixture story from a new brief, or
record E001 as a designed null on independent-label fixtures via a
new decision record. Do not spend seeds 1–10 to reconfirm a
training null, and do not edit DR-002.

## Honest limits

A planted footprint demonstrates instrument sensitivity, not that
real history contains delayed-verification lag, and not that a
fielded prospector would beat a baseline by 0.15 on unplanted
repos. Iteration 1’s finding on the unplanted 0.2.1 family stands
unless a new decision record says otherwise.

## Out of scope

- Scoring or peeking at seeds 1–10.
- Creating `e001-frozen`.
- Editing DR-002 or rewriting `config/e001_tunables.json`.
- Changing the published file-level lag definition in place.
- A second planted footprint.
- History rewrite, or commits containing personal paths,
  hostnames, tokens, or machine-local logs.
- Merging this branch to `main`.
- Further iteration in this series if E003 is null or a failed
  plant.
