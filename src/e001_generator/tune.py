"""Fit prospector weights on training seeds 101-130 only (hard-guarded)."""

from __future__ import annotations

import itertools
import json
from pathlib import Path

from e001_generator.constants import (
    GENERATOR_VERSION,
    PRECISION_AT_K,
    PROSPECTOR_FEATURE_KEYS,
    TRAINING_SEED_MAX,
    TRAINING_SEED_MIN,
    TUNABLES_RELPATH,
)
from e001_generator.evaluate import METHODS, evaluate_fixture, precision_at_k
from e001_generator.ranking import load_tunables, prospector_score, normalize_features, _rank
from e001_generator.seeds import assert_training_only, parse_seed_list


# Small signed grid: enough to flip churn (decoy coupling) without a heavy fit.
WEIGHT_GRID = (-1.0, 0.0, 1.0)


def _mean_p_at_k(cache, weights, k: int = PRECISION_AT_K) -> float:
    ps = []
    for item in cache:
        zrows = item["zrows"]
        ids = item["ids"]
        pos = item["positives"]
        scores = [prospector_score(r, weights) for r in zrows]
        ranking = _rank(ids, scores)
        ps.append(precision_at_k([r["region_id"] for r in ranking], pos, k))
    return sum(ps) / len(ps) if ps else 0.0


def build_cache(fixtures: dict, seeds: list[int]) -> list[dict]:
    """Precompute z-scored features and attributed labels (training only)."""
    from e001_generator.evaluate import attributed_positive_ids
    from e001_generator.features import compute_region_features

    cache = []
    keys = PROSPECTOR_FEATURE_KEYS
    for seed in seeds:
        path = fixtures[seed]
        rows = compute_region_features(path)
        zrows = normalize_features(rows, keys)
        cache.append(
            {
                "seed": seed,
                "zrows": zrows,
                "ids": [r["region_id"] for r in zrows],
                "positives": attributed_positive_ids(path),
            }
        )
    return cache


def fit_weights(cache: list[dict]) -> tuple[dict, float]:
    """Deterministic grid search maximizing mean precision@5.

    All-zero is skipped. Ties go to the lexicographically smallest weight tuple
    (stable, slightly sparser when zeros sort first after a leading minus...
    we compare the tuple itself after maximizing P@5).
    """
    best_p = -1.0
    best_w = None
    keys = PROSPECTOR_FEATURE_KEYS
    for combo in itertools.product(WEIGHT_GRID, repeat=len(keys)):
        if all(c == 0.0 for c in combo):
            continue
        weights = dict(zip(keys, combo))
        p = _mean_p_at_k(cache, weights)
        key = (p, tuple(-abs(c) for c in combo), combo)  # prefer higher P, then sparser, then lex
        if best_w is None or key > best_key:
            best_p = p
            best_w = weights
            best_key = key
    return best_w, best_p


def kfold_cv_precision(cache: list[dict], n_folds: int = 5) -> dict:
    """In-training cross-validation (still 101-130 only; not the E001 result)."""
    n = len(cache)
    if n < n_folds:
        n_folds = max(1, n)
    # Sequential folds for determinism (seeds are already ordered).
    fold_ps = []
    fold_details = []
    for f in range(n_folds):
        test_idx = [i for i in range(n) if i % n_folds == f]
        train_idx = [i for i in range(n) if i % n_folds != f]
        if not test_idx or not train_idx:
            continue
        train_cache = [cache[i] for i in train_idx]
        test_cache = [cache[i] for i in test_idx]
        weights, _ = fit_weights(train_cache)
        p = _mean_p_at_k(test_cache, weights)
        fold_ps.append(p)
        fold_details.append(
            {
                "fold": f,
                "test_seeds": [cache[i]["seed"] for i in test_idx],
                "weights": weights,
                "precision_at_k": p,
            }
        )
    mean = sum(fold_ps) / len(fold_ps) if fold_ps else 0.0
    return {"n_folds": len(fold_ps), "mean_precision_at_k": mean, "folds": fold_details}


def tune(
    seeds,
    fixtures: dict,
    out_path,
) -> dict:
    """Fit tunables on training seeds only and write *out_path*."""
    seeds = assert_training_only(seeds, purpose="tuning")
    missing = [s for s in seeds if s not in fixtures]
    if missing:
        raise KeyError(f"no fixtures for training seeds {missing}")
    cache = build_cache(fixtures, seeds)
    weights, in_sample_p = fit_weights(cache)
    cv = kfold_cv_precision(cache)
    payload = {
        "generator_version": GENERATOR_VERSION,
        "k": PRECISION_AT_K,
        "prospector_features": list(PROSPECTOR_FEATURE_KEYS),
        "weights": {k: float(weights[k]) for k in PROSPECTOR_FEATURE_KEYS},
        "normalize": "zscore_within_fixture",
        "tie_break": "region_id",
        "training_seeds": list(seeds),
        "objective": "mean_precision_at_5_grid_{-1,0,1}",
        "in_sample_mean_precision_at_5": in_sample_p,
        "cv_mean_precision_at_5": cv["mean_precision_at_k"],
        "cv": {"n_folds": cv["n_folds"], "mean_precision_at_k": cv["mean_precision_at_k"]},
        "notes": (
            "Weights were fit on training seeds only (DR-002). "
            "in_sample_mean_precision_at_5 is not the E001 result. "
            "Evaluation seeds 1-10 must not be scored until tag e001-frozen "
            "exists and this file matches the tagged blob."
        ),
    }
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def generate_training_fixtures(seeds, root: Path) -> dict:
    from e001_generator.generator import generate

    seeds = assert_training_only(seeds, purpose="fixture generation for tuning")
    fixtures = {}
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    for seed in seeds:
        dest = root / f"seed-{seed}"
        generate(seed, out_dir=dest)
        fixtures[seed] = dest
    return fixtures
