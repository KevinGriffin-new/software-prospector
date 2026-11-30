# E101 training-only feasibility smoke test

- **Date:** 2026-11-29
- **Status:** Training only. No prospector or baseline was scored.
  Evaluation repositories were not cloned and were not inspected
  for outcomes.
- **Cut T:** `2024-01-01T00:00:00Z`
- **Script:** [`scripts/e101_count_verified_candidates.py`](../scripts/e101_count_verified_candidates.py)
- **Machine-readable counts:** [`data/e101-smoke-training.json`](../data/e101-smoke-training.json)
- **Protocol:** [`E101-real-repo-replay.md`](E101-real-repo-replay.md)

This check asks whether the pre-registered operational definition
yields enough post-T verified-candidate *commits* on training
repositories to make a later freeze worth doing. It is not an
E101 result. Clones were kept outside this git repository and
are not committed.

Two training repositories were used:
[`dateutil/dateutil`](https://github.com/dateutil/dateutil) and
[`pyparsing/pyparsing`](https://github.com/pyparsing/pyparsing).
They were chosen, after the hash split was fixed, as mid-size
pure-Python training repositories with tests at a repository-root
`tests/` directory. The other six training repositories were not
counted in this round.

## Counts

A commit is a verified candidate if it is a non-merge, non-bot,
post-T commit that is not on the exclusion list, changes at least
one test path, and satisfies Path A (fix-like message) and/or
Path B (linked closed issue with a bug-like label). The union is
the official smoke count.

| Repository | Role | Post-T non-merge commits | Excluded (docs / format / bot) | Commits that change tests | Path A | Path B | Union |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| dateutil/dateutil | training | 143 | 18 docs-only | 62 | 16 | 0 | **16** |
| pyparsing/pyparsing | training | 548 | 38 docs-only, 1 format, 4 bot | 146 | 39 | 0 | **39** |

The pre-registered floor for an *evaluation* repository is 15
verified items after attribution. These smoke figures are still
commit counts, not yet attributed to pre-T regions, and they have
not been independently re-verified. Under that caveat:

- pyparsing is comfortably above 15 at the commit stage.
- dateutil is only just above 15. Some Path A subjects look like
  product fixes with tests (`Fix yearday=366 resolving to Dec 30
  in leap years`); others may be test-infrastructure fixes
  (`Fix test_gettz_returns_local outside of UTC`). If independent
  review or attribution drops even a few, dateutil could fall
  below the floor. That is a feasibility warning, not a reason to
  inspect evaluation repositories or to swap the hash split.

## Path B was empty

Path B looked up linked issues (2 on dateutil, 13 on pyparsing)
and found **no** closed issue that also carried a bug-like label.
A training-only spot check of those links found that many
closed, bug-titled issues and pull requests on pyparsing have
*no* labels at all, and that some dateutil links are unlabelled
or labelled by subsystem rather than `bug`. Path A is therefore
carrying the operational definition in this sample.

This is a pre-freeze choice, not a silent loosening: keep Path B
as a high-precision subset, or also accept a linked closed issue
with a test change when it has no bug label, subject to the
independent-verification sample.

## Pre-T feature sample (not a score)

On the tree immediately before T, the script parsed Python
functions and methods in candidate source files (tests, docs,
examples, CI, and `setup.py` excluded) and counted pre-T file
history with `git log --follow` (file-level churn, not the
official region-span intersection feature).

| Repository | Snapshot before T | Candidate `.py` files at T | Regions extracted from the opened files | Sampled file-level churn (min / median / max) |
| --- | --- | ---: | ---: | --- |
| dateutil/dateutil | `0586f4afa26f` | 18 | 304 (from 18 files) | 5 / 16 / 189 |
| pyparsing/pyparsing | `2a1a8e8f4bee` | 13 | 810 (from 13 files) | 12 / 18 / 467 |

Function-level spans could be parsed on these two pure-Python
trees. `dateutil` moved to a `src/` layout on 2021-07-16; without
`--follow`, pre-T churn on those paths collapsed to a single
commit. Rename and layout changes are a real feature-extraction
hazard and will need copy-detection or equivalent in the official
pipeline. pyparsing's region count is concentrated in a small
number of large modules (notably `pyparsing/core.py`).

No weights were fitted and no ranking was produced.

## Script notes

The count script takes `--repo-dir`, `--cut-t`, and optional
`--github-repo`. It hard-codes no machine paths. After a first
training run, the script was adjusted in two mechanical ways,
still on training data only: issue-reference patterns were
extended (`issue #N`, `owner/name#N`) so Path B can see those
links, and the feature sample was restricted to candidate source
plus `--follow`. Path A and union counts did not change.

## What this does not show

- It does not score training or evaluation repositories.
- It does not establish the official E101 label set.
- It does not justify changing k, the margin, or the hash split.
- It does not inspect `Unidata/cftime`, `hgrecco/pint`,
  `mpmath/mpmath`, or `zarr-developers/zarr-python`.
