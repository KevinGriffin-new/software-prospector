"""Leakage detector for training-seed fixtures only.

Uses pre-T features to measure how predictable sealed labels are.
Refuses evaluation seeds 1-10. Does not fit prospector weights.
"""

from __future__ import annotations

from e001_generator.constants import LEAKAGE_AUROC_THRESHOLD
from e001_generator.features import (
    BASELINE_KEYS,
    LEAKAGE_FEATURE_KEYS,
    compute_region_features,
)
from e001_generator.labels import SealedLabelError, is_eval_seed, load_labels
from e001_generator.scorer import load_fixture


def auroc(scores, labels) -> float:
    """Wilcoxon / Mann-Whitney AUROC (positive vs negative). Constant scores -> 0.5."""
    pos = [s for s, y in zip(scores, labels) if y == 1]
    neg = [s for s, y in zip(scores, labels) if y == 0]
    if not pos or not neg:
        return 0.5
    wins = 0.0
    total = len(pos) * len(neg)
    for p in pos:
        for n in neg:
            if p > n:
                wins += 1.0
            elif p == n:
                wins += 0.5
    return wins / total


def directed_association(scores, labels) -> float:
    """max(AUROC, 1-AUROC): predictability in either direction."""
    auc = auroc(scores, labels)
    return max(auc, 1.0 - auc)


def precision_at_k(scores, labels, k: int = 5) -> float:
    if not scores:
        return 0.0
    k = min(k, len(scores))
    ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
    top = ranked[:k]
    return sum(labels[i] for i in top) / k


def _collect(fixture_paths, labels_for_path=None):
    """Gather features and 0/1 maintenance-worthy labels.

    labels_for_path, if set, is a callable(path) -> {region_id: 0|1} used by
    the circular control so it can inject feature-derived labels without
    opening a different scheme of files.
    """
    feats_all = []
    labels_all = []
    paths = [fixture_paths] if isinstance(fixture_paths, (str, bytes)) else list(fixture_paths)
    for path in paths:
        manifest_seed = load_fixture(path)["manifest"]["seed"]
        if is_eval_seed(manifest_seed):
            raise SealedLabelError(
                f"refusing leakage analysis on evaluation seed {manifest_seed}"
            )
        feats = compute_region_features(path)
        if labels_for_path is not None:
            label_map = labels_for_path(path, feats)
        else:
            raw = load_labels(path)
            pos = {p["region_id"] for p in raw.get("positives", [])}
            label_map = {f["region_id"]: (1 if f["region_id"] in pos else 0) for f in feats}
        for f in feats:
            feats_all.append(f)
            labels_all.append(int(label_map[f["region_id"]]))
    return feats_all, labels_all


def association_report(feats, labels, threshold=LEAKAGE_AUROC_THRESHOLD) -> dict:
    per_feature = {}
    for key in LEAKAGE_FEATURE_KEYS:
        scores = [f[key] for f in feats]
        per_feature[key] = {
            "auroc": auroc(scores, labels),
            "directed": directed_association(scores, labels),
        }
    max_directed = max(v["directed"] for v in per_feature.values()) if per_feature else 0.5
    p_at_5 = {}
    for name, key in BASELINE_KEYS.items():
        p_at_5[name] = precision_at_k([f[key] for f in feats], labels, k=5)
    # Random baseline is not deterministic unless seeded; report expected value
    # k positives / n if we had no ranking, i.e. prevalence, as a reference.
    prevalence = (sum(labels) / len(labels)) if labels else 0.0
    p_at_5["random_expected"] = prevalence  # E[precision@k] for random ranking
    return {
        "n_regions": len(labels),
        "n_positives": int(sum(labels)),
        "per_feature": per_feature,
        "max_directed_auroc": max_directed,
        "threshold": threshold,
        "flagged": max_directed >= threshold,
        "precision_at_5": p_at_5,
    }


def detect(fixture_paths, threshold: float = LEAKAGE_AUROC_THRESHOLD) -> dict:
    """Family-level leakage check (training seeds only)."""
    feats, labels = _collect(fixture_paths)
    report = association_report(feats, labels, threshold=threshold)
    report["kind"] = "real_family"
    return report


def circular_control(fixture_path, threshold: float = LEAKAGE_AUROC_THRESHOLD) -> dict:
    """Assign labels as a function of churn, size, and recency; detector must fire."""

    def feature_labels(path, feats):
        # Rank by (churn, size, recency); top half are "positives".
        ranked = sorted(
            feats,
            key=lambda f: (f["churn"], f["size"], f["recency"]),
            reverse=True,
        )
        half = max(1, len(ranked) // 2)
        top = {f["region_id"] for f in ranked[:half]}
        return {f["region_id"]: (1 if f["region_id"] in top else 0) for f in feats}

    feats, labels = _collect([fixture_path], labels_for_path=feature_labels)
    report = association_report(feats, labels, threshold=threshold)
    report["kind"] = "known_circular_control"
    return report
