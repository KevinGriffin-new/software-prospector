# E101 official Path A and attribution rules (consolidated)

- **In force from:** 2026-11-30 (America/Vancouver, UTC-7)
- **Sources:** DR-005, DR-006, DR-007, DR-008, DR-009 (decision records under `decisions/`)
- **Purpose:** This is the standalone rule text that a separate verification reviewer reads. It contains rules only. It deliberately contains no counts, scores, ranks, review outcomes, or history of earlier reviews. Where this file and an earlier record differ, the latest decision record (DR-009) governs and this file states it.

Ambiguous cases default to **exclusion** from the official label set.

## 0. Fixed parameters

- **Cut T:** `2024-01-01T00:00:00Z`.
- **T snapshot:** the last default-branch commit whose *committer* date is strictly before T. The tree at T is the tree of that commit.
- **Region:** a Python function or method span (`def` / `async def`, including methods and nested functions) in a candidate source file of the T tree, identified by its fully qualified name (`Class.method`, `outer.inner`) and its line span at T. Test files, documentation, examples, benchmarks, CI/tool scripts, `setup.py`, `conftest.py`, `noxfile.py`, `versioneer.py`, and C / C++ / Cython files are not candidate source files.

## 1. Post-T membership

A commit is a post-T outcome candidate only if its **author date** is at or after T **and** it is not an ancestor of the T snapshot. Merge commits are not candidates; a single-parent squash or "Merge pull request" commit is an ordinary commit.

## 2. Classified as a bug fix (message rule)

Let the *effective subject* be the commit subject line, except that when the subject is a GitHub merge line (`Merge pull request #N from …` or `Merge branch …`), the effective subject is the first non-empty line of the body (the pull-request title).

The commit is classified as a bug fix only if at least one holds:

1. The effective subject contains one of the words `fix`, `fixes`, `fixed`, `fixing`, `bugfix`, `bug-fix`, `hotfix` (whole words, any case), or the word `regression` where it is **not** immediately followed by `test`, `tests`, or `testing`.
2. Any line of the message contains a GitHub closing keyword followed by an issue number: `close`, `closes`, `closed`, `fix`, `fixes`, `fixed`, `resolve`, `resolves`, `resolved`, then optional `:`, then `#N`.

A fix-like word that appears only in the body (for example "Add regression tests" in a body paragraph) does **not** classify the commit as a fix.

## 3. Exclusion list

A commit is excluded, even if it changes tests, when any of these hold:

- **Security.** The subject or body matches any of: `security`, `vulnerability` / `vulnerabilities` / `vulnerable`, `CVE` (with or without a number), `GHSA-…`, `advisory`, `exploit` (any suffix), `sandbox` (any suffix, including "sandbox escape"), `sanitize` / `sanitise` / `sanitizer` / `sanitization` (any suffix), `injection`, `arbitrary code`, `code execution`, `malicious` (whole words, any case). For post-T candidates the same pattern is applied to the **title and labels** of every same-repository issue or pull request referenced as `#N` in the message (issue and PR bodies are not scanned, because templates carry boilerplate security wording).
- **ReDoS / backtracking.** The message matches `redos`, `re-dos`, `catastrophic backtracking`, or `exponential backtracking`.
- **Dependency bumps** and lockfile-only or vendored-pin updates, including bot version bumps.
- **Formatting / lint** commits (autoformat, reformat, apply or run black / ruff / isort, `STY` prefix, and similar).
- **Documentation-only, changelog-only** commits.
- **Bot commits** (Dependabot, Renovate, pre-commit-ci, github-actions, allcontributors, and equivalent automation).
- **Typing / comment / docstring only.** After stripping annotations, typing imports, `TYPE_CHECKING` blocks, `typing.cast(...)` wrappers, and docstrings, every changed non-test Python file is unchanged.
- **Identifier-rename only.** After that stripping, every changed non-test Python file is unchanged once all identifiers are replaced by a placeholder.
- **Typo-only strings.** The only product change is to string constants and the message mentions a typo or spelling fix.
- **Message-keyword-only fix signal.** After removing typo/typing/refactor phrases, enhancement/feature phrases, and issue-closing tokens from the message, nothing fix-like remains, and either the product change is near-cosmetic or the subject reads as an enhancement, refactor, rename, or class extraction.
- **Feature, performance, or pure test-infrastructure work** not tied to a bug fix.

## 4. New test or new assertion

The commit must change at least one test path, **and** across the commit's changed test files at least one of the following must hold. Comparisons are between each test file's pre-image and post-image. A test file that git's rename or copy detection reports as renamed or copied takes its source file as its pre-image; a genuinely new test file has an empty pre-image. Line numbers are ignored.

- **A1. Net new test function.** Count test functions (`def test…` or `def …_test`, keyed by file and fully qualified name) present after but not before (*N*), and present before but not after (*R*), over all changed test files. A1 holds only if *N* > *R*. A renamed or moved test function therefore does not count as new.
- **A2. New parametrize case.** A `@pytest.mark.parametrize` case (keyed by file, argument names, and the case expression) that did not exist before in that file. Renaming the decorated function does not make its cases new.
- **A3. New assertion.** Pooled over the commit's changed test files, a new assertion shape exists that is not explained by renaming identifiers or editing literals in existing assertions. Changing an expected count or string in an otherwise identical assertion, or moving an assertion between files, does not qualify.
- **A4. Unparseable test file.** If a test file does not parse, a line-based fallback applies to that file: net new `def test_…` names (after more than before), or a new assertion-like line after literals are replaced.

Signature-only edits, expected-value updates, and test retouches that follow a rename do not qualify.

## 5. Attribution to one pre-T region

1. **Span mapping.** Deleted or modified (pre-image) lines of the fix in non-test candidate Python files are mapped back to the T tree by line mapping along the file's history (following renames). A T region whose span contains a mapped line is a candidate region.
2. **Fallback (identical fully qualified name only).** Where a Path A Python file that exists at T has no span-mapped region, a T region may be a candidate only if a changed function in that file has the **identical fully qualified name** as the T region, and that function already exists in the commit's parent tree. A function with the same short name in a different class, or a function first added by the commit, is never matched.
3. **Primary region.** Among candidate regions (at most 8 per commit), only one is credited: the largest number of mapped pre-image lines inside its T span, then the larger T span, then `(path, qualname, start_line)`. Fallback candidates have zero mapped lines and lose to any span-mapped candidate.
4. **Existed-at-T check on the primary region.** The primary region is credited only if, in the commit's parent tree, the function with the identical fully qualified name contains **at least one deleted or modified line** of this commit whose `git blame` at the parent commit points to a commit that is an ancestor of the T snapshot and whose author date is before T. Plain blame is used (no whitespace-ignore, move, or copy detection).
   - A fix that **only inserts** lines into the function (no existing line in it is deleted or modified) is not credited.
   - If no parent-tree function has the identical fully qualified name, the region is not credited.
5. **Non-cosmetic primary change.** The primary region is credited only if the function's own change is not typing-, annotation-, cast-, or docstring-only after the same stripping as in section 3.
6. **No fall-through.** If the primary region fails 4 or 5, the commit is unattributable. A secondary candidate region is not promoted in its place.

Files introduced after T, C / C++ / Cython hunks, and test-only commits are unattributable.

## 6. Scope

Within the selected libraries, Path A does not impose a separate numerical-domain test. A bug fix that repairs incorrect behaviour of library code — wrong values, broken invariants, silent data loss or corruption, wrong return types, crashes on valid input, ignored or mishandled arguments, and broken API or compatibility contracts — is in scope if it satisfies sections 1–5. Security hardening is out of scope (section 3). A change with no observable effect on results or behaviour is not a bug fix.

## 7. What a reviewer judges

For each sampled item, using the repository history:

- **(a) Genuine bug fix, not excluded.** The commit fixes a real defect with an observable effect, and nothing in section 3 applies.
- **(b) New test.** The commit adds a test function, parametrize case, or assertion that exercises the fix (section 4).
- **(c) Defect present at T, and region reasonable.** The defective code existed in the T snapshot (the defect was not introduced after T), and the listed primary region is a reasonable place to credit the fix (section 5).

Verdict: **yes** only if (a), (b), and (c) all hold; **no** if any clearly fails; **unsure** otherwise.
