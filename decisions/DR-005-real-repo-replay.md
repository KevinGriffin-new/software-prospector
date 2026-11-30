# DR-005: Real-repository historical replay after E001

- **Date:** 2026-11-29
- **Status:** Accepted (design and setup only; E101 is not frozen and has not been scored). Amended by [DR-006](DR-006-e101-pre-census-defaults.md); the body below is the original 2026-11-29 text and is not silently rewritten.
- **Related:** [CHARTER.md](../CHARTER.md), [DR-001](DR-001-charter-and-protocol.md), [DR-004](DR-004-e001-freeze-region-lag.md), [E001 eval](../experiments/E001-eval-results.md), [E101](../experiments/E101-real-repo-replay.md), [candidates](../experiments/E101-repo-candidates.md, [DR-006](DR-006-e101-pre-census-defaults.md)

## Context

The E001 series is closed as a recorded negative. On the official
evaluation (seeds 1–10, after tag `e001-frozen`), the region-lag
composite missed the pre-registered 0.15 margin on unplanted 0.2.1
fixtures (mean precision@5 0.380 vs recency 0.460, gap −0.080). A
secondary planted check at strength 0.70 showed a partial recovery
that did not decide E001. Those results stay on `main` and are not
reopened, retuned, or rescored.

E001 was always a fixture study. Charter rule 4 required synthetic
histories first so the harness and metrics could fail under known
injections. They did, on the primary unplanted task. Assumption 8
in `assumptions.md` — that fixture results will transfer, or at
least will not systematically flatter the prospector, on real
histories — is still untested. A negative on fixtures does not
tell us whether the same *protocol* (time cut, no leakage,
verification artifacts, effort-normalised comparison to baselines)
can be executed on real repositories, or whether a pre-registered
ranking of pre-cut regions is associated with later independently
verified useful maintenance there.

Kevin directed a real-repository replay. This record authorises
**design and setup only**. It does not freeze an instrument, does
not create a tag, and does not authorise scoring any evaluation
repository.

## Decision

### Why a real-history study now

Run a new experiment series, E101, on public, permissively
licensed, non-security, non-safety-critical numerical and
data-correctness repositories. E101 is not a retry of E001 and
does not move E001's margin, tunables, seeds, or tag. It asks a
different question on different data, after a recorded fixture
negative, because that is the next honest test of the charter
protocol — not because a negative result is being set aside.

### Claims this study can support

If E101 is later frozen and scored under its own pre-registered
rule, a pass can support only this claim: on the listed evaluation
repositories, a pre-registered composite that uses only pre-cut-T
features ranked regions so that mean precision@k beat the best
pre-registered baseline by the pre-registered margin, where an
outcome is an independently verified useful-maintenance item as
operationally defined in the E101 plan.

A feasibility (smoke) result can support only that the operational
definition yields, or fails to yield, enough post-T candidate
outcomes on *training* repositories to make the design worth
freezing.

### Claims this study cannot support

- That a score is a defect, or that a nominated region "has a bug."
- That the instrument finds bugs in the wild, or works on other
  languages, private code, security, or safety-critical systems.
- That E001's recorded negative is overturned, mitigated, or
  explained away by a later real-repo number.
- Causal claims about what introduces defects.
- That public-repository text was absent from any model used to
  implement or discuss the instrument.
- Any evaluation-repo result until an E101 freeze decision and tag
  exist and those repositories have been scored once under that
  freeze.

### Protocol rules carried over

The charter and DR-001 remain binding. For E101 they are applied
as follows:

1. **Time-based split with a frozen cut T per repository.** Features,
   weights, thresholds, and any fitting use only history strictly
   before T. The cut is the same calendar instant for every
   selected repository and is pre-registered in the E101 plan
   (`2024-01-01T00:00:00Z`).
2. **No leakage.** Post-T commits, issues, tests, and labels are
   outcomes or attribution sources, never features. Evaluation
   repositories are frozen and unscored until a later freeze
   decision. Their outcome counts must not be inspected when
   choosing the repository list, the train/eval split, features,
   weights, k, the margin, or the decision rule.
3. **Pre-registered metric, margin, and decision rule.** These are
   stated in `experiments/E101-real-repo-replay.md` before any
   evaluation repository is scored. They may be revised only
   before an E101 freeze, and only without reference to evaluation
   outcomes.
4. **Retain negatives.** A miss, a no-difference, or an
   underpowered inconclusive result is filed under
   `negative-results/` (or as an official E101 record that states
   the miss). It is not deleted, relabelled, or omitted.
5. **A score does not make a claim.** Never report a defect from a
   score alone. Credit requires an independent verification
   artifact under the operational definition in the E101 plan.
6. **Effort-normalised outcome.** Success is independently verified
   useful maintenance per reviewed region (and precision@k at a
   stated k), not a maximum count of unverified flags.

### What this record does not do

- It does not create or move a freeze tag (`e001-frozen` stays
  where it is; there is no `e101-frozen` yet).
- It does not authorise scoring, even unofficially, of any
  evaluation repository.
- It does not change E001 tunables, seeds, or the 0.15 margin.
- It does not merge this work to `main`.

## Alternatives

1. **Stop after E001's negative.** Rejected for now. The charter
   still wants the protocol tested on real history; the fixture
   miss is a reason to be modest about claims, not a reason to
   leave assumption 8 unexamined.
2. **Retry E001** (new weights, new margin, or a quiet rescore of
   seeds 1–10). Rejected. The eval set is spent; the negative is
   recorded.
3. **Learn a model on mixed real-repo history without a time cut
   or a held-out evaluation set.** Rejected. That violates DR-001.
4. **Treat issue or star counts, or informal "known buggy files,"
   as ground truth.** Rejected. Outcomes need a verification
   artifact.
5. **Choose training and evaluation repositories after looking at
   post-T fix rates.** Rejected. That is outcome-based selection.

## Consequences

- Design documents, the candidate list, and the train/eval split
  are committed before outcome counting. Outcome counting in this
  round is a feasibility smoke test on training repositories only.
- Feature and weight iteration, if it happens later, is confined
  to training repositories and pre-T history.
- An official E101 result requires a new freeze decision and tag,
  after which evaluation repositories are scored once.
- If the training-only smoke test shows too few verification
  artifacts, the honest next step is to tighten or redesign the
  outcome definition *before* freeze, still without inspecting
  evaluation outcomes — or to record that the design is not
  feasible as stated.
