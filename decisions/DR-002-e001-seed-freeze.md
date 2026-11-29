# DR-002: E001 training / evaluation seed freeze

- **Date:** 2026-11-29
- **Status:** Accepted
- **Related:** [DR-001](DR-001-charter-and-protocol.md), [E001](../experiments/E001-historical-replay.md), [E001 fixture generator brief](../experiments/E001-fixture-generator-brief.md)

## Context

Kevin approved keeping E001's provisional pre-registered values: primary metric precision@5, falsification margin 0.15 absolute, and ten evaluation seeds (1–10). Those values must stay fixed. The instrument still needs a place to iterate on feature weights, region granularity, and margin *sensitivity* (how close training-seed results sit to 0.15) without looking at evaluation residuals. A vague “don't peek” rule is not enough; eval seeds that have been scored, even once, cannot be treated as unseen.

## Decision

- **Evaluation seeds 1–10 are frozen** and are never used for tuning, threshold choice, region-granularity choice, feature engineering, or informal peeking. They are scored once, after the freeze below, for the pre-registered test only.
- **Training seeds 101–130** are the only seeds used to iterate on feature weights, region granularity, and margin sensitivity. Time-based cuts and label rules still apply inside each training seed (features and fitting use only pre-`T` history of that seed).
- **All tunables must be frozen and committed**, and the commit tagged `e001-frozen`, **before any evaluation seed is scored**. The tag pins at least: generator version, fixture config, feature definitions and weights, region-granularity rule, thresholds, and the already-registered k, margin, and eval seed list.
- **Rationale.** Iteration is allowed on training seeds only, including adjusting from the provisional weights and granularity toward something that works there. There is no retuning after evaluation residuals are seen. The pre-registered eval criterion (precision@5, margin 0.15, seeds 1–10) does not move if training-seed sensitivity looks better at another margin or `k`.

## Alternatives

1. **Tune on seeds 1–10 with a care rule.** Rejected. Once residuals are seen, retuning is no longer a confirmatory test.
2. **No training seeds; freeze tunables from first principles only.** Rejected as too rigid for a first instrument, and unnecessary if a disjoint seed range exists.
3. **Cross-validate across all seeds, including 1–10.** Rejected for E001. The eval set was already pre-registered as seeds 1–10; mixing them into tuning would un-freeze that set.
4. **Allow the 0.15 margin or `k=5` to change if training-seed sensitivity suggests a better cut.** Rejected. Sensitivity analysis stays on seeds 101–130 and is reported as such; the eval criterion stays as approved.

## Consequences

- Generating fixtures for seeds 1–10 (to test the generator) is allowed; scoring them, inspecting their labels against features, or using them to choose tunables is not, until after `e001-frozen`.
- If an evaluation seed is scored or otherwise peeked at before the tag, that run is invalid. Do not use the residuals. File a short note under `negative-results/` and wait for a new decision record before any re-eval plan.
- After `e001-frozen`, a change to tunables is a new experiment or a new decision record, not a revision of E001.
- Training-seed results may be reported as development evidence; they are not a substitute for the pre-registered test.
