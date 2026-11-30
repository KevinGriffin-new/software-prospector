# E101 amended training census (DR-007)

- **Date:** 2026-11-29
- **Timezone:** America/Vancouver (UTC-7)
- **Status:** Training only, under [DR-007](../decisions/DR-007-e101-floor-fallback-cap.md).
  No prospector composite was scored or tuned. Evaluation
  repositories were not cloned, counted, or inspected. No freeze
  tag was created. Proposed tightening in
  [DR-008](../decisions/DR-008-proposed-verification-tightening.md)
  was later **accepted**. The tables in *this* file are the
  DR-007 training rerun and are not rewritten. The DR-008
  training rerun is in
  [E101-training-census-dr008.md](E101-training-census-dr008.md)
  and [data/e101-training-census-dr008.json](../data/e101-training-census-dr008.json).
- **Protocol:** [E101](E101-real-repo-replay.md),
  [DR-006](../decisions/DR-006-e101-pre-census-defaults.md),
  [DR-007](../decisions/DR-007-e101-floor-fallback-cap.md)
- **Machine-readable counts:** [`data/e101-training-census-amended.json`](../data/e101-training-census-amended.json)
- **Pre-amendment census (unchanged tables):** [E101-training-census.md](E101-training-census.md)
- **Script:** [`scripts/e101_training_census.py`](../scripts/e101_training_census.py)
- **Verification rehearsal sheet:** not regenerated. The original
  file [`e101-verification-sample-training.md`](e101-verification-sample-training.md)
  was left untouched.

This rerun applies only the three DR-007 amendments: floor of 10;
exact then unique-leaf fallback where span mapping credited no
region on a Path A Python file that exists at T; and a cap of 8
regions per commit. Cut T, k = 20, margin 0.10, the hash split,
Path A, and the C-extension exclusion are unchanged.

The script still refuses the evaluation names (`Unidata/cftime`,
`hgrecco/pint`, `mpmath/mpmath`, `zarr-developers/zarr-python`).

## Unique-leaf precision check

DR-007 requires unique-leaf fallback credits to count toward
official totals only if a training precision check is at least
0.80. The seed is
`e101-fallback-precision-training|2024-01-01T00:00:00Z`. The
rule was to sample up to 25 unique-leaf pairs; the training
population was **2**, so both were judged.

| Repo | Commit | Changed function | T region | Judgment |
| --- | --- | --- | --- | --- |
| GeospatialPython/pyshp | `4ef2de36fd94` | `ShpReader.iterShapes` | `Reader.iterShapes` | Correct: class rename; same method; empty-shapefile fix. |
| pyproj4/pyproj | `37c617924f2b` | `CustomConstructorCRS.to_2d` | `CRS.to_2d` | Correct: a new subclass override matched the unique pre-T leaf `to_2d`, the base method that failed on those subclasses. |

Precision is **2/2 = 1.00**, which is ≥ 0.80. Unique-leaf credits
**count** toward official totals and the floor in the tables
below. The sample is tiny; that remains a listed risk.

Exact-qualname fallback always counts under DR-007 (18 pairs
across 13 commits, plus one mixed commit that also had span
hits).

## Per-repo candidates and attribution

Path A candidate counts are unchanged from the pre-amendment
census (the outcome definition did not change). "Fallback only"
means the commit was unattributable under span mapping and was
recovered only by fallback.

| Repo | Test-changing | Path A | Attributed (pre → post) | Fallback-only commits | Exact pairs | Unique-leaf pairs | Unattributable (pre → post) | Floor of 15? | Floor of 10? |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| pydata/bottleneck | 14 | 5 | 0 → 0 | 0 | 0 | 0 | 5 → 5 | No | No |
| pydata/numexpr | 49 | 16 | 3 → 4 | 1 | 2 | 0 | 13 → 12 | No | No |
| asdf-format/asdf | 277 | 41 | 18 → 24 | 6 | 11 | 0 | 23 → 17 | Yes | Yes |
| pyparsing/pyparsing | 146 | 39 | 21 → 23 | 2 | 2 | 0 | 18 → 16 | Yes | Yes |
| shapely/shapely | 119 | 20 | 11 → 11 | 0 | 0 | 0 | 9 → 9 | No | **Yes** |
| GeospatialPython/pyshp | 115 | 12 | 3 → 6 | 3 | 3 | 1 | 9 → 6 | No | No |
| dateutil/dateutil | 62 | 16 | 5 → 5 | 0 | 0 | 0 | 11 → 11 | No | No |
| pyproj4/pyproj | 38 | 14 | 2 → 3 | 1 | 0 | 1 | 12 → 11 | No | No |
| **Total** | **820** | **163** | **63 → 76** | **13** | **18** | **2** | **100 → 87** | **2 of 8** | **3 of 8** |

Shapely meets the new floor of 10 with the same 11 span-attributed
commits as before; fallback was not required for that clearance.
Pyshp rose from 3 to 6 and still misses. Dateutil stayed at 5
(the five `_tzfile.py` commits remain unattributable: that file
was introduced after T, and DR-007 forbids recovering new files).
Bottleneck stays at 0.

Training repositories that would clear the official floor of 10:
asdf (24), pyparsing (23), shapely (11). Three of eight.

### Unattributable reasons after the rerun

| Reason | bottleneck | numexpr | asdf | pyparsing | shapely | pyshp | dateutil | pyproj |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| no-non-test-python-source-hunks | 2 | 9 | 15 | 10 | 3 | 4 | 6 | 7 |
| c-extension-or-native-hunks-only | 3 | 2 | 0 | 0 | 6 | 0 | 0 | 3 |
| line-map-failed | 0 | 0 | 1 | 4 | 0 | 1 | 0 | 0 |
| mapped-but-outside-function-span | 0 | 1 | 0 | 2 | 0 | 1 | 0 | 1 |
| changed-lines-introduced-after-T | 0 | 0 | 1 | 0 | 0 | 0 | 5 | 0 |

Fallback recovered some former line-map and no-span cases. The
largest remaining hole is still test-only or C-extension Path A
commits, which DR-007 does not try to recover.

## Per-commit cap

Three commits exceeded the cap of 8. Regions beyond the cap were
discarded (not redistributed). Item counts were unchanged
because each already had more than one credited region.

| Repo | Commit | Subject | Before cap | Kept | Discarded |
| --- | --- | --- | ---: | ---: | ---: |
| asdf-format/asdf | `c70100e7bb1e` | Fixed test suite typing errors | 10 | 8 | 2 |
| GeospatialPython/pyshp | `d79d5cbcd00b` | Create DbfReader class | 34 | 8 | 26 |
| dateutil/dateutil | `48823220a24b` | Backport zoneinfo logic into tzfile | 24 | 8 | 16 |
| **Total** |  |  |  |  | **44** |

Positive-region counts moved from 182 to 156 (cap cuts minus
fallback additions). The two known inflation outliers are
clipped to 8. Residual risk: 8/20 can still fill 40% of a P@20
list. The asdf typing commit is an example: it still occupies
eight slots under the cap.

## Baseline P@20 before vs after

Training-only, pre-registered baselines, no prospector
composite, k = 20. "Before" is the DR-006 census. "After" is
this DR-007 rerun (fallback + cap). Features remain pre-T only.

| Repo | random | churn | file-size | recency | last-modified-by-bugfix |
| --- | --- | --- | --- | --- | --- |
| bottleneck | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 |
| numexpr | 0.05 → 0.05 | 0.15 → 0.15 | 0.25 → 0.25 | 0.30 → 0.30 | 0.10 → 0.10 |
| asdf | 0.05 → 0.05 | 0.25 → 0.30 | 0.05 → 0.10 | 0.15 → 0.20 | 0.20 → 0.20 |
| pyparsing | 0.00 → 0.00 | 0.05 → 0.05 | 0.00 → 0.00 | 0.20 → 0.20 | 0.00 → 0.00 |
| shapely | 0.05 → 0.05 | 0.05 → 0.05 | 0.05 → 0.05 | 0.05 → 0.05 | 0.00 → 0.00 |
| pyshp | **0.40 → 0.05** | **0.45 → 0.15** | 0.05 → 0.05 | **0.45 → 0.15** | 0.05 → 0.05 |
| dateutil | **0.15 → 0.05** | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 | 0.00 → 0.00 |
| pyproj | 0.00 → 0.00 | 0.05 → 0.05 | 0.00 → 0.00 | 0.05 → 0.05 | 0.00 → 0.00 |

Pyshp-style inflation is reduced. Dateutil's random P@20 also
fell after the 24-region backport was clipped. Asdf's churn and
recency rose slightly after fallback added recovered positives.

Macro-mean P@20 among the training repos that meet the *then*
floor (rehearsal of the official rule, not an official result):

- Before, floor 15 (asdf, pyparsing): random 0.025, churn 0.150,
  file-size 0.025, recency 0.175, last-modified-by-bugfix 0.100.
- After, floor 10 (asdf, pyparsing, shapely): random 0.033,
  churn 0.133, file-size 0.050, recency 0.150,
  last-modified-by-bugfix 0.067.

## Feasibility for official evaluation

Under DR-007, **3 of 8** training repositories meet the floor of
10, up from 2 of 8 under the floor of 15. That is only weakly
reassuring. Five training repos still sit at 0–6 attributed
items, and fallback did not pull any of them over the line.
Official evaluation still needs **at least 3 of 4** evaluation
repositories to meet the floor of 10 or the study is
inconclusive, not a pass. That risk remains real. This is a
training-only reading; evaluation repositories were not
inspected.

## Remaining unresolved risks

1. A separate-agent training rehearsal of 20 attributed items
   reached 13 confirmed, 4 rejected, 3 unsure (**65%**), below
   the 90% agreement threshold. Those findings were **not**
   folded into DR-007. Candidate stricter rules and training-only
   projections are in proposed DR-008, which has not been
   applied.
2. Fallback can recover Path A keyword false positives (for
   example, asdf `efa6c93fbe16` "Fixed more typing errors" and
   numexpr `910a31c0b5d9` "fix typing errors in the tests").
3. The cap still allows 8 regions from one commit, including
   the asdf typing commit `c70100e7bb1e`.
4. Unique-leaf precision is 1.00 on only 2 pairs.
5. Fixes of problems introduced after T can still credit a
   pre-T span of the same function.
6. Post-T membership still uses committer date, so pre-T-authored
   patches merged after T remain in the outcome set (3 attributed
   training commits).
7. C-extension and test-only Path A commits remain out of the
   primary metric, which keeps bottleneck, shapely, numexpr, and
   pyproj thin.
8. Residual SZZ / squash / module-level / post-T new-file holes
   are unchanged.

## What this file does not do

It does not score a prospector composite, retune anything, touch
evaluation repositories, edit the verification sample, create a
freeze tag, or apply DR-008.
