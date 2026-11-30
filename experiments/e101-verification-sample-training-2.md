# E101 training verification rehearsal sample 2

- **Date:** 2026-11-29
- **Status:** Training rehearsal only, under DR-007 + DR-008.
  No prospector or baseline scores are included. Evaluation
  repositories are not in this sample and were not inspected.
- **Protocol:** [E101](E101-real-repo-replay.md),
  [DR-006](../decisions/DR-006-e101-pre-census-defaults.md),
  [DR-007](../decisions/DR-007-e101-floor-fallback-cap.md),
  [DR-008](../decisions/DR-008-proposed-verification-tightening.md)
- **Sample seed:** `e101-verification-rehearsal-2|2024-01-01T00:00:00Z`
- **Exclusion:** every commit from the first rehearsal
  (`e101-verification-sample-training.md`) is excluded.
- **Target size:** 20; **drawn:** 20

## Who should review this

A **separate agent** — not the agent that implemented the
training census, attribution prototype, or any later scores —
should re-judge each item: does it meet the official Path A
definition under DR-007 + DR-008 (a post-T, author-date,
bug-fix commit that adds a new test function, parametrize
case, or assertion, after the exclusion list, attributed to
the listed pre-T primary region)? Answer yes, no, or unsure.
The reviewer must not be shown prospector or baseline
scores or ranks.

The implementing agent that prepared this sheet must **not**
carry out or dispatch that review. Kevin should hand the sheet
to the separate reviewing agent.

Agreement will later be scored against the official automated
labels (all items below were automatically labelled Path A and
attributed to the listed pre-T region). Thresholds remain
Cohen's κ ≥ 0.70, or simple yes/no agreement ≥ 90% under the
E101 treatment of "unsure".

## Items

### Item 1: `GeospatialPython/pyshp` `30d641daa25d`

- Repository: `GeospatialPython/pyshp`
- Commit: `30d641daa25dbe00a5d069359c18baf12193d2ef`
- Author date: 2025-08-08T14:02:54+12:00
- Committer date: 2025-08-09T20:49:58+01:00
- Subject: Fix reading PathLike objects with shp, shx and dbf args
- Diff stats: 3 files, +91 / −89
- Attributed pre-T region: `shapefile.py` `Reader.__init__` lines 931–1090 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `test_shapefile.py`
- Verdict (yes / no / unsure): _pending review_

### Item 2: `asdf-format/asdf` `bd2c611aa861`

- Repository: `asdf-format/asdf`
- Commit: `bd2c611aa861032f09f19b20fac8e49df0de2f8f`
- Author date: 2024-12-20T12:28:41-05:00
- Committer date: 2025-01-22T09:42:44-05:00
- Subject: Fix issue #1882: info not using custom extensions
- Diff stats: 4 files, +283 / −233
- Attributed pre-T region: `asdf/_node_info.py` `NodeSchemaInfo.from_root_node` lines 249–302 at cut T
- Linked issue numbers parsed from the message: #1882
- Test paths changed: `asdf/_tests/test_info.py`
- Verdict (yes / no / unsure): _pending review_

### Item 3: `dateutil/dateutil` `d23ff760f844`

- Repository: `dateutil/dateutil`
- Commit: `d23ff760f8448b51579016d96f39590018445724`
- Author date: 2026-11-01T00:09:02-04:00
- Committer date: 2026-10-31T21:11:36-07:00
- Subject: Fix yearday=366 resolving to Dec 30 in leap years
- Diff stats: 4 files, +19 / −1
- Attributed pre-T region: `src/dateutil/relativedelta.py` `relativedelta.__init__` lines 105–229 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `tests/test_relativedelta.py`
- Verdict (yes / no / unsure): _pending review_

### Item 4: `pydata/numexpr` `0577f26eb59e`

- Repository: `pydata/numexpr`
- Commit: `0577f26eb59eccabf9a43f1aaf2c693048943532`
- Author date: 2026-07-27T16:53:55+02:00
- Committer date: 2026-07-27T16:53:55+02:00
- Subject: Harden expression sanitization with AST validation
- Diff stats: 3 files, +254 / −52
- Attributed pre-T region: `numexpr/necompiler.py` `stringToExpression` lines 271–316 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `numexpr/tests/test_numexpr.py`
- Verdict (yes / no / unsure): _pending review_

### Item 5: `pyparsing/pyparsing` `cd15b715182d`

- Repository: `pyparsing/pyparsing`
- Commit: `cd15b715182d2f8eb31ea1d511c3f755209ef35f`
- Author date: 2026-11-23T19:44:28+05:30
- Committer date: 2026-11-23T08:14:28-06:00
- Subject: Fix QuotedString octal, hex, and \\u escape translation (#696)
- Diff stats: 3 files, +28 / −1
- Attributed pre-T region: `pyparsing/core.py` `QuotedString.__init__` lines 3168–3287 at cut T
- Linked issue numbers parsed from the message: #679
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 6: `shapely/shapely` `2682b22f3f26`

- Repository: `shapely/shapely`
- Commit: `2682b22f3f2680e53e74d78f349d92c4afb1f721`
- Author date: 2025-02-17T08:21:07+01:00
- Committer date: 2025-02-17T08:21:07+01:00
- Subject: BUG: fix GeometryCollection construction from numpy array of geoms (#2226)
- Diff stats: 3 files, +12 / −3
- Attributed pre-T region: `shapely/geometry/collection.py` `GeometryCollection.__new__` lines 36–48 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `shapely/tests/geometry/test_collection.py`
- Verdict (yes / no / unsure): _pending review_

### Item 7: `pyparsing/pyparsing` `a6ae98ba59b9`

- Repository: `pyparsing/pyparsing`
- Commit: `a6ae98ba59b993d0b6d0475e7cb3b0a33c853f22`
- Author date: 2026-08-09T16:51:44-05:00
- Committer date: 2026-08-09T16:51:44-05:00
- Subject: Fix Dict returning an empty nested ParseResults.as_dict() as [] instead of {}; remove vestigial ParseResults._modal attribute; fix incidental bug when Dict tries to create a dict with a ParseResults v
- Diff stats: 5 files, +70 / −8
- Attributed pre-T region: `pyparsing/core.py` `Dict.postParse` lines 5753–5790 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 8: `asdf-format/asdf` `4076a18192f1`

- Repository: `asdf-format/asdf`
- Commit: `4076a18192f107407272002c78804cf1fb0eca4f`
- Author date: 2026-04-10T15:27:33-04:00
- Committer date: 2026-04-10T15:27:33-04:00
- Subject: Fixed warning logic
- Diff stats: 2 files, +31 / −6
- Attributed pre-T region: `asdf/_block/io.py` `generate_write_header` lines 238–325 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `asdf/_tests/_block/test_io.py`
- Verdict (yes / no / unsure): _pending review_

### Item 9: `pyparsing/pyparsing` `16f348651c16`

- Repository: `pyparsing/pyparsing`
- Commit: `16f348651c167f7d557230ecbdf5a678c62e72aa`
- Author date: 2026-06-24T12:55:20+02:00
- Committer date: 2026-06-30T03:10:16-05:00
- Subject: fix: ParseResults.__add__ and __radd__ arithmetic contract violations
- Diff stats: 2 files, +69 / −3
- Attributed pre-T region: `pyparsing/results.py` `ParseResults.__radd__` lines 471–477 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 10: `asdf-format/asdf` `3c1df70c1cae`

- Repository: `asdf-format/asdf`
- Commit: `3c1df70c1caea63f32a4ab3ebe448c8b710b198f`
- Author date: 2025-10-21T17:19:06-04:00
- Committer date: 2025-11-06T09:23:03-05:00
- Subject: fix warn_on_failed_conversion for generator producing converters
- Diff stats: 2 files, +46 / −5
- Attributed pre-T region: `asdf/yamlutil.py` `tagged_tree_to_custom_tree` lines 306–347 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `asdf/_tests/_regtests/test_1948.py`
- Verdict (yes / no / unsure): _pending review_

### Item 11: `asdf-format/asdf` `2daf3a469a9e`

- Repository: `asdf-format/asdf`
- Commit: `2daf3a469a9e903cc96b9f5a7a2b8afa670a6e06`
- Author date: 2024-10-29T12:07:18-04:00
- Committer date: 2024-11-07T13:20:11-05:00
- Subject: add test for namedtuple converter, fix namedtuple handling in treeutil
- Diff stats: 2 files, +34 / −1
- Attributed pre-T region: `asdf/treeutil.py` `walk_and_modify` lines 223–418 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `asdf/_tests/test_extension.py`
- Verdict (yes / no / unsure): _pending review_

### Item 12: `pyparsing/pyparsing` `65d503517d14`

- Repository: `pyparsing/pyparsing`
- Commit: `65d503517d146f83ce3f2ef804ee9448e6a16957`
- Author date: 2026-06-24T07:51:33+02:00
- Committer date: 2026-08-19T23:05:25-05:00
- Subject: When a parse action returns a non-ParseResults, non-list value (e.g. a tuple, set, or defaultdict), the named result was being set to only the first element (tokens[0]) instead of the full return valu
- Diff stats: 2 files, +67 / −14
- Attributed pre-T region: `pyparsing/core.py` `ParserElement._parseNoCache` lines 810–910 at cut T
- Linked issue numbers parsed from the message: #401
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 13: `pyparsing/pyparsing` `f39d8b395ae5`

- Repository: `pyparsing/pyparsing`
- Commit: `f39d8b395ae56ee519e88382b23275fa72b14ae4`
- Author date: 2024-03-09T09:40:58-06:00
- Committer date: 2024-03-09T09:40:58-06:00
- Subject: Fix replaced_by_pep8 calls when wrapping staticmethods (Issue #548)
- Diff stats: 10 files, +71 / −36
- Attributed pre-T region: `pyparsing/util.py` `replaced_by_pep8` lines 240–277 at cut T
- Linked issue numbers parsed from the message: #548
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 14: `pyparsing/pyparsing` `0a2d906a3e6b`

- Repository: `pyparsing/pyparsing`
- Commit: `0a2d906a3e6b9a30b6a0701588caec3937ff271f`
- Author date: 2026-06-19T22:10:56+01:00
- Committer date: 2026-06-21T13:44:38-05:00
- Subject: Fix Located capturing leading whitespace in its location (#621)
- Diff stats: 3 files, +55 / −1
- Attributed pre-T region: `pyparsing/core.py` `Located.parseImpl` lines 4843–4854 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 15: `shapely/shapely` `1b15cc7dd0fc`

- Repository: `shapely/shapely`
- Commit: `1b15cc7dd0fc0ac78db393f027b83825c62dc2da`
- Author date: 2024-07-25T19:31:43+12:00
- Committer date: 2024-07-25T09:31:43+02:00
- Subject: BUG: fix base geometry "project" to return Python float (#2093)
- Diff stats: 2 files, +44 / −5
- Attributed pre-T region: `shapely/geometry/base.py` `BaseGeometry.line_locate_point` lines 822–831 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `shapely/tests/geometry/test_geometry_base.py`
- Verdict (yes / no / unsure): _pending review_

### Item 16: `shapely/shapely` `c847bb7a1312`

- Repository: `shapely/shapely`
- Commit: `c847bb7a1312d72044dd7a4fd2af606b363547c8`
- Author date: 2026-10-02T16:23:00+05:30
- Committer date: 2026-10-02T12:53:00+02:00
- Subject: fix: Forward **kwargs in line_interpolate_point and line_locate_point (#2480)
- Diff stats: 3 files, +28 / −4
- Attributed pre-T region: `shapely/linear.py` `line_interpolate_point` lines 15–51 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `src/shapely/tests/test_linear.py`
- Verdict (yes / no / unsure): _pending review_

### Item 17: `pyparsing/pyparsing` `0d3c2d7a28f1`

- Repository: `pyparsing/pyparsing`
- Commit: `0d3c2d7a28f1314a4d631eaf828119ae68f05524`
- Author date: 2024-10-10T09:29:36-05:00
- Committer date: 2024-10-10T09:29:36-05:00
- Subject: Fix minor internal bug in one_of building regex when all choices are single characters and there are duplicates; updated unit tests
- Diff stats: 3 files, +61 / −25
- Attributed pre-T region: `pyparsing/helpers.py` `one_of` lines 151–274 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 18: `asdf-format/asdf` `36533ce58c56`

- Repository: `asdf-format/asdf`
- Commit: `36533ce58c563a309dba666ba1d6b6b4992a5129`
- Author date: 2026-11-04T14:37:11-05:00
- Committer date: 2026-11-04T14:37:11-05:00
- Subject: Merge pull request #2162 from sydduckworth/scipy-array-api-compat
- Diff stats: 6 files, +75 / −13
- Attributed pre-T region: `asdf/tags/core/ndarray.py` `NDArrayType.__getattr__` lines 379–392 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `asdf/_tests/_regtests/test_2161.py`, `asdf/_tests/conftest.py`
- Verdict (yes / no / unsure): _pending review_

### Item 19: `dateutil/dateutil` `6f1362220007`

- Repository: `dateutil/dateutil`
- Commit: `6f1362220007b9d868638630043636e0f3285a3f`
- Author date: 2026-10-19T14:20:13+05:30
- Committer date: 2026-10-31T20:54:27-07:00
- Subject: Reject non-digit characters in isoparse and tzical numeric fields
- Diff stats: 6 files, +141 / −80
- Attributed pre-T region: `src/dateutil/parser/isoparser.py` `isoparser._parse_isodate_uncommon` lines 253–295 at cut T
- Linked issue numbers parsed from the message: #1074
- Test paths changed: `tests/test_isoparser.py`, `tests/test_tz.py`
- Verdict (yes / no / unsure): _pending review_

### Item 20: `GeospatialPython/pyshp` `4ef2de36fd94`

- Repository: `GeospatialPython/pyshp`
- Commit: `4ef2de36fd944690f339520a0c6a20769fa35f3c`
- Author date: 2026-06-19T15:20:27+01:00
- Committer date: 2026-06-19T15:32:52+01:00
- Subject: Fix error when reading empty shapefiles.  Shp file round trips
- Diff stats: 2 files, +86 / −23
- Attributed pre-T region: `shapefile.py` `Reader.iterShapes` lines 1471–1511 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `tests/hypothesis_tests.py`
- Verdict (yes / no / unsure): _pending review_

## Reviewer notes

Please record a verdict for every item. Do not look up or
ask for prospector scores. Additional comments may be
attached under each item.
