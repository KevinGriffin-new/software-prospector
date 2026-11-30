"""Freeze-time tuning for the DR-004 region-lag composite (training 101-130 only).

Does not score evaluation seeds and does not create the e001-frozen tag.
"""

from __future__ import annotations

import json
from pathlib import Path

from e001_generator.constants import (
    GENERATOR_VERSION,
    PRECISION_AT_K,
    PROSPECTOR_FEATURE_KEYS,
    TUNABLES_RELPATH,
)
from e001_generator.evaluate import METHODS, evaluate_seeds
from e001_generator.iteration1 import (
    BASELINES,
    _grids,
    _mean,
    generate_training_fixtures,
    kfold_select,
    nested_cv,
    per_seed_p_for_weights,
)
from e001_generator.seeds import assert_training_only
from e001_generator.tune import build_cache, fit_weights, kfold_cv_precision, _mean_p_at_k

LAG_KEYS = ("fix_after_change_lag", "fix_after_change_lag_region")
PLANTED_CONFIG = {
    "footprint": "delayed_verification_noline",
    "footprint_strength": 0.70,
    "footprint_lag_steps": 3,
}


def _family_fit(cache) -> dict:
    signed, _nonneg = _grids()
    in_sample_w, in_sample_p = fit_weights(cache)
    selected = kfold_select(cache, signed)
    cv = kfold_cv_precision(cache)
    nested_signed = nested_cv(cache, grid=signed)
    nested_equal = nested_cv(cache, equal=True)
    return {
        "in_sample_weights": {k: float(in_sample_w[k]) for k in PROSPECTOR_FEATURE_KEYS},
        "in_sample_mean_precision_at_5": in_sample_p,
        "kfold_select_weights": {k: float(selected["weights"][k]) for k in PROSPECTOR_FEATURE_KEYS},
        "kfold_select_inner_mean_precision_at_5": selected["inner_mean_precision_at_k"],
        "kfold_cv_mean_precision_at_5": cv["mean_precision_at_k"],
        "nested_cv_signed_grid": nested_signed["mean_precision_at_k"],
        "nested_cv_equal_weights": nested_equal["mean_precision_at_k"],
        "nested_cv_signed_weights_by_fold": [
            {
                "fold": d["fold"],
                "precision_at_k": d["precision_at_k"],
                "weights": {k: float(d["weights"][k]) for k in PROSPECTOR_FEATURE_KEYS},
            }
            for d in nested_signed["folds"]
        ],
    }


def splice_official_weights(unplanted_kfold: dict, planted_kfold: dict) -> dict:
    """Non-lag weights from unplanted kfold_select; lag weights from planted."""
    out = {k: float(unplanted_kfold[k]) for k in PROSPECTOR_FEATURE_KEYS}
    for k in LAG_KEYS:
        out[k] = float(planted_kfold[k])
    return out


def _baseline_means(seeds, fixtures, tunables_path) -> dict:
    summary = evaluate_seeds(seeds, fixtures, tunables_path, require_eval_guard=True)
    means = dict(summary["mean_precision_at_k"])
    best_name = max(BASELINES, key=lambda n: means[n])
    return {
        "mean_precision_at_k": means,
        "best_baseline": best_name,
        "best_baseline_precision_at_k": means[best_name],
    }


def official_payload(seeds, default_fixtures, planted_fixtures, official_w, report: dict) -> dict:
    return {
        "generator_version": GENERATOR_VERSION,
        "k": PRECISION_AT_K,
        "prospector_features": list(PROSPECTOR_FEATURE_KEYS),
        "weights": {k: float(official_w[k]) for k in PROSPECTOR_FEATURE_KEYS},
        "normalize": "zscore_within_fixture",
        "tie_break": "region_id",
        "training_seeds": list(seeds),
        "objective": (
            "DR-004 freeze: kfold_select signed grid {-1,0,1} (iteration-1 "
            "regularised single-vector procedure). Non-lag weights from the "
            "default 0.2.1 training family; fix_after_change_lag and "
            "fix_after_change_lag_region weights from the planted "
            "0.5.0-delayed-verification-noline strength-0.70 training family. "
            "Both families use seeds 101-130 only."
        ),
        "in_sample_mean_precision_at_5": report["default"]["official_weights_mean_precision_at_5"],
        "cv_mean_precision_at_5": report["default"]["fit"]["nested_cv_signed_grid"],
        "cv": {
            "n_folds": 5,
            "mean_precision_at_k": report["default"]["fit"]["nested_cv_signed_grid"],
            "procedure": "nested_cv_signed_grid on default 0.2.1 family",
        },
        "freeze_procedure": {
            "unplanted_family": "default 0.2.1",
            "planted_family": "0.5.0-delayed-verification-noline strength 0.70 lag_steps 3",
            "non_lag_source": "kfold_select on unplanted family",
            "lag_source": "kfold_select on planted family",
            "lag_keys": list(LAG_KEYS),
        },
        "training_report": report,
        "notes": (
            "Weights were fit on training seeds 101-130 only (DR-002 / DR-004). "
            "in_sample_mean_precision_at_5 and cv_mean_precision_at_5 are "
            "training-only numbers on the default 0.2.1 family; they are not "
            "the E001 result. Evaluation seeds 1-10 must not be scored until "
            "tag e001-frozen exists and this file matches the tagged blob. "
            "Training on the unplanted family predicts a null at the 0.15 "
            "margin because that family has no region-lag footprint."
        ),
    }


def run_freeze_tune(seeds, fixtures_root: Path, tunables_path) -> dict:
    seeds = assert_training_only(seeds, purpose="DR-004 freeze tuning")
    root = Path(fixtures_root)
    default_fx = generate_training_fixtures(seeds, root / "default", config=None)
    planted_fx = generate_training_fixtures(seeds, root / "planted-0.70", config=PLANTED_CONFIG)
    default_cache = build_cache(default_fx, seeds)
    planted_cache = build_cache(planted_fx, seeds)
    default_fit = _family_fit(default_cache)
    planted_fit = _family_fit(planted_cache)
    official_w = splice_official_weights(
        default_fit["kfold_select_weights"], planted_fit["kfold_select_weights"]
    )

    def family_official(cache, fixtures, label):
        p = _mean_p_at_k(cache, official_w)
        per_seed = per_seed_p_for_weights(cache, official_w)
        return {
            "label": label,
            "official_weights_mean_precision_at_5": p,
            "official_weights_per_seed": {str(s): per_seed[s] for s in seeds},
        }

    # Write a temporary tunables file so evaluate_seeds can load official weights
    # for baseline means on training seeds (no eval seeds).
    tmp_tunables = {
        "k": PRECISION_AT_K,
        "weights": official_w,
        "prospector_features": list(PROSPECTOR_FEATURE_KEYS),
    }
    tmp_path = root / "_official_weights_tmp.json"
    tmp_path.write_text(json.dumps(tmp_tunables, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    default_eval = _baseline_means(seeds, default_fx, tmp_path)
    planted_eval = _baseline_means(seeds, planted_fx, tmp_path)
    tmp_path.unlink()

    default_official = family_official(default_cache, default_fx, "default")
    planted_official = family_official(planted_cache, planted_fx, "planted-0.70")
    default_gap = (
        default_official["official_weights_mean_precision_at_5"]
        - default_eval["best_baseline_precision_at_k"]
    )
    planted_gap = (
        planted_official["official_weights_mean_precision_at_5"]
        - planted_eval["best_baseline_precision_at_k"]
    )
    report = {
        "status": "TRAINING ONLY — not the E001 result",
        "seeds": list(seeds),
        "official_weights": official_w,
        "default": {
            "fit": default_fit,
            **default_official,
            "baselines": default_eval,
            "official_minus_best_baseline": default_gap,
            "clears_0.15_margin": default_gap >= 0.15,
        },
        "planted_0.70": {
            "fit": planted_fit,
            **planted_official,
            "baselines": planted_eval,
            "official_minus_best_baseline": planted_gap,
            "clears_0.15_margin": planted_gap >= 0.15,
        },
    }
    # Drop bulky per-seed maps from the tunables file; keep them in the sidecar.
    payload = official_payload(seeds, default_fx, planted_fx, official_w, {
        "status": report["status"],
        "official_weights": official_w,
        "default": {
            "fit": {k: v for k, v in default_fit.items() if k != "nested_cv_signed_weights_by_fold"},
            "official_weights_mean_precision_at_5": default_official["official_weights_mean_precision_at_5"],
            "baselines": default_eval,
            "official_minus_best_baseline": default_gap,
            "clears_0.15_margin": default_gap >= 0.15,
            "nested_cv_signed_weights_by_fold": default_fit["nested_cv_signed_weights_by_fold"],
        },
        "planted_0.70": {
            "fit": {k: v for k, v in planted_fit.items() if k != "nested_cv_signed_weights_by_fold"},
            "official_weights_mean_precision_at_5": planted_official["official_weights_mean_precision_at_5"],
            "baselines": planted_eval,
            "official_minus_best_baseline": planted_gap,
            "clears_0.15_margin": planted_gap >= 0.15,
            "nested_cv_signed_weights_by_fold": planted_fit["nested_cv_signed_weights_by_fold"],
        },
    })
    out = Path(tunables_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {"tunables": payload, "full_report": report, "tunables_path": str(out)}


def main(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="e001_generator.freeze_tune")
    parser.add_argument("--seeds", default="101-130")
    parser.add_argument("--fixtures-root", required=True)
    parser.add_argument("--out", default=TUNABLES_RELPATH)
    parser.add_argument("--report-out", help="optional full training JSON report path")
    args = parser.parse_args(argv)
    seeds = assert_training_only(args.seeds, purpose="DR-004 freeze tuning")
    result = run_freeze_tune(seeds, Path(args.fixtures_root), args.out)
    if args.report_out:
        Path(args.report_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report_out).write_text(
            json.dumps(result["full_report"], indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    compact = {
        "status": "TRAINING ONLY — not the E001 result",
        "official_weights": result["tunables"]["weights"],
        "default": {
            k: result["full_report"]["default"][k]
            for k in (
                "official_weights_mean_precision_at_5",
                "official_minus_best_baseline",
                "clears_0.15_margin",
            )
        },
        "default_fit": {
            k: result["full_report"]["default"]["fit"][k]
            for k in (
                "in_sample_mean_precision_at_5",
                "kfold_select_weights",
                "kfold_select_inner_mean_precision_at_5",
                "nested_cv_signed_grid",
                "nested_cv_equal_weights",
            )
        },
        "default_baselines": result["full_report"]["default"]["baselines"],
        "planted_0.70": {
            k: result["full_report"]["planted_0.70"][k]
            for k in (
                "official_weights_mean_precision_at_5",
                "official_minus_best_baseline",
                "clears_0.15_margin",
            )
        },
        "planted_fit": {
            k: result["full_report"]["planted_0.70"]["fit"][k]
            for k in (
                "in_sample_mean_precision_at_5",
                "kfold_select_weights",
                "kfold_select_inner_mean_precision_at_5",
                "nested_cv_signed_grid",
                "nested_cv_equal_weights",
            )
        },
        "planted_baselines": result["full_report"]["planted_0.70"]["baselines"],
    }
    print(json.dumps(compact, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
