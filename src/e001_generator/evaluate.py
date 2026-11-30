"""Precision@5 evaluator: reads labels only here, never inside the scorer."""

from __future__ import annotations

import re
from pathlib import Path

from e001_generator.constants import PRECISION_AT_K, REVIEWER_MINUTES_PER_FLAG
from e001_generator.freeze import EvalGuardError, assert_eval_permitted
from e001_generator.gitutil import git
from e001_generator.labels import load_labels
from e001_generator.ranking import load_tunables, score_fixture, top_k_ids
from e001_generator.scorer import load_fixture
from e001_generator.seeds import has_eval_seeds, parse_seed_list

HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", re.MULTILINE)


def _hunk_old_range(diff: str) -> list[tuple[int, int]]:
    ranges = []
    for m in HUNK_RE.finditer(diff):
        start = int(m.group(1))
        count = int(m.group(2) or "1")
        if count == 0:
            ranges.append((start, start))
        else:
            ranges.append((start, start + count - 1))
    return ranges


def _overlaps(a: int, b: int, start: int, end: int) -> bool:
    return a <= end and start <= b


def _repair_diff(repo: Path, fix: str, path: str) -> str:
    """Single-commit repair, zero context, so hunk ranges are the changed lines at T.

    `git diff T..fix` is wrong: later fixes are cumulative and earlier generator
    rewrites could touch comments in other files. Attribution uses the repair
    commit itself.
    """
    return git(repo, "diff", "-U0", f"{fix}^..{fix}", "--", path)


def attributed_positive_ids(fixture_path, *, allow_eval: bool = False) -> set[str]:
    """Region ids whose span at T intersects a post-T artifact or repair diff."""
    fixture_path = Path(fixture_path)
    info = load_fixture(fixture_path)
    labels = load_labels(fixture_path, allow_eval=allow_eval)
    repo = fixture_path / "repo"
    hits: set[str] = set()
    overlaps_reported: list[tuple[str, str]] = []
    for p in labels.get("positives", []):
        fix = p.get("fix_commit")
        art = p.get("artifact")
        artifact_text = ""
        if art:
            ap = fixture_path / art
            if ap.is_file():
                artifact_text = ap.read_text(encoding="utf-8")
        labelled = p.get("region_id")
        for r in info["regions"]:
            intersected = False
            # Artifact is a hit only for the region it contracts (name + id).
            if artifact_text and labelled == r["id"]:
                if (r.get("name") and r["name"] in artifact_text) or (r["id"] in (art or "")):
                    intersected = True
            if not intersected and fix:
                diff = _repair_diff(repo, fix, r["path"])
                if diff.strip():
                    for a, b in _hunk_old_range(diff):
                        if _overlaps(a, b, r["start_line"], r["end_line"]):
                            intersected = True
                            break
            if intersected:
                hits.add(r["id"])
                if labelled and r["id"] != labelled:
                    overlaps_reported.append((labelled, r["id"]))
    # Multi-region overlap is recorded on the function attribute for callers.
    attributed_positive_ids.last_overlaps = overlaps_reported  # type: ignore[attr-defined]
    return hits


def precision_at_k(ranked_ids: list[str], positive_ids: set[str], k: int = PRECISION_AT_K) -> float:
    if k <= 0:
        return 0.0
    top = ranked_ids[:k]
    if not top:
        return 0.0
    return sum(1 for rid in top if rid in positive_ids) / k


def effort_yield(ranked_ids: list[str], positive_ids: set[str], k: int = PRECISION_AT_K) -> float:
    """Verified useful items in the top-k, per reviewer-minute proxy."""
    hits = sum(1 for rid in ranked_ids[:k] if rid in positive_ids)
    minutes = REVIEWER_MINUTES_PER_FLAG * k
    return hits / minutes if minutes else 0.0


METHODS = ("prospector", "churn_only", "file_size_only", "recency_only", "random")


def evaluate_fixture(fixture_path, tunables: dict, *, allow_eval: bool = False) -> dict:
    scored = score_fixture(fixture_path, tunables)
    positives = attributed_positive_ids(fixture_path, allow_eval=allow_eval)
    k = int(tunables.get("k", PRECISION_AT_K))
    methods = {}
    for name in METHODS:
        ids = top_k_ids(scored["methods"][name], k)
        methods[name] = {
            "top_k": ids,
            "precision_at_k": precision_at_k(
                [r["region_id"] for r in scored["methods"][name]], positives, k
            ),
            "effort_yield": effort_yield(
                [r["region_id"] for r in scored["methods"][name]], positives, k
            ),
        }
    return {
        "seed": scored["seed"],
        "cut_commit": scored["cut_commit"],
        "generator_version": scored["generator_version"],
        "n_regions": len(scored["features"]),
        "n_attributed_positives": len(positives),
        "attributed_positive_ids": sorted(positives),
        "k": k,
        "methods": methods,
    }


def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def evaluate_seeds(
    seeds,
    fixtures: dict,
    tunables_path,
    *,
    repo=None,
    require_eval_guard: bool = True,
) -> dict:
    """Evaluate a seed list. fixtures maps seed -> fixture path.

    If the list includes evaluation seeds 1-10, the freeze guard runs first.
    """
    seeds = parse_seed_list(seeds)
    allow_eval = False
    if has_eval_seeds(seeds):
        if not require_eval_guard:
            raise EvalGuardError(
                "refusing to score evaluation seeds 1-10 with require_eval_guard=False"
            )
        assert_eval_permitted(seeds, tunables_path, repo=repo)
        allow_eval = True
    tunables = load_tunables(tunables_path)
    per_seed = []
    for seed in seeds:
        if seed not in fixtures:
            raise KeyError(f"no fixture provided for seed {seed}")
        per_seed.append(evaluate_fixture(fixtures[seed], tunables, allow_eval=allow_eval))
    means = {}
    for name in METHODS:
        means[name] = _mean([s["methods"][name]["precision_at_k"] for s in per_seed])
    means_yield = {
        name: _mean([s["methods"][name]["effort_yield"] for s in per_seed]) for name in METHODS
    }
    baseline_names = ("random", "churn_only", "file_size_only", "recency_only")
    best_baseline = max(baseline_names, key=lambda n: means[n])
    return {
        "seeds": seeds,
        "n_seeds": len(seeds),
        "k": PRECISION_AT_K,
        "mean_precision_at_k": means,
        "mean_effort_yield": means_yield,
        "best_baseline": best_baseline,
        "best_baseline_precision_at_k": means[best_baseline],
        "prospector_minus_best_baseline": means["prospector"] - means[best_baseline],
        "per_seed": per_seed,
    }
