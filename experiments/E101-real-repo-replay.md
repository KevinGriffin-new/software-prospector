# E101: Real-repository historical replay (pre-registered design)

- **Status:** Design and setup only. Not frozen. Evaluation
  repositories must not be scored. Amended by [DR-006](../decisions/DR-006-e101-pre-census-defaults.md);
  original wording below is kept, with dated marks for what changed.
- **Date:** 2026-11-29 (amended 2026-11-29, DR-006)
- **Related:** [DR-005](../decisions/DR-005-real-repo-replay.md),
  [DR-006](../decisions/DR-006-e101-pre-census-defaults.md),
  [DR-007](../decisions/DR-007-e101-floor-fallback-cap.md),
  [DR-008](../decisions/DR-008-proposed-verification-tightening.md),
  [DR-009](../decisions/DR-009-e101-existed-at-t-and-tightening.md),
  [consolidated Path A rules](E101-path-a-rules.md),
  [candidate list](E101-repo-candidates.md),
  [machine-readable list](../data/e101-repos.json),
  [DR-001](../decisions/DR-001-charter-and-protocol.md),
  [DR-004](../decisions/DR-004-e001-freeze-region-lag.md)

This document pre-registers the E101 design. E001 is closed as a
recorded negative and is not reopened here. No E101 freeze tag is
created in this round.

## Amendment of 2026-11-29 (DR-006)

Kevin confirmed six defaults before the training census. The
original pre-registration text is retained in the sections that
follow; this box states what changed and why. Full wording is in
[DR-006](../decisions/DR-006-e101-pre-census-defaults.md).

1. **Outcome.** Path B's requirement that a linked closed issue
   carry a bug-like label is withdrawn. The official candidate
   definition is Path A: a post-T fix commit that adds or changes
   a regression test (after the existing exclusion list). Linked
   issues may be recorded as metadata; they are not required, and
   a missing bug label does not disqualify a Path A item. Reason:
   the training-only smoke found Path B empty because many
   closed, bug-titled issues were unlabelled, while Path A still
   produced candidates.
2. **Metric.** k = 20 and margin = 0.10 are confirmed and are no
   longer an open choice (they may still be changed only by a new
   decision record before freeze).
3. **Split.** `Unidata/cftime` and the hash-based training /
   evaluation split stay unchanged. Repositories will not be
   swapped after outcomes are seen.
4. **Cut T** remains `2024-01-01T00:00:00Z`.
5. **Regions.** C-extension fallback (file-level) regions stay
   excluded from the primary function-level metric.
6. **Independent review.** A separate agent — not the
   implementing or scoring agent — re-verifies about 20 attributed
   fixes without seeing scores, after a rehearsal on training
   repositories first.

This amendment does not freeze E101 and does not authorise
evaluation-repository clones, outcome counts, or scores.

## Amendment of 2026-11-29 (DR-007)

Kevin approved three pre-freeze amendments, with values fixed
from the training-only census in
[E101-training-census.md](E101-training-census.md) and recorded
in [DR-007](../decisions/DR-007-e101-floor-fallback-cap.md)
*before* the amended rerun. Cut T, k = 20, margin 0.10, and the
hash split are unchanged. Evaluation repositories remain
untouched. Prior wording is kept in the sections below and
marked.

1. **Floor.** The minimum attributed Path A items for an
   evaluation repository to enter the official mean is **10**,
   not 15. If fewer than three evaluation repositories meet that
   floor, the official result remains **inconclusive**, not a
   pass. Rationale: 10 is the smallest drop from 15 that would
   have admitted the training near-miss (shapely, 11) without
   treating 3–5 item repositories as adequate.
2. **Fallback attribution.** Where span-intersection line
   mapping fails on a Path A Python source file that exists at
   T, a conservative qualname match may credit a pre-T region:
   exact qualified name first; otherwise a unique-leaf match in
   the same file (the last dotted component is unique among T
   regions in that file and among changed functions in the
   commit-file). Unique-leaf counts toward totals only if a
   pre-stated training precision check is at least 0.80. Files
   introduced after T, C-extension hunks, and test-only commits
   are not recovered this way.
3. **Per-commit cap.** After line mapping and fallback, at most
   **8** pre-T primary regions are credited per Path A commit,
   chosen by intersection size, then span before fallback, then
   `(path, qualname, start_line)`. This clips the training
   outliers (34 and 24 regions) and leaves the observed
   non-outlier maximum (8) intact. Weights of 1/*n* are not
   used, because they would not reduce binary precision@20
   inflation.

This amendment does not freeze E101 and does not authorise
evaluation-repository clones, outcome counts, or prospector
scores.

## Amendment of 2026-11-30 (DR-009)

Kevin approved the tighter existed-at-T rule on 2026-11-30.
[DR-009](../decisions/DR-009-e101-existed-at-t-and-tightening.md)
is recorded before the DR-009 training rerun. The consolidated,
reviewer-facing rule text is
[E101-path-a-rules.md](E101-path-a-rules.md); verification
reviewers read that file only. Cut T, k = 20, margin 0.10, the
hash split, the floor of 10, and the cap value of 8 are
unchanged. Evaluation repositories remain untouched.

1. **Existed at T by blame.** The primary region is credited
   only if the identically named function in the parent tree
   contains a deleted or modified line whose plain `git blame`
   names a commit authored before T and reachable from the T
   snapshot. Pure-insertion fixes are not credited (known bias).
   No fall-through to secondary regions.
2. **Fallback** only on an identical fully qualified name; the
   unique-leaf form is withdrawn.
3. **Typing-only per function:** the primary function's own
   change must not be typing- or docstring-only.
4. **Rename-aware tests:** renamed or moved tests and cases do
   not count as new (net new test functions; pooled assertions).
5. **Fix message anchored** to the effective subject, or a
   closing keyword with `#N`.
6. **Security exclusion broadened** (security, vulnerability,
   CVE, GHSA, advisory, exploit, sandbox, sanitize, injection,
   arbitrary code / code execution, malicious), including linked
   issue and PR titles and labels for post-T candidates.
7. **Scope:** API / compatibility fixes stay in Path A and are
   reported as a sub-category, not excluded.

## Amendment of 2026-11-29 (DR-008)

*(Prior wording of this box, retained: "Proposed tightening
(DR-008, not adopted)". That draft is no longer in force.)*

Kevin approved adopting
[DR-008](../decisions/DR-008-proposed-verification-tightening.md)
in full. A training-only blinded review of the first 20-item
rehearsal had reached 13 confirmed, 4 rejected, and 3 unsure
(65%), below the 90% agreement threshold. The six tightening
rules are now official Path A / attribution rules. Cut T,
k = 20, margin 0.10, the hash split, the floor of 10, and the
cap value of 8 are unchanged. Evaluation repositories remain
untouched. Prior wording is kept in the sections below and
marked. This amendment was recorded before the DR-008 training
rerun. That rerun is in
[E101-training-census-dr008.md](E101-training-census-dr008.md).

1. **New test or new assertion.** Path A requires a new test
   function, a new parametrize case, or a new assertion, not
   merely a changed test path. Signature-only and
   expected-count-only test edits do not qualify. The
   operational AST (and parse-fallback) checks are in DR-008.
2. **Typing / typo / refactor / keyword-only.** Typing- or
   comment-only diffs, identifier-rename-only diffs, typo-only
   string edits with a typo message, and commits whose only
   fix signal is a message keyword (including enhancement
   "Fixes #N") are excluded.
3. **Code that existed at T.** A region is credited only if
   the commit changes code that existed at T (span-backed
   mapping, or fallback only when the function already existed
   in the parent tree, not a newly introduced function).
   Completing a post-T feature in a pre-T span remains a
   recorded residual.
4. **ReDoS excluded.** Exponential-backtracking and ReDoS
   fixes are excluded as security/performance-adjacent.
5. **Author date.** A commit is post-T only if its author date
   is at or after T and it is not an ancestor of the T
   snapshot. The T snapshot itself is still the last
   default-branch commit with committer date before T.
6. **Primary-region credit.** After fallback and the cap of 8,
   only the primary region (largest intersection, then span,
   then `(path, qualname, start_line)`) is an official
   positive. The cap is retained as a backstop and does not
   bind under this rule.


## Question

On selected public Python libraries in the non-security,
non-safety-critical numerical and data-correctness scope, does a
pre-registered composite of features computed only from history
before a frozen cut T rank regions so that later *independently
verified useful maintenance* appears in the top-k nominations
more often, by a pre-registered margin, than the best of a
pre-registered baseline set?

## Repository set and split

The inclusion criteria, the verified facts, the exclusions, and
the assigned roles are in
[`E101-repo-candidates.md`](E101-repo-candidates.md) and
[`data/e101-repos.json`](../data/e101-repos.json).

**Split rule (fixed before any outcome was counted):**

1. Form the included set of 12 repositories listed in that file.
2. For each repository, compute the SHA-256 hex digest of the
   UTF-8 bytes of its canonical `owner/name` string in lowercase.
3. Sort the twelve repositories by that digest, ascending.
4. The first eight are **training** repositories. The last four
   are **evaluation** repositories.

The split does not use stars, size, issue volume, or any post-T
outcome. Evaluation repositories are frozen and unscored. Their
post-T outcomes must not be inspected for feature work, weight
iteration, tightening of this protocol, or any decision that
could be gamed by knowing the labels. Training-only smoke counts
are labelled as such and do not decide the official result.

## Cut T

For every included repository, **T = `2024-01-01T00:00:00Z`**.

The instrument may use the default-branch tree and the commit
graph strictly before T. Post-T history is used only to identify
and attribute verification artifacts.

A single calendar cut is used so that T is not fitted to each
repository's outcome rate or activity quantile. All twelve
selected repositories have default-branch commits before
2021-11-29, so the pre-T window is more than two years (in fact
more than five years of project history). As of this design date,
the post-T window is just under three years.

Changing T requires a protocol revision before freeze, still
without evaluation-repo outcome inspection.

## Region unit

At the default-branch snapshot immediately before T:

- A **region** is a Python function or method span (including
  `async def`), identified by path, qualified name, and start and
  end line in that tree.
- Nested functions are separate regions.
- Classes are containers, not scored units, except when a class
  body has no extractable methods; those rare cases are recorded
  and excluded from the primary function-level metric.
- Test files, documentation, examples, and generated vendored
  corpora are not candidate regions. They may be used as feature
  *sources* (for example test co-change).
- For non-Python sources in the same repository (C, C++, Cython),
  attempt a function-span parse. If that parse fails, the file is
  a fallback file-level region and is **excluded from the primary
  function-level metric**. A file-level appendix may be reported
  later; it does not decide the official result unless a freeze
  decision explicitly promotes it.

  **Amendment (DR-006):** This exclusion is confirmed. C-extension
  fallback regions are not promoted into the official P@20.

Ties in any ranking are broken by `(path, qualname, start_line)`
lexicographic order.

## Features (pre-T history only)

All features are computed from the pre-T commit graph and the
tree at T. No post-T file, issue, label, or test may enter a
feature. The starting set, carried from the E001/E003 line of
work, is:

| Feature | Direction (provisional) | Definition (pre-T) |
| --- | --- | --- |
| `churn` | higher → more nominated | Pre-T commits (and, as a recorded variant, added-plus-deleted lines) whose hunks intersect the region's T span. |
| `co_change` | higher → more nominated | How often the region changes in the same pre-T commit as at least one other non-test region, summarised as a rate or count (the exact summary is fixed on training data before freeze). |
| `fix_after_change_lag_region` | higher → more nominated | Region-scoped fix-after-change lag: time from a pre-T change in this region to a later pre-T fix whose hunks intersect the same T span (span intersection, as in DR-003 / DR-004). Published file-level lag may be computed for comparison; it is not the primary lag feature. |
| `coverage_gap` | higher gap → more nominated | One minus a test-touch rate: the share of pre-T commits that change the region and also change a test file associated with the same module or package. |
| `assertion_density` | higher density → less nominated | Assertion-like statements per line in pre-T co-changed test files for the region, or zero if there are none. |

Weights and any scaling (for example within-repo z-scores) may be
iterated on **training repositories only**. Evaluation
repositories must not be used to fit weights. Until a later
freeze decision, there is no official E101 weight vector.

## Outcome: independently verified useful maintenance

A post-T event counts as a **verified useful-maintenance item**
only if it has a verification artifact, under one of these two
paths:

- **Path A.** A post-T commit (or the squash commit of a merged
  pull request) that (i) is classified as a bug fix and (ii) adds
  or changes a regression test (a test file in a recognised test
  path, or a new assertion in an existing test).
- **Path B (original text, withdrawn as an official path by
  DR-006).** A post-T commit linked to a closed GitHub issue
  that carries a bug-like label (`bug`, or a clearly equivalent
  project label such as `defect` or `type: bug`), and that commit
  (or its pull request) adds or changes a test as in Path A.

**Amendment (DR-006):** Path B's bug-label requirement is
dropped. Official candidates are Path A only. A linked closed
issue may be recorded for the verification sample; it is not
required, and lack of a bug-like label does not disqualify a
Path A item.

**Amendment (DR-008):** "Post-T" for official Path A means
author date at or after T, and the commit is not an ancestor
of the T snapshot. "Adds or changes a regression test" means
a new test function, a new parametrize case, or a new
assertion under the DR-008 operational checks, not merely a
changed test path. Typing, typo, and rename-only product
diffs, message-keyword-only fixes, and ReDoS /
catastrophic-backtracking commits are excluded. Details are
in DR-008.

"Classified as a bug fix" for Path A means the commit or pull
request message matches a fix-like pattern (`fix`, `bug`,
`regression`, `closes #N` / `fixes #N` and similar) and is not
excluded below. Message matching is a noisy proxy; the
independent-verification sample exists to discipline it.
(Original sentence also credited Path B for that discipline;
that part is withdrawn by DR-006.)

Several items may attach to one region. A region is **positive**
for precision@k if at least one item is attributed to it.

### Exclusion list

The following are **not** verified useful-maintenance items, even
if they change a test:

- Security-labelled issues or commits (labels or text that mark a
  CVE, advisory, or security fix). These are out of charter scope.
- Dependency bumps and lockfile-only or vendored-pin updates,
  including bot-driven version bumps.
- Formatting, lint, or refactor-only changes with no behavioural
  test intent (for example a commit that only applies black/ruff
  or renames a symbol).
- Documentation-only, typo-in-comment, or changelog-only commits.
- Bot commits (Dependabot, Renovate, pre-commit-ci, github-actions
  bot, allcontributors, and clearly equivalent automation).
- Feature work, performance work, or pure test-infrastructure
  changes that are not tied to a bug fix under Path A (original text said "Path A or Path B"; Path B was withdrawn as an official path by DR-006).

Ambiguous cases are recorded and default to **exclusion** for the
official label set, unless the independent verifier later agrees
they meet the definition.

**Amendment (DR-008):** The typo, refactor, and performance /
security exclusions above are operationalised as in DR-008
(typing/comment-only, rename-only, typo-only strings,
message-keyword-only fix signals, and ReDoS / exponential
backtracking). Feature work whose only fix signal is
`Fixes #N` is excluded.

## Attribution of post-T fixes to pre-T regions

Each verified item is attributed to one or more pre-T regions by
**span intersection**:

1. Take the post-T fix hunks that change non-test source.
2. Map those lines backward to the tree at T, using `git blame`
   / copy-detection (an SZZ-style step) for deleted or replaced
   lines, and path-plus-line mapping for lines that still exist.
3. A pre-T region is attributed the item if the mapped lines
   intersect that region's span at T.

Known failure modes, which must be reported rather than wished
away:

- **SZZ / blame error:** the last change to a deleted line may be
  a refactor, a format pass, or a later edit, not the introducing
  change.
- **Squash merges:** GitHub squash commits tangle unrelated diffs
  and drop intermediate history, causing over-attribution.
- **Renames and moves:** a function moved or renamed after T may
  be missed or attributed to a neighbour.
- **Tangled commits:** one "fix" commit touches many regions;
  span intersection will credit all of them.
- **Implicit fixes:** a behaviour changes without an explicit
  bug-fix message or issue, so the item is never labelled.
- **Rewritten history:** force-pushes, imported histories, and
  filter-repo copies break blame.
- **C-extension gaps:** unparsed native functions are absent from
  the primary metric (see region unit).

These failure modes are a reason for the independent-verification
sample and for caution in claims. They are not a reason to treat
a score as ground truth.

**Amendment (DR-007):** A conservative qualname-style fallback
(exact, then unique-leaf with a 0.80 training precision gate)
may attribute a Path A file when line mapping fails, and at most
8 regions are credited per commit. Details are in DR-007. These
rules do not remove the failure modes above.

**Amendment (DR-008):** Fallback is narrowed: exact-qualname and
unique-leaf may credit a T region only if the changed function
already existed in the parent tree (no newly introduced
function crediting a pre-T namesake or unique leaf). After the
cap of 8, only the primary region is an official positive.
The cap value is unchanged and is a backstop. A residual
remains: a post-T defect in a function that existed at T can
still map to the pre-T span.

## Baselines

All baselines use only pre-T information and the same region set,
k, and tie-break as the prospector:

1. **Random.** A seeded permutation of regions. The seed is
   derived from a pre-registered string that does not include
   post-T information or evaluation outcomes (the exact seed
   formula is fixed at freeze, on the pattern of E001's random
   baseline, without leaking evaluation-repo names into a
   shared config hash in a way that couples runs).
2. **Churn-only.** Rank by `churn`, descending.
3. **File-size-only.** Rank by the line count of the containing
   source file at T, descending (regions in the same file share
   this score and then tie-break).
4. **Recency-only.** Rank by the author timestamp of the most
   recent pre-T commit that intersects the region, most recent
   first.
5. **Last-modified-by-bugfix.** Rank by the author timestamp of
   the most recent pre-T commit that intersects the region *and*
   would itself meet Path A (original text said "Path A or Path
   B"; Path B was withdrawn by DR-006) if the cut were ignored
   and the same operational definition were applied entirely
   within pre-T history. Regions with no such pre-T fix fall
   last, then tie-break.

No baseline may be added after evaluation scoring.

## Metrics, margin, and decision rule

Let R be the evaluation repositories that meet the minimum
outcome floor below. Macro-averages give each such repository
equal weight.

- **k = 20.** The top 20 nominated regions per repository
  (or all regions if a repository has fewer than 20 candidate
  regions, which is not expected).
- **Primary metric:** mean precision@20 over R. Precision@20 is
  the fraction of the top-20 regions that are attributed at least
  one verified useful-maintenance item.
- **Effort-normalised co-metric:** V(20) / 20, where V(20) is the
  number of verified items attributed to those top-20 regions
  (an item counts once per region it is attributed to). This can
  exceed 1 when a region has several items. It is always reported.
  It does not decide the official pass/fail unless a freeze
  decision explicitly promotes it.
- **Margin:** 0.10 on the primary metric.
- **Decision rule:** the official result is a **pass** only if

  `(mean P@20 of the frozen prospector) − (mean P@20 of the best
  pre-registered baseline) ≥ 0.10`.

  Otherwise it is a **fail** (a recorded negative). If fewer than
  three evaluation repositories meet the outcome floor, the
  official result is **inconclusive**, not a pass; per-repository
  figures are still published.

The margin is 0.10, not E001's 0.15, because this is a new
pre-registration on noisier real labels, not a change to E001.
**Amendment (DR-006):** This pair (k = 20, margin = 0.10) is
confirmed and is no longer an open choice. It must still not be
changed after any evaluation repository is scored, and any
pre-freeze change still needs a new decision record. (Original
sentence: "This pair (k = 20, margin = 0.10) is an open choice
until an E101 freeze.")

## Uncertainty

Report 95% percentile confidence intervals from 10,000
repository-level bootstrap resamples of R, including a paired
interval on the difference versus each baseline. With only four
evaluation repositories these intervals will be wide. They are
reported honestly; they do not replace the margin rule above, and
they do not authorise a post-hoc "the CI includes the margin"
pass.

## Minimum verified outcomes

Each evaluation repository must have at least **15** verified
useful-maintenance items under the operational definition,
attributed to at least one pre-T region, before it enters the
official mean. Repositories below the floor are still reported
individually and are excluded from the official mean. The floor
must not be used to swap repositories after outcomes are seen;
the hash split stands.

**Amendment (DR-007):** The floor is **10** attributed Path A
items, not 15. The inconclusive rule (fewer than three
evaluation repositories meeting the floor ⇒ inconclusive, not a
pass) is unchanged. Original sentence above is retained.

## Independent-verification plan

After attribution is frozen and **before or alongside** official
scoring, but without showing any prospector or baseline scores to
the verifier:

- A person, or a separate agent that has not seen the scores,
  re-judges a sample of attributed (repository, commit, region)
  triples: "does this meet the operational definition?"
  (yes / no / unsure).
- The sample is drawn stratified by evaluation repository, using
  a pre-registered seed, of size **min(30, 25% of all attributed
  evaluation items)**, with a floor of 15 if at least 15 items
  exist.

  **Amendment (DR-006):** The official reviewer is a *separate
  agent* (not the implementing or scoring agent), looking at
  about 20 attributed fixes, without scores. A rehearsal is run
  first on training repositories. The size formula above is the
  original text; the planning target is now about 20 items.
- Agreement threshold: Cohen's κ ≥ 0.70, *or* simple yes/no
  agreement ≥ 90% after treating "unsure" as a disagreement with
  a "yes" official label (and as agreement with a "no," because
  official labels already default ambiguous cases to exclusion).
- Disagreements are tabulated. If the threshold is missed, official
  labels may be revised only under a new decision record. Already
  published official scores would be invalid and must not be
  quietly patched.

**Amendment (DR-006):** A training-only rehearsal of this review
*is* required before freeze (original text: "may be run"). The
implementing agent prepares a blinded sample sheet and does not
carry out or dispatch the review.

## What is out of scope

- Security and safety-critical code, and any claim that would
  need a security or safety review.
- Reopening E001, moving `e001-frozen`, or rescoring seeds 1–10.
- Scoring evaluation repositories in this design-and-setup round.
- Creating an E101 freeze tag in this round.
- Copyleft or non-permissive repositories, private repositories,
  and repositories included only because they are famous.
- Using a large language model as an official scorer unless a
  later decision pre-registers that instrument and its leakage
  controls.
- Agent-driven automatic repair as an official outcome.

## Threats to validity

- **Label noise.** Commit messages and issue labels are
  inconsistent; Path A will both over-count and under-count.
- **SZZ and span-intersection error.** See attribution failure
  modes. Over-attribution inflates baseline and prospector alike,
  but not necessarily equally.
- **GitHub squash merges and rewritten history.** Especially in
  repositories that squash by default.
- **Popularity and selection bias.** The set is English-language,
  GitHub-hosted, permissively licensed, mid-size, and already
  test-and-issue rich. Results will not represent sparse or
  private projects.
- **Contamination.** These repositories are public and may have
  appeared in training data for models used to write code or to
  discuss fixes. This design does not use an LLM as the official
  scorer; contamination remains a threat if one is added later,
  and a softer threat for human or agent review that recalls
  well-known bugs.
- **C-extension and generated-code gaps.** Function-level
  coverage of native modules will be incomplete.
- **Time-varying process.** A 2024-01-01 cut may straddle a
  project's tooling or squash-merge policy change.
- **Low statistical power.** Four evaluation repositories and a
  floor of 15 items may produce an inconclusive official result.

  **Amendment (DR-007):** The floor is 10, not 15. With only
  four evaluation repositories the inconclusive risk remains and
  is still reported honestly.
- **Outcome rarity.** If verified artifacts are scarce, precision@20
  will be low for every method and the margin will be hard to meet
  honestly.

## This round (design and setup only)

Delivered with this design:

- This protocol, and [DR-005](../decisions/DR-005-real-repo-replay.md).
- The verified candidate list, split, and exclusions.
- A feasibility smoke test that counts post-T verified-candidate
  items on one or two **training** repositories only, and
  extracts a small sample of pre-T features there. No model is
  scored. Evaluation repositories are not cloned for outcomes
  and are not scored. Training-only counts:
  [E101-smoke-training.md](E101-smoke-training.md).

A later freeze decision is required before any official E101
result.
