# E001-iteration-1 (training only)

- **Date:** 2026-11-29
- **Experiment:** E001 iteration 1, training seeds 101–130
- **Plan:** [`../experiments/E001-iteration-1.md`](../experiments/E001-iteration-1.md)
- **Full results:** [`../experiments/E001-iteration-1-results.md`](../experiments/E001-iteration-1-results.md)
- **Pre-registered E001 criterion (unchanged, not evaluated here):**
  prospector mean precision@5 beats the best baseline by 0.15 on
  evaluation seeds 1–10, after a freeze. Those seeds were not scored.
- **Observed (training only):**
  - Default 0.2.1 family, in-sample prospector 0.467 vs best baseline
    0.393 (gap +0.073). Nested-CV prospector 0.387 (does not beat
    the baseline). Primary paired 95% CI versus recency_only is
    [0.000, 0.140] and excludes 0.15. n = 30 is enough to detect a
    true 0.15 gap vs zero; the miss is not an n problem.
  - Equal-weight and coarse-grid nested CV fall to 0.360 and 0.347.
  - Neutral-activity variant: churn-only rises from 0.367 to 0.400
    (coupling confirmed and removed); nested-CV signed prospector
    0.440 still does not beat that family’s best baseline (random
    0.447).
  - Large-fixture variant: nested-CV signed prospector 0.473 vs
    random 0.500 (in-sample 0.540, gap +0.040 vs that random).
    `fix_after_change_lag` remains uninformative (AUROC 0.500).
  - No E001 feature cleared the pre-stated residual directed-AUROC
    bar of 0.60 after controlling for file size and recency.
- **Pass/fail:** Negative / null on the training diagnosis question
  for a freeze. The in-sample gain overfits; after regularisation
  and after two generator-sensitivity variants, the prospector does
  not beat the best baseline by the registered margin, and usually
  does not beat it at all.
- **What this does not license:** scoring seeds 1–10; creating
  `e001-frozen`; editing DR-002; claiming that these features cannot
  work on a different family with a planted, recoverable
  maintenance footprint; treating the in-sample 0.467 as an E001
  result.
