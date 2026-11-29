"""Scorer-shaped interface: cut SHA and region spans from repo/ + manifest.

Never opens labels.json. Does not implement composite scores or weights.
"""

from __future__ import annotations

import json
from pathlib import Path

from e001_generator.gitutil import git


def load_fixture(fixture_path) -> dict:
    """Return cut_commit, regions, and the manifest (no labels)."""
    fixture_path = Path(fixture_path)
    manifest = json.loads((fixture_path / "manifest.json").read_text(encoding="utf-8"))
    return {
        "cut_commit": manifest["cut_commit"],
        "regions": manifest["regions"],
        "manifest": manifest,
    }


def pre_cut_history(fixture_path) -> list[str]:
    """Commit SHAs in pre-T history (ancestors of cut, including cut), newest first."""
    fixture_path = Path(fixture_path)
    info = load_fixture(fixture_path)
    cut = info["cut_commit"]
    repo = fixture_path / "repo"
    out = git(repo, "log", "--format=%H", cut).strip()
    return out.splitlines() if out else []


def region_at_cut(fixture_path, region_id: str) -> dict | None:
    info = load_fixture(fixture_path)
    for r in info["regions"]:
        if r["id"] == region_id:
            return r
    return None


def inspect(fixture_path) -> dict:
    """CLI-friendly view: cut SHA and region spans only."""
    info = load_fixture(fixture_path)
    return {"cut_commit": info["cut_commit"], "regions": info["regions"]}
