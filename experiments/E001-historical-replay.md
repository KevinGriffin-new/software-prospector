# E001: Historical replay on synthetic fixtures

**Status:** Proposed (first experiment)
**Date:** 2026-11-29
**Related:** [CHARTER.md](../CHARTER.md), [DR-001](../decisions/DR-001-charter-and-protocol.md), [DR-002](../decisions/DR-002-e001-seed-freeze.md), [fixture generator brief](E001-fixture-generator-brief.md)

## Question

Can a cheap, region-level score built from change patterns nominate locations that later receive independently verified useful fixes, better than simple baselines, on a synthetic repository history whose maintenance-worthy regions and decoys are known?

This is the smallest falsifiable test of the prospector idea. No learned model, no real repository, no defect claims from scores.

## Method

Generate a synthetic git history from a frozen fixture generator. The fixture injects a known set of maintenance-worthy regions (numerical or data-correctness issues that are later repaired, or that become visible via a deferred test or contract) and a known set of decoy regions (churny, large, recently touched, or sparsely tested areas that are not actually maintenance-worthy).

At a frozen time cut `T`, compute **region-level scores** using only pre-`T` history, from:

- churn
- co-change
- fix-after-change lag
- test coverage gaps
- contract / assertion density

Attribute post-`T` verified outcomes to regions (see below). Rank regions by the composite prospector score and by each baseline. Do not inspect post-`T` outcomes while choosing weights, thresholds, or region definitions.

## Hypothesis

On held-out synthetic histories, the composite prospector ranks maintenance-worthy regions ahead of decoys more accurately than the best of the pre-registered baselines, by the margin in the falsification criterion.

## Pre-registered metrics

**Primary:** precision@5 — among the five highest-scoring regions, the fraction whose later independently verified useful fixes fall inside the flagged region. Mean over fixture seeds.

**Secondary (reported, not used to rescue a miss):** effort-normalised yield — independently verified useful items per reviewer-minute proxy, with a fixed 5-minute proxy cost per flagged region reviewed (top-5 only). Credit only items backed by a verification artifact (failing test or contract) attributed to that region.

Baselines, each producing its own top-5: **random region**, **churn-only**, **file-size-only**, **recency-only**.

## Falsification criterion

Use **10** frozen evaluation seeds (seeds **1–10**). These values are approved and pre-registered: primary metric precision@5, margin **0.15** absolute, seeds 1–10.

The prospector **fails** unless its mean precision@5 exceeds the **best baseline's** mean precision@5 by **at least 0.15 absolute** (15 percentage points).

If that margin is not met, record E001 as a **negative result** under `negative-results/`. Do not change `k`, the margin, the seed list, or the primary metric after scoring. The secondary metric is reported in either case and cannot override a miss.

## Train / eval split

Two separations apply (see [DR-002](../decisions/DR-002-e001-seed-freeze.md)):

1. **Across seeds.** Seeds **101–130** are the training set for iterating on feature weights, region granularity, and margin sensitivity. Seeds **1–10** are evaluation only and are never used for tuning. All tunables are committed and tagged `e001-frozen` before any evaluation seed is scored. No retuning after eval residuals are seen.
2. **Within each seed.** Time-based split at frozen cut commit `T` (pinned per seed in the fixture manifest). Fitting, thresholds, and all features use only commits **strictly before** `T`. If weights are fitted, use only a pre-`T` fold of a training seed; never post-`T` labels and never seeds 1–10. Evaluation labels are post-`T` verified fixes and deferred verification artifacts only. The eval set (seeds, cut commits, region map, injected labels) is frozen before any prospector scoring run on seeds 1–10.

## Region attribution

Regions are pre-declared spans (function or contiguous line-range units) defined by the fixture at `T`, independent of scores. A post-`T` verified useful fix is attributed to a region if the verification artifact or the repair diff **intersects** that region's span as of `T`. Intersection is a binary hit for precision@5. Decoys are known negatives. A fix that intersects several regions counts as a hit for each intersected region; the fixture must keep such overlap rare and must report it.

## Threats to validity

- **Construct / circularity:** if the generator injects “maintenance-worthy” regions using the same signals the scorer uses, success is uninformative.
- **External validity:** synthetic histories may not resemble real repositories.
- **Granularity:** region size and intersection rules can inflate or deflate precision@k.
- **Proxy effort:** a flat 5-minute cost may not track real review cost.
- **Variance:** n = 10 seeds is small; the pre-registered test still stands.
- **Composite specification:** a poorly weighted composite might lose even if some features are useful.

## Out of scope

Real repositories; security or safety-critical defects; score-only defect claims; learned models and hyperparameter search on eval labels; automated repair; production use; comparing review quality across human reviewers.

## What to file

A short run report (seeds, generator version, cut commits, per-seed precision@5 for prospector and baselines, means, pass/fail on the criterion, secondary yields, overlap notes). On a miss, file it in `negative-results/` and leave the protocol unchanged until a new decision record.
