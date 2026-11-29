"""E003 region-scoped lag analyses (training seeds 101-130 only).

Does not score evaluation seeds, does not create e001-frozen, and does
not rewrite config/e001_tunables.json. See experiments/E003-region-scoped-lag.md.
"""

from __future__ import annotations

import json
from pathlib import Path

from e001_generator.constants import PRECISION_AT_K, PROSPECTOR_FEATURE_KEYS, TUNABLES_RELPATH
from e001_generator.evaluate import METHODS, precision_at_k
from e001_generator.features import compute_region_features
from e001_generator.generator import config_hash, variant_label
from e001_generator.iteration1 import (
    BASELINES,
    EQUAL_WEIGHTS,
    _grids,
    _mean,
    bootstrap_ci,
    fit_weights,
    generate_training_fixtures,
    nested_cv,
    per_seed_p_for_weights,
    per_seed_precision,
)
from e001_generator.labels import load_labels
from e001_generator.leakage import auroc, circular_control, detect, directed_association
from e001_generator.ranking import _rank, load_tunables, normalize_features
from e001_generator.seeds import assert_training_only

BOOT_STREAM = "e003-region-lag-boot"
BOOT_B = 10_000
MARGIN = 0.15
STRENGTHS = (0.0, 0.35, 0.70, 1.0)
DEFAULT_LAG_STEPS = 3
SIDE_CHANNEL_BAR = 0.60
SIDE_CHANNEL_KEYS = ("size", "file_size", "recency", "churn")
PUBLISHED_LAG = "fix_after_change_lag"
REGION_LAG = "fix_after_change_lag_region"

DEFAULT_CONFIG_HASH = "f3775a25f8c1ab5453e9bcc5479633d7189406e40c0f360062e153ac9690a4b8"
DEFAULT_SEED101_CUT = "e3762d640c2a18ca3218f05fcd4c8227b1766052"

# Near 0.5 for a broken-instrument check at strength 1.
NEAR_HALF = 0.60


def footprint_config(strength: float) -> dict:
    return {
        "footprint": "delayed_verification_noline",
        "footprint_strength": float(strength),
        "footprint_lag_steps": DEFAULT_LAG_STEPS,
    }


def planted_ids_for_fixture(path) -> set[str]:
    man = json.loads((Path(path) / "manifest.json").read_text(encoding="utf-8"))
    fp = man.get("planted_footprint") or {}
    return set(fp.get("region_ids") or [])


def _remap_lag_slot(rows: list[dict], lag_key: str) -> list[dict]:
    """Substitute *lag_key* into the published lag slot used by the composite."""
    if lag_key == PUBLISHED_LAG:
        return rows
    out = []
    for r in rows:
        d = dict(r)
        d[PUBLISHED_LAG] = float(r[lag_key])
        out.append(d)
    return out


def build_lag_cache(fixtures, seeds, lag_key: str) -> list[dict]:
    """Z-scored five-feature cache; *lag_key* occupies the published lag slot."""
    from e001_generator.evaluate import attributed_positive_ids

    cache = []
    for seed in seeds:
        path = fixtures[seed]
        rows = _remap_lag_slot(compute_region_features(path), lag_key)
        zrows = normalize_features(rows, PROSPECTOR_FEATURE_KEYS)
        cache.append(
            {
                "seed": seed,
                "zrows": zrows,
                "ids": [r["region_id"] for r in zrows],
                "positives": attributed_positive_ids(path),
            }
        )
    return cache


def _weights_for_report(weights: dict, lag_key: str) -> dict:
    out = {k: float(weights[k]) for k in PROSPECTOR_FEATURE_KEYS}
    if lag_key != PUBLISHED_LAG:
        out[lag_key] = out.pop(PUBLISHED_LAG)
    return out


def _signed_mean_p(fixtures, seeds, score_fn) -> float:
    ps = []
    for seed in seeds:
        path = fixtures[seed]
        rows = compute_region_features(path)
        pos = {p["region_id"] for p in load_labels(path).get("positives", [])}
        ids = [r["region_id"] for r in rows]
        raw = [score_fn(path, r) for r in rows]
        ranked = _rank(ids, raw)
        ps.append(precision_at_k([x["region_id"] for x in ranked], pos, PRECISION_AT_K))
    return _mean(ps)


def _feat_stats(scores, labels) -> dict:
    return {
        "auroc": auroc(scores, labels),
        "directed": directed_association(scores, labels),
    }


def _spillover(rows, labels_pos, key: str) -> dict:
    n_nonpos_lag = n_nonpos = n_pos_lag = n_pos = 0
    for r, y in zip(rows, labels_pos):
        if y == 0:
            n_nonpos += 1
            if r[key] > 0:
                n_nonpos_lag += 1
        else:
            n_pos += 1
            if r[key] > 0:
                n_pos_lag += 1
    return {
        "nonpositive_with_lag_gt_0": n_nonpos_lag,
        "n_nonpositives": n_nonpos,
        "rate": (n_nonpos_lag / n_nonpos) if n_nonpos else 0.0,
        "positives_with_lag_gt_0": n_pos_lag,
        "n_positives": n_pos,
        "positive_rate": (n_pos_lag / n_pos) if n_pos else 0.0,
    }


def side_channel_check(per_feature: dict, leak: dict) -> dict:
    directed = {k: float(per_feature[k]["directed"]) for k in SIDE_CHANNEL_KEYS}
    failed_keys = [k for k, d in directed.items() if d >= SIDE_CHANNEL_BAR]
    leak_driver = None
    if leak.get("flagged"):
        pf = leak.get("per_feature") or {}
        if pf:
            leak_driver_key = max(pf, key=lambda k: float(pf[k].get("directed", 0.0)))
            if leak_driver_key in SIDE_CHANNEL_KEYS or leak_driver_key == "size":
                leak_driver = leak_driver_key
    failed = bool(failed_keys) or leak_driver is not None
    return {
        "passed": not failed,
        "bar": SIDE_CHANNEL_BAR,
        "directed": directed,
        "failed_keys": failed_keys,
        "leakage_driven_by_side_channel": leak_driver,
    }


def _composite_block(cache, lag_key: str, best_p: float) -> dict:
    signed, _nonneg = _grids()
    in_sample_w, in_sample_p = fit_weights(cache)
    ins = per_seed_p_for_weights(cache, in_sample_w)
    nested_equal = nested_cv(cache, equal=True)
    nested_signed = nested_cv(cache, grid=signed)
    nested_gap = nested_signed["mean_precision_at_k"] - best_p
    return {
        "lag_key": lag_key,
        "in_sample_precision_at_k": in_sample_p,
        "in_sample_minus_best": in_sample_p - best_p,
        "in_sample_clears_0.15_margin": (in_sample_p - best_p) >= MARGIN,
        "in_sample_weights": _weights_for_report(in_sample_w, lag_key),
        "nested_cv_equal_weights": nested_equal["mean_precision_at_k"],
        "nested_cv_signed_grid": nested_signed["mean_precision_at_k"],
        "nested_cv_signed_minus_best": nested_gap,
        "nested_cv_clears_0.15_margin": nested_gap >= MARGIN,
        "nested_cv_signed_weights_by_fold": [
            {
                "fold": d["fold"],
                "precision_at_k": d["precision_at_k"],
                "weights": _weights_for_report(d["weights"], lag_key),
            }
            for d in nested_signed["folds"]
        ],
        "per_seed_in_sample": ins,
        "_in_sample_weights_raw": in_sample_w,
    }


def condition_report(seeds, fixtures, tunables_path, label: str) -> dict:
    seeds = assert_training_only(seeds, purpose=f"E003 ({label})")
    rows, _summary = per_seed_precision(seeds, fixtures, tunables_path)
    methods_means = {m: _mean([r[m] for r in rows]) for m in METHODS}
    committed_p = methods_means["prospector"]
    best_name = max(BASELINES, key=lambda n: methods_means[n])
    best_p = methods_means[best_name]

    pub_cache = build_lag_cache(fixtures, seeds, PUBLISHED_LAG)
    reg_cache = build_lag_cache(fixtures, seeds, REGION_LAG)
    published = _composite_block(pub_cache, PUBLISHED_LAG, best_p)
    region = _composite_block(reg_cache, REGION_LAG, best_p)

    for r in rows:
        r["prospector_committed_tunables"] = r["prospector"]
        r["prospector_published_lag_in_sample"] = published["per_seed_in_sample"][r["seed"]]
        r["prospector_region_lag_in_sample"] = region["per_seed_in_sample"][r["seed"]]
        r["prospector"] = r["prospector_region_lag_in_sample"]

    methods_means["prospector"] = region["in_sample_precision_at_k"]
    methods_means["prospector_committed_tunables"] = committed_p
    methods_means["prospector_published_lag_in_sample"] = published["in_sample_precision_at_k"]
    methods_means["prospector_region_lag_in_sample"] = region["in_sample_precision_at_k"]
    methods_means["prospector_published_lag_nested_cv_signed"] = published["nested_cv_signed_grid"]
    methods_means["prospector_region_lag_nested_cv_signed"] = region["nested_cv_signed_grid"]
    methods_means["prospector_published_lag_nested_cv_equal"] = published["nested_cv_equal_weights"]
    methods_means["prospector_region_lag_nested_cv_equal"] = region["nested_cv_equal_weights"]

    vs_best = [r["prospector_region_lag_in_sample"] - r[best_name] for r in rows]
    vs_recency = [r["prospector_region_lag_in_sample"] - r["recency_only"] for r in rows]
    vs_random = [r["prospector_region_lag_in_sample"] - r["random"] for r in rows]
    vs_per_seed = [r["prospector_region_lag_in_sample"] - r["per_seed_best_baseline_p"] for r in rows]

    feats, labs, oracles = [], [], []
    for seed in seeds:
        path = fixtures[seed]
        planted = planted_ids_for_fixture(path)
        pos = {p["region_id"] for p in load_labels(path).get("positives", [])}
        for r in compute_region_features(path):
            rid = r["region_id"]
            feats.append(r)
            labs.append(1 if rid in pos else 0)
            oracles.append(1 if rid in planted else 0)

    pub_stats = _feat_stats([float(r[PUBLISHED_LAG]) for r in feats], labs)
    reg_stats = _feat_stats([float(r[REGION_LAG]) for r in feats], labs)
    oracle_stats = _feat_stats(oracles, labs)
    pub_sign = 1.0 if pub_stats["auroc"] >= 0.5 else -1.0
    reg_sign = 1.0 if reg_stats["auroc"] >= 0.5 else -1.0
    oracle_sign = 1.0 if oracle_stats["auroc"] >= 0.5 else -1.0
    pub_p = _signed_mean_p(
        fixtures, seeds, lambda path, r, s=pub_sign: s * float(r[PUBLISHED_LAG])
    )
    reg_p = _signed_mean_p(
        fixtures, seeds, lambda path, r, s=reg_sign: s * float(r[REGION_LAG])
    )
    oracle_p = _signed_mean_p(
        fixtures,
        seeds,
        lambda path, r, s=oracle_sign: s
        * (1.0 if r["region_id"] in planted_ids_for_fixture(path) else 0.0),
    )

    per_feature = {}
    for key in list(PROSPECTOR_FEATURE_KEYS) + [REGION_LAG, "file_size", "recency", "size"]:
        per_feature[key] = _feat_stats([float(r[key]) for r in feats], labs)

    leak = detect([fixtures[s] for s in seeds])
    circ_seeds = [s for s in (101, 116, 130) if s in set(seeds)]
    if len(circ_seeds) < 3:
        circ_seeds = [seeds[0], seeds[len(seeds) // 2], seeds[-1]]
    circ = {s: circular_control(fixtures[s])["flagged"] for s in circ_seeds}
    side = side_channel_check(per_feature, leak)

    # Drop bulky per-seed weight maps from the stored composite blocks.
    published_out = {k: v for k, v in published.items() if not k.startswith("_") and k != "per_seed_in_sample"}
    region_out = {k: v for k, v in region.items() if not k.startswith("_") and k != "per_seed_in_sample"}

    return {
        "label": label,
        "status": "TRAINING ONLY — not the E001 result",
        "seeds": list(seeds),
        "n_seeds": len(seeds),
        "variant": variant_label(
            json.loads((Path(fixtures[seeds[0]]) / "manifest.json").read_text())["config"]
        ),
        "config_hash": json.loads((Path(fixtures[seeds[0]]) / "manifest.json").read_text()).get(
            "config_hash"
        ),
        "seed101_cut": (
            json.loads((Path(fixtures[101]) / "manifest.json").read_text())["cut_commit"]
            if 101 in fixtures
            else None
        ),
        "mean_precision_at_k": methods_means,
        "best_baseline": best_name,
        "best_baseline_precision_at_k": best_p,
        "published_lag_composite": published_out,
        "region_lag_composite": region_out,
        "in_sample_prospector_minus_best": region["in_sample_minus_best"],
        "nested_cv_signed_minus_best": region["nested_cv_signed_minus_best"],
        "nested_cv_clears_0.15_margin": region["nested_cv_clears_0.15_margin"],
        "in_sample_clears_0.15_margin": region["in_sample_clears_0.15_margin"],
        "paired": {
            "region_lag_in_sample_minus_family_best": bootstrap_ci(
                vs_best, b=BOOT_B, stream=BOOT_STREAM
            ),
            "region_lag_in_sample_minus_recency": bootstrap_ci(
                vs_recency, b=BOOT_B, stream=f"{BOOT_STREAM}|recency"
            ),
            "region_lag_in_sample_minus_random": bootstrap_ci(
                vs_random, b=BOOT_B, stream=f"{BOOT_STREAM}|random"
            ),
            "region_lag_in_sample_minus_per_seed_best": bootstrap_ci(
                vs_per_seed, b=BOOT_B, stream=f"{BOOT_STREAM}|perseed"
            ),
        },
        "published_lag": pub_stats,
        "region_lag": reg_stats,
        "oracle": oracle_stats,
        "published_lag_only_precision_at_5": pub_p,
        "region_lag_only_precision_at_5": reg_p,
        "oracle_only_precision_at_5": oracle_p,
        "spillover": {
            "published_lag": _spillover(feats, labs, PUBLISHED_LAG),
            "region_lag": _spillover(feats, labs, REGION_LAG),
        },
        "feature_auroc": per_feature,
        "side_channel": side,
        "leakage_detect": {
            "flagged": leak["flagged"],
            "max_directed_auroc": leak["max_directed_auroc"],
            "threshold": leak["threshold"],
            "per_feature": leak["per_feature"],
        },
        "circular_control_flagged_on": circ,
        "per_seed": rows,
    }


def classify(results: dict) -> dict:
    """Apply the pre-registered E003 decision rule to the training-only table."""
    conditions = results["conditions"]
    pins = results["pins"]
    default = conditions["default"]
    s0 = conditions["strength-0.00"]
    planted = {
        name: conditions[name]
        for name in ("strength-0.35", "strength-0.70", "strength-1.00")
    }
    s1 = conditions["strength-1.00"]

    broken_reasons = []
    if not pins["default_path_unchanged"]:
        broken_reasons.append("default 0.2.1 config_hash or seed-101 cut changed")
    if default["nested_cv_signed_minus_best"] >= MARGIN:
        broken_reasons.append("default 0.2.1 nested-CV cleared a surprise 0.15 margin")
    if s0["nested_cv_signed_minus_best"] >= MARGIN:
        broken_reasons.append("strength 0 nested-CV cleared a surprise 0.15 margin")
    if abs(s1["oracle"]["auroc"] - 0.5) <= (NEAR_HALF - 0.5):
        broken_reasons.append("strength 1 oracle AUROC near 0.5")
    if abs(s1["region_lag"]["auroc"] - 0.5) <= (NEAR_HALF - 0.5):
        broken_reasons.append("strength 1 region-lag AUROC near 0.5")

    failed_plant_at = [
        name for name, c in planted.items() if not c["side_channel"]["passed"]
    ]
    # Oracle recovers at strength 1 when AUROC is 1.0 (every positive planted)
    # or, more loosely, well above 0.5. Pre-reg: AUROC should be 1.0 and P@5
    # well above 0.4.
    oracle_recovers = s1["oracle"]["auroc"] >= 0.99 and s1["oracle_only_precision_at_5"] >= 0.6

    positive_at = []
    for name, c in planted.items():
        if (
            c["side_channel"]["passed"]
            and oracle_recovers
            and c["region_lag_composite"]["nested_cv_clears_0.15_margin"]
        ):
            positive_at.append(name)

    if broken_reasons:
        verdict = "negative-broken"
    elif failed_plant_at:
        verdict = "failed-plant"
    elif positive_at:
        verdict = "positive"
    elif oracle_recovers and all(c["side_channel"]["passed"] for c in planted.values()):
        verdict = "null"
    else:
        # Side-channel passed, but oracle did not recover and AUROC was not "near 0.5"
        # (already handled as broken). Treat as negative-broken for safety.
        verdict = "negative-broken"
        if not oracle_recovers and "strength 1 oracle did not recover the plant" not in broken_reasons:
            broken_reasons.append("strength 1 oracle did not recover the plant")

    return {
        "verdict": verdict,
        "status": "TRAINING ONLY — not the E001 result",
        "broken_reasons": broken_reasons,
        "failed_plant_at": failed_plant_at,
        "positive_at": positive_at,
        "lowest_positive_strength": (
            min(float(n.split("-")[1]) for n in positive_at) if positive_at else None
        ),
        "oracle_recovers_at_strength_1": oracle_recovers,
        "side_channel_passed_at_all_planted_strengths": all(
            c["side_channel"]["passed"] for c in planted.values()
        ),
        "region_lag_clears_0.15_at_any_planted_strength": any(
            c["region_lag_composite"]["nested_cv_clears_0.15_margin"] for c in planted.values()
        ),
        "published_lag_clears_0.15_at_any_planted_strength": any(
            c["published_lag_composite"]["nested_cv_clears_0.15_margin"] for c in planted.values()
        ),
        "stop_iterating": verdict in {"null", "failed-plant"},
    }


def _pins(default_fixtures, seeds) -> dict:
    observed_hash = config_hash(None)
    cut = None
    if 101 in default_fixtures:
        man = json.loads((Path(default_fixtures[101]) / "manifest.json").read_text())
        cut = man["cut_commit"]
        observed_hash_from_manifest = man.get("config_hash")
    else:
        observed_hash_from_manifest = observed_hash
    return {
        "expected_config_hash": DEFAULT_CONFIG_HASH,
        "observed_default_config_hash": observed_hash,
        "observed_default_manifest_config_hash": observed_hash_from_manifest,
        "expected_seed101_cut": DEFAULT_SEED101_CUT,
        "observed_seed101_cut": cut,
        "default_path_unchanged": (
            observed_hash == DEFAULT_CONFIG_HASH and cut == DEFAULT_SEED101_CUT
        ),
    }


def main(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="e001_generator.e003")
    parser.add_argument("--seeds", default="101-130")
    parser.add_argument("--fixtures-root", required=True)
    parser.add_argument("--tunables", default=TUNABLES_RELPATH)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    seeds = assert_training_only(args.seeds, purpose="E003")
    load_tunables(args.tunables)
    root = Path(args.fixtures_root)
    results = {
        "status": "TRAINING ONLY — not the E001 result",
        "experiment": "E003-region-scoped-lag",
        "conditions": {},
    }
    fixture_sets = {}
    for name, cfg in [
        ("default", None),
        ("strength-0.00", footprint_config(0.0)),
        ("strength-0.35", footprint_config(0.35)),
        ("strength-0.70", footprint_config(0.70)),
        ("strength-1.00", footprint_config(1.00)),
    ]:
        dest = root / name
        fixtures = generate_training_fixtures(seeds, dest, config=cfg)
        fixture_sets[name] = fixtures
        results["conditions"][name] = condition_report(seeds, fixtures, args.tunables, name)
    results["pins"] = _pins(fixture_sets["default"], seeds)
    # Strength 0 cut must match default.
    s0_cut = results["conditions"]["strength-0.00"].get("seed101_cut")
    results["pins"]["strength0_seed101_cut"] = s0_cut
    results["pins"]["strength0_cut_matches_default"] = s0_cut == results["pins"]["observed_seed101_cut"]
    results["decision"] = classify(results)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    compact = {
        "status": results["status"],
        "pins": results["pins"],
        "decision": results["decision"],
        "conditions": {},
    }
    for name, c in results["conditions"].items():
        compact["conditions"][name] = {
            k: c[k]
            for k in (
                "label",
                "variant",
                "mean_precision_at_k",
                "best_baseline",
                "best_baseline_precision_at_k",
                "in_sample_prospector_minus_best",
                "nested_cv_signed_minus_best",
                "nested_cv_clears_0.15_margin",
                "in_sample_clears_0.15_margin",
                "published_lag_composite",
                "region_lag_composite",
                "published_lag",
                "region_lag",
                "oracle",
                "published_lag_only_precision_at_5",
                "region_lag_only_precision_at_5",
                "oracle_only_precision_at_5",
                "spillover",
                "side_channel",
                "leakage_detect",
            )
            if k in c
        }
        for block in ("published_lag_composite", "region_lag_composite"):
            if block in compact["conditions"][name]:
                compact["conditions"][name][block] = {
                    k: v
                    for k, v in compact["conditions"][name][block].items()
                    if k != "nested_cv_signed_weights_by_fold"
                }
        compact["conditions"][name]["leakage_detect"] = {
            "flagged": c["leakage_detect"]["flagged"],
            "max_directed_auroc": c["leakage_detect"]["max_directed_auroc"],
        }
    print(json.dumps(compact, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
