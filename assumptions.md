# Assumptions to challenge

These are load-bearing assumptions, not background beliefs. Each should be tested, tightened, or retired. E001 addresses some of them only on synthetic fixtures.

## Measurement and claims

1. Independently verified useful work per unit of effort can be measured well enough to decide whether the instrument is worth building further, including with a reviewer-minute proxy.
2. A score is a safe nomination signal: using it to rank locations will not slide into treating the score as a defect claim.
3. Deferred verification and testable contracts can be produced at nominated locations at a cost that leaves net positive yield.

## Signals and units

4. Change-pattern features (churn, co-change, fix-after-change lag, coverage gaps, contract/assertion density) predict later *useful* maintenance, not merely activity, size, or recency.
5. A composite of those features can beat the best single-feature baseline by a meaningful margin. (E001 tests this on fixtures.)
6. “Region” (function or span) is a better attribution unit than file, commit, or line, and span-intersection attribution is fair enough not to dominate the result.

## Fixtures and splits

7. Synthetic fixtures with injected maintenance-worthy regions and decoys are not circular: ground truth is not a restatement of the scoring features.
8. Results on those fixtures will transfer, or at least will not systematically flatter the prospector, when the same protocol is later applied to real histories. (E001 is closed as a recorded negative on unplanted fixtures. E101 is the planned real-history challenge of this assumption; this round is design and setup only.)
9. A time-based split with a frozen eval set is sufficient to prevent leakage, including for synthetic generators and for any later real-repo study.
10. Decoy regions are realistic enough that baselines cannot be beaten by trivial discriminators (for example “has a test gap”).

## Process

11. Local coding agents can implement fixtures, scorers, and harnesses without silently altering pre-registered metrics, seeds, or cuts.
12. Ten fixture seeds and precision@5 are enough to falsify or tentatively support the idea, despite variance.

## Highest priority to challenge first

See the research summary: (7) circular fixtures, (4) usefulness vs. activity, and (6) region attribution. If any of these fails, E001 cannot be read as support for the charter goal.
