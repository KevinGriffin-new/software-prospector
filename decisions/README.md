# Decision records

Lightweight records of choices that bind the Software Prospector protocol or experiment design. Each record is a markdown file named `DR-NNN-short-title.md`.

## Index

| ID | Title | Date | Status |
| --- | --- | --- | --- |
| [DR-001](DR-001-charter-and-protocol.md) | Charter and evaluation protocol | 2026-11-29 | Accepted |
| [DR-002](DR-002-e001-seed-freeze.md) | E001 training / evaluation seed freeze | 2026-11-29 | Accepted |
| [DR-003](DR-003-region-scoped-lag-variant.md) | Region-scoped lag as a separate feature variant | 2026-11-29 | Accepted |
| [DR-004](DR-004-e001-freeze-region-lag.md) | E001 freeze for the region-scoped lag variant | 2026-11-29 | Accepted |
| [DR-005](DR-005-real-repo-replay.md) | Real-repository historical replay after E001 | 2026-11-29 | Accepted (design and setup only; amended by DR-006; E101 is not frozen) |
| [DR-006](DR-006-e101-pre-census-defaults.md) | E101 pre-census defaults (amendment to DR-005) | 2026-11-29 | Accepted (amended in part by DR-007; still not frozen) |
| [DR-007](DR-007-e101-floor-fallback-cap.md) | E101 floor, refactor-fallback attribution, and per-commit cap | 2026-11-29 | Accepted (amended in part by DR-008; still not frozen) |
| [DR-008](DR-008-proposed-verification-tightening.md) | E101 verification tightening | 2026-11-29 | Accepted (amended in part by DR-009; still not frozen) |
| [DR-009](DR-009-e101-existed-at-t-and-tightening.md) | E101 existed-at-T blame rule and further Path A tightening | 2026-11-30 | Accepted (still not frozen; no evaluation scoring) |

## Template

Copy the block below into `DR-NNN-short-title.md`. Do not edit an accepted record in place to change its decision; supersede it with a new record and update this index.

```markdown
# DR-NNN: Title

- **Date:** YYYY-MM-DD
- **Status:** Proposed | Accepted | Superseded by DR-NNN | Deprecated
- **Related:** charter, experiment IDs, or prior DRs

## Context

What problem or question forced a choice? What constraints matter?

## Decision

What was chosen, in enough detail that a later experimenter can follow it.

## Alternatives

Options that were considered and why they were not chosen.

## Consequences

What becomes easier, harder, or forbidden. What must be recorded if the decision is wrong.
```
