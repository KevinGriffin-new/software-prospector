"""E002 planted-footprint analyses (training seeds 101-130 only).

Does not score evaluation seeds, does not create e001-frozen, and does
not rewrite config/e001_tunables.json. See experiments/E002-planted-footprint.md.
"""

from __future__ import annotations

import json
from pathlib import Path

from e001_generator.constants import PRECISION_AT_K, TUNABLES_RELPATH
from e001_generator.evaluate import METHODS, precision_at_k
from e001_generator.features import compute_region_features
from e001_generator.generator import generate, variant_label
from e001_generator.iteration1 import (
    BASELINES,
    EQUAL_WEIGHTS,
    _grids,
    _mean,
    bootstrap_ci,
    build_cache,
    fit_weights,
    generate_training_fixtures,
    nested_cv,
    per_seed_p_for_weights,
    per_seed_precision,
)
from e001_generator.labels import load_labels
from e001_generator.leakage import auroc, circular_control, detect, directed_association
from e001_generator.ranking import _rank, load_tunables
from e001_generator.seeds import assert_training_only

BOOT_STREAM = "e002-planted-boot"
BOOT_B = 10_000
MARGIN = 0.15
STRENGTHS = (0.0, 0.35, 0.70, 1.0)
DEFAULT_LAG_STEPS = 3
RESIDUAL_BAR = 0.60


def footprint_config(strength: float) -> dict:
    return {
        "footprint": "delayed_verification",
        "footprint_strength": float(strength),
        "footprint_lag_steps": DEFAULT_LAG_STEPS,
    }


def planted_ids_for_fixture(path) -> set[str]:
    man = json.loads((Path(path) / "manifest.json").read_text(encoding="utf-8"))
    fp = man.get("planted_footprint") or {}
    return set(fp.get("region_ids") or [])


def _signed_mean_p(fixtures, seeds, score_fn) -> float:
    ps = []
    for seed in seeds:
        path = fixtures[seed]
        rows = compute_region_features(path)
        pos = {p["region_id"] for p in load_labels(path).get("positives", [])}
        ids = [r["region_id"] for r in rows]
        raw = [score_fn(path, r) for r in rows]
        # Sign so higher score prefers the positive class, using this fixture's
        # direction only would leak; we flip after seeing family AUROC in the
        # caller. Here we just take the raw scores; caller passes already-signed.
        ranked = _rank(ids, raw)
        ps.append(precision_at_k([x["region_id"] for x in ranked], pos, PRECISION_AT_K))
    return _mean(ps)


def condition_report(seeds, fixtures, tunables_path, label: str) -> dict:
    seeds = assert_training_only(seeds, purpose=f"E002 ({label})")
    rows, _summary = per_seed_precision(seeds, fixtures, tunables_path)
    cache = build_cache(fixtures, seeds)
    in_sample_w, in_sample_p = fit_weights(cache)
    ins = per_seed_p_for_weights(cache, in_sample_w)
    for r in rows:
        r["prospector_committed_tunables"] = r["prospector"]
        r["prospector_in_sample"] = ins[r["seed"]]
        r["prospector"] = r["prospector_in_sample"]
    methods_means = {m: _mean([r[m] for r in rows]) for m in METHODS}
    methods_means["prospector"] = in_sample_p
    methods_means["prospector_committed_tunables"] = _mean(
        [r["prospector_committed_tunables"] for r in rows]
    )
    methods_means["prospector_in_sample"] = in_sample_p
    best_name = max(BASELINES, key=lambda n: methods_means[n])
    best_p = methods_means[best_name]

    signed, _nonneg = _grids()
    nested_equal = nested_cv(cache, equal=True)
    nested_signed = nested_cv(cache, grid=signed)
    vs_best = [r["prospector"] - r[best_name] for r in rows]
    vs_recency = [r["prospector"] - r["recency_only"] for r in rows]
    vs_random = [r["prospector"] - r["random"] for r in rows]
    vs_per_seed = [r["prospector"] - r["per_seed_best_baseline_p"] for r in rows]

    # Family features + oracle + spillover.
    feats, labs, oracles, lags = [], [], [], []
    n_nonpos_lag = 0
    n_nonpos = 0
    n_pos_lag = 0
    n_pos = 0
    for seed in seeds:
        path = fixtures[seed]
        planted = planted_ids_for_fixture(path)
        pos = {p["region_id"] for p in load_labels(path).get("positives", [])}
        for r in compute_region_features(path):
            rid = r["region_id"]
            y = 1 if rid in pos else 0
            feats.append(r)
            labs.append(y)
            oracles.append(1 if rid in planted else 0)
            lags.append(float(r["fix_after_change_lag"]))
            if y == 0:
                n_nonpos += 1
                if r["fix_after_change_lag"] > 0:
                    n_nonpos_lag += 1
            else:
                n_pos += 1
                if r["fix_after_change_lag"] > 0:
                    n_pos_lag += 1

    def feat_stats(scores, labels):
        return {
            "auroc": auroc(scores, labels),
            "directed": directed_association(scores, labels),
        }

    lag_stats = feat_stats(lags, labs)
    oracle_stats = feat_stats(oracles, labs)
    lag_sign = 1.0 if lag_stats["auroc"] >= 0.5 else -1.0
    oracle_sign = 1.0 if oracle_stats["auroc"] >= 0.5 else -1.0
    lag_p = _signed_mean_p(fixtures, seeds, lambda path, r: lag_sign * float(r["fix_after_change_lag"]))
    oracle_p = _signed_mean_p(
        fixtures,
        seeds,
        lambda path, r: oracle_sign * (1.0 if r["region_id"] in planted_ids_for_fixture(path) else 0.0),
    )

    per_feature = {}
    size = [float(r["file_size"]) for r in feats]
    rec = [float(r["recency"]) for r in feats]
    from e001_generator.iteration1 import _ols_residuals
    from e001_generator.constants import PROSPECTOR_FEATURE_KEYS

    for key in list(PROSPECTOR_FEATURE_KEYS) + ["file_size", "recency"]:
        scores = [float(r[key]) for r in feats]
        entry = feat_stats(scores, labs)
        if key == "fix_after_change_lag":
            resid = _ols_residuals(scores, size, rec)
            entry["residual_auroc"] = auroc(resid, labs)
            entry["residual_directed"] = directed_association(resid, labs)
            entry["clears_residual_bar"] = entry["residual_directed"] >= RESIDUAL_BAR
        per_feature[key] = entry

    leak = detect([fixtures[s] for s in seeds])
    circ = {s: circular_control(fixtures[s])["flagged"] for s in (seeds[0], seeds[len(seeds)//2], seeds[-1])}
    nested_gap = nested_signed["mean_precision_at_k"] - best_p

    return {
        "label": label,
        "status": "TRAINING ONLY — not the E001 result",
        "seeds": list(seeds),
        "n_seeds": len(seeds),
        "variant": variant_label(
            json.loads((Path(fixtures[seeds[0]]) / "manifest.json").read_text())["config"]
        ),
        "mean_precision_at_k": methods_means,
        "best_baseline": best_name,
        "best_baseline_precision_at_k": best_p,
        "in_sample_prospector_minus_best": in_sample_p - best_p,
        "nested_cv_signed_minus_best": nested_gap,
        "nested_cv_clears_0.15_margin": nested_gap >= MARGIN,
        "in_sample_clears_0.15_margin": (in_sample_p - best_p) >= MARGIN,
        "paired": {
            "prospector_minus_family_best": bootstrap_ci(vs_best, b=BOOT_B, stream=BOOT_STREAM),
            "prospector_minus_recency": bootstrap_ci(vs_recency, b=BOOT_B, stream=f"{BOOT_STREAM}|recency"),
            "prospector_minus_random": bootstrap_ci(vs_random, b=BOOT_B, stream=f"{BOOT_STREAM}|random"),
            "prospector_minus_per_seed_best": bootstrap_ci(vs_per_seed, b=BOOT_B, stream=f"{BOOT_STREAM}|perseed"),
        },
        "overfitting": {
            "in_sample_signed_grid": {
                "weights": in_sample_w,
                "mean_precision_at_5": in_sample_p,
            },
            "nested_cv_equal_weights": nested_equal["mean_precision_at_k"],
            "nested_cv_signed_grid": nested_signed["mean_precision_at_k"],
            "nested_cv_signed_weights_by_fold": [
                {"fold": d["fold"], "precision_at_k": d["precision_at_k"], "weights": d["weights"]}
                for d in nested_signed["folds"]
            ],
        },
        "lag": lag_stats,
        "oracle": oracle_stats,
        "lag_only_precision_at_5": lag_p,
        "oracle_only_precision_at_5": oracle_p,
        "spillover": {
            "nonpositive_with_lag_gt_0": n_nonpos_lag,
            "n_nonpositives": n_nonpos,
            "rate": (n_nonpos_lag / n_nonpos) if n_nonpos else 0.0,
            "positives_with_lag_gt_0": n_pos_lag,
            "n_positives": n_pos,
            "positive_rate": (n_pos_lag / n_pos) if n_pos else 0.0,
        },
        "feature_auroc": per_feature,
        "residual_directed_bar": RESIDUAL_BAR,
        "leakage_detect": {
            "flagged": leak["flagged"],
            "max_directed_auroc": leak["max_directed_auroc"],
            "threshold": leak["threshold"],
            "per_feature": leak["per_feature"],
        },
        "circular_control_flagged_on": circ,
        "per_seed": rows,
    }


def main(argv=None) -> int:
    import argparse
    import sys

    parser = argparse.ArgumentParser(prog="e001_generator.e002")
    parser.add_argument("--seeds", default="101-130")
    parser.add_argument("--fixtures-root", required=True)
    parser.add_argument("--tunables", default=TUNABLES_RELPATH)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    seeds = assert_training_only(args.seeds, purpose="E002")
    load_tunables(args.tunables)
    root = Path(args.fixtures_root)
    results = {
        "status": "TRAINING ONLY — not the E001 result",
        "experiment": "E002-planted-footprint",
        "conditions": {},
    }
    # Negative control first: default 0.2.1 (no footprint keys), then each strength
    # including explicit 0.0 (tree-identical, distinct config_hash).
    for name, cfg in [
        ("default", None),
        ("strength-0.00", footprint_config(0.0)),
        ("strength-0.35", footprint_config(0.35)),
        ("strength-0.70", footprint_config(0.70)),
        ("strength-1.00", footprint_config(1.00)),
    ]:
        dest = root / name
        fixtures = generate_training_fixtures(seeds, dest, config=cfg)
        results["conditions"][name] = condition_report(
            seeds, fixtures, args.tunables, name
        )
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    # Compact stdout (no per-seed, no machine paths).
    compact = {}
    for name, c in results["conditions"].items():
        compact[name] = {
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
                "overfitting",
                "lag",
                "oracle",
                "lag_only_precision_at_5",
                "oracle_only_precision_at_5",
                "spillover",
                "leakage_detect",
            )
            if k in c
        }
        compact[name]["overfitting"] = {
            k: c["overfitting"][k]
            for k in c["overfitting"]
            if k != "nested_cv_signed_weights_by_fold"
        }
        compact[name]["leakage_detect"] = {
            "flagged": c["leakage_detect"]["flagged"],
            "max_directed_auroc": c["leakage_detect"]["max_directed_auroc"],
        }
    print(json.dumps(compact, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
