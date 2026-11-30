# DR-008: E101 verification tightening

- **Date:** 2026-11-29
- **Timezone:** America/Vancouver (UTC-7)
- **Status:** Accepted (still design only; E101 is not frozen and has not been scored). Amended in part by [DR-009](DR-009-e101-existed-at-t-and-tightening.md) (rule 3, A1–A4, B1 scope, fallback, fix message, security); the body below is not rewritten.
- **Related:** [DR-005](DR-005-real-repo-replay.md), [DR-006](DR-006-e101-pre-census-defaults.md), [DR-007](DR-007-e101-floor-fallback-cap.md), [E101](../experiments/E101-real-repo-replay.md), [amended training census](../experiments/E101-training-census-amended.md)
- **Amends:** the E101 Path A outcome definition and attribution rules. This record does **not** change cut T, k = 20, the 0.10 margin, the hash-based training/evaluation split, the floor of 10, or the per-commit cap value of 8 from DR-007. The cap is retained as a backstop; under rule F below it does not bind because at most one region is credited.
- **Prior wording:** The original Proposed draft is retained below, marked, and is no longer in force. Training-only projections in that draft were estimates made before this adoption and before the official DR-008 rerun; they are not official counts.

Kevin approved adopting DR-008 in full on 2026-11-29. The six candidate rules are now binding, with the open questions resolved below. This record is committed **before** the training-only rerun under DR-007 + DR-008. Evaluation repositories remain untouched.

## Decision

Official Path A and attribution for E101 are the DR-006 / DR-007 rules plus all six of the following. A candidate must satisfy every applicable rule. Ambiguous cases default to exclusion from the official label set. The checks are operational and deterministic; residual cases the checks cannot see are listed, not wished away.

### 1. New test or new assertion (not signature- or expected-count-only)

A Path A commit must still change at least one recognised test path (existing `is_test_path` rule). In addition, at least one changed test path must satisfy **A1, A2, or A3** when comparing the parent blob to the commit blob (a newly added test file is compared against an empty pre-image).

Files are parsed with the Python AST when possible. Line and column numbers are ignored. If a blob does not parse, a documented line-based fallback is used (A4).

**Test function.** A `FunctionDef` or `AsyncFunctionDef` whose name starts with `test` or ends with `_test`.

**Assertion node.** Any of: an `ast.Assert`; a `with` / `async with` (or `Call`) whose callee is `pytest.raises`, `pytest.warns`, `pytest.deprecated_call`, `pytest.fail`, a bare `raises` / `warns` / `deprecated_call`, or a `unittest` / `TestCase` method matching `assert*` or `fail` (including `self.assertEqual`, `self.assertRaises`, …); a `Call` to `numpy.testing.assert_*`, `np.testing.assert_*`, `assert_equal`, `assert_allclose`, `assert_array_equal`, `assert_array_almost_equal`, or a name or attribute matching `^assertParse` or `^assertRaises`.

**Normalisation.**
- *Constants-stripped skeleton:* `ast.dump` of the assertion node with all `Constant` values replaced by the placeholder `LIT`.
- *Fully-stripped skeleton:* the same, also replacing every `Name` and `Attribute.attr` with the placeholder `ID`.

**A1. New test function.** A test-function qualified name (`ClassName.method` or the function name) is present in the post-image AST and absent from the pre-image AST of that file.

**A2. New parametrize case.** For a `@pytest.mark.parametrize` (or `@parametrize`) decorator on a test function, each top-level case in the parameter list is dumped with line numbers stripped. A case that appears for that function and `argnames` in the post-image and not in the pre-image counts as a new test.

**A3. New assertion.** There exists an assertion node in the post-image whose constants-stripped skeleton is not present in the pre-image, *and* it is not the case that every post-image fully-stripped assertion skeleton can be matched one-to-one against the pre-image fully-stripped set (i.e. the assertion changes are not only identifier renames plus literal edits). Changing an expected count or expected string in an otherwise identical assertion therefore does not qualify. Renaming identifiers in existing assertions, without a new constants-stripped skeleton that is not explained by a matching fully-stripped pre-image set, does not qualify. Adding a genuinely new assertion shape, or an assertion on a new call/attribute structure, does.

**A4. Parse fallback.** If either blob of a test path fails to parse, A1–A3 are replaced for that file by: (i) a test-function name (`def test_…` or `def …_test(`) present in the post-image text and not in the pre-image text, or (ii) a line matching an assertion token (`assert`, `pytest.raises`, `pytest.warns`, `self.assert`, `self.fail`, `assert_equal`, `assert_allclose`, `assertParse`) whose constants (string and numeric literals) have been replaced by `LIT` and which is not in the similarly normalised pre-image line set.

A commit that only adapts test signatures, updates expected counts, or retouches tests to follow a rename fails this rule and is not Path A.

### 2. Exclude typo / typing / refactor-only diffs and message-keyword-only "fixes"

Apply these checks to non-test Python product files in the commit (any changed `.py` path that is not a test path). Documentation, changelog, and data files are ignored here. If there are no non-test Python files, the existing docs-only / test-only holes already apply.

**B1. Typing / comment / docstring / whitespace / typing-import only.** For each changed non-test Python file that parses, strip annotations (`annotation` on arguments and `AnnAssign`, return annotations), `typing` / `collections.abc` / `typing_extensions` imports, `TYPE_CHECKING` blocks, `typing.cast(...)` wrappers, and module/class/function docstrings, then compare `ast.dump` of the remainder (line numbers omitted). If every such file is unchanged after stripping, or the only remaining token differences in a parse-failed file are comments, docstrings, whitespace, or `TYPE_CHECKING` / annotation lines, the commit is excluded as typing-or-comment-only. This applies regardless of the message.

**B2. Identifier-rename-only.** If B1 does not fire, compare fully identifier-normalised AST dumps (`Name` and `Attribute.attr` replaced by `ID`, annotations and docstrings already stripped as in B1). If the dumps match for every changed non-test Python file, the commit is excluded as a rename-only refactor. This applies regardless of the message.

**B3. Typo-only string edits.** If the only remaining product differences after B1 stripping are `Constant` string or bytes values, and the message matches a typo/spelling pattern (`\b(typo|typos|typographical|spelling)\b`), the commit is excluded.

**B4. Message-keyword-only fix signal.** Let the *stripped message* be the commit subject and body after removing: typo/typing/refactor phrases (including "type hints", "type annotations", "extract class", "rename", "refactor"); enhancement/feature phrases (`feat:`, `\benhancement\b`, `\bfeature\b`, `\badd(s|ed)? option\b`, `\bproposal\b`); and issue-closing tokens (`fixes? #N`, `closes? #N`, `resolves? #N`). If the stripped message no longer matches the Path A fix-like pattern, *and* at least one of the following holds, the commit is excluded: (i) B1, B2, or B3 would almost apply (product changes are annotations, comments, docstrings, typo strings, or renames) ; (ii) the unstripped subject or first line matches an enhancement/create-class/refactor pattern (`\b(add|adds|added) option\b`, `^feat\b`, `\benhancement\b`, `\bcreate \w+ class\b`, `\brefactor`, `\brename\b`). This is the rule that drops an enhancement whose only fix signal was `Fixes #N`, or a squashed refactor whose only fix signal was "Fix typo".

The existing format/lint exclusion remains. These checks are conservative and will under-count some real fixes that are worded as typo or refactor work; they will not be loosened after seeing evaluation data.

### 3. The fix must change code that existed at T

A region may be credited only if the commit changes code that existed in the T snapshot, under one of these operational tests. The T tree and path-follow mapping are unchanged from DR-007.

**C1. Span-backed change.** At least one pre-image changed line in a non-test candidate source file maps to a line inside the credited region's T span. This is the existing span-intersection test; it already means a T line was touched.

**C2. Exact-qualname fallback,** used only when a Path A file has no span-backed region, is allowed only if a function with that exact qualified name exists *both* in the T file *and* in the parent tree of the commit (the function existed at T and is being modified, not first introduced in this commit).

**C3. Unique-leaf fallback** is allowed only if the matched T region exists at T (always true of the T region set) *and* the changed function (the post- or parent-image function that matched the leaf) already exists in the parent tree. A function first introduced in this commit must not credit a different T function via unique-leaf (for example a new subclass override matched to a pre-T base method that this commit did not edit).

A commit with no credited region under C1–C3 is unattributable. Files introduced after T remain unattributable.

**Residual, recorded and not closed by this rule:** if a function existed at T and later post-T edits introduced a defect in that same span, a subsequent fix can still map onto the pre-T region (the rehearsal's post-T feature-completion case). Detecting "the defect was not present at T" requires a semantic judgment this census does not make. That residual is a reason for independent verification, not a reason to loosen C1–C3.

### 4. ReDoS / catastrophic backtracking is excluded

Commits whose subject or body match

`\b(redos|re-?dos|catastrophic backtrack(?:ing)?|exponential backtrack(?:ing)?)\b`

(case-insensitive) are excluded from Path A, even if they also change tests or improve parse correctness.

**Rationale.** E101 is scoped to non-security, non-safety-critical numerical and data maintenance. ReDoS and exponential-backtracking fixes sit on the existing security and performance exclusion boundary. The conservative choice is to exclude them rather than argue case by case whether a hang on a crafted input is "correctness" or "hardening". The one training example (pyparsing `#725`) is therefore out of the official set. This choice is made before the rerun and will not be revisited on evaluation data.

### 5. Post-T membership uses author date

A commit is a **post-T outcome candidate** only if its **author date** is at or after T (`2024-01-01T00:00:00Z`) *and* it is not an ancestor of the T snapshot. A commit authored before T and merged after T is not a post-T outcome (it may still be recorded as pre-T Path A for the last-modified-by-bugfix feature if it is otherwise Path A, but it does not enter official post-T counts).

**The T snapshot is unchanged:** it remains the last default-branch commit with *committer* date strictly before T. The tree at T does not move.

**Rationale.** Committer date is often the merge date. Using it admitted patches written before T (in one training case, years before T) into the post-T outcome set. Author date is the better proxy for when the work was written. Authorship after T with a later merge still counts. Ancestor-of-T filtering prevents a backdated or skewed commit already in the T tree from being treated as a post-T outcome.

Pre-T Path A for the last-modified-by-bugfix baseline uses author date < T, and that baseline still only inspects history that is an ancestor of the T snapshot (features remain pre-T only).

### 6. Multi-region credit: one primary region

After span mapping, fallback under rule 3, and the DR-007 cap of 8, credit **only the primary region** of the commit to the official positive set. The primary region is the first after a deterministic sort:

1. larger pre-image intersection with the T span (fallback regions have intersection 0 and therefore lose to any span-backed region),
2. then larger T span (`end_line - start_line + 1`),
3. then lexicographic `(path, qualname, start_line)`.

Regions not selected are recorded as not credited (they do not count as positives for P@20 and are not listed as the attributed region in a verification sample). Attributed *item* counts still treat the commit as one item if at least one region remains.

The DR-007 cap value of 8 is unchanged and is retained as a backstop. Under this rule at most one region is official, so the cap does not bind.

**Rationale.** The rehearsal showed peripheral functions in tangled commits receiving official credit. 1/n weights were already rejected in DR-007 because they would not reduce binary P@20 inflation. Primary-region credit is conservative and deterministic.

### What is unchanged

Cut T, k = 20, margin 0.10, the hash split, the floor of 10, the inconclusive rule (fewer than three evaluation repositories meeting the floor ⇒ inconclusive, not a pass), the C-extension exclusion, and the DR-007 fallback *forms* (exact then unique-leaf, unique-leaf still gated at 0.80 on training) remain as in DR-007, except that fallback is narrowed by rule 3 and credit is narrowed by rule 6.

## Consequences

The official training census must be rerun under these rules before any evaluation contact. A fresh blinded verification sample must be drawn from the new official attributed set, excluding every item from the first 20-item rehearsal, under a new documented seed. Training agreement on the first sample was 65%; this adoption is a tightening in response, not a claim that agreement will now clear 90%. If fewer training repositories meet the floor of 10 after the rerun, that is a recorded feasibility result; the rules will not be loosened to rescue the floor.

## Prior proposed wording (retained, not in force)

The text below is the 2026-11-29 Proposed draft, kept for the
record. Status, scope, candidate-rule, and projection wording
in this section are **not** the accepted rules. The Decision
section above is binding. The projections were pre-adoption
estimates and are not the official DR-008 census.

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
