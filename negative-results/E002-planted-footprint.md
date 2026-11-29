# E002-planted-footprint (training only)

- **Date:** 2026-11-29
- **Experiment:** E002 planted delayed-verification footprint,
  training seeds 101–130
- **Plan:** [`../experiments/E002-planted-footprint.md`](../experiments/E002-planted-footprint.md)
- **Full results:** [`../experiments/E002-results.md`](../experiments/E002-results.md)
- **Pre-registered E001 criterion (unchanged, not evaluated here):**
  prospector mean precision@5 beats the best baseline by 0.15 on
  evaluation seeds 1–10, after a freeze. Those seeds were not scored.
- **Observed (training only):**
  - Negative control (0.2.1 and strength 0) holds: nested-CV
    signed-grid prospector 0.387, no surprise 0.15 win; seed-101
    cut SHA unchanged.
  - Oracle (region-level plant ids) recovers the plant: AUROC 1.000
    and P@5 0.800 at strength 1.00. The pipeline can detect a real
    stamp.
  - Published file-level `fix_after_change_lag` is weaker (AUROC
    0.608 / 0.691 / 0.714; P@5 0.493 / 0.540 / 0.553) because of
    sibling spillover (24% / 58% / 65% of non-positives).
  - Nested-CV signed-grid prospector minus the family best
    baseline: +0.040, −0.027, −0.033 at strengths 0.35, 0.70,
    1.00. **Never clears 0.15.** In-sample gaps also stay at or
    below +0.080. file_size_only becomes the best baseline as the
    plant adds a line to the file. Region `size` AUROC reaches
    0.914 and trips the leakage flag at mid and high dose.
- **Pass/fail:** Null per the pre-registered rule (oracle works;
  the published composite does not deliver a 0.15 nested-CV win at
  any planted strength).
- **What this does not license:** scoring seeds 1–10; creating
  `e001-frozen`; editing DR-002; claiming that real repositories
  contain this footprint; treating in-sample or recency-only
  contrasts as an E002 or E001 success.
