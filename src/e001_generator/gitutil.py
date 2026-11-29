"""Isolated, deterministic git helpers."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from e001_generator.constants import AUTHOR_EMAIL, AUTHOR_NAME


def git_env(ts: int) -> dict:
    env = os.environ.copy()
    # Isolate from the caller's git configuration.
    env["GIT_CONFIG_GLOBAL"] = "/dev/null"
    env["GIT_CONFIG_SYSTEM"] = "/dev/null"
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_AUTHOR_NAME"] = AUTHOR_NAME
    env["GIT_AUTHOR_EMAIL"] = AUTHOR_EMAIL
    env["GIT_COMMITTER_NAME"] = AUTHOR_NAME
    env["GIT_COMMITTER_EMAIL"] = AUTHOR_EMAIL
    env["GIT_AUTHOR_DATE"] = f"{ts} +0000"
    env["GIT_COMMITTER_DATE"] = f"{ts} +0000"
    env["EMAIL"] = AUTHOR_EMAIL
    return env


def git(repo: Path, *args: str, env: dict | None = None, check: bool = True) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    if check and result.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} failed (exit {result.returncode}) in {repo}:\n"
            f"{result.stderr or result.stdout}"
        )
    return result.stdout


def init_repo(repo: Path, ts: int) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    env = git_env(ts)
    git(repo, "init", "-b", "main", env=env)
    git(repo, "config", "user.name", AUTHOR_NAME, env=env)
    git(repo, "config", "user.email", AUTHOR_EMAIL, env=env)
    git(repo, "config", "commit.gpgsign", "false", env=env)
    git(repo, "config", "core.autocrlf", "false", env=env)
    git(repo, "config", "core.safecrlf", "false", env=env)
    git(repo, "config", "advice.ignoredHook", "false", env=env)


def commit(repo: Path, message: str, ts: int) -> str:
    """Stage everything and create a non-empty, signed-off-never commit.

    Raises RuntimeError if there is nothing to commit (the empty-inject bug).
    Returns the new HEAD SHA.
    """
    env = git_env(ts)
    git(repo, "add", "-A", env=env)
    diff = subprocess.run(
        ["git", "-C", str(repo), "diff", "--cached", "--quiet"],
        env=env,
        capture_output=True,
    )
    # exit 1 means there is a staged diff; 0 means empty.
    if diff.returncode == 0:
        raise RuntimeError(f"refusing empty commit {message!r} in {repo}")
    if diff.returncode not in (0, 1):
        raise RuntimeError(f"git diff --cached failed in {repo}: {diff.stderr.decode()}")
    git(
        repo,
        "-c",
        "commit.gpgsign=false",
        "commit",
        "--no-verify",
        "--no-gpg-sign",
        "-m",
        message,
        env=env,
    )
    return git(repo, "rev-parse", "HEAD", env=env).strip()
