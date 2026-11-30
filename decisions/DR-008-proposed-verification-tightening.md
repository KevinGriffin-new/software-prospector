# DR-008: Proposed E101 verification tightening (draft)

- **Date:** 2026-11-29
- **Status:** Proposed (not adopted, not applied, does not amend DR-007)
- **Related:** [DR-005](DR-005-real-repo-replay.md), [DR-006](DR-006-e101-pre-census-defaults.md), [DR-007](DR-007-e101-floor-fallback-cap.md), [E101](../experiments/E101-real-repo-replay.md), [amended training census](../experiments/E101-training-census-amended.md)
- **Scope:** Draft candidate rules prompted by a training-only blinded review of the 20-item rehearsal sample. This record does **not** change the official Path A definition, attribution, floor, cap, T, k, margin, or split. It must not be applied to the census or to evaluation repositories unless a later accepted decision says so.

## Context

A separate agent reviewed the 20-item training rehearsal sheet
(`experiments/e101-verification-sample-training.md`) without
scores. The verdict was 13 confirmed, 4 rejected, and 3 unsure
(13/20 = **65%**), below the pre-registered 90% agreement
threshold (Cohen's κ was undefined because official automated
labels have no variance). Recurring patterns:

1. Message-keyword false positives (typo / typing / refactor /
   enhancement "Fixes #N").
2. "Changed a test file" is too weak (signature-only edits,
   rename adaptations, expected-count updates).
3. Multi-region commits credit peripheral functions.
4. Fixes of code changed after T still credit the pre-T span of
   the same function.
5. ReDoS / exponential-backtracking classification is unclear
   against the security/performance exclusions.
6. Post-T membership is decided by committer date, so work
   written before T and merged after T enters the outcome set.

DR-007 (floor 10, fallback, cap of 8) was already scoped from
the pre-review training census and is not rewritten here. The
tables below are **training-only projections** against the
DR-007 amended census (76 attributed Path A commits; 3 of 8
training repos meet the floor of 10). They are not official
counts.

## Candidate rules (proposed, not in force)

### A. Require a new test or a new assertion

Path A would require the commit to add a new test function or a
new assertion that exercises the fix, not merely to touch a test
path. Mechanical signature updates, rename adaptations, and
expected-count-only edits would not qualify.

### B. Exclude typing-, typo-, and refactor-only diffs

A commit whose product diff is only type annotations, typo
fixes, or a behaviour-preserving refactor (including class
extracts and moves with test adaptations but no defect fix)
would be excluded even if the message contains "fix" or
"Fixes #N". Enhancement work labelled as such, or whose linked
issue/PR is an enhancement, would also be excluded.

### C. Require the fix to change code that existed at T

Attribution would credit a pre-T region only when the defect
itself was present in that region's T snapshot, not merely when
a later version of the same function was patched. Completing a
post-T feature, or repairing a post-T fix attempt, would not
count as a positive for the pre-T region. Files introduced after
T remain unattributable (already true under DR-007).

### D. State ReDoS handling

**Proposed default, still open:** exponential-backtracking and
ReDoS-class parser/regex fixes are **in scope** for E101 when
they restore correct parse behaviour or prevent a hang on
ordinary inputs in a numerical/data library, and **out of
scope** when the change is only a hardening of an untrusted-input
attack surface with no correctness symptom. The one training
case (`pyparsing` `1e7d5bc43b74`, issue #725, "Fix exponential
backtracking in quoted string regexes") would need an explicit
call under that rule before freeze. This draft does not adopt
either direction.

### E. Committer date vs author date

**Proposed default, still open:** a commit is post-T only if
its **author date** is at or after T (`2024-01-01T00:00:00Z`).
Committer date (often the merge date) would no longer admit a
patch written before T and merged afterwards. Authorship after
T with a later merge would still count. The alternative is to
keep committer date (the current rule) and treat delayed merges
of pre-T work as intended post-T outcomes.

### F. Region credit in multi-region commits

After the existing cap of 8, credit only the **primary** region
in each Path A commit: the region with the largest pre-image
intersection, then the largest T span, then `(path, qualname,
start_line)`. Peripheral functions in a tangled commit would
not become official positives. Attributed *item* counts (and
therefore the floor) would be unchanged; the positive-region
set used for P@20 would shrink. A harsher alternative is to
drop the whole commit when it is a refactor/tangle (for
example pyshp `d79d5cbcd00b`); that alternative is folded into
rule B rather than this credit rule.

## Training-only projections

Baseline for every projection: the DR-007 amended training
census, unique-leaf included (precision 2/2 = 1.00). Totals:
163 Path A, 76 attributed, 3 of 8 training repos at or above
the floor of 10 (asdf 24, pyparsing 23, shapely 11). Bottleneck
0, numexpr 4, pyshp 6, dateutil 5, pyproj 3 remain below.

These figures are labelled **projections**. They were estimated
on training clones only. They were not written into the
amended census JSON.

### A. New test or new assertion

Heuristic: an added `def test_…` line, or an added line matching
`assert`, `pytest.raises`, or `self.assertRaises`. This is
strict and can over-drop genuine fixes whose tests use helpers
or only edit existing assertions (several pyparsing commits add
tens of test lines without those tokens). Under the heuristic:
76 → 53 attributed items.

| Repo | Now | Projected | Floor of 10 now | Projected floor |
| --- | ---: | ---: | --- | --- |
| bottleneck | 0 | 0 | No | No |
| numexpr | 4 | 2 | No | No |
| asdf | 24 | 19 | Yes | Yes |
| pyparsing | 23 | 12 | Yes | Yes |
| shapely | 11 | 10 | Yes | Yes (tight) |
| pyshp | 6 | 6 | No | No |
| dateutil | 5 | 2 | No | No |
| pyproj | 3 | 2 | No | No |
| **Repos at floor** |  |  | **3 of 8** | **3 of 8** |

If "change an existing expected value" also counted, fewer than
23 items would drop and the floor set would still be 3 of 8.

### B. Exclude typing / typo / refactor-only (message heuristic)

Five attributed commits have typo/typing/refactor language in
the subject (numexpr `910a31c0b5d9`, asdf `efa6c93fbe16`,
`c70100e7bb1e`, `71c7ce96efc9`, shapely `5ad2a752d504`). 76 → 71.
Asdf 24 → 21 (still yes); shapely 11 → 10 (still yes, tight);
numexpr 4 → 3 (still no). Floor remains **3 of 8**.

The message heuristic is incomplete. The training review also
rejected pyshp `d79d5cbcd00b` (DbfReader refactor / squashed
"Fix typo"), pyparsing `471801e30a44` (diagram cache / expected
counts), and pyproj `bc88b986797b` (enhancement "Fixes #1497").
Dropping those as well would take pyshp 6 → 5, pyparsing 23 → 22,
pyproj 3 → 2, and would **not** change the 3-of-8 floor set.

### C. Change code that existed at T

No full mechanical recount is offered. Path existence at the
current post-image path is confounded by post-T renames and
layout moves (pyshp `shapefile.py` → `src/shapefile.py`, asdf
command path moves, shapely `src/` layout), and DR-007
attribution already maps through those moves when a T region
exists.

From the rehearsal: item 20 (shapely `7d39785e7a65`, allow
`.coords` to include M values) is a post-T feature completion
and is still one of shapely's 11 official items; item 5
(pyparsing `99e8f248fe3c`) partly repairs a post-T attempt.
Dropping item 20 alone would leave shapely at 10 (still at the
floor). The rule is unlikely, by itself, to change how many
training repos meet the floor, but it makes shapely a
knife-edge.

### D. ReDoS

One attributed training commit matches: pyparsing
`1e7d5bc43b74`. Excluding it: pyparsing 23 → 22, still yes.
Including it: no change. Floor remains **3 of 8** either way.

### E. Author date at or after T

Three attributed training commits have author date before T and
committer date after T (times below converted to
America/Vancouver, UTC-7):

| Repo | Commit | Author (America/Vancouver) | Committer (America/Vancouver) | Subject |
| --- | --- | --- | --- | --- |
| asdf-format/asdf | `eba85e464e37` | 2023-12-21 08:44 | 2024-05-08 06:41 | dict with an id breaks contained refs |
| dateutil/dateutil | `68994217fbe2` | 2021-07-30 17:36 | 2026-10-20 15:30 | Fix dateutil/dateutil#1157 |
| dateutil/dateutil | `48823220a24b` | 2021-05-20 05:56 | 2026-10-20 14:01 | Backport zoneinfo logic into tzfile |

The rehearsal's item 3 (dateutil `950abb6d1602`) was authored
after T (2024-07) and merged later (2026-10); an author-date
rule would **keep** it. Item 10 is the 2021 dateutil fix above.

Projection if author date must be ≥ T: 76 → 73; asdf 24 → 23
(still yes); dateutil 5 → 3 (still no). Floor remains **3 of 8**.
Two of the three (asdf `eba85e464e37`, dateutil `68994217fbe2`)
were confirmed as real fixes in the rehearsal.

### F. Credit only the primary region

Attributed item counts and floor status are unchanged (**3 of
8**). Official positive regions would fall from 156 to 76 (one
per attributed commit). This would further limit tangled-commit
inflation beyond the cap of 8, without moving anyone across the
item floor. P@20 was not re-estimated here; a later accepted
rule should recompute baselines with the same script.

### Stacked projection (A + B, and the shapely knife-edge)

Applying the new-test heuristic and the typing/typo subject
heuristic together (they overlap): 76 → 51; asdf 17, pyparsing
12, shapely 10, all still at the floor; others still below.
Floor remains **3 of 8**.

Shapely is the only training repo near the line. The typo commit
`5ad2a752d504` is also in the "no new assertion" set, so A and B
together still leave it at 10. If rule C additionally dropped
the post-T `.coords` M-values commit `7d39785e7a65`, shapely
would project to **9** and would **miss** the floor of 10. In
that stacked case, training clearance would fall from 3 of 8 to
**2 of 8** (asdf, pyparsing only). That is a projection, not a
recorded result.

None of the six candidate rules, taken **alone**, would drop a
training repository that currently meets the floor of 10 below
that floor. Combined tightening could.

## Alternatives

- Adopt none of this and keep DR-007 as the last pre-freeze
  amendment, accepting that training agreement was 65%.
- Adopt a subset (for example B + F, or E only) after a second
  training rehearsal under the new wording.
- Raise the agreement threshold treatment of "unsure", or redraw
  a new sample after tightening, rather than changing Path A.
- Move the official mean to repos that survive tightening and
  accept a higher inconclusive risk.

## Consequences if later accepted

A later accepted record would have to re-run the training
census under the adopted wording, possibly redraw the
verification sample, and only then consider evaluation
repositories. This draft does not do those things. Until then,
DR-007 remains the in-force amendment, and the figures in
`E101-training-census-amended.md` remain the official training
rerun.
