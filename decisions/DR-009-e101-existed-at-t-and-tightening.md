# DR-009: E101 existed-at-T blame rule and further Path A tightening

- **Date:** 2026-11-30
- **Timezone:** America/Vancouver (UTC-7)
- **Status:** Accepted at Kevin's direction on 2026-11-30 ("Go with the tighter rule 3"). Still design only; E101 is not frozen and has not been scored.
- **Related:** [DR-005](DR-005-real-repo-replay.md), [DR-006](DR-006-e101-pre-census-defaults.md), [DR-007](DR-007-e101-floor-fallback-cap.md), [DR-008](DR-008-proposed-verification-tightening.md), [E101](../experiments/E101-real-repo-replay.md), [consolidated rules](../experiments/E101-path-a-rules.md)
- **Amends:** DR-008 rule 3 (C1–C3), DR-008 rule 1 (A1–A4), DR-008 rule 2 (B1 scope), the Path A fix-message rule, the security exclusion, and the DR-007 fallback forms. It does **not** change cut T, k = 20, the 0.10 margin, the hash split, the floor of 10, the cap value of 8, author-date membership (DR-008 rule 5), primary-region credit (DR-008 rule 6), or the agreement thresholds.

This record is committed **before** the training-only rerun under DR-007 + DR-008 + DR-009. Evaluation repositories (`Unidata/cftime`, `hgrecco/pint`, `mpmath/mpmath`, `zarr-developers/zarr-python`) remain untouched.

## Context

A second separate-agent blind review of a fresh 20-item training sample drawn under DR-008 agreed with the automated Path A labels on 12 of 20 items (60%), below the pre-registered 90% threshold. Six of the eight rejections had the same cause: the fix was real, but the defect it fixed was introduced after T. DR-008 rule 3 only checks that a changed line or function lies in a region that existed at T, not that the *defective code* existed at T. DR-008 had listed this as a residual; the review showed it is the dominant failure.

The reviewer also found smaller gaps: security hardening (sanitiser / sandbox) passed because only ReDoS had an operational check; the fix-message pattern matched "regression" anywhere in the body ("Add regression tests"); B1 (typing-only) was applied per file rather than to the credited function; A1 counted a renamed test function as new; and unique-leaf fallback credited a same-named method in a different class. Three confirmed items were API, operator-contract, or interop fixes rather than strictly numerical or data defects; the reviewer confirmed them but flagged scope drift.

Kevin approved the tighter rule 3 on 2026-11-30. The other tightenings below were specified with that approval and are recorded here, in full, before any rerun.

## Decision

The operational rule text that a verification reviewer reads is in [`experiments/E101-path-a-rules.md`](../experiments/E101-path-a-rules.md). That file is rules only. It contains no counts, scores, or review history. The binding changes are:

### 1. Rule 3 tightened: blame-at-cut on the primary function (replaces DR-008 C1–C3 as the existed-at-T test)

After span mapping, fallback, the cap of 8, and primary-region selection (DR-008 rule 6), the primary region is credited only if:

- in the commit's **parent tree**, the function whose fully qualified name is **identical** to the credited region's qualname (in the parent path that maps to the region's T path) contains **at least one deleted or modified line** of this commit (a `-` line in `git diff -U0 --find-renames --find-copies parent commit`), and
- `git blame --porcelain` at the parent commit, for at least one such line, names a commit that (i) has **author date before T** and (ii) is an **ancestor of (or equal to) the T snapshot**.

Plain blame is used: no `-w`, no `-M` / `-C` move or copy detection (git still follows whole-file renames). A line reformatted or moved after T therefore blames to a post-T commit and does not count. This is the conservative direction.

Condition (ii) is added to the author-date wording so that a backdated commit merged after T cannot satisfy the rule; it only narrows.

**No fall-through.** If the primary region fails, the commit is unattributable (reason `primary-no-pre-T-blamed-line`). A secondary candidate region is not promoted in its place, because that would rescue commits after seeing that their best region failed.

**Pure-insertion fixes are excluded.** A fix that only inserts lines into the function (a new guard, a new branch, a missing `return`) without deleting or modifying any existing line in it has nothing to blame and is not credited. **Known bias:** this under-counts a real class of fixes (missing-check defects), and does so unevenly across repositories and code styles. It is accepted as the price of a deterministic existed-at-T test and must be reported alongside any E101 result.

**Residual still not closed:** blame identifies the last change to the modified line, not the origin of the defect. If a post-T commit introduced the defect by removing or changing *other* code (for example deleting a pre-T safeguard), and the fix then edits a pre-T line, the rule still credits it. Behaviour-neutral "internal" fixes with no observable effect are also not detected mechanically. Both remain reasons for independent verification.

### 2. Fallback attribution only on identical fully qualified name

The DR-007 unique-leaf fallback form is **withdrawn**. Fallback may credit a T region only when a changed function has the identical fully qualified name as the T region and already exists in the parent tree (DR-008 C2 is retained; C3 is removed). Because every fallback region also has to pass rule 1 above, a fallback credit additionally needs a pre-T blamed line in the identically named parent function.

### 3. B1 typing-only judged per credited function

In addition to the commit-level B1–B4 checks, the primary region is credited only if its function's own change is not typing-, annotation-, `cast(...)`-, or docstring-only: the parent-image function and the post-image function with the identical qualname are compared after B1 stripping. If they are equal, the commit is unattributable (reason `primary-typing-only`). No fall-through.

### 4. A1 / A2 / A3 rename-aware

- Each changed test file's pre-image is its git rename or copy source when git reports one (`--find-renames --find-copies`, the same detection used for attribution), else the same path in the parent, else empty.
- **A1:** over all changed test files of the commit, let *N* be the number of test functions (keyed by file and fully qualified name, with renamed files mapped to their new path) present after but not before, and *R* the number present before but not after. A1 holds only if *N* > *R*. A renamed or moved test function is paired against the removed one and does not count. (A rename that also adds a different new test still passes, via *N* > *R* or A2/A3.)
- **A2:** parametrize cases are keyed by file, argument names, and case expression, without the function name, so renaming a parametrized test does not make its cases new.
- **A3:** assertion skeletons are pooled across the commit's changed test files, so an assertion moved between files is not new. The DR-008 one-to-one rename/literal test is otherwise unchanged.
- **A4** (parse fallback) applies per file with the same rename mapping, and its name test uses the same net-count rule.

### 5. Fix-message rule anchored

The fix classification no longer matches anywhere in the message. A commit is a fix only if:

- the **effective subject** (the subject, or for a `Merge pull request #N …` / `Merge branch …` subject, the first non-empty body line) contains `fix`, `fixes`, `fixed`, `fixing`, `bugfix`, `bug-fix`, or `hotfix`, or contains `regression` not immediately followed by `test`, `tests`, or `testing`; **or**
- some message line contains a GitHub closing keyword (`close(s|d)`, `fix(es|ed)`, `resolve(s|d)`), an optional colon, and `#N`.

The word set is the same as before; this is a strict narrowing of the previous match (no new forms are admitted).

### 6. Security exclusion broadened

The previous pattern (`CVE-YYYY-N` or "security fix/advisory/patch/vulnerability") is replaced by a whole-word, case-insensitive match on any of: `security`, `vulnerability`, `vulnerabilities`, `vulnerable`, `CVE` (with or without a number), `GHSA-…`, `advisory`, `exploit*`, `sandbox*` (including "sandbox escape"), `sanitize*` / `sanitise*` / `sanitizer*` / `sanitization`, `injection`, `arbitrary code`, `code execution`, `malicious`. It is applied to the subject and body of every commit, and for post-T candidates also to the **title and labels** of each same-repository issue or pull request referenced as `#N` in the message, fetched read-only from the GitHub API and cached with a retrieval time in `data/e101-linked-issues-training-dr009.json`. Issue and PR **bodies are not scanned**, because issue and PR templates carry boilerplate security wording that would exclude unrelated work; this is a recorded limit. A reference that cannot be fetched is recorded as unavailable and does not exclude. Pre-T Path A commits (used only by the last-modified-by-bugfix baseline) use the message check without linked-issue lookups.

The match is deliberately broad: in a library whose public API has a `sanitize` argument, any commit message naming that argument is excluded. That over-exclusion is accepted.

### 7. Scope: API / compatibility fixes are kept and reported as a sub-category

Existing documents state the numerical and data-correctness scope at the level of the **charter and repository selection** (CHARTER.md, DR-005, the E101 question). The Path A item definition (DR-006, DR-008) does not add a numerical-domain test, and no existing document says Path A items must be numerical-only. Therefore:

- Path A scope is kept as defined. API-contract, operator-contract, return-type, argument-handling, and compatibility fixes are in scope if they meet every other rule. The consolidated rules file says so explicitly, so reviewers do not have to guess.
- Each attributed item is tagged with a deterministic message heuristic, `api_compat` (effective subject or body mentions compatibility, deprecation, API, interop, PEP 8 / synonyms / aliases, signatures, keyword arguments, or numpy/Python version support). The tag is **reported** per repository in the census, **not used to exclude**, and **not shown** on reviewer sample sheets.
- Reasoning: narrowing the domain now would be a definition change made in response to a review that confirmed those items, and would further shrink an already floor-limited pool without a pre-stated criterion. Reporting the sub-category keeps a sensitivity analysis possible. A later decision record may narrow scope before freeze; it may not do so after evaluation contact.

### 8. Blinding of rule text

The second reviewer read DR-008, whose retained "prior proposed wording" section included a paragraph summarising the first rehearsal (its verdict counts and error patterns). The reviewer reported not using it, but it is a blinding leak. From this record on:

- reviewer-facing rule text lives only in `experiments/E101-path-a-rules.md`, which contains no review history, counts, scores, or ranks;
- verification sample sheets point the reviewer to that file and to nothing else in the repository;
- decision records (including this one) carry history and are not reviewer reading.

## What is unchanged

Cut T and the T snapshot, k = 20, margin 0.10, the hash split, the floor of 10, the inconclusive rule (fewer than three evaluation repositories meeting the floor ⇒ inconclusive, not a pass), the C-extension exclusion, the cap value of 8, author-date post-T membership, primary-region selection order, ReDoS exclusion, B1–B4 at commit level, and the agreement thresholds (κ ≥ 0.70 or ≥ 90% simple agreement under the stated "unsure" treatment).

## Alternatives

1. **Keep DR-008 and accept 60%.** Rejected; the threshold is pre-registered.
2. **Blame against "ancestor of T" only, without the author-date condition, or author date only.** Both conditions are required; each closes a different hole and together they only narrow.
3. **Allow fall-through to a secondary region that passes.** Rejected as a rescue after failure.
4. **Credit pure insertions to the enclosing pre-T function.** Rejected: the insertion point says nothing about whether the defective behaviour existed at T. Recorded as a known bias instead.
5. **Narrow scope to numerical / data defects now.** Deferred (section 7).
6. **Scan linked issue and PR bodies for security wording.** Rejected because of template boilerplate; titles and labels are scanned.

## Consequences

The official training census must be rerun under DR-007 + DR-008 + DR-009 before any evaluation contact. A fresh blinded sample must be drawn from the new official attributed set under a new seed, excluding every commit from the first two rehearsal samples; if fewer than 20 remain, all are taken and the shortfall is stated. The new sheet points reviewers only to the consolidated rules file. If fewer training repositories meet the floor of 10, or none do, that is a recorded feasibility result; the rules will not be loosened to rescue the floor or the agreement rate.
