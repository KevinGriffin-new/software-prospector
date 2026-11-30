# E101 repository candidates

- **Date:** 2026-11-29
- **Companion:** [`data/e101-repos.json`](../data/e101-repos.json)
- **Protocol:** [`E101-real-repo-replay.md`](E101-real-repo-replay.md)

All figures in this file were retrieved from the GitHub API
(GraphQL and REST via `gh`) on 2026-11-29, at 18:28 America/Vancouver
(the box clock, labelled MST, UTC-7). They are snapshots, not
guesses. `created_at` and `pushed_at` are stored in the JSON as
GitHub returned them (UTC, `Z` suffix). `size_kb` is GraphQL
`diskUsage` in kibibytes. `commits_before_2021_11_29` is the
default-branch history count with `until: 2021-11-29T00:00:00Z`.
Where GitHub SPDX was `NOASSERTION`, the licence file was read
and the finding is recorded.

This list and the train/eval split were fixed **before** any
post-T verified-outcome counts were taken. Evaluation
repositories must not be scored, and their outcomes must not be
inspected, in this design-and-setup round.

**Amendment (DR-006, 2026-11-29):** Kevin confirmed that
`Unidata/cftime` and this hash-based split stay unchanged.
Repositories will not be swapped after outcomes are seen. This
note does not rewrite the tables below.

## Inclusion criteria

A repository is eligible for the official twelve if all of the
following hold:

1. Public, not archived, not a thin fork used only as a mirror.
2. Primary language Python.
3. Licence is MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0, or a
   verified licence-file equivalent of those families. GitHub
   SPDX `NOASSERTION` is not accepted on its own.
4. Default-branch history includes at least one commit before
   2021-11-29 (at least five years of history relative to this
   design date).
5. Small-to-mid size: flagship libraries (NumPy, SciPy, pandas,
   scikit-learn, and similarly large trees) are out. Repositories
   with several-thousand-plus commits *and* a very large working
   tree were also held out so that later clones stay practical.
6. In the charter scope: non-security, non-safety-critical
   numerical or data correctness (units, geodesy, arrays,
   calendars, parsing, scientific data formats, geometry).
7. Observable issue and test culture: a tests directory (at the
   root or inside the package), and at least one bug-like issue
   label, plus enough issues and pull requests that fix commits
   can plausibly be linked to issues or tests. Culture filters
   used only these pre-outcome metadata; they did not use post-T
   verified-fix counts.

## Split rule

For each included repository, compute the SHA-256 hex digest of
the UTF-8 bytes of the lowercase canonical `owner/name`. Sort
those twelve digests **ascending**. The first eight repositories
are **training**. The last four are **evaluation**.

The rule does not use stars, size, activity, or any outcome. It
is recorded in `data/e101-repos.json` as `split_sha256` and
`split_rank`.

## Official included set

### Training (feature and weight iteration only)

| Repo | Licence (verified) | Language | Commits (pre-2021-11-29) | Size (KB) | Stars | Issues (closed) | PRs | Tests path |
| --- | --- | --- | ---: | ---: | ---: | --- | ---: | --- |
| [pydata/bottleneck](https://github.com/pydata/bottleneck) | BSD-2-Clause | Python | 1503 (1241) | 13916 | 1184 | 278 (228) | 351 | `bottleneck/tests` |
| [pydata/numexpr](https://github.com/pydata/numexpr) | MIT | Python | 1115 (692) | 3113 | 2550 | 414 (408) | 171 | `numexpr/tests` |
| [asdf-format/asdf](https://github.com/asdf-format/asdf) | BSD-3-Clause | Python | 5074 (2339) | 7305 | 570 | 669 (564) | 1474 | `asdf/_tests` (includes `_regtests`) |
| [pyparsing/pyparsing](https://github.com/pyparsing/pyparsing) | MIT | Python | 1735 (924) | 16384 | 2500 | 390 (354) | 290 | `tests` |
| [shapely/shapely](https://github.com/shapely/shapely) | BSD-3-Clause | Python | 2544 (1958) | 5992 | 4554 | 1329 (1129) | 1145 | `src/shapely/tests` |
| [GeospatialPython/pyshp](https://github.com/GeospatialPython/pyshp) | MIT | Python | 1102 (383) | 3864 | 1160 | 205 (196) | 266 | `tests` |
| [dateutil/dateutil](https://github.com/dateutil/dateutil) | Apache-2.0 (post-2017-12-01) plus historical BSD (licence file) | Python | 1726 (1552) | 5991 | 2650 | 786 (462) | 889 | `tests` |
| [pyproj4/pyproj](https://github.com/pyproj4/pyproj) | MIT | Python | 1755 (1277) | 29728 | 1245 | 688 (646) | 855 | `test` |

Default branches, creation and last-push timestamps, fork counts,
and observed bug-like labels are in the JSON. All eight have a
`bug` label (asdf also has `testing`; dateutil has `tests`;
pyproj has `test`; shapely also has `needs test` and related
labels). sha-256 ranks 1–8.

`dateutil` GitHub SPDX is `NOASSERTION` because the tree is
dual-licensed by era; both licences are permissive and in scope.
`asdf` sits at the high end of commit count in this set but has a
moderate working tree and issue-numbered regression tests under
`asdf/_tests/_regtests`.

### Evaluation (frozen, unscored in this round)

| Repo | Licence (verified) | Language | Commits (pre-2021-11-29) | Size (KB) | Stars | Issues (closed) | PRs | Tests path |
| --- | --- | --- | ---: | ---: | ---: | --- | ---: | --- |
| [Unidata/cftime](https://github.com/Unidata/cftime) | MIT | Python | 1329 (942) | 8306 | 99 | 166 (152) | 274 | `test` |
| [hgrecco/pint](https://github.com/hgrecco/pint) | BSD-3-Clause-style (licence file; GitHub SPDX NOASSERTION) | Python | 3075 (2077) | 5412 | 2834 | 1464 (1300) | 1034 | `pint/testsuite` |
| [mpmath/mpmath](https://github.com/mpmath/mpmath) | BSD-3-Clause | Python | 2540 (1442) | 19860 | 1240 | 687 (610) | 547 | `mpmath/tests` |
| [zarr-developers/zarr-python](https://github.com/zarr-developers/zarr-python) | MIT | Python | 3254 (1510) | 26795 | 2096 | 1622 (1298) | 2834 | `tests` |

sha-256 ranks 9–12. **Do not clone these for outcome counting
and do not score them in this round.**

`cftime` is the smallest evaluation repository by issue volume
(166 issues). It remains in the evaluation set because the split
is hash-based. If it later falls short of the pre-registered
floor of 15 verified items, the protocol already says it is
dropped from the official mean, not swapped for another
repository after outcomes are seen. That risk is listed as an
open choice before freeze (change the include list and re-hash
*without* looking at evaluation outcomes, or leave the floor as
written).

## Why each included repository qualifies

All twelve are public, not archived, Python, permissively
licensed as verified above, have default-branch commits before
2021-11-29, expose a tests path and a bug-like label, and sit in
the numerical / data-correctness scope:

- bottleneck, numexpr, mpmath: numerical array or arithmetic
  libraries.
- pyproj, shapely, pyshp, pint, cftime: geodesy, geometry, GIS
  parsing, units, calendars.
- dateutil, pyparsing: datetime and grammar / data parsing.
- asdf, zarr-python: scientific data formats and chunked arrays.

None is a security or safety-critical product.

## Exclusions

Exclusions used only pre-outcome metadata (licence, size, history
depth, issue/PR/test culture). They were **not** based on post-T
verified-fix counts. Fuller snapshots, where taken, are in the
JSON.

### Above the small-to-mid target, or held out to cap the set at 12

numpy, scipy, pandas, scikit-learn, statsmodels, scikit-image,
and networkx were excluded as flagship / large libraries
(statsmodels was measured at 20760 commits; scikit-image at 14757
commits; networkx at 8465 commits; licences for the last two were
not fully classified because size already disqualified them).

Otherwise in-scope libraries held out for size or to keep N = 12,
not because of outcomes:

- pydata/xarray (Apache-2.0, 6764 commits, 57160 KB)
- h5py/h5py (BSD-3-Clause, 5383 commits, tests at `h5py/tests`)
- PyTables/PyTables (BSD-3-Clause, 5808 commits, 43773 KB)
- Unidata/netcdf4-python (MIT, diskUsage 189441 KB)
- cvxpy/cvxpy (Apache-2.0, diskUsage 229632 KB)
- geopandas/geopandas (BSD-3-Clause, 59852 KB)
- rasterio/rasterio (BSD-3-Clause-style licence file, 4103 commits;
  a qualified alternate)
- SciTools/cartopy (BSD-3-Clause licence file, 88240 KB)
- lmfit/lmfit-py (BSD-3-Clause licence file, diskUsage 376671 KB)
- intake/intake (BSD-2-Clause; a reasonable data-loading alternate)
- skyfielders/python-skyfield (MIT, tests at `skyfield/tests`, but
  weaker generic bug-label culture — only `platform bug` was
  observed — and a large data-bearing tree, 87890 KB)
- pydata/sparse (BSD-3-Clause, tests at `sparse/tests`; qualified
  alternate)
- pydata/patsy (2-clause BSD licence file; qualified alternate)

### Too thin an issue, test, or commit culture

- geographiclib/geographiclib-python (MIT, 251 commits, 4 issues,
  3 PRs)
- Turbo87/utm (MIT, 226 commits, 53 issues)
- rasterio/affine (BSD-3-Clause, 175 commits, 61 issues)
- brandon-rhodes/python-sgp4 (MIT, 457 commits, 103 issues)
- brandon-rhodes/python-jplephem (MIT, 362 commits, 49 issues,
  large data tree)
- geospace-code/pymap3d (BSD-2-Clause, 825 commits, 59 issues,
  39 PRs)
- h5netcdf/h5netcdf (BSD-3-Clause, 338 commits)
- yaml/pyyaml (MIT, only 329 commits despite a long calendar
  history and a `tests` directory)

### Licence or resolution problems

- lmfit/uncertainties and pbrod/nvector: GitHub licence "Other";
  not accepted as verified MIT/BSD/Apache.
- formulaic-dev/formulaic: GraphQL could not resolve the
  owner/name during the 2026-11-29 survey.

## Changing the set

The official twelve and the hash split are the pre-registered
design. Adding or removing a repository before freeze is allowed
only without inspecting evaluation-repo outcomes, and it requires
recomputing the hash split on the new include list and a short
amendment to this file and the JSON. After any evaluation
repository is scored, the set is frozen.
