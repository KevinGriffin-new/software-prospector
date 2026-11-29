# E002 — planted delayed-verification footprint (pre-registered)

**Status: pre-registered before any E002 run.** This document states
the hypothesis, the planted footprint, metrics, the nested-CV
protocol, and what would count as a positive, null, or negative
result. It is **not** an E001 evaluation and it does **not** change
DR-002.

Work is restricted to **training seeds 101–130**. Evaluation seeds
1–10 will not be scored. The tag `e001-frozen` will not be created.
`config/e001_tunables.json` will not be rewritten. Default generator
paths stay unchanged: generator **0.2.1**, default `config_hash`, and
the pinned seed-101 cut SHA remain bit-identical when no footprint
is requested.

Results will be written after the runs in
[`E002-results.md`](E002-results.md), with a `negative-results/`
entry if the outcome is null or negative.

---

## Why this experiment

Iteration 1 found that on the default E001 fixtures, labels are
independent of the published pre-T features, `fix_after_change_lag`
is identically uninformative (useful fixes are post-T, so lag is 0),
and a prospector cannot beat the best baseline under nested CV
except by overfitting. That is a fact about an independent-label
family, not a test of whether the scoring *pipeline* can recover a
real pre-T signal when one exists.

E002 is a **positive-control / sensitivity** experiment. One
pre-declared footprint is planted so that `fix_after_change_lag`
has a job. A success shows that the instrument can detect a signal
we put there. It does **not** show that real repositories contain
this footprint, and it does not by itself license freezing E001
eval seeds 1–10.

Only **one** footprint is planted (pre-T delayed verification). A
second footprint is not used, so a recovered gap cannot be blamed
on mixed plants.

---

## Generative story (not “labels = score”)

The E001 latent **correctness-debt** process is unchanged: positives
are still a seeded shuffle over region ids, independent of scoring
features. After those labels are assigned, a *second*, documented
process runs only when a footprint is requested:

> Some debt sites had an earlier, incomplete repair. A change
> landed, verification was deferred, and a later pre-T commit
> recorded as `fix: deferred verification for <region>` arrived
> after a delay. That repair did not remove the residual numerical
> defect, which remains at `T` and is still the post-T useful-fix
> target.

Concretely, after official defect injections and before the
existing late pre-T touches (so recency is not uniquely the plant):

- Each **positive** region is selected independently with
  probability `footprint_strength`.
- For a selected region, the generator writes a comment inside or
  immediately after that function (a no-op relative to the
  numerical defect) and commits it with message
  `fix: deferred verification for <region_id>`. The commit
  timestamp is lagged by a fixed `footprint_lag_steps` hours
  (default 3, i.e. 3 × `TS_STEP`) from the previous commit, by
  advancing the deterministic clock without inserting dummy
  commits. No other files are touched by that commit.
- Non-positives are **not** selected by this process. Any lag
  observed on a non-positive region can come only from
  **file-level spillover** in the published feature (see below).

Labels are never assigned from `fix_after_change_lag`, from the
prospector score, or from any other published feature. The
footprint is *correlated* with labels because it is applied to
debt sites after labels exist. That correlation is the thing being
tested; it is also the circularity risk, and is declared here
rather than discovered after the run.

---

## Circularity risk (explicit)

This plant is designed to show up in the published feature
`fix_after_change_lag`. At `footprint_strength = 1`, if that
feature had no spillover and no noise, ranking by lag would recover
labels almost perfectly, and the leakage detector could flag the
family (directed AUROC ≥ 0.85). That would mean “we wrote a
feature-shaped stamp onto the positives,” not “we found a natural
regularity.”

E002 treats that as a **sensitivity/positive-control** result, not
as evidence that lag is a generally useful real-world signal, and
not as a license to freeze E001. We will quantify the stamp:

- Family AUROC and directed AUROC of `fix_after_change_lag` versus
  the useful-fix label, at each strength.
- Spillover rate: fraction of non-positive regions with lag > 0
  (expected if a sibling region in the same file was planted,
  because the published lag feature is computed from commits that
  touch the *file*).
- Whether churn or recency baselines also rise, because a planted
  fix is still an extra pre-T commit on that file (late touches
  after the plant are kept in order to stop the plant from being
  uniquely most-recent, but they cannot erase the extra churn).

A prospector win that appears only because the signed grid puts
weight +1 on lag, and that tracks the AUROC of lag itself, will be
described as **recovering the plant**, not as discovering a
composite of five features.

---

## Generator versioning (default path unchanged)

- Default `generate(seed)` with no footprint keys remains
  **0.2.1**: same `config_hash`, same seed-101 cut
  `e3762d640c2a18ca3218f05fcd4c8227b1766052`, no
  `generator_variant`.
- Requesting a footprint is a labelled variant
  **`0.4.0-planted-footprint`** (manifest `generator_variant`),
  with `footprint = "delayed_verification"` and
  `footprint_strength` in the config. The package’s default
  `GENERATOR_VERSION` stays `0.2.1`.
- Structure, label, and history RNG streams are keyed on a **core**
  config hash that **excludes** footprint keys, so a strength-0
  request (or a request that plants nothing) produces the same
  pre-T tree as 0.2.1, and a strength > 0 request shares the same
  prefix history up to the plant. Footprint selection uses a
  separate `footprint` RNG stream. The published `config_hash` in
  the manifest still hashes the full config (including footprint
  keys) so strengths remain distinguishable.

---

## Controls

**Negative control (footprint off).** Default 0.2.1 fixtures, and
an explicit `footprint=delayed_verification`,
`footprint_strength=0` request, which must have the same cut SHA as
0.2.1. Nested-CV prospector should again fail to beat the best
baseline (replication of iteration 1). If strength 0 suddenly
shows a 0.15 gap, the pipeline is not trustworthy.

**Positive control (oracle recoverability).** The manifest records
the region ids actually planted (not in `labels.json`, and not
read by `score_fixture` / `compute_region_features`). An oracle
ranker uses `oracle_planted ∈ {0,1}`. At strength 1.0 the oracle
should recover labels up to file-level identity (every positive
planted); mean precision@5 of the oracle should be far above
prevalence, and family AUROC of the oracle should be 1.0, or 1.0
on the planted set. If the oracle cannot recover the plant, the
pipeline or the bookkeeping is broken and we stop rather than
interpret prospector numbers.

**Leakage detector and circular control.** The existing family
leakage detector and known-circular control still run at each
strength. We report whether lag (or the family max) crosses the
0.85 leakage flag. Circular control must still fire.

---

## Dose-response

Three pre-declared strengths, plus the off control:

| Condition | `footprint_strength` | Intent |
| --- | ---: | --- |
| off (negative control) | 0.00 | no plant; same tree as 0.2.1 |
| low | 0.35 | weak, noisy stamp |
| mid | 0.70 | majority of debt sites stamped |
| high | 1.00 | every debt site stamped |

`footprint_lag_steps` is held at 3. Strength is the *selection
probability*, not a change in lag length, because with unplanted
lag = 0 the published feature is essentially a presence stamp; AUROC
is driven by who is stamped, not by how many hours the lag lasted.

---

## Metrics and protocol (training seeds 101–130 only)

For each condition, generate seeds 101–130, then:

1. Mean precision@5 (k=5) for: in-sample signed-grid prospector
   (`{-1,0,1}^5`, all-zero skipped), nested 5-fold CV signed-grid
   prospector (inner 5-fold to pick weights, same fold assignment as
   iteration 1: seed index `i % 5`), nested-CV equal weights
   (+1 on all five published features, no fit), and the four
   baselines (random, churn-only, file-size-only, recency-only).
2. Primary contrast: **nested-CV signed-grid prospector minus the
   family best baseline**, with a paired bootstrap 95% CI (B =
   10,000, stream `e002-planted-boot`) of in-sample prospector minus
   that same family best baseline, and also minus recency-only and
   random, as in iteration 1. Nested-CV is the *honest* headline;
   in-sample is reported and not treated as the E002 success
   number.
3. Lag-only and oracle-only mean P@5 (signed in the direction of
   family AUROC; ties broken by region_id).
4. Feature honest-check: family AUROC / directed AUROC of each
   published feature; residual directed AUROC of lag after
   controlling for file_size and recency (same OLS residual bar of
   0.60 as iteration 1, for comparison).
5. Spillover rate; leakage detector; circular control on seeds
   101, 116, 130.

The tuner hard-guard remains: no evaluation seeds, no writes to
`config/e001_tunables.json`. Official E001 tunables stay the 0.2.1
default-family file and are not used as the headline scorer here
(weights are refit per condition, then judged by nested CV).

---

## What counts as a result

**Positive (pipeline sensitivity confirmed), at a given strength.**
Nested-CV signed-grid prospector beats the best baseline by at
least **0.15** on seeds 101–130, the oracle control recovers the
plant, and lag’s family AUROC moves as the dose increases. We then
state *at which strength* the 0.15 margin is first crossed
(nested-CV headline, in-sample reported separately). If lag-only
or the oracle already clears 0.15 and the composite does too, that
is recovery of the plant, not a new five-feature discovery. If
churn-only or recency-only also clear 0.15, the plant leaked into
baselines; we will say so and treat the prospector win as only
partly specific to lag.

**Null.** Oracle recovers the plant (AUROC high, P@5 well above
0.4) but nested-CV prospector does not beat the best baseline by
0.15 at any of the three strengths. The pipeline can see the
stamp in an oracle/lag-only ranker, yet the published composite
and protocol do not convert it into a margin-sized win (for
example because spillover, grid regularisation, or baseline
leakage absorbs it). That is a real limit, not a freeze license.

**Negative / broken.** Strength 0 (or default 0.2.1) shows a
surprise 0.15 nested-CV win; or strength 1.0 leaves lag AUROC near
0.5 and the oracle also fails; or default seed-101 cut / 0.2.1
`config_hash` changes. In that case we do not interpret dose-
response as a sensitivity result and we do not freeze.

**Ready to freeze E001?** A positive E002 result is **not** by
itself a reason to create `e001-frozen` or to score seeds 1–10.
Those eval seeds were reserved for the *unplanted* 0.2.1 story in
DR-002. Planting a lag stamp on training fixtures does not make
the original independent-label eval set a fair test of that
stamp, and it does not show that real repos have this footprint.
If E002 is positive, the recommended next step is a **new decision
record** (new experiment, new or re-justified eval policy), not a
silent use of seeds 1–10. If E002 is null or negative, do not
freeze, and say what failed.

---

## Honest limits (apply to every positive number)

A planted footprint demonstrates **instrument sensitivity**. It
does not demonstrate that historical software repositories contain
delayed-verification lag of this form, or that a fielded prospector
would beat a baseline by 0.15 on real pre-T history. It also does
not retire iteration 1’s finding that the unplanted E001 family has
no usable residual signal.

## Out of scope

- Scoring or loading labels for seeds 1–10.
- Creating tag `e001-frozen`.
- Changing `config/e001_tunables.json` or editing DR-002.
- A second planted footprint.
- History rewrite, or any commit containing personal paths,
  hostnames, tokens, or machine-local logs.
- Merging this branch to `main`.
