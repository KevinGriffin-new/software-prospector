# E101 training census under DR-007 + DR-008

- **Date:** 2026-11-29
- **Timezone:** America/Vancouver (UTC-7)
- **Status:** Training only, under
  [DR-007](../decisions/DR-007-e101-floor-fallback-cap.md) and
  accepted [DR-008](../decisions/DR-008-proposed-verification-tightening.md).
  No prospector composite was scored or tuned. Evaluation
  repositories were not cloned, counted, or inspected. No freeze
  tag was created.
- **Acceptance commit (docs first, before this rerun):**
  `fe23bb48025043811f494c5df726a495bface9bd`
- **Protocol:** [E101](E101-real-repo-replay.md)
- **Machine-readable counts:** [`data/e101-training-census-dr008.json`](../data/e101-training-census-dr008.json)
- **Prior official training rerun (DR-007 only):** [E101-training-census-amended.md](E101-training-census-amended.md)
- **Script:** [`scripts/e101_training_census.py`](../scripts/e101_training_census.py)
- **Superseded as the official training rerun by:** [E101-training-census-dr009.md](E101-training-census-dr009.md) (DR-009, 2026-11-30); this file is kept unchanged otherwise.
- **Verification rehearsal sheet:** [`e101-verification-sample-training-2.md`](e101-verification-sample-training-2.md)
  (fresh sample; the first sheet was not edited and was not
  reused). This agent did not review the sample and did not
  dispatch a reviewer.

Cut T, k = 20, margin 0.10, the hash split, the floor of 10, and
the cap value of 8 are unchanged. Official Path A and attribution
now also require a new test or assertion, exclude typo / typing /
refactor-only and message-keyword-only fixes, require a change to
code that existed at T, exclude ReDoS / catastrophic
backtracking, treat post-T membership by author date, and credit
only the primary region.

The script still refuses the evaluation names (`Unidata/cftime`,
`hgrecco/pint`, `mpmath/mpmath`, `zarr-developers/zarr-python`).

## Unique-leaf precision check

The DR-007 unique-leaf gate still applies. After DR-008 rule 3
(parent-function existence), the training unique-leaf population
is **1** (the pyproj `CustomConstructorCRS.to_2d` → `CRS.to_2d`
pair dropped because `to_2d` was introduced on the subclass in
that commit). The remaining pair is pyshp `4ef2de36fd94`,
`ShpReader.iterShapes` → `Reader.iterShapes`, previously judged
correct and still satisfying C3 (the function existed in the
parent tree). Precision is **1/1 = 1.00**, which is ≥ 0.80, so
unique-leaf credits count toward official totals. The sample is
tiny.

## Per-repo candidates and attribution

"Before" is the DR-007 amended census. "After" is this DR-008
rerun. Path A candidate counts fall because the outcome
definition tightened, not because T or the split changed.

| Repo | Test-changing (pre → post) | Path A (pre → post) | Attributed (pre → post) | Fallback-only | Unique-leaf | Unattributable (pre → post) | Floor of 10? (pre → post) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| pydata/bottleneck | 14 → 14 | 5 → 5 | 0 → 0 | 0 | 0 | 5 → 5 | No → No |
| pydata/numexpr | 49 → 49 | 16 → 6 | 4 → 2 | 0 | 0 | 12 → 4 | No → No |
| asdf-format/asdf | 277 → 258 | 41 → 17 | 24 → 15 | 5 | 0 | 17 → 2 | Yes → **Yes** |
| pyparsing/pyparsing | 146 → 146 | 39 → 25 | 23 → 16 | 1 | 0 | 16 → 9 | Yes → **Yes** |
| shapely/shapely | 119 → 119 | 20 → 14 | 11 → 9 | 0 | 0 | 9 → 5 | Yes → **No** |
| GeospatialPython/pyshp | 115 → 115 | 12 → 8 | 6 → 4 | 3 | 1 | 6 → 4 | No → No |
| dateutil/dateutil | 62 → 50 | 16 → 11 | 5 → 3 | 0 | 0 | 11 → 8 | No → No |
| pyproj4/pyproj | 38 → 38 | 14 → 8 | 3 → 0 | 0 | 0 | 11 → 8 | No → No |
| **Total** |  | **163 → 94** | **76 → 49** | **9** | **1** | **87 → 45** | **3 of 8 → 2 of 8** |

Every official attributed commit has exactly one credited
(primary) region. Asdf test-changing and dateutil test-changing
fell because post-T membership now uses author date (commits
authored before T and merged after T leave the official post-T
set).

### Official post-T Path A exclusions added or applied by DR-008

Counts below are of otherwise-fix-like, post-T (author date)
commits excluded before attribution. Docs-only, format, and
dependency exclusions were already in force.

| Reason | bottleneck | numexpr | asdf | pyparsing | shapely | pyshp | dateutil | pyproj |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| no-new-test-or-assertion | 0 | 9 | 18 | 8 | 4 | 3 | 2 | 4 |
| typing-or-comment-only | 0 | 1 | 0 | 2 | 1 | 0 | 0 | 1 |
| typing-or-typo-message | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| rename-only-refactor | 0 | 0 | 0 | 3 | 1 | 0 | 0 | 0 |
| message-keyword-only | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| redos-or-catastrophic-backtracking | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |

### Unattributable reasons after tightening

| Reason | bottleneck | numexpr | asdf | pyparsing | shapely | pyshp | dateutil | pyproj |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| no-non-test-python-source-hunks | 2 | 2 | 1 | 6 | 1 | 3 | 4 | 5 |
| c-extension-or-native-hunks-only | 3 | 2 | 0 | 0 | 4 | 0 | 0 | 2 |
| line-map-failed | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| mapped-but-outside-function-span | 0 | 0 | 0 | 2 | 0 | 1 | 0 | 1 |
| changed-lines-introduced-after-T | 0 | 0 | 1 | 0 | 0 | 0 | 4 | 0 |

## Baseline P@20 before vs after

Training-only, pre-registered baselines, no prospector
composite, k = 20. Features remain pre-T only. Official
positives are now at most one primary region per attributed
commit.

| Repo | random | churn | file-size | recency | last-modified-by-bugfix |
| --- | --- | --- | --- | --- | --- |
| bottleneck | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 |
| numexpr | 0.05 → 0.05 | 0.15 → 0.05 | 0.25 → 0.05 | 0.30 → 0.05 | 0.10 → 0.05 |
| asdf | 0.05 → 0.00 | 0.30 → 0.10 | 0.10 → 0.05 | 0.20 → 0.05 | 0.20 → 0.10 |
| pyparsing | 0.00 → 0.00 | 0.05 → 0.00 | 0.00 → 0.00 | 0.20 → 0.10 | 0.00 → 0.00 |
| shapely | 0.05 → 0.00 | 0.05 → 0.00 | 0.05 → 0.00 | 0.05 → 0.00 | 0.00 → 0.00 |
| pyshp | 0.05 → 0.00 | 0.15 → 0.05 | 0.05 → 0.00 | 0.15 → 0.05 | 0.05 → 0.00 |
| dateutil | 0.05 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 |
| pyproj | 0.00 → 0.00 | 0.05 → 0.00 | 0.00 → 0.00 | 0.05 → 0.00 | 0.00 → 0.00 |

Macro-mean P@20 among the training repos that meet the floor of
10 (rehearsal of the official rule, not an official result):

- DR-007, floor 10 (asdf, pyparsing, shapely): random 0.033,
  churn 0.133, file-size 0.050, recency 0.150,
  last-modified-by-bugfix 0.067.
- DR-008, floor 10 (asdf, pyparsing only): random 0.000,
  churn 0.050, file-size 0.025, recency 0.075,
  last-modified-by-bugfix 0.050.

## Floor and feasibility

**The number of training repositories that meet the floor of 10
dropped from 3 of 8 to 2 of 8.** Asdf (15) and pyparsing (16)
still clear it. Shapely fell from 11 to 9 and now misses. No
rule was loosened to keep shapely above the line.

Official evaluation still requires at least 3 of 4 evaluation
repositories to meet the floor of 10, or the study is
inconclusive, not a pass. With only 2 of 8 training repos
clearing the tightened floor, that inconclusive risk is
**higher** than it was under DR-007 alone. This is a
training-only reading; evaluation repositories were not
inspected.

## Fresh verification sample

A new blinded 20-item rehearsal is in
[`e101-verification-sample-training-2.md`](e101-verification-sample-training-2.md).

- Seed: `e101-verification-rehearsal-2|2024-01-01T00:00:00Z`
- Every commit from the first 20-item sheet is excluded. There
  is no overlap.
- 39 attributed training commits remained after that exclusion;
  20 were drawn. The sample is a full 20-item sheet.
- No prospector or baseline scores or ranks are in the sheet.
- This agent did not review the items and did not dispatch a
  reviewer.

## Remaining unresolved risks

1. Training agreement on the first sample was 65%. This rerun
   tightens the labels; it does not claim that a second review
   will clear 90%.
2. Rule 3 does not detect a post-T defect introduced inside a
   function that already existed at T (the recorded residual).
3. Unique-leaf precision is 1.00 on a single remaining pair.
4. C-extension and test-only Path A commits still leave
   bottleneck at 0 and pyproj at 0 attributed items.
5. 8/20 of one tangled commit can no longer fill a P@20 list
   (primary-region credit), but a primary region can still be a
   weak choice if intersection size is a poor proxy for the
   true defect location.

## What this file does not do

It does not score a prospector composite, retune anything, touch
evaluation repositories, edit the first verification sample,
create a freeze tag, or loosen DR-008 after seeing these counts.
