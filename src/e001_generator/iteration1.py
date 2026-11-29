"""E001 iteration-1 training-only analyses (seeds 101-130 only).

Does not score evaluation seeds, does not create e001-frozen, and does
not rewrite config/e001_tunables.json. See experiments/E001-iteration-1.md.
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

from e001_generator.constants import (
    PRECISION_AT_K,
    PROSPECTOR_FEATURE_KEYS,
    TUNABLES_RELPATH,
)
from e001_generator.evaluate import METHODS, evaluate_seeds, precision_at_k
from e001_generator.features import compute_region_features
from e001_generator.generator import generate, variant_label
from e001_generator.labels import load_labels
from e001_generator.leakage import auroc, circular_control, detect, directed_association
from e001_generator.ranking import _rank, load_tunables, normalize_features, prospector_score
from e001_generator.seeds import assert_training_only, parse_seed_list
from e001_generator.tune import _mean_p_at_k, build_cache, fit_weights

BOOT_STREAM = "e001-iteration-1-boot"
BOOT_B = 10_000
RESIDUAL_DIRECTED_BAR = 0.60
MARGIN = 0.15
# Primary paired contrast, pre-registered against the training-analysis best baseline.
PRIMARY_BASELINE = "recency_only"
BASELINES = ("random", "churn_only", "file_size_only", "recency_only")

# Pre-registered large-fixture config (prevalence still 0.4).
LARGE_FIXTURE_CONFIG = {
    "region_count": 30,
    "injection_count": 12,
    "decoy_count": 12,
    "history_length": 40,
}

EQUAL_WEIGHTS = {k: 1.0 for k in PROSPECTOR_FEATURE_KEYS}


def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def _sd(xs: list[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    m = _mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


def _percentile(sorted_xs: list[float], q: float) -> float:
    """Linear interpolation percentile; *sorted_xs* must be sorted."""
    if not sorted_xs:
        return 0.0
    if len(sorted_xs) == 1:
        return sorted_xs[0]
    pos = q * (len(sorted_xs) - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_xs[lo]
    w = pos - lo
    return sorted_xs[lo] * (1.0 - w) + sorted_xs[hi] * w


def bootstrap_ci(values: list[float], b: int = BOOT_B, stream: str = BOOT_STREAM) -> dict:
    """Percentile 95% CI for the mean, deterministic bootstrap stream."""
    rng = random.Random(stream)
    n = len(values)
    means = []
    for _ in range(b):
        sample = [values[rng.randrange(n)] for _ in range(n)]
        means.append(_mean(sample))
    means.sort()
    return {
        "mean": _mean(values),
        "sd": _sd(values),
        "n": n,
        "B": b,
        "ci95": [_percentile(means, 0.025), _percentile(means, 0.975)],
    }


def n_for_paired_power(sd: float, delta: float = MARGIN, alpha: float = 0.05, power: float = 0.80) -> int:
    """Smallest n for a two-sided paired z-test (normal approximation)."""
    if sd <= 0 or delta <= 0:
        return 1
    # Inverse normal via erfcinv-like Acklam / rational approximation is heavy;
    # pin the conventional z values for α=0.05 and 80% power.
    if abs(alpha - 0.05) > 1e-12 or abs(power - 0.80) > 1e-12:
        raise ValueError("this helper is pinned to alpha=0.05, power=0.80")
    z_a = 1.959963984540054
    z_p = 0.841621233572914
    n = math.ceil(((z_a + z_p) ** 2) * (sd ** 2) / (delta ** 2))
    return max(2, int(n))


def simulated_power(paired: list[float], true_delta: float, n: int, b: int = 2000, alpha: float = 0.05) -> float:
    """Share of rescaled-empirical paired samples of size n whose 95% bootstrap
    CI for the mean excludes 0 (two-sided), approximating power vs H0: gap=0.
    """
    if not paired:
        return 0.0
    m = _mean(paired)
    shifted = [x - m + true_delta for x in paired]
    rng = random.Random(f"{BOOT_STREAM}|sim-power|{n}|{true_delta}")
    rejections = 0
    # Use a cheap normal CI (mean ± 1.96 * s/sqrt(n)) on each simulated draw.
    z = 1.959963984540054
    for _ in range(b):
        sample = [shifted[rng.randrange(len(shifted))] for _ in range(n)]
        mu = _mean(sample)
        se = _sd(sample) / math.sqrt(n) if n > 1 else 0.0
        lo, hi = mu - z * se, mu + z * se
        if lo > 0.0 or hi < 0.0:
            rejections += 1
    return rejections / b


def n_for_simulated_power(paired: list[float], true_delta: float = MARGIN, target: float = 0.80) -> int:
    """Smallest n in {30, 40, ..., 400} with simulated power >= target."""
    for n in range(30, 401, 10):
        if simulated_power(paired, true_delta, n) >= target:
            return n
    return 400


def generate_training_fixtures(seeds, root: Path, config=None) -> dict:
    seeds = assert_training_only(seeds, purpose="iteration-1 fixture generation")
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    fixtures = {}
    for seed in seeds:
        dest = root / f"seed-{seed}"
        generate(seed, config=config, out_dir=dest)
        fixtures[seed] = dest
    return fixtures


def per_seed_precision(seeds, fixtures, tunables) -> list[dict]:
    seeds = assert_training_only(seeds, purpose="iteration-1 evaluation")
    summary = evaluate_seeds(seeds, fixtures, tunables, require_eval_guard=True)
    rows = []
    for item in summary["per_seed"]:
        row = {"seed": item["seed"], "n_attributed_positives": item["n_attributed_positives"]}
        for name in METHODS:
            row[name] = item["methods"][name]["precision_at_k"]
        best_here = max(BASELINES, key=lambda n: row[n])
        row["per_seed_best_baseline"] = best_here
        row["per_seed_best_baseline_p"] = row[best_here]
        rows.append(row)
    return rows, summary


def _grid(values) -> list[dict]:
    import itertools

    keys = PROSPECTOR_FEATURE_KEYS
    out = []
    for combo in itertools.product(values, repeat=len(keys)):
        if all(c == 0.0 for c in combo):
            continue
        out.append(dict(zip(keys, combo)))
    return out


SIGNED_GRID = None  # filled lazily
NONNEG_GRID = None


def _grids():
    global SIGNED_GRID, NONNEG_GRID
    if SIGNED_GRID is None:
        SIGNED_GRID = _grid((-1.0, 0.0, 1.0))
        NONNEG_GRID = _grid((0.0, 1.0))
    return SIGNED_GRID, NONNEG_GRID


def fit_weights_on_grid(cache, grid) -> tuple[dict, float]:
    best_p = -1.0
    best_w = None
    best_key = None
    for weights in grid:
        p = _mean_p_at_k(cache, weights)
        key = (p, tuple(-abs(weights[k]) for k in PROSPECTOR_FEATURE_KEYS),
               tuple(weights[k] for k in PROSPECTOR_FEATURE_KEYS))
        if best_w is None or key > best_key:
            best_p, best_w, best_key = p, weights, key
    return best_w, best_p


def per_seed_p_for_weights(cache, weights) -> dict[int, float]:
    out = {}
    for item in cache:
        scores = [prospector_score(r, weights) for r in item["zrows"]]
        ranking = _rank(item["ids"], scores)
        out[item["seed"]] = precision_at_k(
            [r["region_id"] for r in ranking], item["positives"], PRECISION_AT_K
        )
    return out


def _subset_cache(cache, feature_keys: tuple[str, ...]) -> list[dict]:
    """Zero out features not in *feature_keys* so existing scorers still work."""
    drop = [k for k in PROSPECTOR_FEATURE_KEYS if k not in feature_keys]
    if not drop:
        return cache
    out = []
    for item in cache:
        zrows = []
        for r in item["zrows"]:
            z = dict(r)
            z["_z"] = dict(r["_z"])
            for k in drop:
                z["_z"][k] = 0.0
            zrows.append(z)
        out.append({**item, "zrows": zrows})
    return out


def nested_cv(cache: list[dict], grid=None, equal: bool = False, n_folds: int = 5, feature_keys=None) -> dict:
    """Outer 5-fold, inner 5-fold weight selection (or equal weights, no search)."""
    if feature_keys is not None:
        cache = _subset_cache(cache, tuple(feature_keys))
    n = len(cache)
    if n < n_folds:
        n_folds = max(1, n)
    signed, nonneg = _grids()
    if grid is None and not equal:
        grid = signed
    fold_ps = []
    fold_details = []
    for f in range(n_folds):
        test_idx = [i for i in range(n) if i % n_folds == f]
        train_idx = [i for i in range(n) if i % n_folds != f]
        if not test_idx or not train_idx:
            continue
        train_cache = [cache[i] for i in train_idx]
        test_cache = [cache[i] for i in test_idx]
        if equal:
            weights = dict(EQUAL_WEIGHTS)
            if feature_keys is not None:
                weights = {k: (1.0 if k in feature_keys else 0.0) for k in PROSPECTOR_FEATURE_KEYS}
                if all(v == 0.0 for v in weights.values()):
                    raise ValueError("equal-weight ablation dropped every feature")
        else:
            # Inner 5-fold on the outer training set: pick weights with the
            # best mean inner-test P@5; ties use the same key as fit_weights.
            inner = kfold_select(train_cache, grid, n_folds=n_folds)
            weights = inner["weights"]
        p = _mean_p_at_k(test_cache, weights)
        fold_ps.append(p)
        fold_details.append({
            "fold": f,
            "test_seeds": [cache[i]["seed"] for i in test_idx],
            "weights": {k: float(weights[k]) for k in PROSPECTOR_FEATURE_KEYS},
            "precision_at_k": p,
        })
    return {
        "n_folds": len(fold_ps),
        "mean_precision_at_k": _mean(fold_ps),
        "folds": fold_details,
    }


def kfold_select(cache: list[dict], grid: list[dict], n_folds: int = 5) -> dict:
    """Choose a grid point by inner k-fold mean P@5 (deterministic tie-break)."""
    n = len(cache)
    if n < n_folds:
        n_folds = max(1, n)
    best = None
    for weights in grid:
        fold_ps = []
        for f in range(n_folds):
            test_idx = [i for i in range(n) if i % n_folds == f]
            train_idx = [i for i in range(n) if i % n_folds != f]
            if not test_idx or not train_idx:
                continue
            # Score inner test with these *fixed* weights (no refit inside inner
            # fold: this is a grid evaluation, not a twice-nested fit).
            fold_ps.append(_mean_p_at_k([cache[i] for i in test_idx], weights))
        p = _mean(fold_ps)
        key = (p, tuple(-abs(weights[k]) for k in PROSPECTOR_FEATURE_KEYS),
               tuple(weights[k] for k in PROSPECTOR_FEATURE_KEYS))
        if best is None or key > best[0]:
            best = (key, weights, p)
    return {"weights": best[1], "inner_mean_precision_at_k": best[2]}


def _ols_residuals(y: list[float], x1: list[float], x2: list[float]) -> list[float]:
    """Residuals of y ~ a + b1 x1 + b2 x2 (ordinary least squares, stdlib)."""
    n = len(y)
    # Normal equations for [a, b1, b2].
    sx1 = sum(x1)
    sx2 = sum(x2)
    sy = sum(y)
    sx1x1 = sum(a * a for a in x1)
    sx2x2 = sum(a * a for a in x2)
    sx1x2 = sum(a * b for a, b in zip(x1, x2))
    sx1y = sum(a * b for a, b in zip(x1, y))
    sx2y = sum(a * b for a, b in zip(x2, y))
    # 3x3 system
    A = [
        [float(n), sx1, sx2],
        [sx1, sx1x1, sx1x2],
        [sx2, sx1x2, sx2x2],
    ]
    b = [sy, sx1y, sx2y]
    coef = _solve3(A, b)
    if coef is None:
        # Degenerate predictors: residualise against the mean only.
        mu = sy / n if n else 0.0
        return [yi - mu for yi in y]
    a, b1, b2 = coef
    return [yi - (a + b1 * u + b2 * v) for yi, u, v in zip(y, x1, x2)]


def _solve3(A: list[list[float]], b: list[float]) -> list[float] | None:
    M = [A[i][:] + [b[i]] for i in range(3)]
    for i in range(3):
        pivot = i
        for r in range(i + 1, 3):
            if abs(M[r][i]) > abs(M[pivot][i]):
                pivot = r
        if abs(M[pivot][i]) < 1e-12:
            return None
        M[i], M[pivot] = M[pivot], M[i]
        div = M[i][i]
        for c in range(i, 4):
            M[i][c] /= div
        for r in range(3):
            if r == i:
                continue
            factor = M[r][i]
            for c in range(i, 4):
                M[r][c] -= factor * M[i][c]
    return [M[i][3] for i in range(3)]


def family_feature_report(fixtures: dict, seeds: list[int]) -> dict:
    seeds = assert_training_only(seeds, purpose="iteration-1 feature honest-check")
    feats = []
    labels = []
    for seed in seeds:
        path = fixtures[seed]
        rows = compute_region_features(path)
        pos = {p["region_id"] for p in load_labels(path).get("positives", [])}
        for r in rows:
            feats.append(r)
            labels.append(1 if r["region_id"] in pos else 0)
    size = [float(r["file_size"]) for r in feats]
    rec = [float(r["recency"]) for r in feats]
    keys = list(PROSPECTOR_FEATURE_KEYS) + ["file_size", "recency"]
    per = {}
    for key in keys:
        scores = [float(r[key]) for r in feats]
        auc = auroc(scores, labels)
        directed = directed_association(scores, labels)
        entry = {"auroc": auc, "directed": directed}
        if key in PROSPECTOR_FEATURE_KEYS:
            resid = _ols_residuals(scores, size, rec)
            entry["residual_auroc"] = auroc(resid, labels)
            entry["residual_directed"] = directed_association(resid, labels)
            entry["clears_residual_bar"] = entry["residual_directed"] >= RESIDUAL_DIRECTED_BAR
        per[key] = entry
    # Single-feature per-fixture P@5, signed in the direction of family AUROC.
    p_at_5 = {}
    for key in keys:
        sign = 1.0 if per[key]["auroc"] >= 0.5 else -1.0
        ps = []
        for seed in seeds:
            path = fixtures[seed]
            rows = compute_region_features(path)
            pos = {p["region_id"] for p in load_labels(path).get("positives", [])}
            ids = [r["region_id"] for r in rows]
            scores = [sign * float(r[key]) for r in rows]
            ranked = _rank(ids, scores)
            ps.append(precision_at_k([r["region_id"] for r in ranked], pos, PRECISION_AT_K))
        p_at_5[key] = _mean(ps)
    return {
        "n_regions": len(labels),
        "n_positives": int(sum(labels)),
        "residual_directed_bar": RESIDUAL_DIRECTED_BAR,
        "per_feature": per,
        "mean_precision_at_5_signed_ranker": p_at_5,
    }


def run_family(seeds, fixtures, tunables_path, label: str) -> dict:
    """Full iteration-1 battery on one fixture family (training seeds only)."""
    seeds = assert_training_only(seeds, purpose=f"iteration-1 ({label})")
    rows, summary = per_seed_precision(seeds, fixtures, tunables_path)
    cache = build_cache(fixtures, seeds)
    in_sample_w, in_sample_p = fit_weights(cache)
    ins = per_seed_p_for_weights(cache, in_sample_w)
    for r in rows:
        r["prospector_committed_tunables"] = r["prospector"]
        r["prospector_in_sample"] = ins[r["seed"]]
    methods_means = {m: _mean([r[m] for r in rows]) for m in METHODS}
    methods_means["prospector_committed_tunables"] = _mean([r["prospector_committed_tunables"] for r in rows])
    methods_means["prospector_in_sample"] = in_sample_p
    # Experiment 1 uses committed tunables (default family). Variants use the
    # family in-sample signed grid as the headline prospector, labelled as such.
    if label != "0.2.1-default":
        for r in rows:
            r["prospector"] = r["prospector_in_sample"]
        methods_means["prospector"] = in_sample_p
    primary = [r["prospector"] - r[PRIMARY_BASELINE] for r in rows]
    vs_random = [r["prospector"] - r["random"] for r in rows]
    vs_per_seed_best = [r["prospector"] - r["per_seed_best_baseline_p"] for r in rows]
    power_sd = _sd(primary)
    analytic_n = n_for_paired_power(power_sd, MARGIN)
    sim_n = n_for_simulated_power(primary, MARGIN)
    # "CI entirely above 0.15 when true gap is 0.15" is not a well-posed 80%
    # target (a 95% CI is expected to cover the true value). Report instead
    # the n at which the expected 95% CI half-width is 0.075 (half the margin).
    z = 1.959963984540054
    half = 0.075
    n_halfwidth = max(2, math.ceil((z * power_sd / half) ** 2)) if power_sd > 0 else 2

    signed, nonneg = _grids()
    nested_equal = nested_cv(cache, equal=True)
    nested_nonneg = nested_cv(cache, grid=nonneg)
    nested_signed = nested_cv(cache, grid=signed)

    loo = {}
    for drop in PROSPECTOR_FEATURE_KEYS:
        keep = tuple(k for k in PROSPECTOR_FEATURE_KEYS if k != drop)
        loo[drop] = {
            "nested_signed_cv": nested_cv(cache, grid=signed, feature_keys=keep)["mean_precision_at_k"],
            "nested_equal": nested_cv(cache, equal=True, feature_keys=keep)["mean_precision_at_k"],
        }

    features = family_feature_report(fixtures, seeds)
    leak = detect([fixtures[s] for s in seeds])
    circ = {s: circular_control(fixtures[s])["flagged"] for s in (seeds[0], seeds[len(seeds)//2], seeds[-1])}

    return {
        "label": label,
        "status": "TRAINING ONLY — not the E001 result",
        "seeds": list(seeds),
        "n_seeds": len(seeds),
        "variant": variant_label(
            json.loads((Path(fixtures[seeds[0]]) / "manifest.json").read_text())["config"]
        ),
        "mean_precision_at_k": methods_means,
        "best_baseline": max(BASELINES, key=lambda n: methods_means[n]),
        "prospector_minus_family_best": methods_means["prospector"] - max(methods_means[n] for n in BASELINES),
        "paired": {
            "primary_baseline": PRIMARY_BASELINE,
            "prospector_minus_recency": bootstrap_ci(primary),
            "prospector_minus_random": bootstrap_ci(vs_random),
            "prospector_minus_per_seed_best_baseline": bootstrap_ci(vs_per_seed_best),
        },
        "method_bootstrap": {m: bootstrap_ci([r[m] for r in rows]) for m in METHODS},
        "power": {
            "paired_sd_prospector_minus_recency": power_sd,
            "analytic_n_80pct_detect_0.15_vs_zero": analytic_n,
            "simulated_n_80pct_detect_0.15_vs_zero": sim_n,
            "n_for_expected_ci_halfwidth_0.075": n_halfwidth,
            "note": (
                "The pre-registered 'CI entirely above 0.15 when the true gap "
                "is 0.15' target is not a well-posed 80% power goal, because a "
                "95% CI is constructed to cover the true value. We report n to "
                "detect a 0.15 gap versus zero, and n for an expected CI "
                "half-width of 0.075."
            ),
        },
        "overfitting": {
            "in_sample_signed_grid": {
                "weights": in_sample_w,
                "mean_precision_at_5": in_sample_p,
            },
            "nested_cv_equal_weights": nested_equal["mean_precision_at_k"],
            "nested_cv_nonneg_grid": nested_nonneg["mean_precision_at_k"],
            "nested_cv_signed_grid": nested_signed["mean_precision_at_k"],
            "nested_cv_equal_folds": [{"fold": d["fold"], "precision_at_k": d["precision_at_k"]} for d in nested_equal["folds"]],
            "nested_cv_nonneg_folds": [{"fold": d["fold"], "precision_at_k": d["precision_at_k"], "weights": d["weights"]} for d in nested_nonneg["folds"]],
            "nested_cv_signed_folds": [{"fold": d["fold"], "precision_at_k": d["precision_at_k"], "weights": d["weights"]} for d in nested_signed["folds"]],
        },
        "leave_one_out": loo,
        "feature_honest_check": features,
        "leakage_detect": {
            "flagged": leak["flagged"],
            "max_directed_auroc": leak["max_directed_auroc"],
            "threshold": leak["threshold"],
            "per_feature": leak["per_feature"],
            "precision_at_5_pooled": leak["precision_at_5"],
        },
        "circular_control_flagged_on": circ,
        "per_seed": rows,
    }


def write_json(path: Path, payload: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    import argparse
    import sys

    parser = argparse.ArgumentParser(prog="e001_generator.iteration1")
    parser.add_argument("--seeds", default="101-130")
    parser.add_argument("--fixtures-root", required=True, help="root for family subdirectories")
    parser.add_argument("--tunables", default=TUNABLES_RELPATH)
    parser.add_argument("--out", required=True, help="JSON results path")
    parser.add_argument("--families", default="default,neutral,large",
                        help="comma list: default,neutral,large")
    args = parser.parse_args(argv)
    seeds = assert_training_only(args.seeds, purpose="iteration-1")
    # Refuse to invent a tunables path that would score eval seeds.
    load_tunables(args.tunables)
    root = Path(args.fixtures_root)
    families = [f.strip() for f in args.families.split(",") if f.strip()]
    results = {"status": "TRAINING ONLY — not the E001 result", "families": {}}
    for name in families:
        if name == "default":
            dest = root / "default"
            fixtures = generate_training_fixtures(seeds, dest, config=None)
            results["families"]["default"] = run_family(seeds, fixtures, args.tunables, "0.2.1-default")
        elif name == "neutral":
            dest = root / "neutral"
            cfg = {"activity_policy": "neutral"}
            fixtures = generate_training_fixtures(seeds, dest, config=cfg)
            results["families"]["neutral"] = run_family(seeds, fixtures, args.tunables, "0.3.0-neutral-activity")
        elif name == "large":
            dest = root / "large"
            fixtures = generate_training_fixtures(seeds, dest, config=dict(LARGE_FIXTURE_CONFIG))
            results["families"]["large"] = run_family(seeds, fixtures, args.tunables, "0.3.0-large-fixture")
        else:
            print(f"unknown family {name}", file=sys.stderr)
            return 2
    # Variant runs must not overwrite committed tunables; we never write TUNABLES_RELPATH here.
    write_json(Path(args.out), results)
    print(json.dumps({k: {fk: {kk: fv[kk] for kk in fv if kk not in ("per_seed", "overfitting", "leave_one_out", "feature_honest_check")}
                          for fk, fv in v.items()} if k == "families" else v
                      for k, v in results.items()}, indent=2, default=str)[:4000])
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
