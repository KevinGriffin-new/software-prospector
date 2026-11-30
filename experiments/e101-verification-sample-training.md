# E101 training verification rehearsal sample

- **Date:** 2026-11-29
- **Status:** Training rehearsal only. No prospector or baseline
  scores are included. Evaluation repositories are not in this
  sample and were not inspected.
- **Protocol:** [E101](E101-real-repo-replay.md), [DR-006](../decisions/DR-006-e101-pre-census-defaults.md)
- **Sample seed:** `e101-verification-rehearsal-training|2024-01-01T00:00:00Z`
- **Target size:** 20; **drawn:** 20
- **Coverage:** At least one item from each training repository
  that had at least one attributed Path A fix. `pydata/bottleneck`
  had zero attributed fixes after exclusions (remaining Path A
  candidates were unattributable), so it does not appear.


## Who should review this

A **separate agent** — not the agent that implemented the
training census, attribution prototype, or any later scores —
should re-judge each item: does it meet the official Path A
definition (a post-T bug-fix commit that adds or changes a
regression test, after the exclusion list)? Answer yes, no, or
unsure. The reviewer must not be shown prospector or baseline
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

### Item 1: `GeospatialPython/pyshp` `d79d5cbcd00b`

- Repository: `GeospatialPython/pyshp`
- Commit: `d79d5cbcd00ba889081f69255f5bb36a89e9dc5a`
- Committer date: 2026-05-20T00:25:44+01:00
- Subject: Create DbfReader class
- Diff stats: 5 files, +913 / −819
- Attributed pre-T region: `shapefile.py` `Reader.__dbfHeader` lines 1513–1553 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `test_shapefile.py`
- Verdict (yes / no / unsure): _pending review_

### Item 2: `asdf-format/asdf` `0c1fb579e01e`

- Repository: `asdf-format/asdf`
- Commit: `0c1fb579e01e9038b1b343a68ca86a241e1b08df`
- Committer date: 2026-06-24T15:46:45-04:00
- Subject: Fixed structured arrays with zero-length dimensions failing to roundtrip correctly.
- Diff stats: 2 files, +26 / −7
- Attributed pre-T region: `asdf/tags/core/ndarray.py` `inline_data_asarray` lines 150–202 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `asdf/_tests/tags/core/tests/test_ndarray.py`
- Verdict (yes / no / unsure): _pending review_

### Item 3: `dateutil/dateutil` `950abb6d1602`

- Repository: `dateutil/dateutil`
- Commit: `950abb6d1602a87d590a6ce2d139517b96c7603b`
- Committer date: 2026-10-20T15:18:15-07:00
- Subject: fix(rrule): don't die on experimental properties
- Diff stats: 4 files, +21 / −1
- Attributed pre-T region: `src/dateutil/rrule.py` `_rrulestr._parse_rfc` lines 1615–1729 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `tests/test_rrule.py`
- Verdict (yes / no / unsure): _pending review_

### Item 4: `pydata/numexpr` `f1487d4dc52f`

- Repository: `pydata/numexpr`
- Commit: `f1487d4dc52f141e21eeeaff6fbbdc06755b65da`
- Committer date: 2025-09-30T14:43:12+02:00
- Subject: Fix boolean add/mult
- Diff stats: 2 files, +9 / −0
- Attributed pre-T region: `numexpr/expressions.py` `OpNode.__init__` lines 513–516 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `numexpr/tests/test_numexpr.py`
- Verdict (yes / no / unsure): _pending review_

### Item 5: `pyparsing/pyparsing` `99e8f248fe3c`

- Repository: `pyparsing/pyparsing`
- Commit: `99e8f248fe3c0ccf6c4f8b1b766032ce4dfc89db`
- Committer date: 2026-04-09T12:45:20-05:00
- Subject: Better tests for match_previous_expr(); revert match_previous_expr, fix using smaller change
- Diff stats: 3 files, +75 / −105
- Attributed pre-T region: `pyparsing/helpers.py` `match_previous_expr` lines 115–148 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 6: `pyproj4/pyproj` `bc88b986797b`

- Repository: `pyproj4/pyproj`
- Commit: `bc88b986797b5d9df4f88b1c5b7f7fe3c01ea9fa`
- Committer date: 2025-10-29T08:17:58-05:00
- Subject: TransformerGroup: add option to ignore CRS extents (Fixes #1497) (#1538)
- Diff stats: 7 files, +111 / −5
- Attributed pre-T region: `pyproj/transformer.py` `TransformerGroup.__init__` lines 156–219 at cut T
- Linked issue numbers parsed from the message: #1497
- Test paths changed: `test/test_transformer.py`
- Verdict (yes / no / unsure): _pending review_

### Item 7: `shapely/shapely` `21a770993341`

- Repository: `shapely/shapely`
- Commit: `21a770993341eff413e8404db5f96d80ef0830eb`
- Committer date: 2024-09-20T14:21:12+02:00
- Subject: FIX: mapping of empty point (#2120)
- Diff stats: 3 files, +5 / −1
- Attributed pre-T region: `shapely/geometry/point.py` `Point.__geo_interface__` lines 103–104 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `shapely/tests/geometry/test_point.py`
- Verdict (yes / no / unsure): _pending review_

### Item 8: `asdf-format/asdf` `3fec9f129f11`

- Repository: `asdf-format/asdf`
- Commit: `3fec9f129f11affca61ffe4c7460ba39c208b75b`
- Committer date: 2026-04-16T15:56:58-04:00
- Subject: Fixed checksum calculation to use compressed block contents.
- Diff stats: 4 files, +75 / −41
- Attributed pre-T region: `asdf/_block/io.py` `calculate_block_checksum` lines 30–37 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `asdf/_tests/_block/test_io.py`, `asdf/_tests/_block/test_reader.py`
- Verdict (yes / no / unsure): _pending review_

### Item 9: `shapely/shapely` `8200a8c1498d`

- Repository: `shapely/shapely`
- Commit: `8200a8c1498dcf81312fce9d297d55489a177467`
- Committer date: 2024-07-08T09:42:14+12:00
- Subject: BUG: fix Point x/y/z/m attribtues to return Python floats (#2074)
- Diff stats: 2 files, +7 / −4
- Attributed pre-T region: `shapely/geometry/point.py` `Point.x` lines 86–88 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `shapely/tests/geometry/test_point.py`
- Verdict (yes / no / unsure): _pending review_

### Item 10: `dateutil/dateutil` `68994217fbe2`

- Repository: `dateutil/dateutil`
- Commit: `68994217fbe253835989e7c1e3eeef5c653088d1`
- Committer date: 2026-10-20T15:30:56-07:00
- Subject: Fix dateutil/dateutil#1157
- Diff stats: 4 files, +9 / −3
- Attributed pre-T region: `src/dateutil/relativedelta.py` `relativedelta.__ne__` lines 567–568 at cut T
- Linked issue numbers parsed from the message: #1157
- Test paths changed: `tests/test_relativedelta.py`
- Verdict (yes / no / unsure): _pending review_

### Item 11: `asdf-format/asdf` `efa6c93fbe16`

- Repository: `asdf-format/asdf`
- Commit: `efa6c93fbe16d8b9104226e1e687ea92966f745f`
- Committer date: 2026-08-11T12:01:08-04:00
- Subject: Fixed more typing errors
- Diff stats: 6 files, +79 / −33
- Attributed pre-T region: `asdf/_node_info.py` `NodeSchemaInfo.collect_info` lines 304–326 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `asdf/_tests/tags/core/tests/test_ndarray.py`, `asdf/_tests/test_config.py`
- Verdict (yes / no / unsure): _pending review_

### Item 12: `pyparsing/pyparsing` `471801e30a44`

- Repository: `pyparsing/pyparsing`
- Commit: `471801e30a4432a79535e8a3a21685dc19e934c5`
- Committer date: 2024-12-30T08:25:13-06:00
- Subject: Fixed cacheing bug in diagram generation; modified names for inner elements of infix_notation expressions
- Diff stats: 6 files, +28 / −29
- Attributed pre-T region: `pyparsing/diagram/__init__.py` `_to_diagram_element` lines 452–656 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `tests/test_diagram.py`, `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 13: `pyparsing/pyparsing` `d0673488e389`

- Repository: `pyparsing/pyparsing`
- Commit: `d0673488e389b36989f495d5006b78f0b9ff9527`
- Committer date: 2026-04-09T12:08:35-05:00
- Subject: fix issue #633
- Diff stats: 2 files, +28 / −2
- Attributed pre-T region: `pyparsing/helpers.py` `match_previous_expr` lines 115–148 at cut T
- Linked issue numbers parsed from the message: #633
- Test paths changed: `tests/test_issue_633.py`
- Verdict (yes / no / unsure): _pending review_

### Item 14: `pyparsing/pyparsing` `8de05337485a`

- Repository: `pyparsing/pyparsing`
- Commit: `8de05337485a2d7adf430fb78c0adcc6b306eeca`
- Committer date: 2025-01-04T19:24:52-06:00
- Subject: Fix exception messages for MatchFirst and Or expressions - fixes Issue #592
- Diff stats: 4 files, +28 / −3
- Attributed pre-T region: `pyparsing/core.py` `MatchFirst.parseImpl` lines 4235–4264 at cut T
- Linked issue numbers parsed from the message: #592
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 15: `shapely/shapely` `8d9dd2fd697e`

- Repository: `shapely/shapely`
- Commit: `8d9dd2fd697e20026f239660a4fcc9b0d8667164`
- Committer date: 2024-04-16T13:31:48+02:00
- Subject: BUG: fix to_ragged_array for Points with missing values (#2034)
- Diff stats: 2 files, +36 / −8
- Attributed pre-T region: `shapely/_ragged_array.py` `_get_arrays_point` lines 48–59 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `shapely/tests/test_ragged_array.py`
- Verdict (yes / no / unsure): _pending review_

### Item 16: `asdf-format/asdf` `ddff7e400096`

- Repository: `asdf-format/asdf`
- Commit: `ddff7e400096bef5d7cb78f9da04aec1870b085e`
- Committer date: 2024-12-23T17:11:24-05:00
- Subject: apply hotfix for schema info collection combiner handling
- Diff stats: 3 files, +113 / −27
- Attributed pre-T region: `asdf/_node_info.py` `NodeSchemaInfo.get_schema_for_property` lines 222–232 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `asdf/_tests/test_info.py`
- Verdict (yes / no / unsure): _pending review_

### Item 17: `pyparsing/pyparsing` `59b167db1ba3`

- Repository: `pyparsing/pyparsing`
- Commit: `59b167db1ba364422e1505e8e112f8447764cd22`
- Committer date: 2026-07-25T17:56:54+05:30
- Subject: Preserve whitespace in QuotedString multi-char delimiters (fixes #492)
- Diff stats: 3 files, +40 / −7
- Attributed pre-T region: `pyparsing/core.py` `QuotedString.__init__` lines 3168–3287 at cut T
- Linked issue numbers parsed from the message: #492
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 18: `asdf-format/asdf` `bfa0edb1112c`

- Repository: `asdf-format/asdf`
- Commit: `bfa0edb1112c02e1e466aedd7154f39a6f95c54b`
- Committer date: 2026-06-11T16:12:29-04:00
- Subject: Fixed file failing to load if extension history entries didn't contain a schema tag
- Diff stats: 2 files, +29 / −1
- Attributed pre-T region: `asdf/_asdf.py` `AsdfFile._check_extensions` lines 297–360 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `asdf/_tests/test_history.py`
- Verdict (yes / no / unsure): _pending review_

### Item 19: `pyparsing/pyparsing` `1e7d5bc43b74`

- Repository: `pyparsing/pyparsing`
- Commit: `1e7d5bc43b740f56040ed564fac0a7ff56e8858a`
- Committer date: 2026-11-23T08:11:43-06:00
- Subject: Fix exponential backtracking in quoted string regexes (#725)
- Diff stats: 2 files, +46 / −14
- Attributed pre-T region: `pyparsing/core.py` `QuotedString.__init__` lines 3168–3287 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 20: `shapely/shapely` `7d39785e7a65`

- Repository: `shapely/shapely`
- Commit: `7d39785e7a651f8a5fdbd8444909808ef77e69e6`
- Committer date: 2025-02-25T11:53:02+01:00
- Subject: FIX: allow .coords to include M coordinates if present (#2238)
- Diff stats: 3 files, +39 / −7
- Attributed pre-T region: `shapely/geometry/base.py` `BaseGeometry.coords` lines 221–224 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `shapely/tests/geometry/test_coords.py`
- Verdict (yes / no / unsure): _pending review_

## Reviewer notes

Please record a verdict for every item. Do not look up or
ask for prospector scores. Additional comments may be
attached under each item.
