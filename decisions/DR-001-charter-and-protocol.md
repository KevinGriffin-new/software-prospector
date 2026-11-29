# DR-001: Charter and evaluation protocol

- **Date:** 2026-11-29
- **Status:** Accepted
- **Related:** [CHARTER.md](../CHARTER.md), [E001](../experiments/E001-historical-replay.md), [DR-002](DR-002-e001-seed-freeze.md), [assumptions.md](../assumptions.md)

## Context

Software Prospector is a new experimental prototype. It needs a written goal, a success metric that cannot be gamed by inflating unverified bug claims, a tight scope, and evaluation rules that prevent training-on-the-test and post-hoc metric shopping. The first piece of work should be the smallest experiment that could falsify the core idea, not a large instrument built on untested assumptions.

## Decision

Adopt the charter in `CHARTER.md` as binding:

- Goal: an inexpensive instrument that nominates promising locations for useful maintenance from repository history, change patterns, deferred verification, and testable contracts.
- Success metric: independently verified useful work per unit of effort, not maximum bug claims.
- Scope: non-security, non-safety-critical numerical and data correctness.
- Rules: scores nominate only; claims need an independent verification artifact; negative results are retained; time-based train/eval split with no leakage and a frozen eval set; synthetic fixtures first; coding agents may implement but must not silently alter the protocol.

The first experiment is E001 (historical replay on synthetic fixtures). Further protocol changes require a new decision record.

## Alternatives

1. **Start on real repositories.** Rejected. Real history has unknown ground truth, leakage hazards, and no controlled decoys. Fixtures come first so the harness and metrics can be checked against known injections.
2. **Optimize for bug-count or precision of raw flags.** Rejected. That metric rewards over-claiming. Verification cost is part of success.
3. **Allow score-only defect reports, with confidence thresholds.** Rejected. A threshold is still a score. Claims require an independent artifact.
4. **Random or k-fold split of files or commits, rather than a time cut.** Rejected. Those splits leak future fixes into features and do not match deployment (the instrument only sees the past).
5. **A larger first experiment (learned models, real-repo transfer, agent repair).** Rejected. E001 should be the smallest test that can fail.

## Consequences

- Experiment write-ups must pre-register metrics and a falsification criterion, and must file negative results when the criterion is missed.
- Implementation may be delegated, but frozen eval sets, seeds, and criteria are not tunable after scoring.
- Scope exclusions (security, safety-critical) are firm for this prototype.
- External validity of synthetic fixtures remains an open assumption and is called out in E001 and `assumptions.md`.
