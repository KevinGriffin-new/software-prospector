# Negative results

Failed, null, and negative experiments are retained here. They are not deleted, softened, or left out of summaries. The charter's success metric is independently verified useful work per unit of effort, not a clean win record.

## What belongs here

- An experiment that missed its pre-registered falsification criterion (for example E001 if the prospector does not beat the best baseline by the stated margin).
- A clearly negative secondary finding that would change what we try next (a feature that adds cost and no yield, a fixture bug that invalidated a run, a leaked split that forced a redo).
- Abandoned design branches, with a pointer to the decision record that superseded them.

A rerun with a changed metric, seed list, or cut is a new experiment or a new decision record. It does not replace the original negative file.

## How to file

Add `E0NN-short-name.md` (or `DR-NNN-note.md`) with: date, experiment or decision ID, pre-registered criterion, observed result, pass/fail, and a short note on what is *not* licensed by the miss (no silent protocol edits; no claim that a secondary metric “almost” saved the run).

## Index

| ID | Result | Date |
| --- | --- | --- |
| [E001-iteration-1](E001-iteration-1.md) | Training-only: in-sample P@5 gain overfits; nested CV and generator variants do not beat the best baseline by (or usually at all near) the registered 0.15 margin. Not a freeze. | 2026-11-29 |
| [E002-planted-footprint](E002-planted-footprint.md) | Training-only null: oracle recovers a planted lag stamp (AUROC 1.0 at strength 1), but nested-CV prospector never clears a 0.15 gap vs the best baseline. Not a freeze. | 2026-11-29 |
| [E001-eval](E001-eval.md) | Official eval, seeds 1–10, region-lag composite (DR-004): primary unplanted 0.2.1 miss (prospector 0.380 vs recency 0.460, gap −0.080). Secondary planted 0.70 partial recovery (gap +0.100), does not decide E001. | 2026-11-29 |
