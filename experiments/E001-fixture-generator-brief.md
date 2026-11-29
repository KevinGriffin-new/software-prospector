# E001 fixture generator brief

Implement a **synthetic repository-history generator** for [E001](E001-historical-replay.md). This brief is for a local coding agent. Docs and protocol stay in this repo; do not score evaluation seeds 1–10 and do not change pre-registered metrics ([DR-002](../decisions/DR-002-e001-seed-freeze.md)).

The generator produces a small, deterministic git history of non-security, non-safety-critical numerical or data-correctness code, with known maintenance-worthy regions, known decoys, a frozen time cut `T`, and post-`T` verification artifacts.

## Inputs

- **`seed`** (integer). Training seeds are 101–130; evaluation seeds are 1–10 (generateable, not scorable until `e001-frozen`).
- **`config`** (version-pinned YAML or JSON): language (default Python), approximate history length, region count, count of maintenance-worthy injections, decoy count, and the policy for choosing cut `T` (for example a fixed commit index or a fixed fraction of the timeline). Config must not accept scoring-feature weights or label-from-feature rules.

## Outputs (per seed)

A fixture directory, bit-reproducible for a given `(generator_version, seed, config)`:

- **`repo/`** — a git history with a unique cut commit `T`.
- **`manifest.json`** — `generator_version`, `seed`, `config_hash`, `cut_commit`, and **declared region spans at `T`** (stable region id, path, start/end line or function span in the tree at `T`). Regions are defined independently of scores and of labels. Overlaps must be rare and listed.
- **`labels.json`** (sealed; not read by the scorer) — injected **maintenance-worthy** region ids, each with a documented defect kind and a post-`T` **verified-fix artifact** (failing test or contract on the `T` tree, passing after the fix commit); and **decoy** region ids, which look churny, large, or recent (and may be sparsely tested) but receive **no** useful post-`T` fix.
- **`artifacts/`** — the tests or contracts named in `labels.json`, plus the post-`T` fix commits in `repo/`.

## Generative story (anti-circularity)

Labels must be generated from a process that does **not** use the scoring features (churn, co-change, fix-after-change lag, coverage gaps, assertion density), nor any close proxy of them.

Document a short generative story in the generator docs, for example: modules own data transformations; a latent correctness-debt process injects a numerical or data bug (wrong constant, off-by-boundary, inverted comparison, unit mismatch, silent truncation) into a module according to that story; some of those bugs become visible only after `T` via a deferred test or contract and are then fixed. Decoys come from a **separate** process that *does* add surface activity (extra edits, file growth, recent commits, thin tests) but introduces no correctness bug and no post-`T` useful fix.

The story must be writable without referring to the feature formulas. Ground truth is not “the regions the scorer would like.”

## Leakage check (must be able to detect feature-only leakage)

Ship a leakage detector used on **training seeds only**:

- Using pre-`T` scoring features alone, measure how predictable the sealed labels are (for example a simple classifier or feature-vs-label association, reported as AUROC or equivalent, plus precision@5 of each baseline on training seeds).
- **Accept** a fixture family only if labels are not almost perfectly recoverable from those features (document the exact threshold in the generator's test config; it must leave room for a non-trivial prospector and for baselines to be beaten, not guaranteed to win).
- **Detectability check:** the same detector **must fire** on a built-in known-circular control (labels assigned as a function of churn, size, or recency). If that control does not fail the detector, the detector is broken.

Do not use seeds 1–10 for this check.

## Determinism and versioning

The same `(generator_version, seed, config)` must reproduce the same trees, `cut_commit`, region spans, and labels (pin timestamps, authors, dependency versions; record `generator_version` in `manifest.json`). Bump the version on any change that can alter fixtures. The version used for evaluation is the one pinned at `e001-frozen`.

## Interface for scorer and baselines

The scorer and the four baselines (random region, churn-only, file-size-only, recency-only) read only `repo/` (history strictly before `T`) and `manifest.json` (region list and `cut_commit`). They must not need `labels.json` to compute scores. Expose a stable, documented layout and a small library or CLI: “given a fixture path, return the cut SHA and region spans.” Labels are opened only by the evaluation harness, and for seeds 1–10 only after `e001-frozen`.

## Acceptance tests

1. **Determinism:** two runs of seed 101 with the same config are identical in trees, manifest, and labels.
2. **Split integrity:** no post-`T` file content or commit metadata appears in pre-`T` history; `cut_commit` is an ancestor of every fix commit.
3. **Regions at `T`:** every declared span exists in the tree at `T`.
4. **Positive labels:** every maintenance-worthy region has a post-`T` artifact that fails on the `T` tree and passes after its fix; the fix intersects that region’s span at `T`.
5. **Decoys:** no decoy has a useful post-`T` fix or a passing-for-the-wrong-reason artifact that would count as a verified useful item.
6. **Leakage detector:** known-circular control is flagged; the real training-seed family is not.
7. **Sealed labels:** a scorer-shaped client can load regions and history without opening `labels.json`.

## Out of scope

Scoring, baseline comparison, weight fitting, real repositories, security or safety-critical defects, and any implementation that chooses labels from scoring features. Do not treat this brief as permission to score seeds 1–10.
