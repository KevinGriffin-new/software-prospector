"""Eval-seed freeze guard: refuse scoring 1-10 unless e001-frozen matches tunables."""

from __future__ import annotations

import subprocess
from pathlib import Path

from e001_generator.constants import FROZEN_TAG, TUNABLES_RELPATH
from e001_generator.seeds import SeedGuardError, has_eval_seeds, parse_seed_list


class EvalGuardError(SeedGuardError):
    """Raised when evaluation seeds would be scored without a valid freeze."""


def repo_root() -> Path:
    here = Path(__file__).resolve()
    # src/e001_generator/freeze.py -> repo root
    return here.parents[2]


def _git_bytes(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        check=False,
    )


def frozen_tag_exists(repo: Path | None = None) -> bool:
    repo = repo or repo_root()
    proc = _git_bytes(repo, "tag", "--list", FROZEN_TAG)
    tags = {line.strip() for line in proc.stdout.decode("utf-8", "replace").splitlines() if line.strip()}
    return FROZEN_TAG in tags


def tunables_match_frozen_tag(tunables_path, repo: Path | None = None) -> bool:
    repo = repo or repo_root()
    path = Path(tunables_path).resolve()
    try:
        rel = path.relative_to(repo.resolve())
    except ValueError:
        rel = Path(TUNABLES_RELPATH)
    proc = _git_bytes(repo, "show", f"{FROZEN_TAG}:{rel.as_posix()}")
    if proc.returncode != 0:
        return False
    return proc.stdout == path.read_bytes()


def assert_eval_permitted(seeds, tunables_path, repo: Path | None = None) -> None:
    """If *seeds* includes 1-10, require tag e001-frozen and matching tunables.

    This function never creates the tag.
    """
    seeds = parse_seed_list(seeds)
    if not has_eval_seeds(seeds):
        return
    repo = repo or repo_root()
    if not frozen_tag_exists(repo):
        raise EvalGuardError(
            "refusing to score evaluation seeds 1-10: git tag "
            f"{FROZEN_TAG!r} does not exist (DR-002). This code will not create the tag."
        )
    if not Path(tunables_path).is_file():
        raise EvalGuardError(f"tunables file not found: {tunables_path}")
    if not tunables_match_frozen_tag(tunables_path, repo=repo):
        raise EvalGuardError(
            f"refusing to score evaluation seeds 1-10: tunables file {tunables_path} "
            f"does not match {FROZEN_TAG}:{TUNABLES_RELPATH}"
        )
