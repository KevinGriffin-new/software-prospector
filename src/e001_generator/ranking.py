"""Region ranking from pre-T features. Never opens labels.json."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

from e001_generator.constants import PRECISION_AT_K, PROSPECTOR_FEATURE_KEYS
from e001_generator.features import compute_region_features
from e001_generator.generator import core_config_hash
from e001_generator.scorer import load_fixture


class TunablesError(ValueError):
    pass


def load_tunables(path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    weights = data.get("weights")
    if not isinstance(weights, dict):
        raise TunablesError("tunables file must contain a weights object")
    missing = [k for k in PROSPECTOR_FEATURE_KEYS if k not in weights]
    if missing:
        raise TunablesError(f"tunables missing weights for {missing}")
    data["k"] = int(data.get("k", PRECISION_AT_K))
    if data["k"] != PRECISION_AT_K:
        # Pre-registered k must stay 5; we still record the file's k but rank at 5
        # unless this is clearly a documented training-only experiment. Keep k=5.
        pass
    data["k"] = PRECISION_AT_K
    return data


def _zscore(values: list[float]) -> list[float]:
    n = len(values)
    if n == 0:
        return []
    mean = sum(values) / n
    var = sum((v - mean) ** 2 for v in values) / n
    std = math.sqrt(var)
    if std == 0:
        return [0.0] * n
    return [(v - mean) / std for v in values]


def normalize_features(feat_rows: list[dict], keys: tuple[str, ...]) -> list[dict]:
    """Z-score each key within the fixture. Constant columns become 0."""
    zcols = {k: _zscore([float(r[k]) for r in feat_rows]) for k in keys}
    out = []
    for i, row in enumerate(feat_rows):
        z = dict(row)
        z["_z"] = {k: zcols[k][i] for k in keys}
        out.append(z)
    return out


def prospector_score(zrow: dict, weights: dict) -> float:
    return sum(float(weights[k]) * zrow["_z"][k] for k in PROSPECTOR_FEATURE_KEYS)


def _rank(region_ids: list[str], scores: list[float]) -> list[dict]:
    """Highest score first; ties broken by region_id for determinism."""
    order = sorted(range(len(region_ids)), key=lambda i: (-scores[i], region_ids[i]))
    return [
        {"region_id": region_ids[i], "score": scores[i], "rank": r + 1}
        for r, i in enumerate(order)
    ]


def score_fixture(fixture_path, tunables: dict) -> dict:
    """Compute prospector and baseline rankings. Does not read labels."""
    fixture_path = Path(fixture_path)
    info = load_fixture(fixture_path)
    seed = int(info["manifest"]["seed"])
    rows = compute_region_features(fixture_path)
    if not rows:
        return {"seed": seed, "cut_commit": info["cut_commit"], "methods": {}}
    keys = PROSPECTOR_FEATURE_KEYS + ("file_size", "recency")
    # some keys may already be in rows
    zrows = normalize_features(rows, tuple(k for k in keys if k in rows[0]))
    ids = [r["region_id"] for r in zrows]
    weights = tunables["weights"]
    p_scores = [prospector_score(r, weights) for r in zrows]
    methods = {
        "prospector": _rank(ids, p_scores),
        "churn_only": _rank(ids, [float(r["churn"]) for r in zrows]),
        "file_size_only": _rank(ids, [float(r["file_size"]) for r in zrows]),
        "recency_only": _rank(ids, [float(r["recency"]) for r in zrows]),
    }
    # Seed the random baseline with core_config_hash so footprint keys in the
    # published config_hash cannot change the draw (DR-004). Default 0.2.1
    # has core_config_hash == config_hash, so historical default-family
    # random rankings are unchanged.
    manifest = info["manifest"]
    core_hash = manifest.get("core_config_hash")
    if not core_hash:
        cfg = manifest.get("config")
        core_hash = core_config_hash(cfg) if cfg is not None else manifest.get("config_hash", "")
    rng = random.Random(f"e001-random-baseline|{seed}|{core_hash}")
    rand_scores = [rng.random() for _ in ids]
    methods["random"] = _rank(ids, rand_scores)
    return {
        "seed": seed,
        "cut_commit": info["cut_commit"],
        "generator_version": info["manifest"].get("generator_version"),
        "features": rows,  # raw pre-T features, no labels
        "methods": methods,
    }


def top_k_ids(ranking: list[dict], k: int = PRECISION_AT_K) -> list[str]:
    return [row["region_id"] for row in ranking[:k]]
