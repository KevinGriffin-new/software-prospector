# Software Prospector Charter

**Owner:** Kevin Griffin
**Status:** Adopted 2026-11-29 (see [DR-001](decisions/DR-001-charter-and-protocol.md))

## Goal

Build and evaluate an inexpensive instrument that finds promising locations for useful software maintenance. The instrument uses repository history, change patterns, deferred verification, and testable contracts. It nominates where to look; it does not replace verification.

## Success metric

**Independently verified useful work per unit of effort.**

This is not maximum bug claims, not raw defect counts, and not leaderboard score. Credit is given only when a nominated location yields independently verified useful maintenance (for example a failing test or contract that a later, justified fix satisfies). Effort includes scoring, review, and verification time. An instrument that flags many unverified issues, or that spends more effort than it saves, has failed the metric even if it produces a long list of claims.

## Scope

In scope: non-security, non-safety-critical **numerical and data correctness** — wrong values, broken invariants, silent data corruption, off-by-boundary calculations, and similar maintainable defects in ordinary software.

Out of scope: security vulnerabilities, safety-critical or life-critical systems, and any claim that would require a security or safety review process. Those domains have different costs of being wrong and are not this prototype's job.

## Binding rules

1. **A score does not make a claim.** A high score only nominates a location for inspection. A defect claim requires an independent verification artifact, such as a failing test or a violated contract. Never report a defect from a score alone.

2. **Retain negative results.** Failed experiments, beaten-by-baseline runs, and refuted hypotheses are first-class records under `negative-results/`. They are not deleted, relabeled, or omitted from summaries.

3. **Strict train / eval separation.** Historical training data and evaluation data are separated by a time-based split. No leakage: scores, thresholds, weights, and any fitting use only pre-cut data. The evaluation set is frozen before scoring. Features must not be computed from post-cut history.

4. **Synthetic fixtures first.** The first experiments use generated repository histories with known injected maintenance-worthy regions and known decoys. Real repositories come only after the protocol and the instrument have been exercised on fixtures.

5. **Coordinate, do not contaminate.** Local coding agents may implement the instrument, fixtures, and harnesses. They must not change pre-registered metrics, falsification criteria, frozen eval sets, or other protocol rules without a new decision record.

## Protocol stance

Work proceeds as a sequence of small, pre-registered, falsifiable experiments (starting with [E001](experiments/E001-historical-replay.md)). Assumptions that the design depends on are listed in [assumptions.md](assumptions.md) and are expected to be challenged, not merely listed.
