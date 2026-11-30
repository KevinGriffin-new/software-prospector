# Software Prospector

Experimental prototype owned by Kevin Griffin.

This repository holds the research charter, decision records, experiment protocols, assumptions, and negative results for Software Prospector. It is a docs-first protocol repo. Implementation is coordinated with local coding agents and must preserve the protocol in [CHARTER.md](CHARTER.md).

## Contents

- [CHARTER.md](CHARTER.md) — goal, success metric, scope, and binding rules
- [decisions/](decisions/) — decision records (start with [DR-001](decisions/DR-001-charter-and-protocol.md))
- [experiments/E001-historical-replay.md](experiments/E001-historical-replay.md) — first falsifiable experiment (series closed as a recorded negative)
- [experiments/E101-real-repo-replay.md](experiments/E101-real-repo-replay.md) — real-repository replay (design and setup only; not frozen, evaluation repos unscored)
- [experiments/E101-repo-candidates.md](experiments/E101-repo-candidates.md) — verified candidates and the training / evaluation split
- [experiments/E101-smoke-training.md](experiments/E101-smoke-training.md) — training-only feasibility counts (not an official result; evaluation repos unscored)
- [experiments/E101-training-census.md](experiments/E101-training-census.md) — training-only census, attribution prototype, and baseline P@20 (not an official result; evaluation repos untouched)
- [experiments/E001-fixture-generator-brief.md](experiments/E001-fixture-generator-brief.md) — brief for the synthetic history generator
- [assumptions.md](assumptions.md) — assumptions to challenge
- [negative-results/](negative-results/) — retained negative and null results

## Binding rules (short)

A score only nominates a location. A defect claim requires an independent verification artifact. Historical training data and evaluation data stay strictly separated. Synthetic fixtures come first. Negative results are retained.

## Implementation (E001 generator and scorer)

The synthetic fixture generator, prospector scorer, baselines, and
training-only tuner live in [`src/e001_generator/`](src/e001_generator/)
(story and usage: [`src/e001_generator/README.md`](src/e001_generator/README.md)).
Tunables: [`config/e001_tunables.json`](config/e001_tunables.json).
Training-seed analysis (not the E001 result):
[`experiments/E001-training-analysis.md`](experiments/E001-training-analysis.md).
Iteration-1 training diagnosis (not the E001 result):
[`experiments/E001-iteration-1-results.md`](experiments/E001-iteration-1-results.md).
E002 planted-footprint training results (not the E001 result):
[`experiments/E002-results.md`](experiments/E002-results.md).
E003 region-scoped lag training results (not the E001 result):
[`experiments/E003-results.md`](experiments/E003-results.md).
E001 freeze tuning for the region-lag composite (training only):
[`experiments/E001-freeze-tuning.md`](experiments/E001-freeze-tuning.md).
E001 official evaluation (seeds 1–10, after `e001-frozen`; recorded negative):
[`experiments/E001-eval-results.md`](experiments/E001-eval-results.md).
Tests: `PYTHONPATH=src python3 -m unittest discover -s tests -v`.
They use training seeds 101–130 only and do not create the `e001-frozen` tag.

## Licence

This project is released under the [MIT License](LICENSE). Copyright (c) 2026 Kevin Griffin.
