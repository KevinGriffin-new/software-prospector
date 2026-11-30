# DR-006: E101 pre-census defaults (amendment to DR-005)

- **Date:** 2026-11-29
- **Status:** Accepted (still design only; E101 is not frozen and has not been scored). Amended in part by [DR-007](DR-007-e101-floor-fallback-cap.md) (floor, fallback attribution, per-commit cap); the body below is the original text and is not silently rewritten.
- **Related:** [DR-005](DR-005-real-repo-replay.md), [E101](../experiments/E101-real-repo-replay.md), [candidates](../experiments/E101-repo-candidates.md), [training smoke](../experiments/E101-smoke-training.md, [DR-007](DR-007-e101-floor-fallback-cap.md)
- **Amends:** DR-005 and the original E101 pre-registration, before any training census or evaluation-repo contact. This record does not silently rewrite DR-005; the earlier text stays as the first pre-registration, and the six items below replace only the named open choices.

## Context

DR-005 and `experiments/E101-real-repo-replay.md` pre-registered E101 as a design-and-setup study. Several choices were left open until freeze, including the Path B bug-label requirement, the pair (k = 20, margin = 0.10), whether to keep `Unidata/cftime` in the hash-based evaluation set, the calendar cut T, treatment of C-extension fallback regions, and who would run independent re-verification.

A training-only smoke test on `dateutil/dateutil` and `pyparsing/pyparsing` then showed that Path B (linked closed issue *with a bug-like label*) yielded zero candidates, while Path A (fix-like message plus a test change) yielded 16 and 39 candidate commits respectively. Many closed, bug-titled issues in that sample had no labels. Kevin approved a set of defaults so a training census and attribution prototype can run without silent protocol drift.

This amendment is recorded **before** that census. It does not inspect evaluation-repository outcomes, does not change the hash split, does not create a freeze tag, and does not authorise scoring any evaluation repository or any prospector composite.

## Decision

The following six defaults are now binding for E101 unless a later decision record revises them, still before freeze and still without evaluation-repo outcome inspection.

1. **Outcome definition: Path A only; Path B's bug-label requirement is dropped.**
   A post-T commit (or the squash commit of a merged pull request) qualifies as a verified useful-maintenance *candidate* when it is classified as a bug fix and it adds or changes a regression test, after the existing exclusion list (security-labelled work, dependency bumps, formatting or refactor-only, docs-only, bot commits). "Classified as a bug fix" remains the Path A message rule in the E101 plan (`fix`, `bug`, `regression`, `closes #N` / `fixes #N`, and similar). A linked closed issue may still be *recorded* as metadata for the verification sample. It is not required, and the absence of a bug-like label does not disqualify a Path A item. The earlier Path B rule — that a linked closed issue must carry a bug-like label — is withdrawn.

2. **k = 20 and margin = 0.10 are confirmed.**
   The primary metric remains macro-mean precision@20. The official pass rule remains: the frozen prospector passes only if its mean P@20 beats the best pre-registered baseline by at least 0.10. These values are no longer listed as open choices. They may still be changed only by a new decision record before freeze, and never after any evaluation repository is scored. E001's margin of 0.15 and k = 5 are unchanged and are not reused here.

3. **Keep `Unidata/cftime` and the hash-based split unchanged.**
   The official twelve and the SHA-256 split in `data/e101-repos.json` stand. Evaluation repositories are still `Unidata/cftime`, `hgrecco/pint`, `mpmath/mpmath`, and `zarr-developers/zarr-python`. Repositories will not be swapped after outcomes are seen. If cftime later falls short of the floor of 15 attributed verified items, it is dropped from the official mean under the existing rule, not replaced.

4. **Cut T remains `2024-01-01T00:00:00Z`** for every included repository.

5. **C-extension fallback regions stay excluded from the primary metric.**
   Unparsed C, C++, or Cython files are not promoted to file-level units in the official function-level precision@20. They may be described in an appendix; that appendix does not decide a pass or fail.

6. **Independent re-verification is by a separate agent, after a training rehearsal.**
   A separate agent — not the agent that implements the census, attribution, or any later scores — re-judges about 20 attributed fixes without seeing prospector or baseline scores. A rehearsal of that review is run first on *training* repositories (a blinded sample sheet, no scores). The official evaluation-repo sample, when the time comes, follows the same blinding rule and is also reviewed by a separate agent. The earlier size formula (min(30, 25%) with a floor of 15) is replaced, for planning, by a target of about 20 attributed items. Agreement thresholds in the E101 plan (Cohen's κ ≥ 0.70, or simple agreement ≥ 90% under the stated treatment of "unsure") still apply unless a later record changes them.

## What is unchanged

DR-005's claims, non-claims, and carried-over protocol rules remain in force: time-based cut, no leakage, retained negatives, scores do not make defect claims, effort-normalised reporting, no evaluation-repo scoring until a freeze, and no quiet retry of E001. The inclusion list, the split rule, the floor of 15 attributed items per evaluation repository, the inconclusive rule when fewer than three evaluation repositories meet that floor, the baseline set, and the exclusion list are unchanged except as item 1 withdraws Path B's label requirement.

## Alternatives

1. **Keep Path B's bug-label requirement.** Rejected. The training smoke showed it was effectively empty, not because fixes were absent, but because labelling is inconsistent. Kevin chose Path A as the official definition.
2. **Revert to E001's k = 5 and margin 0.15.** Rejected. Kevin confirmed the pre-registered E101 pair.
3. **Drop or replace cftime before the census, or otherwise rebuild the include list.** Rejected. The hash split is not to be edited after the fact, and no evaluation outcomes have been (or will be) used to justify a swap.
4. **Move T, or include C-extension fallback regions in the primary metric.** Rejected; Kevin confirmed the original design on both points.
5. **Have the implementing agent also perform official independent review.** Rejected. The reviewer must be a separate agent and must not see scores. A training rehearsal is prepared first; the implementing agent produces the blinded sheet and does not dispatch or carry out the review.

## Consequences

- Training census, attribution, baseline-only tables, and the verification rehearsal must use the Path A definition and the confirmed k, margin, T, split, and C-extension rule.
- The E101 design document keeps its original wording and marks this amendment in a dated section, rather than silently substituting new text.
- This record still does not freeze E101, does not create a tag, and does not authorise evaluation-repository clones, outcome counts, or scores.
