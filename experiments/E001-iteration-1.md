# E001 iteration 1 — training-only diagnosis (pre-registered)

**Status: pre-registered before any iteration-1 run.** This document
states the hypotheses, metrics, and what would count as a result
either way. It is **not** an E001 evaluation. Work is restricted to
**training seeds 101–130**. Evaluation seeds 1–10 will not be scored.
The tag `e001-frozen` will not be created. Pre-registered E001
criteria (precision@5, margin 0.15, eval seeds 1–10, DR-002) are not
changed here. Recommendations for a new decision record, if any, will
be written in the results file, not by editing DR-002.

Parent numbers (training only, generator 0.2.1, already recorded in
[`E001-training-analysis.md`](E001-training-analysis.md)):

- In-sample prospector mean precision@5: 0.467
- Best baseline (tie: random, recency_only): 0.393
- Gap: +0.073 (registered success margin is 0.15)
- 5-fold CV prospector: 0.387 (does not beat the best baseline)

**Question.** Is that weak training result due to **(a) fixture and
analysis design** (n=30 small fixtures, 243-point grid overfitting,
decoy activity biased toward the negative class, uninformative
`fix_after_change_lag` because useful fixes are post-T) or **(b) the
feature set itself** (no recoverable pre-T signal on this family)?

All four experiments below use the same official metric as E001,
mean precision@5 over the listed training seeds, k=5, with the same
region-attribution rule. Scores use pre-T history only. The tuner
and any iteration script keep the hard training-seed guard. Results,
including negatives, will be written after the runs in
[`E001-iteration-1-results.md`](E001-iteration-1-results.md) and,
where they are negative or null, indexed under `negative-results/`.

Bootstrap and cross-validation RNGs are independent of fixture
seeds and will be pinned (bootstrap stream `e001-iteration-1-boot`,
B = 10,000).

---

## Experiment 1 — statistical power

**Hypothesis.** The observed +0.073 in-sample gap is small relative
to seed-to-seed variation. With 30 fixtures, a 0.15 gap may not be
detectable, and +0.073 may be consistent with a true gap of 0.

**Method.** On the existing 0.2.1 default fixtures for seeds
101–130, using the already-committed tunables in
`config/e001_tunables.json` for the in-sample prospector, and the
same four baselines:

1. Per-seed precision@5 for prospector and each baseline.
2. Paired differences: prospector minus each baseline, and
   prospector minus the *family* best baseline as identified in the
   training analysis (random and recency_only tied at 0.393; the
   primary paired contrast is prospector minus recency_only, with
   random reported alongside). Also report prospector minus the
   per-seed best of the four baselines (a tougher, secondary
   contrast).
3. Bootstrap (B = 10,000, resample the 30 seeds with replacement)
   percentile 95% confidence intervals for each method’s mean P@5
   and for each paired difference.
4. Sample-size planning: using the observed paired-difference
   standard deviation (prospector minus recency_only), the smallest
   n such that a two-sided paired test at α = 0.05 has 80% power to
   detect a true mean gap of 0.15. Also report n for 80% power to
   have the 95% CI lie entirely above 0.15 when the true gap is
   0.15 (closer to “detect the registered margin”). Simulation from
   the empirical paired differences, rescaled to mean 0.15, is
   allowed if the analytic normal approximation is poor (P@5 is
   coarse: multiples of 0.2).

**What counts as a result.**

- If the 95% CI for (prospector − recency_only) includes 0 and
  excludes 0.15, and the planned n for an 0.15 gap is substantially
  larger than 30: n=30 is underpowered for the registered margin;
  the observed gap is not distinguishable from noise. That supports
  **(a) experiment size / design**, not a claim that the feature set
  is validated or refuted.
- If the CI lies entirely above 0 but entirely below 0.15: a real
  but smaller-than-registered in-sample gain (still training-only,
  still subject to overfitting checks in experiment 2).
- If the CI includes 0.15: n=30 cannot rule out a margin-sized
  effect.
- If planned n is about 30 or less: this training family already
  had enough power; a miss of 0.15 is then more likely a true
  small or zero effect (see experiments 2–4).

---

## Experiment 2 — overfitting / regularisation

**Hypothesis.** The in-sample +0.073 is an artefact of searching
242 non-zero weight vectors (`{-1,0,1}^5`) on 30 seeds. A much
coarser or unfitted rule, evaluated with nested cross-validation,
will not beat the best baseline.

**Method.** Same 0.2.1 default fixtures, seeds 101–130 only.

Three prospector rules, all z-scored within fixture on the five
E001 features:

1. **Equal weights (no fit):** weight +1 on all five features.
2. **Coarse non-negative grid:** weights in `{0, 1}^5`, skip
   all-zero (31 candidates). Chosen by maximizing mean P@5 on the
   inner training seeds.
3. **Original signed grid** (`{-1,0,1}^5`, skip all-zero), for
   comparison, under the same nested protocol (the earlier 5-fold
   CV fit weights in-sample on 24 seeds; this experiment nests).

**Nested CV.** Outer 5-fold (sequential, deterministic, same
assignment as the existing tuner: seed index i is in outer fold
`i % 5`). On each outer training set, pick the rule’s weights by
inner 5-fold mean P@5 (for equal weights there is no inner search).
Score the outer test fold once with the chosen weights. Report the
mean outer-fold P@5 and the mean of the four baselines on the same
outer folds (baselines need no fitting except random, which is
already deterministic).

**What counts as a result.**

- If equal-weight or coarse nested-CV prospector still beats the
  best baseline by a comparable margin: the in-sample gain is not
  only 243-grid overfitting (leans against a pure overfitting
  story).
- If those rules fall to about the best baseline or below (in the
  same band as the existing CV 0.387): the in-sample gain was
  overfitting. Supports **(a) analysis design**. Combined with
  experiment 4, this may also support **(b) weak features**.
- If the coarse grid survives but the signed 243-grid does not: the
  large signed grid was the problem; a simpler rule is more honest
  on this family.

---

## Experiment 3 — generator sensitivity

**Hypothesis A (coupling).** The default generator gives extra
file-level activity to all decoys plus a smaller set of non-decoys,
and slightly thinner pre-T tests on decoys (p=0.20 vs 0.35). That
pushes churn (and possibly coverage) inverse to the useful-fix
label. A variant that assigns the same activity budget and the
same pre-T test probability independently of label class will move
churn AUROC toward 0.5 and churn-only precision@5 toward the
prevalence baseline (~0.4). Inject commits on positives remain
(they are the planted defect, not the decoy-activity process); a
small *positive* churn association after neutralisation would be
consistent with that and will be reported, not treated as a bug.

**Hypothesis B (scale).** The default fixtures are small (10
regions, 12 baseline history commits, 4 positives). Larger fixtures
should lower seed-level noise and may make co-change more
informative. `fix_after_change_lag` is expected to remain near-zero
and uninformative, because useful fixes stay post-T by protocol;
larger size alone is not a fix for that feature.

**Method.** New generator *variants*, clearly labelled, with the
**default path unchanged** (generator 0.2.1, default config, bit-
identical fixtures and `config_hash` when no variant is requested).
Variants are recorded as `generator_variant` in the manifest, not
by silently changing DR-002 or the default version used for E001.

- **`0.3.0-neutral-activity`:** same default sizes (10 regions, 4
  positives, 4 decoys, 12 baseline commits). Activity-target count
  stays `decoy_count + min(len(non_decoys), max(1, decoy_count // 2))`
  but targets are sampled from *all* declared regions without
  preferring decoys. Pre-T existence-test probability is 0.30 for
  every region (the mid-point of 0.20 and 0.35).
- **`0.3.0-large-fixture`:** `region_count=30`, `injection_count=12`,
  `decoy_count=12`, `history_length=40`, default (decoy-biased)
  activity policy. Prevalence remains 0.4, so random expected P@5
  remains 0.4. k stays 5.

For each variant, generate seeds 101–130 only, then: leakage
detector (training family), circular control on a few seeds,
in-sample signed-grid prospector *and* nested-CV / equal-weight
P@5 as in experiment 2, and the four baselines. Do not write the
committed `config/e001_tunables.json` from a variant run (that file
stays the 0.2.1 default-family freeze candidate).

**What counts as a result.**

- Neutral variant, churn AUROC ≈ 0.5 and churn-only P@5 ≈ 0.4: the
  previous inverse churn was **(a) generator coupling**. If, after
  that, nested-CV prospector still does not beat the best baseline
  by a meaningful amount: remaining failure leans **(b) features
  have little independent-label signal**, which is what a
  non-circular fixture is *designed* to produce, and is a fact
  about this family, not a free pass to freeze.
- Neutral variant, prospector nested-CV then beats the best
  baseline by about 0.15: coupling was suppressing a real
  composite signal (surprising given independent labels; would
  require a careful residual-coupling check before any freeze).
- Large fixtures: if gaps stay near zero with tighter seed-level
  variance, scale was not the missing ingredient. If a margin-sized
  nested-CV gap appears, small fixtures were under-powered or too
  coarse (still training-only; still not an E001 result).
- If `fix_after_change_lag` remains constant / AUROC 0.5 on both
  variants: confirm it is uninformative by construction; a later
  experiment, not this one, would be needed to give that feature
  a pre-T job.

---

## Experiment 4 — feature ablations and honest-check

**Hypothesis.** On the default 0.2.1 family, no E001 feature
carries useful ranking signal beyond file size and recency, and
dropping any one feature will not change nested-CV P@5 in a way
that exceeds seed-level noise. `fix_after_change_lag` in particular
contributes nothing.

**Method.** Default 0.2.1 fixtures, seeds 101–130.

1. **Leave-one-out:** for each of the five E001 features, drop it
   and run the nested-CV signed grid on the remaining four (and
   also evaluate equal weights on the remaining four). Compare
   outer-fold mean P@5 to the five-feature nested-CV number from
   experiment 2.
2. **Honest-check against size and recency.** For each E001
   feature, and for file_size and recency themselves: family-level
   AUROC and directed AUROC vs the useful-fix label (training
   regions pooled, same leakage-style AUROC as the detector, which
   is *not* the official P@5). Then residualise each E001 feature
   on file_size and recency with an ordinary within-family least-
   squares fit (feature ~ a + b1 file_size + b2 recency) and
   report AUROC of the residual. A feature “carries signal beyond
   size/recency” if the residual directed AUROC is at least 0.60
   (a modest bar, well below the 0.85 leakage flag, pre-stated so
   we cannot walk it around after seeing the numbers). Also report
   mean per-fixture P@5 of each single feature as a ranker (signed
   in the direction of its family AUROC, ties broken by region_id).

**What counts as a result.**

- Residual directed AUROC < 0.60 for every E001 feature, and LOO
  nested-CV flat: the feature set has no usable signal beyond size
  and recency on this family. That is **(b) on this fixture
  design**, and is consistent with labels being assigned
  independently of features. It does **not** license scoring eval
  seeds, and it does not by itself say the features would fail on
  a family where a recoverable maintenance footprint was planted.
- One or more features clear the 0.60 residual bar and LOO of that
  feature clearly drops nested-CV P@5: there is a residual
  association (still possibly a generator artefact; inspect which
  feature and why before any freeze).
- `fix_after_change_lag` residual AUROC ≈ 0.50 and LOO-neutral:
  confirm it is dead weight here.

---

## Diagnosis rule (written before the runs)

After all four experiments, the results file will pick one of:

1. **Mostly (a) fixture / analysis design:** power too low, or
   coupling / small fixtures shown to be the main distortion, or
   the in-sample gain vanishes under regularisation, while a
   sensitivity variant *does* produce a stable training gap.
2. **Mostly (b) feature set on this family:** even after
   neutralisation, larger fixtures, and regularisation, nothing
   beats the best baseline, and no feature clears the residual
   bar. The honest reading is that an independent-label fixture
   plus these pre-T features cannot deliver the registered 0.15
   margin in expectation.
3. **Mixed,** with the evidence named.

A recommendation on whether the setup is ready to freeze
(`e001-frozen` and then score seeds 1–10) will be given only after
that diagnosis. The default stance, pre-stated: **do not freeze**
if nested-CV prospector on the default family does not beat the
best baseline, or if the only apparent gain is in-sample or
coupling-driven. If a protocol change (margin, k, fixture story)
seems warranted, recommend a **new** decision record; do not edit
DR-002.

## Out of scope

- Scoring or loading labels for seeds 1–10.
- Creating tag `e001-frozen`.
- Changing `config/e001_tunables.json` as the official tunables
  (variant weights may be stored under `experiments/` only).
- History rewrite, or any commit containing personal paths,
  hostnames, tokens, or machine-local logs.
- Merging this branch to `main`.
