"""Pre-T region features computed from repo/ + manifest.json only.

These are feature *definitions*, not fitted weights. No post-T history is
used. This module never opens labels.json.
"""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

from e001_generator.gitutil import git
from e001_generator.scorer import load_fixture


def _pre_t_commits_touching(repo: Path, cut: str, path: str) -> list[tuple[str, int]]:
    out = git(repo, "log", "--format=%H %at", cut, "--", path).strip()
    rows = []
    if not out:
        return rows
    for line in out.splitlines():
        parts = line.split()
        rows.append((parts[0], int(parts[1])))
    return rows


def _files_in_commit(repo: Path, sha: str) -> set[str]:
    out = git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", sha).strip()
    return set(out.splitlines()) if out else set()


def _file_size_at_cut(repo: Path, cut: str, path: str) -> int:
    try:
        text = git(repo, "show", f"{cut}:{path}")
    except RuntimeError:
        return 0
    return len(text.splitlines())


def _region_source_at_cut(repo: Path, cut: str, region: dict) -> str:
    text = git(repo, "show", f"{cut}:{region['path']}")
    lines = text.splitlines()
    start, end = region["start_line"], region["end_line"]
    return "\n".join(lines[start - 1 : end])


def _coverage_gap(repo: Path, cut: str, region: dict) -> float:
    """1.0 if no pre-T test references the function name, else 0.0."""
    # List tests at T.
    try:
        listing = git(repo, "ls-tree", "-r", "--name-only", cut)
    except RuntimeError:
        return 1.0
    test_paths = [
        p
        for p in listing.splitlines()
        if p.startswith("tests/") and p.endswith(".py") and not p.endswith("__init__.py")
    ]
    name = region.get("name") or ""
    for tp in test_paths:
        try:
            src = git(repo, "show", f"{cut}:{tp}")
        except RuntimeError:
            continue
        if name and name in src:
            return 0.0
    return 1.0


def _assertion_density(source: str) -> float:
    lines = [ln for ln in source.splitlines() if ln.strip()]
    if not lines:
        return 0.0
    asserts = sum(1 for ln in lines if "assert " in ln)
    return asserts / len(lines)


def _fix_after_change_lag(commits: list[tuple[str, int]], repo: Path) -> int:
    """Seconds from a pre-T change to a later pre-T 'fix:' commit on this path.

    Synthetic E001 histories place useful fixes *after* T, so this is usually 0
    and does not use post-T data. The definition is still computed so the
    feature exists for the leakage detector.
    """
    if not commits:
        return 0
    # Need messages: walk parent order (git log is newest-first).
    # Re-read with messages would be cleaner; we look up one by one.
    latest_fix_lag = 0
    # commits is newest-first from git log.
    dated = list(reversed(commits))  # oldest first
    last_change_ts = None
    for sha, ts in dated:
        msg = git(repo, "log", "-1", "--format=%s", sha).strip()
        if last_change_ts is not None and msg.startswith("fix:"):
            latest_fix_lag = ts - last_change_ts
        if not msg.startswith("fix:"):
            last_change_ts = ts
    return latest_fix_lag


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


def _commit_intersects_span(repo: Path, sha: str, path: str, start_line: int, end_line: int) -> bool:
    """True if zero-context hunks of *sha* on *path* overlap [start_line, end_line] (1-based)."""
    try:
        diff = git(repo, "diff", "-U0", f"{sha}^", sha, "--", path)
    except RuntimeError:
        return False
    for a, b in _hunk_old_range(diff):
        if a <= end_line and start_line <= b:
            return True
    return False


def _fix_after_change_lag_region(
    commits: list[tuple[str, int]], repo: Path, start_line: int, end_line: int, path: str
) -> int:
    """Like published lag, but a fix counts only if its diff intersects the region span at T."""
    if not commits:
        return 0
    dated = list(reversed(commits))
    last_change_ts = None
    latest_fix_lag = 0
    for sha, ts in dated:
        msg = git(repo, "log", "-1", "--format=%s", sha).strip()
        if last_change_ts is not None and msg.startswith("fix:"):
            if _commit_intersects_span(repo, sha, path, start_line, end_line):
                latest_fix_lag = ts - last_change_ts
        if not msg.startswith("fix:"):
            last_change_ts = ts
    return latest_fix_lag


def compute_region_features(fixture_path) -> list[dict]:
    """Return one feature dict per declared region (no labels)."""
    fixture_path = Path(fixture_path)
    info = load_fixture(fixture_path)
    repo = fixture_path / "repo"
    cut = info["cut_commit"]
    regions = info["regions"]
    path_to_region_ids = defaultdict(list)
    for r in regions:
        path_to_region_ids[r["path"]].append(r["id"])

    # Cache commits per path.
    commits_by_path = {
        path: _pre_t_commits_touching(repo, cut, path) for path in path_to_region_ids
    }

    # Co-change: for each pre-T commit, which region-files it touched.
    all_shas = set()
    for rows in commits_by_path.values():
        for sha, _ in rows:
            all_shas.add(sha)
    files_by_sha = {sha: _files_in_commit(repo, sha) for sha in all_shas}

    out = []
    for r in regions:
        path = r["path"]
        commits = commits_by_path.get(path, [])
        churn = len(commits)
        recency = max((ts for _, ts in commits), default=0)
        size = r["end_line"] - r["start_line"] + 1
        file_size = _file_size_at_cut(repo, cut, path)
        if commits:
            co_vals = []
            for sha, _ in commits:
                touched = files_by_sha.get(sha, set())
                others = [p for p in touched if p != path and p in path_to_region_ids]
                co_vals.append(len(others))
            co_change = sum(co_vals) / len(co_vals)
        else:
            co_change = 0.0
        source = _region_source_at_cut(repo, cut, r)
        feats = {
            "region_id": r["id"],
            "churn": churn,
            "recency": recency,
            "size": size,
            "file_size": file_size,
            "co_change": co_change,
            "fix_after_change_lag": _fix_after_change_lag(commits, repo),
            "fix_after_change_lag_region": _fix_after_change_lag_region(
                commits, repo, r["start_line"], r["end_line"], path
            ),
            "coverage_gap": _coverage_gap(repo, cut, r),
            "assertion_density": _assertion_density(source),
        }
        out.append(feats)
    return out


# Features used by the leakage detector (pre-T scoring features from the brief,
# plus file_size for the file-size-only baseline report).
LEAKAGE_FEATURE_KEYS = (
    "churn",
    "co_change",
    "fix_after_change_lag",
    "fix_after_change_lag_region",
    "coverage_gap",
    "assertion_density",
    "size",
    "recency",
)

BASELINE_KEYS = {
    "churn": "churn",
    "file_size": "file_size",
    "recency": "recency",
}
