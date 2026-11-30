# DR-007: E101 floor, refactor-fallback attribution, and per-commit cap

- **Date:** 2026-11-29
- **Status:** Accepted (still design only; E101 is not frozen and has not been scored)
- **Related:** [DR-005](DR-005-real-repo-replay.md), [DR-006](DR-006-e101-pre-census-defaults.md), [E101](../experiments/E101-real-repo-replay.md), [training census](../experiments/E101-training-census.md)
- **Amends:** DR-006 and the E101 plan on three points only, decided from training data, before any rerun and without evaluation-repo contact. Prior wording is kept in those documents and marked. This record does not change cut T, k = 20, the 0.10 margin, or the hash-based training/evaluation split.

## Context

The training-only census recorded in
[`E101-training-census.md`](../experiments/E101-training-census.md)
(commit `89346cf`, after DR-006) found that only 2 of 8 training
repositories would have met the floor of 15 attributed Path A
items (asdf 18, pyparsing 21). Shapely sat at 11; dateutil at 5;
pyshp at 3; numexpr at 3; pyproj at 2; bottleneck at 0. Of 163
Path A candidates, 100 were unattributable. The main holes were
test-only or C-extension hunks (out of scope for a fallback),
plus line-mapping failures after post-T refactors and moves.
Two tangled commits (`Create DbfReader class` in pyshp, 34
regions; `Backport zoneinfo logic into tzfile` in dateutil, 24)
inflated positive-region sets and baseline P@20.

Kevin approved three pre-freeze amendments: lower the attributed
item floor; add a conservative qualname-style fallback where
line mapping fails; and cap the number of regions credited per
commit. This record fixes the values and rules from that
training census only. It is committed **before** the amended
training rerun.

## Decision

### 1. Floor of 10 attributed items

Each evaluation repository must have at least **10** verified
useful-maintenance *items* (Path A commits attributed to at
least one pre-T primary region after the fallback and the cap
below) to enter the official mean. Repositories below the floor
are still reported individually and are excluded from that mean.

The inconclusive rule is unchanged: if fewer than **three**
evaluation repositories meet the floor, the official result is
**inconclusive**, not a pass.

**Rationale (training only).** The suggested default was 10.
The training census supports that value as the smallest drop
from 15 that would have admitted the one near-miss (shapely,
11) without also treating 3–5 item repositories (numexpr,
pyshp, dateutil under the pre-amendment attribution) as
adequate. A floor of 5 was considered and rejected: it would
have counted dateutil’s 5 pre-fallback items as enough despite
thin attribution. The include list and cftime’s evaluation
role are not changed.

### 2. Refactor-fallback attribution

Fallback is used only for Path A commits (or for individual
changed Python source files in such a commit) where
span-intersection line mapping did not credit any pre-T region
in that file. It does not add extra regions to a file that
already has a line-mapped hit. It does not apply to
C-extension-only hunks or to test-only commits. Native fallback
file-level regions remain excluded from the primary metric.

**Matching rule** (deterministic, same-file, conservative):

1. Identify the Python functions or methods in the fix’s parent
   tree (pre-image), or in the post-image for addition-only
   hunks, whose spans contain the changed lines.
2. Resolve the path of that file in the tree at T with the
   existing follow / copy path recovery.
3. If the file has no path at T, stop. A file introduced after
   T is not attributed (training example: dateutil
   `src/dateutil/tz/_tzfile.py`, first added after T).
4. Match each changed function *F* to at most one T region *R*
   in that T file, in this order:
   - **Exact qualname.** *F*’s qualified name equals *R*’s.
   - **Unique-leaf**, only if exact fails: let the leaf be the
     last dotted component of the qualname (underscores
     preserved). If that leaf occurs on exactly one T region in
     the file, and on exactly one changed function in this
     commit-file, match *F* to that T region. This is intended
     for class or qualifier renames that leave the method name
     unique (training example: `ShpReader.iterShapes` →
     `Reader.iterShapes`).
5. No other fuzzy rule is used. In particular: no
   `DbfReader` → `Reader` class-name guess when the leaf is not
   unique or does not match; no matching across files; no
   matching on stemmed or case-folded names; no credit when two
   T regions share the leaf (`Reader.__dbfHeader` and
   `Writer.__dbfHeader` would not be eligible under unique-leaf
   for a leaf `__dbfHeader`).

Fallback hits are labelled `attribution=fallback_qualname` with
a subkind `exact` or `unique_leaf`. Line-mapped hits stay
`attribution=span`.

**Precision check (training only, pre-stated).** After the
amended rerun, take every training (commit, region) pair that
was credited solely by fallback. Judge unique-leaf pairs
against this checklist: (i) the changed post-T function was
correctly taken from the hunks; (ii) the T region satisfies
the unique-leaf rule as written; (iii) the two names are the
same logical function, not a coincidental namesake. If more
than 25 unique-leaf pairs exist, a deterministic sample of 25
is drawn, stratified by repository, with seed
`e101-fallback-precision-training|2024-01-01T00:00:00Z`;
otherwise all unique-leaf pairs are judged. Exact-qualname
pairs are counted and reported; they always count toward
official training totals. **Unique-leaf pairs count toward
attributed totals and the floor only if this training
precision is at least 0.80.** If it is lower, unique-leaf
matches are reported in an appendix and are not counted.
This check is a method audit of the fallback, not a substitute
for the separate-agent verification rehearsal, and it does not
dispatch that rehearsal.

A pre-rerun probe of the already-recorded unattributable
training commits found several exact-qualname recoveries of
clearly named fixes that line mapping had missed (for example
pyparsing `QuotedString.__init__`, asdf
`AsdfFile.add_history_entry`) and a small number of unique-leaf
class-rename recoveries on pyshp. That is why both tiers are
specified, with the 0.80 gate on unique-leaf.

### 3. Per-commit region cap of 8

After line mapping and fallback have been applied, if a single
Path A commit would be attributed to more than **8** pre-T
primary regions, credit **at most 8** of them. The 8 that are
kept are chosen deterministically: most intersecting mapped
lines first (fallback-only regions have intersection 0, so
line-mapped regions win ties against them), then
`attribution=span` before `attribution=fallback_qualname`, then
`(path, qualname, start_line)` lexicographic order. Discarded
regions are not positives for that commit (another commit may
still credit them). The commit remains an attributed item if at
least one region is kept.

Fractional 1/*n* weights are not used: they would still mark
every region as positive under the binary precision@20 rule and
would not have reduced the observed inflation.

**Rationale (training only).** Among attributed training
commits that were not the two rewrite/tangle outliers, no
commit credited more than 8 regions (asdf and shapely each had
a maximum of 8; pyparsing 7; numexpr 6; typical median 1–2).
The two outliers — pyshp `d79d5cbcd0` with 34 regions and
dateutil `48823220a2` with 24 — were the inflation. A cap of 5
was considered and rejected because it would also have clipped
several ordinary multi-hunk fixes (checksum and extension
info in asdf, a Dict.as_dict fix in pyparsing). A cap of 8
clips only those outliers. Residual risk: 8 regions can still
occupy 40% of a precision@20 list; that is recorded below as
unresolved rather than tightened on this pass.

## What is unchanged

Cut T (`2024-01-01T00:00:00Z`), k = 20, margin 0.10, the hash
split and official twelve, Path A as the official outcome
(DR-006), exclusion of C-extension fallback file-level regions
from the primary metric, the inconclusive rule when fewer than
three evaluation repositories meet the floor, the baseline set,
and the ban on evaluation-repo clones, counts, or scores until
a freeze. The training verification rehearsal sheet
(`experiments/e101-verification-sample-training.md`) is not
edited or dispatched by this record.

## Alternatives

1. **Keep the floor at 15.** Rejected. Training showed it is
   rarely met after honest attribution; Kevin asked to lower it.
2. **Lower the floor to 5.** Rejected as too loose given
   dateutil’s 5 pre-fallback items and other thin repositories.
3. **Exact-qualname only, no unique-leaf.** Conservative, but
   would ignore the class-rename cases the fallback was meant to
   cover. Unique-leaf is included with a 0.80 precision gate.
4. **Fuzzy class-name mapping** (for example `DbfReader` →
   `Reader` even when leaves differ). Rejected as too loose;
   training already showed split names (`_dbfHeader` vs
   `__dbfHeader`) where that would be guesswork.
5. **Cap of 5, or treat n > cap as wholly unattributable, or
   weight 1/*n*.** Cap 5 would clip ordinary multi-hunk fixes.
   Whole-commit exclusion would drop two real Path A items
   entirely. 1/*n* would not reduce binary P@20 inflation.

## Consequences

- The training census is rerun under these rules after this
  record is committed. Evaluation repositories remain untouched.
- Official E101, when later frozen, uses the floor of 10, the
  fallback (unique-leaf only if the training precision gate
  passed), and the cap of 8. A further change still needs a new
  decision before freeze.
- This record does not freeze E101, does not create a tag, and
  does not authorise evaluation-repository contact or
  prospector scoring.
