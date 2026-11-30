# E001 official evaluation (DR-004)

- **Date:** 2026-11-29
- **Experiment:** E001 historical replay, official evaluation on
  seeds 1–10 after tag `e001-frozen`, region-lag composite
- **Plan:** [`../decisions/DR-004-e001-freeze-region-lag.md`](../decisions/DR-004-e001-freeze-region-lag.md)
- **Full results:** [`../experiments/E001-eval-results.md`](../experiments/E001-eval-results.md)
- **Pre-registered primary criterion:** prospector mean
  precision@5 beats the best baseline by at least 0.15 absolute
  on default 0.2.1 (unplanted) fixtures, seeds 1–10.
- **Observed (primary):** prospector 0.380, best baseline
  recency_only 0.460, gap **−0.080**. Does not clear 0.15.
  Paired bootstrap 95% CI for the gap (B = 10,000):
  [−0.240, 0.060]. Training on 101–130 had predicted a null.
- **Observed (secondary, does not decide E001):** planted
  `0.5.0-delayed-verification-noline` strength 0.70, same seeds
  and tunables: prospector 0.560, best baseline churn_only 0.460,
  gap **+0.100**. Partial recovery, short of 0.15.
- **Pass/fail:** Primary **fail** (recorded negative) per DR-004.
- **What this does not license:** rescoring seeds 1–10; editing
  DR-002, DR-004, or the frozen tunables; changing k or the 0.15
  margin; treating the secondary partial recovery as an E001
  pass; claiming that real repositories contain this footprint
  or that a fielded prospector would beat a baseline by 0.15.
