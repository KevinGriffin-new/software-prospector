# E001 iteration 1 — training-only results

**TRAINING ONLY. This is not the E001 result.** Seeds **101–130**
only. Evaluation seeds 1–10 were not scored. Tag `e001-frozen` was
not created. Pre-registered E001 criteria were not changed. Plan:
[`E001-iteration-1.md`](E001-iteration-1.md). Numeric companion:
[`E001-iteration-1-results.json`](E001-iteration-1-results.json).

Date: 2026-11-29. Generator default path remains **0.2.1** (default
`config_hash` and seed-101 cut SHA unchanged). Variants are labelled
`0.3.0-neutral-activity` and `0.3.0-large-fixture`. Committed
`config/e001_tunables.json` was not rewritten.

All means are precision@5 (k=5) over 30 training seeds. Prevalence
is 0.4 on every family, so a random ranking has expected P@5 = 0.4.

---

## Experiment 1 — statistical power (default 0.2.1 family)

Committed-tunables / in-sample prospector mean P@5 = **0.467**
(bootstrap 95% CI [0.413, 0.513]). Baselines: random **0.393**
([0.327, 0.460]), recency_only **0.393** ([0.340, 0.447]),
file_size_only 0.387, churn_only 0.367.

Paired differences (prospector minus baseline), B = 10,000:

| Contrast | Mean | SD | 95% CI |
| --- | ---: | ---: | --- |
| minus recency_only (primary) | +0.073 | 0.200 | [0.000, 0.140] |
| minus random | +0.073 | 0.232 | [−0.013, 0.153] |
| minus per-seed best of four baselines | −0.067 | 0.199 | [−0.133, 0.007] |

The primary CI versus recency_only includes 0 (lower bound is a
floating-point zero) and **excludes 0.15** (upper bound 0.140).
Versus random, the CI includes both 0 and 0.15. Versus the per-seed
best baseline, the prospector is behind.

Sample size for a true gap of 0.15 versus zero, α = 0.05, 80% power,
using the observed paired SD versus recency (0.200):

- Analytic paired z-test: **n = 14**
- Simulation from the empirical paired differences, rescaled to
  mean 0.15 (pre-registered fallback because P@5 is coarse): **n = 30**
- n for an expected 95% CI half-width of 0.075: **28**

(The pre-registered wording “80% power for the CI to lie entirely
above 0.15 when the true gap is 0.15” is not a well-posed goal: a
95% CI is built to cover the true value. The figures above replace
it, as noted in the JSON.)

**Result.** n = 30 is enough, on the simulation criterion, to
detect a true 0.15 gap versus zero. The miss of the registered
margin on this family is **not** well explained by “too few
fixtures.” The in-sample +0.073 versus recency is consistent with a
small or zero true gap and is smaller than 0.15. This leans against
a pure underpowered-experiment story for the margin miss, and
leaves experiments 2–4 to explain the +0.073 itself.

---

## Experiment 2 — overfitting / regularisation (default family)

Nested 5-fold CV (inner 5-fold to pick weights, except equal
weights, which are unfitted):

| Rule | Nested-CV mean P@5 |
| --- | ---: |
| Equal weights (+1 on all five features) | 0.360 |
| Coarse non-negative grid `{0,1}^5` | 0.347 |
| Signed grid `{-1,0,1}^5` | 0.387 |
| Best baseline on the same family (random / recency) | 0.393 |
| In-sample signed grid (not CV) | 0.467 |

**Result.** The in-sample +0.073 does **not** survive regularisation
or nested CV. Equal weights and the coarse grid fall *below* the
best baseline. The signed-grid nested-CV figure (0.387) matches the
earlier non-nested CV and does not beat 0.393. The in-sample gain
was overfitting of a 243-point grid on 30 small fixtures.

---

## Experiment 3 — generator sensitivity

### Neutral activity (`0.3.0-neutral-activity`)

Same sizes as the default family; activity targets and pre-T test
probability assigned independently of label class.

- Churn AUROC moved from **0.451** (mildly inverse) to **0.514**
  (near 0.5, slightly positive, consistent with leftover inject
  commits on positives).
- Churn-only P@5 moved from **0.367** to **0.400** (the prevalence
  baseline). Hypothesis A is confirmed: the inverse-churn effect
  was generator coupling, and it was mild.
- file_size_only 0.400, recency_only 0.367, random 0.447.
- In-sample signed-grid prospector: 0.473 (weights: only
  `coverage_gap = −1`). Transfer of the committed 0.2.1 tunables:
  0.413 (worse).
- Nested CV: equal 0.387, non-negative grid 0.427, signed grid
  **0.440**. That last figure is still **below** the family’s best
  baseline (random 0.447). Gap versus family best: in-sample +0.027
  (CI versus random includes 0); nested signed −0.007.
- `fix_after_change_lag` AUROC remains 0.500.
- Leakage detector not flagged (max directed AUROC 0.540). Circular
  control still fires.

**Result.** Neutralising decoy activity removed the inverse-churn
artefact. It did **not** produce a nested-CV prospector that beats
the best baseline, and it did not produce a 0.15 gap.

### Large fixtures (`0.3.0-large-fixture`)

30 regions, 12 positives, 12 decoys, 40 baseline commits; default
(decoy-biased) activity policy. 900 training regions.

- Baselines: random **0.500**, recency_only 0.400, file_size_only
  0.327, churn_only 0.313 (still inverse; policy still decoy-biased).
  Random at 0.500 is 0.100 above the 0.4 expectation; treat the
  family-best comparison with that luck in mind.
- In-sample signed-grid prospector: 0.540. Gap versus family best
  (random): **+0.040**. Nested CV: equal 0.353, non-negative 0.333,
  signed **0.473** (below random 0.500; above recency 0.400).
- Versus recency, the in-sample paired gap is +0.140 (CI [0.040,
  0.233]), but recency is not the best baseline here.
- Versus random, the in-sample paired CI is [−0.060, 0.140] and
  includes 0. Even comparing the nested-CV 0.473 to the *expected*
  random 0.400 gives only +0.073, still short of 0.15.
- `fix_after_change_lag` AUROC remains 0.500, as predicted:
  useful fixes are still post-T.
- Leakage detector not flagged (max directed 0.554).

**Result.** Larger fixtures did not yield a margin-sized nested-CV
gap versus the best baseline. Scale was not the missing ingredient.
`fix_after_change_lag` stays uninformative by construction.

---

## Experiment 4 — feature ablations and honest-check

Default 0.2.1 family, residual directed-AUROC bar pre-stated at
0.60. **No E001 feature cleared the bar.** Closest was
`coverage_gap` (residual directed 0.567). Churn residual directed
0.553 (still the inverse association). `fix_after_change_lag` is
exactly 0.500 and leave-one-out of it leaves nested-CV P@5
unchanged at 0.387 (dead weight).

Leave-one-out nested signed-grid P@5 on the default family:

| Feature dropped | Nested signed P@5 | Nested equal P@5 |
| --- | ---: | ---: |
| none (five features) | 0.387 | 0.360 |
| assertion_density | 0.400 | 0.367 |
| churn | 0.407 | 0.393 |
| co_change | 0.400 | 0.347 |
| coverage_gap | 0.373 | 0.407 |
| fix_after_change_lag | 0.387 | 0.360 |

Single-feature signed rankers (mean P@5): coverage_gap 0.447, churn
and co_change 0.433, assertion_density 0.413, file_size 0.400,
fix_after_change_lag 0.413, recency 0.393. All sit close to
prevalence. No leave-one-out change is large relative to seed-level
noise, and none of the nested figures beat the best baseline by a
useful amount. On the neutral and large families, again **no**
feature cleared the 0.60 residual bar (large-family `coverage_gap`
residual directed 0.571 was the closest).

**Result.** On these families, the E001 feature set does not carry
usable ranking signal beyond file size and recency. That is
consistent with labels being assigned independently of features.

---

## Diagnosis

**Mixed, with (b) dominant on this fixture family, and (a)
explaining the in-sample mirage.**

- **(a) Analysis and fixture design** explain the *appearance* of a
  prospector win: a 243-point grid overfitted 30 seeds (experiment
  2); decoy-biased activity made churn-only look slightly weak
  (experiment 3, confirmed by the neutral variant). n = 30 is
  *not* the reason a 0.15 gap was missed: there was enough power to
  detect that margin if it had been present (experiment 1).
- **(b) The feature set, on this family,** has no residual signal
  that survives honest checks or nested CV (experiment 4). After
  the coupling is neutralised, and after fixtures are enlarged,
  nested-CV prospector still does not beat the best baseline, let
  alone by 0.15 (experiment 3). That is what an independent-label
  fixture is designed to produce. It is a fact about *this* family,
  not a general proof that the same features would fail on a family
  with a planted, recoverable maintenance footprint.

Pre-stated freeze stance, applied: **the setup is not ready to
freeze.** Nested-CV prospector on the default family does not beat
the best baseline. The only apparent gain is in-sample and/or
coupling-tinged. Do not create `e001-frozen` and do not score seeds
1–10 on the back of these numbers.

A filed negative summary is in
[`../negative-results/E001-iteration-1.md`](../negative-results/E001-iteration-1.md).

## Recommendation (not a change to DR-002)

Do not edit DR-002. The pre-registered E001 criteria
(precision@5, margin 0.15, eval seeds 1–10) still stand for a
future freeze of the *current* fixture story, if one is ever
justified.

Suggested direction for a **new** decision record, if wanted:

- The current generator’s latent label process is independent of
  the scoring features. After decoy activity is neutralised, there
  is essentially nothing for the prospector to find. Spending the
  frozen eval seeds 1–10 now would most likely confirm a null that
  training nested-CV already shows, and would spend the only
  reserved eval split.
- The next smallest *falsifiable* step is not a freeze. It is a
  short, docs-first brief (call it E002 or iteration 2) that plants
  **one pre-declared recoverable footprint** — for example a pre-T
  delayed-verification or abortive-repair process on debt regions
  that would give `fix_after_change_lag` (or a closely related
  feature) a job — without setting labels as a function of the
  published score. Repeat nested-CV on training seeds 101–130 only.
  Freeze and open seeds 1–10 only if that training check shows a
  stable gap worth spending the eval set on, or if a new decision
  record explicitly accepts “confirm a designed null on
  independent-label fixtures” as the E001 goal (in which case the
  margin 0.15 should be revisited in that new record, not by
  silently editing DR-002).

The 0.15 margin is ambitious given seed-level P@5 steps of 0.2, but
experiment 1 shows n = 30 can still detect it. The margin itself is
not the present blocker; the absence of a recoverable training
signal is.
