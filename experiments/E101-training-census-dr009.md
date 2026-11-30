# E101 training census under DR-007 + DR-008 + DR-009

- **Date:** 2026-11-30
- **Timezone:** America/Vancouver (UTC-7)
- **Status:** Training only, under
  [DR-007](../decisions/DR-007-e101-floor-fallback-cap.md),
  [DR-008](../decisions/DR-008-proposed-verification-tightening.md), and
  accepted [DR-009](../decisions/DR-009-e101-existed-at-t-and-tightening.md).
  No prospector composite was scored or tuned. Evaluation
  repositories were not cloned, counted, or inspected. No freeze
  tag was created.
- **Acceptance commit (docs first, before this rerun):**
  `c879ce54a51c19ae016b16423d49719f5eb89249`
- **Consolidated reviewer-facing rules:** [E101-path-a-rules.md](E101-path-a-rules.md)
- **Machine-readable counts:** [`data/e101-training-census-dr009.json`](../data/e101-training-census-dr009.json)
- **Linked issue / PR title and label cache:** [`data/e101-linked-issues-training-dr009.json`](../data/e101-linked-issues-training-dr009.json)
  (40 references fetched read-only from the GitHub API for post-T
  training candidates; 0 unavailable)
- **Prior official training rerun (DR-007 + DR-008):** [E101-training-census-dr008.md](E101-training-census-dr008.md)
- **Script:** [`scripts/e101_training_census.py`](../scripts/e101_training_census.py); tests in `tests/test_e101_dr009.py`
- **Verification sheet:** [`e101-verification-sample-training-3.md`](e101-verification-sample-training-3.md).
  This agent did not review the sample and did not dispatch a reviewer.

The training clones are the same checkouts used for the DR-008
rerun (same T snapshots and commit counts per repository), so the
before/after comparison below changes only the rules.

## Per-repo candidates and attribution

"Before" is the DR-008 census. "After" is this DR-009 rerun.

| Repo | Path A (before → after) | Attributed (before → after) | Unattributable (after) | Primary-check failures (after) | Floor of 10? (before → after) |
| --- | ---: | ---: | ---: | ---: | --- |
| pydata/bottleneck | 5 → 5 | 0 → 0 | 5 | 0 | No → No |
| pydata/numexpr | 6 → 5 | 2 → 0 | 5 | 1 | No → No |
| asdf-format/asdf | 17 → 17 | 15 → **8** | 9 | 7 | Yes → **No** |
| pyparsing/pyparsing | 25 → 24 | 16 → **12** | 12 | 4 | Yes → **Yes** |
| shapely/shapely | 14 → 14 | 9 → 8 | 6 | 1 | No → No |
| GeospatialPython/pyshp | 8 → 5 | 4 → 0 | 5 | 2 | No → No |
| dateutil/dateutil | 11 → 6 | 3 → 2 | 4 | 0 | No → No |
| pyproj4/pyproj | 8 → 5 | 0 → 0 | 5 | 0 | No → No |
| **Total** | **94 → 81** | **49 → 30** | **51** | **15** | **2 of 8 → 1 of 8** |

Every attributed commit has exactly one credited (primary)
region, and every one of the 30 is span-backed. No fallback
credit survives: the unique-leaf form is withdrawn, and no
exact-qualname fallback region passed the blame check.

### Why Path A fell from 94 to 81

All 13 dropped commits were Path A under DR-008. None were added.

| Cause (DR-009 section) | Commits | Repos |
| --- | ---: | --- |
| Anchored fix message (5): no fix word in the effective subject and no closing keyword with `#N` | 10 | pyparsing 1, pyshp 2, dateutil 5, pyproj 2 |
| Anchored fix message **and** broadened security (5, 6) | 1 | numexpr 1 (sanitiser / sandbox hardening) |
| Rename-aware new-test check (4) | 2 | pyshp 1 (renamed test function), pyproj 1 (spelling fix in test names) |

No post-T candidate was excluded by a linked issue or PR title or
label alone. The broadened message pattern also excludes three
pyshp commits (`SECURITY.md`, a `uv.lock` note naming a CVE, a
"Security:" pre-commit change) that were not Path A anyway.

The anchored message rule also drops real fixes. Examples: a
dateutil commit titled "Reject non-digit characters in isoparse
and tzical numeric fields" (a data-correctness fix whose message
names a GitHub issue without a closing keyword), and a pyproj
commit titled "BUG: Preserve transformer options …" (numpy-style
`BUG:` prefix, which is not in the DR-009 word set). This is an
under-count by design; the word set was fixed before this rerun
and is not being widened after seeing it.

### Primary-region check failures (DR-009 sections 1 and 3)

| Failure | numexpr | asdf | pyparsing | shapely | pyshp | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| every modified line in the primary function blames to a post-T commit | 0 | 4 | 3 | 0 | 1 | 8 |
| pure insertion (no deleted or modified line in the primary function) | 1 | 3 | 1 | 0 | 0 | 5 |
| no identically named function in the parent tree | 0 | 0 | 0 | 0 | 1 | 1 |
| primary function's change is typing / docstring only | 0 | 0 | 0 | 1 | 0 | 1 |

Pure insertions are 5 of the 15 failures (one third). That is the
known bias recorded in DR-009: missing-guard fixes are not
credited.

### Other unattributable reasons (after)

| Reason | bottleneck | numexpr | asdf | pyparsing | shapely | pyshp | dateutil | pyproj |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| no-non-test-python-source-hunks | 2 | 2 | 1 | 5 | 1 | 2 | 2 | 3 |
| c-extension-or-native-hunks-only | 3 | 2 | 0 | 0 | 4 | 0 | 0 | 1 |
| line-map-failed | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 |
| mapped-but-outside-function-span | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 1 |
| changed-lines-introduced-after-T | 0 | 0 | 1 | 0 | 0 | 0 | 2 | 0 |

### API / compatibility sub-category (reported, not excluded)

The deterministic `api_compat` message tag marks **2 of 30**
attributed items (asdf 1, shapely 1). The tag is a weak proxy:
at least two attributed pyparsing operator-contract / PEP 8
synonym fixes are not tagged. It is reported for later
sensitivity analysis and is not used to exclude anything.

## Baseline P@20 before vs after

Training-only, pre-registered baselines, no prospector composite,
k = 20. Features remain pre-T only. Pre-T Path A commits that feed
the last-modified-by-bugfix baseline also fell (for example asdf
100 → 80, shapely 98 → 86), because the anchored message rule and
rename-aware test check apply to pre-T history too.

| Repo | random | churn | file-size | recency | last-modified-by-bugfix |
| --- | --- | --- | --- | --- | --- |
| bottleneck | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 |
| numexpr | 0.05 → 0.00 | 0.05 → 0.00 | 0.05 → 0.00 | 0.05 → 0.00 | 0.05 → 0.00 |
| asdf | 0.00 → 0.00 | 0.10 → 0.05 | 0.05 → 0.00 | 0.05 → 0.00 | 0.10 → 0.05 |
| pyparsing | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.10 → 0.10 | 0.00 → 0.00 |
| shapely | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 |
| pyshp | 0.00 → 0.00 | 0.05 → 0.00 | 0.00 → 0.00 | 0.05 → 0.00 | 0.00 → 0.00 |
| dateutil | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 |
| pyproj | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 |

Macro-mean P@20 over training repos that meet the floor of 10
(rehearsal of the official rule, not an official result):

- DR-008 (asdf, pyparsing): random 0.000, churn 0.050,
  file-size 0.025, recency 0.075, last-modified-by-bugfix 0.050.
- DR-009 (pyparsing only): random 0.00, churn 0.00,
  file-size 0.00, recency 0.10, last-modified-by-bugfix 0.00.
  One repository is not a mean; under the official rule this
  would be **inconclusive**.

Most cells are now 0.00 or 0.05, that is zero or one positive in
a top-20 list. At this density, P@20 cannot separate a prospector
from baselines by the 0.10 margin except by one or two hits.

## Floor and feasibility

**Training repositories meeting the floor of 10 fell from 2 of 8
to 1 of 8.** Pyparsing (12) still clears it. Asdf fell from 15 to
8. Shapely is at 8. No rule was loosened.

The official rule needs at least 3 of 4 evaluation repositories
to meet the floor, or E101 is inconclusive. With 1 of 8 training
repositories clearing it, and 30 attributed items across all 8
(median 1 per repository), an inconclusive E101 result is now the
most likely outcome under the current rules. This is a training
reading only; evaluation repositories were not inspected. Floor
feasibility has, in practice, collapsed. That is a decision for
Kevin (for example: accept likely-inconclusive, a longer post-T
window, more repositories under a new pre-registered split, or a
different outcome definition), not something this rerun changes.

## Diagnostic: effect on the second rehearsal's items (not an agreement measurement)

Of the 20 items on the second rehearsal sheet: of the 8 the
reviewer rejected, 6 are no longer official positives: 3 fail
the primary-region blame check (2 with every edited line
blaming post-T, 1 pure insertion), 1 fails the fix-message and
security rules, 1 fails the rename-aware test check, and 1 (the
different-class same-leaf match) is unattributable now that
unique-leaf fallback is withdrawn. The 2 rejected items that are still attributed are
the two residuals DR-009 names: a behaviour-neutral "internal"
fix, and a fix whose defect was introduced post-T by deleting a
pre-T safeguard elsewhere while the edited line is pre-T. Of the
12 the reviewer confirmed, 10 remain; 2 are lost (one to the
anchored message rule, one as a pure insertion). Restricted to
items still labelled positive, that would be 10/12. This is
**in-sample**: DR-009 was written after seeing those items, so
it is optimistic and is not evidence that a fresh review will
clear 90%.

## Fresh verification sample

[`e101-verification-sample-training-3.md`](e101-verification-sample-training-3.md):

- Seed: `e101-verification-rehearsal-3|2024-01-01T00:00:00Z`.
- All 40 commits from the first two sheets are excluded; no
  overlap.
- **Only 10 attributed training commits remained eligible, so
  all 10 were taken** (target 20). By repository: pyparsing 6,
  asdf 3, shapely 1. Dateutil's two attributed items were both
  on earlier sheets.
- With 10 items, the 90% threshold allows at most one
  disagreement, and the estimate is very noisy.
- The sheet contains no scores, ranks, review history, or
  sub-category tags, and it tells the reviewer to read only the
  sheet and `E101-path-a-rules.md`.

## Remaining unresolved risks

1. The blame rule identifies the last change to an edited line,
   not where the defect came from. At least one sampled item's
   own subject says the bug was introduced in a post-T release,
   yet its edited lines blame to pre-T code. That is the
   recorded residual, and it is still present.
2. Pure-insertion fixes are not credited (known bias, about one
   third of primary-check failures here).
3. The anchored message rule drops real fixes titled without a
   fix word (`BUG:` prefixes, descriptive subjects).
4. Behaviour-neutral "internal" fixes are not detected.
5. The sample is half the planned size, and there are only 30
   positives across eight training repositories.

## What this file does not do

It does not score a prospector composite, retune anything, touch
evaluation repositories, edit earlier verification sheets, create
a freeze tag, or loosen DR-009 after seeing these counts.
