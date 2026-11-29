# E003 — region-scoped lag and no-added-line plant (training-only results)

**TRAINING ONLY. This is not the E001 result.** Seeds **101–130**
only. Evaluation seeds 1–10 were not scored. Tag `e001-frozen` was
not created. DR-002 and `config/e001_tunables.json` were not
changed. The published definition of `fix_after_change_lag` was
not changed. Plan (committed before any E003 run, `7927053`):
[`E003-region-scoped-lag.md`](E003-region-scoped-lag.md). Binding
feature policy: [`DR-003`](../decisions/DR-003-region-scoped-lag-variant.md).
Numeric companion: [`E003-results.json`](E003-results.json).

Date: 2026-11-29. Default generator path remains **0.2.1**:
`config_hash` and seed-101 cut
`e3762d640c2a18ca3218f05fcd4c8227b1766052` are unchanged when no
footprint is requested. An explicit
`footprint = "delayed_verification_noline"` request at strength 0
has the same cut SHA (core history identical). Planted conditions
are labelled `0.5.0-delayed-verification-noline`.

All means are precision@5 (k=5) over 30 training seeds. Prevalence
is 0.4; a random ranking has expected P@5 = 0.4. The headline
contrast is nested-CV signed-grid **region-lag** composite minus
the family best baseline, as pre-registered.

**Verdict (training only): positive.** The side-channel check
passed at every planted strength, the oracle recovered the plant,
and the region-lag nested-CV composite cleared a 0.15 gap versus
the best baseline from strength **0.70** upward. Published-lag
composite never cleared 0.15. This is instrument sensitivity on a
planted footprint, not an E001 freeze, and not evidence that real
repositories contain delayed-verification lag.

---

## Negative control (footprint off)

Default 0.2.1 and explicit strength 0.00 replicate iteration 1 on
the feature-driven methods. Both composites agree (there is no lag
signal to substitute):

| Method | Default 0.2.1 | Strength 0.00 |
| --- | ---: | ---: |
| In-sample signed-grid (either composite) | 0.467 | 0.467 |
| Nested-CV signed grid | 0.387 | 0.387 |
| Nested-CV equal weights | 0.360 | 0.360 |
| recency_only | 0.393 | 0.393 |
| file_size_only | 0.387 | 0.387 |
| churn_only | 0.367 | 0.367 |
| random | 0.393 | 0.373 |
| Published-lag AUROC | 0.500 | 0.500 |
| Region-lag AUROC | 0.500 | 0.500 |
| Oracle AUROC | 0.500 | 0.500 |

The trees match (same seed-101 cut). Random differs (0.393 vs
0.373) because the deterministic random baseline is seeded with
the *full* `config_hash`, which includes footprint keys even at
strength 0. Feature baselines, nested-CV composites, both lags,
and the oracle are identical. Nested-CV gap versus the family best
baseline is −0.007 in both conditions. Neither is a surprise 0.15
win. Circular control still fires on seeds 101, 116, and 130.
Leakage detector not flagged (max directed 0.549, churn).

**Negative control holds.**

---

## Side-channel check

Directed AUROC of `size`, `file_size`, `recency`, and `churn`
versus the useful-fix label (pass if all four are **< 0.60**, and
the leakage flag is not driven by one of those features):

| Strength | size | file_size | recency | churn | Leakage flag | Pass? |
| ---: | ---: | ---: | ---: | ---: | --- | --- |
| 0.00 (off) | 0.529 | 0.526 | 0.505 | 0.549 | no | yes |
| 0.35 | 0.529 | 0.526 | 0.533 | 0.525 | no | yes |
| 0.70 | 0.529 | 0.526 | 0.514 | 0.511 | yes (`fix_after_change_lag_region` 0.850) | yes |
| 1.00 | 0.529 | 0.526 | 0.513 | 0.510 | yes (`fix_after_change_lag_region` 1.000) | yes |

`size` and `file_size` are **identical** to the unplanted family
at every strength (AUROC 0.471 / 0.474). The no-added-line plant
removed the E002 size side-channel. Recency and churn stay near
0.5. Leakage flags at mid and high dose are driven by the intended
region-lag stamp, which the pre-registered rule allows. **The
plant is not a failed plant.**

---

## Dose-response (training seeds 101–130)

Headline is the region-lag nested-CV signed composite. Published
lag is reported alongside, as pre-registered.

| Strength | Oracle AUROC | Oracle P@5 | Pub lag AUROC | Pub lag P@5 | Pub spill | Reg lag AUROC | Reg lag P@5 | Reg spill | Reg in-sample | Reg nested-CV | Best baseline | Reg nested gap | Clears 0.15? |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 0.00 (off) | 0.500 | 0.413 | 0.500 | 0.413 | 0.000 | 0.500 | 0.413 | 0.000 | 0.467 | 0.387 | recency 0.393 | −0.007 | no |
| 0.35 | 0.650 | 0.527 | 0.613 | 0.500 | 0.178 | 0.650 | 0.527 | 0.000 | 0.533 | 0.480 | random 0.400 | +0.080 | no |
| 0.70 | 0.850 | 0.647 | 0.651 | 0.500 | 0.500 | 0.850 | 0.647 | 0.000 | 0.667 | 0.633 | churn 0.400 | **+0.233** | **yes** |
| 1.00 | **1.000** | **0.800** | 0.714 | 0.553 | 0.650 | **1.000** | **0.800** | **0.000** | 0.800 | 0.800 | random 0.427 | **+0.373** | **yes** |

Published-lag nested-CV gaps at the same strengths: −0.007,
+0.093, +0.040, +0.100. **Never clears 0.15.**

`file_size_only` stays at 0.387 at every strength (it became the
best baseline in E002 once the plant added a line).

In-sample region-lag composite minus the family best baseline,
paired bootstrap 95% CIs (B = 10,000, stream
`e003-region-lag-boot`):

| Strength | Mean | 95% CI |
| ---: | ---: | --- |
| 0.00 | +0.073 | [0.000, 0.140] |
| 0.35 | +0.133 | [0.053, 0.213] |
| 0.70 | +0.267 | [0.207, 0.327] |
| 1.00 | +0.373 | [0.320, 0.427] |

The 0.70 and 1.00 intervals lie entirely above 0.15. Versus
recency-only and random the in-sample gaps at those strengths are
similarly above 0.15.

At strength 1.00, every nested-CV fold puts weight **+1 on
`fix_after_change_lag_region`** and 0 on the other four features;
nested-CV P@5 equals the oracle and region-lag-only P@5 (0.800).
At strength 0.70 every fold also puts +1 on region lag (in-sample
adds −1 on churn and co_change). Region-lag-only P@5 already
clears a 0.15 gap versus the best baseline at 0.70 (0.647 − 0.400
= 0.247) and at 1.00 (0.800 − 0.427 = 0.373). Per the
pre-registered rule, this is **recovery of the plant**, not a new
five-feature discovery.

---

## Sibling spillover

Fraction of non-positive regions with lag > 0:

| Strength | Published lag | Region lag |
| ---: | ---: | ---: |
| 0.35 | 0.178 | **0.000** |
| 0.70 | 0.500 | **0.000** |
| 1.00 | 0.650 | **0.000** |

Region-scoped lag has **no sibling spillover** at any dose.
Published file-level lag still spills (65% of non-positives at
strength 1.00), which is why its composite never clears 0.15 —
the same mechanism as E002, now isolated from the size channel.

At strength 1.00, region lag is > 0 on every positive (120 / 120)
and on no non-positive (0 / 180).

---

## Controls

- **Oracle positive control:** at strength 1.00, oracle AUROC is
  1.000 and oracle P@5 is 0.800 (ceiling with four positives and
  k=5). Every positive was planted. The pipeline can detect a
  real stamp.
- **Side-channel check:** passed, as above.
- **Leakage detector:** fires at strengths 0.70 and 1.00 on
  `fix_after_change_lag_region`. Allowed. Not a failed plant.
- **Circular control:** flagged on seeds 101, 116, and 130 in
  every condition.

---

## Diagnosis

E002’s null had two documented mechanisms. E003 separated them:

1. **Size / file_size side-channel (removed).** The no-added-line
   plant leaves region span, line count, and file byte size
   unchanged. `size` and `file_size` AUROCs are bit-identical to
   the unplanted family. `file_size_only` no longer rises with
   dose.
2. **File-level lag spillover (confirmed, and fixed by the
   variant).** Published `fix_after_change_lag` still spills to
   siblings and still fails to deliver a 0.15 nested-CV margin.
   `fix_after_change_lag_region` has zero sibling spillover, matches
   the oracle AUROC at every dose, and the region-lag composite
   clears 0.15 from strength 0.70.

The unplanted 0.2.1 family is unchanged: nested-CV composites stay
at 0.387, short of a 0.15 gap. Iteration 1’s finding on
independent-label fixtures stands.

---

## Recommendation

This is a **training-only positive** for instrument sensitivity. It
does **not** license `e001-frozen` or scoring seeds 1–10. Those
seeds remain reserved for the *published* feature set under DR-002.
Using `fix_after_change_lag_region` in an E001 evaluation would
need a **new explicit freeze decision** (a new DR and tag, not a
silent amendment of DR-002 or of the official tunables).

Recommended next step is a decision, not another plant in this
series:

- Do not freeze E001 on the published file-level lag set. That set
  did not recover this plant with a 0.15 nested-CV margin (E002
  and the published-lag composite here).
- If the project wants an evaluation that uses region-scoped lag,
  write a new decision record that freezes that variant’s
  definition, tunables, and a new tag, and only then consider
  seeds 1–10. State clearly that a win would still be a test of
  the planted-sensitive instrument, and that the unplanted 0.2.1
  family remains a designed-looking null under the published
  features.
- Do not spend seeds 1–10 to reconfirm the published-feature
  training null, and do not edit DR-002.

Because E003 is positive, the pre-registered “stop iterating if
null again” clause does not trigger. Further plants in this series
are not needed to answer the E002 diagnosis.

## Honest limits

A planted footprint demonstrates that the region-scoped lag
feature and the no-added-line plant work as designed on these
synthetic fixtures. It is not evidence that real history contains
delayed-verification lag, and not a claim that a fielded
prospector would beat a baseline by 0.15 on unplanted repositories.
