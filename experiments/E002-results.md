# E002 — planted delayed-verification footprint (training-only results)

**TRAINING ONLY. This is not the E001 result.** Seeds **101–130**
only. Evaluation seeds 1–10 were not scored. Tag `e001-frozen` was
not created. DR-002 and `config/e001_tunables.json` were not
changed. Plan (committed before any E002 run):
[`E002-planted-footprint.md`](E002-planted-footprint.md). Numeric
companion: [`E002-results.json`](E002-results.json).

Date: 2026-11-29. Default generator path remains **0.2.1**:
`config_hash` and seed-101 cut
`e3762d640c2a18ca3218f05fcd4c8227b1766052` are unchanged when no
footprint is requested. An explicit `footprint_strength = 0`
request has the same cut SHA (core history identical). Variants are
labelled `0.4.0-planted-footprint`.

All means are precision@5 (k=5) over 30 training seeds. Prevalence
is 0.4; a random ranking has expected P@5 = 0.4. Nested-CV
signed-grid prospector minus the family best baseline is the
headline, as pre-registered.

---

## Negative control (footprint off)

Default 0.2.1 and explicit strength 0.00 replicate iteration 1 on
the feature-driven methods:

| Method | Default 0.2.1 | Strength 0.00 |
| --- | ---: | ---: |
| In-sample signed-grid prospector | 0.467 | 0.467 |
| Nested-CV signed grid | 0.387 | 0.387 |
| Nested-CV equal weights | 0.360 | 0.360 |
| recency_only | 0.393 | 0.393 |
| file_size_only | 0.387 | 0.387 |
| churn_only | 0.367 | 0.367 |
| random | 0.393 | 0.413 |
| Lag AUROC | 0.500 | 0.500 |
| Oracle AUROC | 0.500 | 0.500 |

The trees match (same seed-101 cut). Random differs (0.393 vs
0.413) because the deterministic random baseline is seeded with
the *full* `config_hash`, which includes footprint keys even at
strength 0. Feature baselines, nested-CV prospector, lag, and the
oracle are identical. Nested-CV gap versus the family best baseline
is −0.007 (default) and −0.027 (strength 0, because that random
draw was higher). Neither is a surprise 0.15 win. Circular control
still fires. Leakage detector not flagged (max directed 0.549).

**Negative control holds.**

---

## Dose-response (training seeds 101–130)

| Strength | Oracle AUROC | Oracle P@5 | Lag AUROC | Lag-only P@5 | In-sample prospector | Nested-CV signed | Best baseline | Nested gap vs best | Clears 0.15? |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 0.00 (off) | 0.500 | 0.413 | 0.500 | 0.413 | 0.467 | 0.387 | random 0.413 | −0.027 | no |
| 0.35 | 0.671 | 0.507 | 0.608 | 0.493 | 0.533 | 0.493 | file_size 0.453 | **+0.040** | no |
| 0.70 | 0.933 | 0.727 | 0.691 | 0.540 | 0.547 | 0.460 | file_size 0.487 | −0.027 | no |
| 1.00 | **1.000** | **0.800** | 0.714 | 0.553 | 0.553 | 0.460 | file_size 0.493 | −0.033 | no |

In-sample minus best baseline is also short of 0.15 at every
strength (0.053, 0.080, 0.060, 0.060). Bootstrap 95% CIs on that
in-sample paired difference versus the family best baseline (B =
10,000):

| Strength | Mean | 95% CI |
| ---: | ---: | --- |
| 0.00 | +0.053 | [−0.013, 0.120] |
| 0.35 | +0.080 | [0.020, 0.140] |
| 0.70 | +0.060 | [−0.013, 0.133] |
| 1.00 | +0.060 | [0.000, 0.127] |

No interval lies above 0.15. Versus recency-only, the in-sample
gap *does* reach +0.153 and +0.160 at strengths 0.70 and 1.00, but
recency is not the best baseline once the plant is on.

In-sample signed-grid weights put **+1 on `fix_after_change_lag`**
at all three planted strengths. At strength 1.00 the fitted
composite is *exactly* lag-only (other weights 0), and in-sample
P@5 equals lag-only P@5 (0.553). Nested-CV equal weights sit at
0.420 (low) and 0.453 (mid, high) — below or near the rising
file-size baseline.

---

## Oracle (positive control) and lag (published feature)

The **oracle** (region ids recorded in the manifest, not read by
the scorer) recovers the plant: AUROC 1.000 and P@5 0.800 at
strength 1.00. That 0.800 is the ceiling for k=5 with four
positives (4/5): the four planted debt regions are ranked first.
The bookkeeping and the evaluation pipeline can detect a real
region-level stamp.

Published **file-level** `fix_after_change_lag` is weaker, as the
pre-registration warned. Spillover — non-positives with lag > 0,
because a sibling in the same file was planted — is:

| Strength | Positives with lag > 0 | Non-positives with lag > 0 (spillover) |
| ---: | ---: | ---: |
| 0.00 | 0 / 120 (0%) | 0 / 180 (0%) |
| 0.35 | 56 / 120 (47%) | 44 / 180 (24%) |
| 0.70 | 111 / 120 (93%) | 104 / 180 (58%) |
| 1.00 | 120 / 120 (100%) | 117 / 180 (**65%**) |

At strength 1.00 almost every declared region lives in a file that
received at least one planted fix, so lag-as-presence saturates.
What remains is lag *magnitude* (AUROC 0.714, P@5 0.553), not a
clean recovery of labels. Lag residual directed AUROC after
controlling for file_size and recency still clears the 0.60 bar
used in iteration 1 (0.613, 0.683, 0.707 at the three planted
strengths), but that is well short of a 0.15 precision@5 margin
over the best baseline.

---

## Did baselines also pick up the plant?

Yes, in part.

- **recency_only** stays at 0.393 at every strength. Late touches
  after the plant did their job; the plant is not uniquely
  most-recent.
- **churn_only** rises only slightly (0.367 → 0.393 → 0.413 →
  0.420). Extra pre-T commits are a weak class signal here.
- **file_size_only** rises steadily (0.387 → 0.453 → 0.487 →
  0.493) and becomes the **best baseline** as soon as the plant is
  on. The planted note is an extra line in the file, so size
  leaks.
- An **unintended side-channel** is stronger still: the published
  *region* `size` feature (span length, not used by the prospector
  but used by the leakage detector) gets AUROC 0.643 / 0.855 /
  0.914 at the three planted strengths, because the note is
  inserted inside the function and extends the span at T by one
  line. The leakage detector **flags** the family at strengths 0.70
  and 1.00 (max directed AUROC 0.855 and 0.914), driven by `size`,
  not by lag (0.691 / 0.714). That is the detector working as
  designed: labels become almost recoverable from a pre-T feature.
  It is also a reminder that this plant stamped more than lag.

Circular control still fires on seeds 101, 116, and 130 at every
strength.

---

## Diagnosis (pre-registered rule)

**Null**, in the sense pre-registered: the oracle recovers the
plant, but **nested-CV prospector never beats the best baseline by
0.15** (and does not beat it at mid or high dose at all). The
in-sample composite also never clears 0.15 versus the family best
baseline. The pipeline is shown able to detect a real *region-level*
stamp (oracle AUROC 1.0, P@5 0.80). The published file-level lag
feature, the five-feature composite, and the nested-CV protocol do
not convert *this* plant into a margin-sized win, because:

1. file-level lag spills onto siblings (65% of non-positives at
   strength 1.00);
2. the comment line leaks into `file_size` (the baseline to beat)
   and, more strongly, into region `size` (leakage flag);
3. once those side-channels and the spillover are in play, adding
   a stronger plant helps the oracle much more than it helps the
   published composite relative to the best baseline.

This is a limit of the plant plus the published feature
definition, not a broken evaluator (the oracle control passed)
and not a license to freeze E001.

A planted footprint demonstrates **instrument sensitivity**, not
that real repositories contain delayed-verification lag of this
form. Iteration 1’s finding on the unplanted 0.2.1 family still
stands.

A negative summary is in
[`../negative-results/E002-planted-footprint.md`](../negative-results/E002-planted-footprint.md).

## Ready to freeze E001? No.

Seeds 1–10 remain reserved for the unplanted 0.2.1 story in
DR-002. E002 did not make that eval set a fair test of a planted
lag stamp, and it did not produce a nested-CV 0.15 win even on the
planted *training* family. Do not create `e001-frozen` and do not
score seeds 1–10 on the back of these numbers. Do not edit DR-002.

## Recommended next smallest step

If the goal is a positive control in which the **published** lag
feature (or a clearly revised, region-scoped lag) can be converted
into a nested-CV margin of 0.15, write a short new brief that
changes one pre-declared thing at a time, for example:

- attribute `fix_after_change_lag` to a region only when the
  `fix:` diff intersects that region’s span at T (so siblings are
  not stamped), and/or
- plant without adding a line (do not extend region `size` or
  `file_size`),

then repeat nested CV on training seeds 101–130 only. That is a
new experiment (and, if the feature definition changes for E001
itself, a new decision record). It is not a silent edit to DR-002
and not a reason to spend eval seeds 1–10.
