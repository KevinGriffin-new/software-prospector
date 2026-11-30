# E101 training verification sample 3

- **Date:** 2026-11-30 (America/Vancouver, UTC-7)
- **Status:** Training repositories only. No prospector or baseline
  scores or ranks are included. Evaluation repositories are not in
  this sample.
- **Sample seed:** `e101-verification-rehearsal-3|2024-01-01T00:00:00Z`
- **Exclusion:** every commit that appeared on an earlier training
  verification sheet is excluded.
- **Target size:** 20; **drawn:** 10
- **Note:** fewer attributed training items were eligible than the target, so the sample is the full eligible set.

## Reviewer instructions

A **separate agent** that did not build the census, attribution,
this sheet, or any scores should review each item.

**Read only two files in this repository:** this sheet and
[`experiments/E101-path-a-rules.md`](E101-path-a-rules.md). Do not
open decision records, census files, data files, other experiment
files, earlier verification sheets, or earlier review files. Do not
look up or ask for prospector or baseline scores or ranks. You may
clone and read the upstream repository history for each item.

For each item judge columns (a), (b), and (c) as defined in
section 7 of the rules file, give an overall verdict (yes / no /
unsure) and a confidence, with a one-line reason.

## Items

### Item 1: `asdf-format/asdf` `9afb97621bd5`

- Repository: `asdf-format/asdf`
- Commit: `9afb97621bd569e3dfe006fcb680632e9582c492`
- Author date: 2024-01-23T12:42:46-05:00
- Committer date: 2024-05-07T15:51:35-04:00
- Subject: fix __asdf_traverse__ for non-tagged object
- Diff stats: 2 files, +41 / −1
- Attributed pre-T region: `asdf/_node_info.py` `NodeSchemaInfo.from_root_node` lines 249–302 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `asdf/_tests/_regtests/test_1738.py`
- Verdict (yes / no / unsure): _pending review_

### Item 2: `pyparsing/pyparsing` `4dace945ce8c`

- Repository: `pyparsing/pyparsing`
- Commit: `4dace945ce8cd7211c5d935b6d7be21c86cad8da`
- Author date: 2025-03-24T20:39:35-05:00
- Committer date: 2025-03-24T20:39:35-05:00
- Subject: Fixed bug in nested_expr introduced in 3.2.2, fixes #600
- Diff stats: 4 files, +50 / −12
- Attributed pre-T region: `pyparsing/helpers.py` `nested_expr` lines 412–540 at cut T
- Linked issue numbers parsed from the message: #600
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 3: `shapely/shapely` `2590a0c8b4bb`

- Repository: `shapely/shapely`
- Commit: `2590a0c8b4bb63ed5a1acc25ed691e6ce707f6aa`
- Author date: 2026-10-05T11:04:26+02:00
- Committer date: 2026-10-05T11:04:26+02:00
- Subject: BUG: fix empty / non-array cases for transform (#2523)
- Diff stats: 2 files, +40 / −18
- Attributed pre-T region: `shapely/coordinates.py` `transform` lines 11–129 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `src/shapely/tests/test_coordinates.py`
- Verdict (yes / no / unsure): _pending review_

### Item 4: `asdf-format/asdf` `19bada9a099b`

- Repository: `asdf-format/asdf`
- Commit: `19bada9a099bc36f2ecbdf4d2e37f0cd381f2a65`
- Author date: 2026-04-15T14:56:27-04:00
- Committer date: 2026-04-15T14:56:27-04:00
- Subject: Fixed bug where missing/all-zero block checksums were treated as invalid when `validate_checksums` is enabled.
- Diff stats: 2 files, +28 / −10
- Attributed pre-T region: `asdf/_block/reader.py` `ReadBlock.data` lines 58–86 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `asdf/_tests/_block/test_reader.py`
- Verdict (yes / no / unsure): _pending review_

### Item 5: `asdf-format/asdf` `32555c984440`

- Repository: `asdf-format/asdf`
- Commit: `32555c9844409cd63ca7c2f5b843a00a86c9812b`
- Author date: 2024-01-17T12:26:08-05:00
- Committer date: 2024-02-27T08:01:38-05:00
- Subject: fix yaml.constructor.ConstructorError import
- Diff stats: 2 files, +28 / −4
- Attributed pre-T region: `asdf/yamlutil.py` `AsdfLoader.construct_yaml_omap` lines 173–204 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `asdf/_tests/test_yaml.py`
- Verdict (yes / no / unsure): _pending review_

### Item 6: `pyparsing/pyparsing` `ec7dc522214f`

- Repository: `pyparsing/pyparsing`
- Commit: `ec7dc522214fb10075685cdccbcd7249ea10ff84`
- Author date: 2024-09-23T17:25:43-05:00
- Committer date: 2024-09-23T17:25:43-05:00
- Subject: fixed bug in transform_string where whitespace in the input string was not fully preserved in the output string
- Diff stats: 4 files, +107 / −4
- Attributed pre-T region: `pyparsing/core.py` `ParserElement.scan_string` lines 1205–1294 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 7: `pyparsing/pyparsing` `13065174b69f`

- Repository: `pyparsing/pyparsing`
- Commit: `13065174b69ff9b412795b1bc043d0acedfdf6d6`
- Author date: 2024-09-22T15:13:21-05:00
- Committer date: 2024-09-22T15:13:21-05:00
- Subject: fix off-by-one error in LRUMemo; code simplification and comments in _collapse_string_to_ranges; redo _flatten to remove recursion; add unit tests for util.py functions
- Diff stats: 2 files, +162 / −9
- Attributed pre-T region: `pyparsing/util.py` `_collapse_string_to_ranges` lines 186–227 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `tests/test_util.py`
- Verdict (yes / no / unsure): _pending review_

### Item 8: `pyparsing/pyparsing` `af7e1d0211a1`

- Repository: `pyparsing/pyparsing`
- Commit: `af7e1d0211a1e133a91c2ff5becc20fe0f94757f`
- Author date: 2024-08-30T23:03:57-05:00
- Committer date: 2024-08-30T23:03:57-05:00
- Subject: fix overwrite of specific exception message by generic exception message
- Diff stats: 3 files, +49 / −7
- Attributed pre-T region: `pyparsing/core.py` `PrecededBy.parseImpl` lines 4788–4812 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 9: `pyparsing/pyparsing` `51560caba558`

- Repository: `pyparsing/pyparsing`
- Commit: `51560caba558d87349f4f497b82acef1de9ec8f8`
- Author date: 2026-08-12T13:31:05+08:00
- Committer date: 2026-08-12T00:31:05-05:00
- Subject: Fix RecursionError for bounded repetition with large upper bound (issue #332) (#652)
- Diff stats: 3 files, +144 / −11
- Attributed pre-T region: `pyparsing/core.py` `ParserElement.__mul__` lines 1487–1565 at cut T
- Linked issue numbers parsed from the message: #332
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

### Item 10: `pyparsing/pyparsing` `92f52e2c3b3f`

- Repository: `pyparsing/pyparsing`
- Commit: `92f52e2c3b3ffb24215e966c0c349ca5678a7f86`
- Author date: 2026-06-30T12:57:04-04:00
- Committer date: 2026-07-14T22:19:44-05:00
- Subject: fix: deepcopy results names referencing nested ParseResults
- Diff stats: 3 files, +64 / −1
- Attributed pre-T region: `pyparsing/results.py` `ParseResults.deepcopy` lines 568–587 at cut T
- Linked issue numbers parsed from the message: (none recorded in the commit message)
- Test paths changed: `tests/test_unit.py`
- Verdict (yes / no / unsure): _pending review_

## Reviewer notes

Please record a verdict for every item. Do not look up or
ask for prospector scores. Additional comments may be
attached under each item.
