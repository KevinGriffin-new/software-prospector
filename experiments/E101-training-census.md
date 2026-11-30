# E101 training census, attribution prototype, and baseline P@20

- **Date:** 2026-11-29
- **Status:** Training only. No prospector composite was scored or
  tuned. Evaluation repositories were not cloned, counted, or
  inspected. No freeze tag was created.
- **Protocol:** [E101](E101-real-repo-replay.md),
  [DR-006](../decisions/DR-006-e101-pre-census-defaults.md)
- **Machine-readable counts:** [`data/e101-training-census.json`](../data/e101-training-census.json)
- **Script:** [`scripts/e101_training_census.py`](../scripts/e101_training_census.py)
- **Verification rehearsal sheet:** [`e101-verification-sample-training.md`](e101-verification-sample-training.md)

**Later amendment:** [DR-007](../decisions/DR-007-e101-floor-fallback-cap.md) changes the floor, adds fallback attribution, and caps regions per commit. The tables in *this* file are the pre-DR-007 training census and are not rewritten. The amended training rerun is in [E101-training-census-amended.md](E101-training-census-amended.md) and [data/e101-training-census-amended.json](../data/e101-training-census-amended.json). A separate proposed tightening ([DR-008](../decisions/DR-008-proposed-verification-tightening.md)) is not adopted and was not applied to either census.

This census follows DR-006: Path A only; k = 20 and margin 0.10
confirmed but not spent on evaluation data; hash split unchanged;
cut T = `2024-01-01T00:00:00Z`; C-extension fallback regions
excluded from the primary region set; independent review is
prepared as a blinded training rehearsal and is **not** carried
out here.

The eight training repositories are the hash-split set. The
evaluation set (`Unidata/cftime`, `hgrecco/pint`,
`mpmath/mpmath`, `zarr-developers/zarr-python`) was not touched.
The script refuses those names.

Dateutil and pyparsing Path A commit counts were refreshed; they
match the earlier smoke (16 and 39) under Path A. Attribution,
features, and baselines are new in this round.

## Per-repository counts

A **candidate verified fix** is a post-T, non-merge, non-bot
commit that survives the exclusion list (including format/lint
commits such as `ruff --fix` and `STY:` even when they also touch
test files), changes at least one test path, and has a fix-like
message (Path A). **Attributed** means that candidate was mapped
to at least one pre-T Python function/method region by span
intersection. The floor column is whether the repository *would*
meet the pre-registered floor of 15 attributed items if it were
an evaluation repository. That counterfactual does not change the
hash split.

| Repository | Post-T test-changing commits | Candidate verified fixes (Path A) | Attributed to a pre-T region | Unattributable | Meets floor of 15? |
| --- | ---: | ---: | ---: | ---: | --- |
| pydata/bottleneck | 14 | 5 | 0 | 5 | No |
| pydata/numexpr | 49 | 16 | 3 | 13 | No |
| asdf-format/asdf | 277 | 41 | 18 | 23 | **Yes** |
| pyparsing/pyparsing | 146 | 39 | 21 | 18 | **Yes** |
| shapely/shapely | 119 | 20 | 11 | 9 | No |
| GeospatialPython/pyshp | 115 | 12 | 3 | 9 | No |
| dateutil/dateutil | 62 | 16 | 5 | 11 | No |
| pyproj4/pyproj | 38 | 14 | 2 | 12 | No |
| **Training total** | **820** | **163** | **63** | **100** | 2 of 8 |

Unattributable reasons (a commit may be counted under one primary
reason): no non-test Python source hunks 56; line-map failed 15;
C-extension or native hunks only 14; mapped but outside a
function span 9; changed lines introduced after T 6.

## Baseline P@20 (training only, no prospector)

Regions are Python functions and methods at T. Rankings use only
pre-T features. The random baseline is seeded from
`e101-random-baseline|{owner/name}|2024-01-01T00:00:00Z`. Ties
break by `(path, qualname, start_line)`. C-extension fallback
file-level regions are not in the set. These numbers are **not**
an official E101 result and were not used to change k, the
margin, or the split.

| Repository | Random | Churn | File size | Recency | Last-modified-by-bugfix |
| --- | ---: | ---: | ---: | ---: | ---: |
| pydata/bottleneck | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| pydata/numexpr | 0.05 | 0.15 | 0.25 | 0.30 | 0.10 |
| asdf-format/asdf | 0.05 | 0.25 | 0.05 | 0.15 | 0.20 |
| pyparsing/pyparsing | 0.00 | 0.05 | 0.00 | 0.20 | 0.00 |
| shapely/shapely | 0.05 | 0.05 | 0.05 | 0.05 | 0.00 |
| GeospatialPython/pyshp | 0.40 | 0.45 | 0.05 | 0.45 | 0.05 |
| dateutil/dateutil | 0.15 | 0.00 | 0.00 | 0.00 | 0.00 |
| pyproj4/pyproj | 0.00 | 0.05 | 0.00 | 0.05 | 0.00 |

Pyshp's high random/churn/recency figures should be read with
caution: one attributed commit (`Create DbfReader class`) mapped
to 34 pre-T `Reader.*` regions after a large post-T rewrite, which
inflates the positive-region set. Dateutil has a similar
concentration (`Backport zoneinfo logic into tzfile`, 24 regions).
On the two repositories that meet the floor, absolute P@20 is
modest (best single baselines: asdf churn 0.25, pyparsing recency
0.20).

## Attribution method and failure modes

For each Path A commit, pre-image lines of non-test Python hunks
are mapped back to the tree at T:

1. Recover the path at T with `git cat-file` or, if the file was
   moved after T, `git log --follow`.
2. Diff the T blob against the parent blob (`-U0`).
3. If git reports a single whole-file hunk (common when a post-T
   rewrite drops similarity below the default rename threshold —
   pyshp `shapefile.py` → `src/shapefile.py` was only an 18%
   rename), fall back to a `difflib.SequenceMatcher` line map.
   That is still span intersection, not a qualname guess.
4. Intersect mapped T lines with function/method spans parsed
   from the T tree. Native (C/C++/Cython) hunks are recorded and
   do not create primary regions.

Documented failure modes, observed in this census:

- **C-extension only.** bottleneck, numexpr, shapely, and pyproj
  lose Path A fixes whose source hunks are only `.c`/`.pyx` (14
  commits). Confirmed by DR-006: these do not enter official P@20.
- **Test-only Path A.** 56 candidates change tests and have a
  fix-like message but no non-test Python hunk (test-infrastructure
  fixes, or the product change is not in Python).
- **Heavy post-T rewrite.** Line mapping cannot join a fix in
  post-T classes (`DbfReader`, new dateutil TZ helpers) to a
  pre-T span when those lines were introduced or renamed after T
  (pyshp, dateutil). Follow recovers the *path*; it cannot invent
  a T span for code that did not exist yet.
- **Tangled / over-wide attribution.** A large refactor that also
  qualifies as Path A can paint many pre-T regions (pyshp 34,
  dateutil 24). This inflates precision@k if left unchecked.
- **Format/lint leakage into Path A.** Message-based Path A
  initially counted `ruff --fix` and `STY:` commits, especially
  when they also touched tests. The existing exclusion list was
  applied more faithfully (format match excludes even if tests
  changed). That dropped bottleneck from 2 attributed to 0, and
  trimmed pyshp and shapely.
- **Module-level spans.** Some mapped lines sit outside any
  function (imports, constants) and are unattributable under the
  function-level rule.
- **Squash merges and blame limits.** Surviving-lineage mapping
  will miss a pre-T change that was later rewritten. Feature
  churn uses the same limitation.

## Feasibility for evaluation

Only **2 of 8** training repositories would meet the floor of 15
attributed items (asdf 18, pyparsing 21). Shapely is closest of
the rest (11). Repositories with substantial C extensions
(bottleneck 0, pyproj 2, numexpr 3) are far below. Dateutil, which
looked adequate at the commit-count smoke (16 Path A), falls to 5
after attribution.

The official rule still requires at least three evaluation
repositories to meet the floor, or the result is inconclusive.
This training census cannot say what the evaluation repositories
will do — they were not inspected — but it shows the current
operational definition plus attribution is **thin**. A later
official run is at real risk of being inconclusive, and even the
two training repos that clear the floor have low baseline P@20, so
a 0.10 margin will be demanding.

## Recommendations (not applied; need a new decision)

None of the following is in force. They would require a dated
decision before freeze, still without evaluation-repo outcome
inspection, and must not be used to swap the hash split.

1. **Lower the attributed-item floor**, or measure the official
   mean over whatever evaluation repos clear a lower bar, and
   accept a higher chance of an official inconclusive.
2. **A pre-registered attribution fallback** (for example, map
   unmapped fix lines to a same- or similarly-named function at
   T) to recover some post-T refactors. This can also
   over-attribute and should be rehearsed on training first.
3. **A cap on regions per commit** (for example, treat a Path A
   commit that hits more than k regions as unattributable or as a
   single coarse hit) to limit tangled-commit inflation.
4. **Leave the protocol as written** and proceed, expecting that
   official E101 may be inconclusive and that C-extension
   libraries will contribute few primary items.

The include list, cftime's evaluation role, T, k, and the margin
should not be changed on the basis of evaluation guesses.

## Verification rehearsal

A blinded sample of 20 attributed training triples, with no
scores or ranks, is in
[`e101-verification-sample-training.md`](e101-verification-sample-training.md).
The seed is `e101-verification-rehearsal-training|2024-01-01T00:00:00Z`.
The sample is stratified then filled; bottleneck is absent
because it had no attributed items.

**Who should review it:** a separate agent that did not implement
this census and has not seen prospector or baseline scores.
Kevin should dispatch that review. The implementing agent that
wrote the sheet must not carry it out or send it.

## Next smallest step

Do not freeze and do not score evaluation repositories. First,
have a separate agent complete the training verification
rehearsal. In parallel, Kevin should decide whether to leave the
floor and attribution rules as written (accepting a serious
inconclusive risk) or to record a new pre-freeze decision on
items 1–3 above, still without touching the evaluation set.
