#!/usr/bin/env python3
"""E101 training-only census, attribution, and baseline P@20.

This script must not be pointed at an evaluation repository
(Unidata/cftime, hgrecco/pint, mpmath/mpmath,
zarr-developers/zarr-python). It refuses those names.

It does not score a prospector composite and does not tune weights.

Usage:
  python3 scripts/e101_training_census.py \\
    --clones-dir PATH/TO/CLONES \\
    --cut-t 2024-01-01T00:00:00Z \\
    --json-out PATH \\
    [--sample-out PATH] \\
    [--sample-size 20]
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import difflib
import hashlib
import json
import os
import random
import time
import re
import subprocess
import sys
from collections import defaultdict
from typing import Any

CUT_DEFAULT = "2024-01-01T00:00:00Z"

EVAL_REPOS = frozenset(
    {
        "unidata/cftime",
        "hgrecco/pint",
        "mpmath/mpmath",
        "zarr-developers/zarr-python",
    }
)

TRAINING_REPOS = [
    "pydata/bottleneck",
    "pydata/numexpr",
    "asdf-format/asdf",
    "pyparsing/pyparsing",
    "shapely/shapely",
    "GeospatialPython/pyshp",
    "dateutil/dateutil",
    "pyproj4/pyproj",
]

# Directory names under --clones-dir (repo name only; unique in this set).
CLONE_DIR_NAME = {repo: repo.split("/", 1)[1] for repo in TRAINING_REPOS}

REGION_CAP = 8
ATTRIBUTED_FLOOR = 10
FALLBACK_PRECISION_SEED = "e101-fallback-precision-training|2024-01-01T00:00:00Z"

FIX_LIKE = re.compile(
    r"\b(fix|fixes|fixed|fixing|bugfix|bug-fix|hotfix|regression)\b"
    r"|(\b(close|closes|closed|fix|fixes|fixed|resolve|resolves|resolved)\s+#\d+)",
    re.IGNORECASE,
)
ISSUE_REF = re.compile(
    r"\b(?:close|closes|closed|fix|fixes|fixed|resolve|resolves|resolved)\s+#(\d+)"
    r"|\bissue\s+#(\d+)"
    r"|\b[\w.-]+/[\w.-]+#(\d+)"
    r"|https://github\.com/[^/\s]+/[^/\s]+/issues/(\d+)",
    re.IGNORECASE,
)
SECURITY = re.compile(
    r"\bcve-\d{4}-\d+\b|\bsecurity (fix|advisory|patch|vulnerability)\b",
    re.IGNORECASE,
)
DEPS = re.compile(
    r"chore\s*\(\s*deps?\s*\)|\bbump\b.+\bfrom\b.+\bto\b|\bdependenc(?:y|ies)\b",
    re.IGNORECASE,
)
FORMAT_ONLY = re.compile(
    r"\b(autoformat|reformat|apply (black|ruff|isort|prettier|linting)|format.?only)\b"
    r"|\brun\s+(ruff|black|isort|pylint)\b"
    r"|\b(ruff|black|isort)\b[^\n]{0,60}\b(--fix|unsafe fixes)\b"
    r"|\bupdate ruff\b"
    r"|^STY\b",
    re.IGNORECASE,
)
BOT_MARKERS = (
    "dependabot",
    "renovate",
    "pre-commit-ci",
    "github-actions",
    "allcontributors",
    "all-contributors",
    "pyup.io",
    "imgbot",
    "greenkeeper",
    "mergify",
    "[bot]",
    "bors[bot]",
)
TEST_DIR = re.compile(
    r"(^|/)(tests|test|testing|testsuite|_tests|_regtests)(/|$)",
    re.IGNORECASE,
)
TEST_FILE = re.compile(r"(^|/)(test_[^/]+\.py|[^/]+_test\.py|[^/]+_tests\.py)$")
DOC_PATH = re.compile(
    r"(^|/)(docs?|documentation|changelog\.d|news|history|author|license)(/|$)"
    r"|\.(md|rst|txt|adoc)$",
    re.IGNORECASE,
)
NON_CANDIDATE_SOURCE = re.compile(
    r"(^|/)(examples?|benchmarks?|asv_bench|ci|ci_tools|\.github|devtools|tools|scripts)(/|$)"
    r"|(^|/)(setup\.py|versioneer\.py|conftest\.py|noxfile\.py)$",
    re.IGNORECASE,
)
NATIVE_SOURCE = re.compile(r"\.(c|cc|cpp|cxx|h|hpp|hxx|pyx|pxd)$", re.IGNORECASE)
HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
RANDOM_SEED_PREFIX = "e101-random-baseline"
SAMPLE_SEED = "e101-verification-rehearsal-training|2024-01-01T00:00:00Z"


def parse_cut(value: str) -> dt.datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    stamp = dt.datetime.fromisoformat(text)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=dt.timezone.utc)
    return stamp.astimezone(dt.timezone.utc)


def parse_date(value: str) -> dt.datetime:
    return parse_cut(value)


def run_git(repo: str, args: list[str], check: bool = True) -> str:
    proc = subprocess.run(
        ["git", "-C", repo, *args],
        capture_output=True,
        text=True,
        check=False,
        errors="replace",
    )
    if check and proc.returncode != 0:
        raise SystemExit(
            f"git {' '.join(args)} failed ({proc.returncode}): {proc.stderr.strip()[:400]}"
        )
    return proc.stdout


def is_bot(name: str, email: str) -> bool:
    blob = f"{name} {email}".lower()
    return any(marker in blob for marker in BOT_MARKERS)


def is_test_path(path: str) -> bool:
    return bool(TEST_DIR.search(path) or TEST_FILE.search(path))


def is_doc_path(path: str) -> bool:
    if is_test_path(path):
        return False
    return bool(DOC_PATH.search(path))


def is_native_path(path: str) -> bool:
    return bool(NATIVE_SOURCE.search(path))


def is_candidate_source(path: str) -> bool:
    if not path.endswith(".py"):
        return False
    if is_test_path(path) or is_doc_path(path) or NON_CANDIDATE_SOURCE.search(path):
        return False
    return True


def issue_numbers(message: str) -> list[int]:
    found = []
    for match in ISSUE_REF.finditer(message):
        raw = next((g for g in match.groups() if g), None)
        if raw:
            found.append(int(raw))
    return sorted(set(found))


def exclusion_reason(message: str, paths: list[str]) -> str | None:
    if SECURITY.search(message):
        return "security"
    if paths and all(is_doc_path(p) for p in paths):
        return "docs-only"
    non_docs = [p for p in paths if not is_doc_path(p)]
    if FORMAT_ONLY.search(message):
        # Format/lint commits often touch test files (ruff/black on the tree)
        # without behavioural test intent.
        return "format-or-refactor-only"
    if DEPS.search(message):
        if not non_docs or all(
            p.endswith(
                (
                    ".lock",
                    ".txt",
                    ".in",
                    ".toml",
                    ".cfg",
                    "yarn.lock",
                    "package-lock.json",
                    "pyproject.toml",
                    "setup.py",
                    "setup.cfg",
                    ".yaml",
                    ".yml",
                )
            )
            or "requirements" in p.lower()
            or "/_vendor/" in p
            for p in non_docs
        ):
            return "dependency-bump"
    return None


def guard_repo(github_repo: str) -> None:
    key = github_repo.strip().lower()
    if key in EVAL_REPOS or any(key.endswith("/" + ev.split("/")[1]) for ev in EVAL_REPOS):
        raise SystemExit(
            f"refusing evaluation repository {github_repo!r}: "
            "E101 training census must not clone, count, or inspect eval repos"
        )
    if key not in {r.lower() for r in TRAINING_REPOS}:
        raise SystemExit(f"refusing unlisted repository {github_repo!r}")


def load_commits(repo: str) -> list[dict]:
    out = run_git(
        repo,
        [
            "log",
            "--no-merges",
            "--format=%x1e%H%x1f%cI%x1f%an%x1f%ae%x1f%s%x1f%B%x1d",
            "--name-only",
        ],
    )
    commits = []
    for rec in out.split("\x1e"):
        rec = rec.strip("\n")
        if not rec:
            continue
        if "\x1d" in rec:
            header, names = rec.split("\x1d", 1)
        else:
            header, names = rec, ""
        parts = header.split("\x1f")
        if len(parts) < 6:
            continue
        sha, cdate, an, ae, subject, body = parts[0], parts[1], parts[2], parts[3], parts[4], parts[5]
        paths = [p for p in names.splitlines() if p.strip()]
        commits.append(
            {
                "sha": sha,
                "committer_date": cdate,
                "author_name": an,
                "author_email": ae,
                "subject": subject,
                "message": body,
                "paths": paths,
            }
        )
    return commits


def snapshot_at_cut(repo: str, cut: dt.datetime) -> str:
    stamp = cut.strftime("%Y-%m-%d %H:%M:%S +0000")
    sha = run_git(repo, ["rev-list", "-1", "--before=" + stamp, "HEAD"]).strip()
    if not sha:
        raise SystemExit("no commit found strictly before cut T")
    return sha


def list_tree_files(repo: str, treeish: str) -> list[str]:
    out = run_git(repo, ["ls-tree", "-r", "--name-only", treeish])
    return [p for p in out.splitlines() if p]


def extract_functions(source: str, path: str) -> list[dict]:
    try:
        tree = ast.parse(source, filename=path)
    except SyntaxError:
        return []
    regions: list[dict] = []

    def walk(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                walk(child, f"{prefix}{child.name}.")
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                regions.append(
                    {
                        "path": path,
                        "qualname": f"{prefix}{child.name}",
                        "start_line": child.lineno,
                        "end_line": getattr(child, "end_lineno", child.lineno) or child.lineno,
                    }
                )
                walk(child, f"{prefix}{child.name}.")
            elif isinstance(
                child,
                (ast.Module, ast.If, ast.Try, ast.With, ast.For, ast.While, ast.ExceptHandler),
            ):
                walk(child, prefix)

    walk(tree, "")
    return regions


def file_line_count(repo: str, treeish: str, path: str) -> int:
    src = run_git(repo, ["show", f"{treeish}:{path}"], check=False)
    if not src:
        return 0
    return src.count("\n") + (0 if src.endswith("\n") or src == "" else 1)


def parse_diff(text: str) -> list[dict]:
    files: list[dict] = []
    old_path = new_path = None
    hunks: list[dict] = []
    minus_lines: list[int] = []
    plus_lines: list[int] = []

    def flush_file() -> None:
        nonlocal old_path, new_path, hunks
        if old_path is not None or new_path is not None:
            files.append({"old_path": old_path, "new_path": new_path, "hunks": hunks})
        old_path = new_path = None
        hunks = []

    cur_minus = cur_plus = None
    cur_minus_lines: list[int] = []
    cur_plus_lines: list[int] = []

    def flush_hunk() -> None:
        nonlocal cur_minus, cur_plus, cur_minus_lines, cur_plus_lines
        if cur_minus is not None:
            hunks.append(
                {
                    "old_start": cur_minus[0],
                    "old_count": cur_minus[1],
                    "new_start": cur_plus[0],
                    "new_count": cur_plus[1],
                    "minus_lines": cur_minus_lines,
                    "plus_lines": cur_plus_lines,
                }
            )
        cur_minus = cur_plus = None
        cur_minus_lines = []
        cur_plus_lines = []

    minus_i = plus_i = 0
    for raw in text.splitlines():
        if raw.startswith("diff --git "):
            flush_hunk()
            flush_file()
            continue
        if raw.startswith("rename from "):
            old_path = raw[len("rename from ") :]
            continue
        if raw.startswith("rename to "):
            new_path = raw[len("rename to ") :]
            continue
        if raw.startswith("copy from "):
            old_path = raw[len("copy from ") :]
            continue
        if raw.startswith("copy to "):
            new_path = raw[len("copy to ") :]
            continue
        if raw.startswith("--- "):
            val = raw[4:].strip()
            if val.startswith("a/"):
                val = val[2:]
            old_path = None if val == "/dev/null" else val
            continue
        if raw.startswith("+++ "):
            val = raw[4:].strip()
            if val.startswith("b/"):
                val = val[2:]
            new_path = None if val == "/dev/null" else val
            continue
        m = HUNK_RE.match(raw)
        if m:
            flush_hunk()
            old_start = int(m.group(1))
            old_count = int(m.group(2)) if m.group(2) is not None else 1
            new_start = int(m.group(3))
            new_count = int(m.group(4)) if m.group(4) is not None else 1
            cur_minus = (old_start, old_count)
            cur_plus = (new_start, new_count)
            cur_minus_lines = []
            cur_plus_lines = []
            minus_i = old_start
            plus_i = new_start
            continue
        if cur_minus is None:
            continue
        if raw.startswith("\\"):
            continue
        if raw.startswith("-"):
            cur_minus_lines.append(minus_i)
            minus_i += 1
        elif raw.startswith("+"):
            cur_plus_lines.append(plus_i)
            plus_i += 1
        elif raw.startswith(" "):
            minus_i += 1
            plus_i += 1
    flush_hunk()
    flush_file()
    return files


def map_parent_line(mapping_pack: Any, parent_line: int) -> int | None:
    if mapping_pack is None:
        return parent_line  # identity; file unchanged between T and parent
    if mapping_pack == "added-after-T":
        return None
    mapping, entry = mapping_pack
    if parent_line in mapping:
        return mapping[parent_line]
    if entry.get("_identity_tail"):
        t_cursor = entry["_t_cursor"]
        p_cursor = entry["_p_cursor"]
        if parent_line >= p_cursor:
            return t_cursor + (parent_line - p_cursor)
    return None



def file_exists_at(repo: str, treeish: str, path: str) -> bool:
    proc = subprocess.run(
        ["git", "-C", repo, "cat-file", "-e", f"{treeish}:{path}"],
        capture_output=True,
        check=False,
    )
    return proc.returncode == 0


def follow_names(repo: str, commit: str, path: str) -> list[str]:
    out = run_git(
        repo,
        ["log", "--follow", "--name-only", "--pretty=format:%H", commit, "--", path],
        check=False,
    )
    names: list[str] = []
    seen: set[str] = set()
    for line in out.splitlines():
        line = line.strip()
        if not line or len(line) == 40 and all(c in "0123456789abcdef" for c in line):
            continue
        if line not in seen:
            seen.add(line)
            names.append(line)
    if path not in seen:
        names.append(path)
    return names


def resolve_path_at_t(repo: str, t_sha: str, later_commit: str, later_path: str) -> str | None:
    """Find the path of the same file in the tree at T, if any."""
    if file_exists_at(repo, t_sha, later_path):
        return later_path
    for name in follow_names(repo, later_commit, later_path):
        if file_exists_at(repo, t_sha, name):
            return name
    return None


def _mapping_from_hunks(hunks: list[dict], t_path: str) -> tuple[dict[int, int], dict]:
    mapping: dict[int, int] = {}
    t_cursor = 1
    p_cursor = 1
    for h in sorted(hunks, key=lambda h: (h["old_start"], h["new_start"])):
        t_start, t_count = h["old_start"], h["old_count"]
        p_start, p_count = h["new_start"], h["new_count"]
        t_hunk_begin = t_start if t_count > 0 else t_start + 1
        p_hunk_begin = p_start if p_count > 0 else p_start + 1
        while t_cursor < t_hunk_begin and p_cursor < p_hunk_begin:
            mapping[p_cursor] = t_cursor
            t_cursor += 1
            p_cursor += 1
        t_cursor = t_start + t_count if t_count > 0 else t_start + 1
        p_cursor = p_start + p_count if p_count > 0 else p_start + 1
    return mapping, {
        "_t_cursor": t_cursor,
        "_p_cursor": p_cursor,
        "_identity_tail": True,
        "old_path": t_path,
    }


def build_t_parent_maps(repo: str, t_sha: str, parent_sha: str, parent_paths: list[str]) -> dict[str, Any]:
    """Map parent-tree paths and lines back to the tree at T.

    When git's rename threshold misses a move (common if a file also
    changed a lot after T), fall back to `git log --follow` to recover
    the path at T, then diff the two blobs directly.
    """
    packs: dict[str, Any] = {}
    if not parent_paths:
        return packs
    for path in parent_paths:
        t_path = resolve_path_at_t(repo, t_sha, parent_sha, path)
        if t_path is None:
            packs[path] = "added-after-T"
            continue
        if t_path == path:
            diff = run_git(
                repo,
                ["diff", "-U0", t_sha, parent_sha, "--", path],
                check=False,
            )
        else:
            # Explicit blob-to-blob diff so a post-T move still maps lines.
            diff = run_git(
                repo,
                ["diff", "-U0", f"{t_sha}:{t_path}", f"{parent_sha}:{path}"],
                check=False,
            )
        parsed = parse_diff(diff)
        use_difflib = False
        if parsed:
            entry = parsed[0]
            entry["old_path"] = t_path
            entry["new_path"] = path
            hunks = entry["hunks"]
            # A single whole-file hunk means git found no common context
            # (typical after a heavy post-T rewrite or a low-similarity move).
            if len(hunks) == 1:
                h = hunks[0]
                t_src = run_git(repo, ["show", f"{t_sha}:{t_path}"], check=False)
                t_len = t_src.count("\n") + (0 if not t_src or t_src.endswith("\n") else 1)
                if h["old_count"] >= max(1, t_len - 1):
                    use_difflib = True
            if not use_difflib:
                packs[path] = _mapping_from_hunks(hunks, t_path)
                continue
        # SequenceMatcher line map: still span intersection, more robust
        # than git's one-hunk rewrite.
        t_src = run_git(repo, ["show", f"{t_sha}:{t_path}"], check=False)
        p_src = run_git(repo, ["show", f"{parent_sha}:{path}"], check=False)
        t_lines = t_src.splitlines()
        p_lines = p_src.splitlines()
        sm = difflib.SequenceMatcher(a=t_lines, b=p_lines, autojunk=False)
        mapping: dict[int, int] = {}
        for a, b, sz in sm.get_matching_blocks():
            for i in range(sz):
                mapping[b + 1 + i] = a + 1 + i
        packs[path] = (
            mapping,
            {
                "_t_cursor": 1,
                "_p_cursor": 1,
                "_identity_tail": False,
                "old_path": t_path,
                "mapper": "difflib",
            },
        )
    return packs


def t_path_for_parent_path(packs: dict[str, Any], parent_path: str) -> str | None:
    pack = packs.get(parent_path)
    if pack is None:
        return parent_path
    if pack == "added-after-T":
        return None
    if isinstance(pack, tuple):
        return pack[1].get("old_path") or parent_path
    return parent_path


def regions_intersecting(regions_by_path: dict[str, list[dict]], path: str, lines: set[int]) -> list[dict]:
    if not path or not lines:
        return []
    hits = []
    for region in regions_by_path.get(path, []):
        start, end = region["start_line"], region["end_line"]
        if any(start <= ln <= end for ln in lines):
            hits.append(region)
    return hits


def commit_parent(repo: str, sha: str) -> str | None:
    out = run_git(repo, ["rev-parse", f"{sha}^"], check=False).strip()
    return out or None


def diff_numstat(repo: str, sha: str) -> dict[str, int]:
    out = run_git(repo, ["diff-tree", "--no-commit-id", "-r", "--numstat", sha], check=False)
    added = deleted = files = 0
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        a, d = parts[0], parts[1]
        if a == "-" or d == "-":
            files += 1
            continue
        added += int(a)
        deleted += int(d)
        files += 1
    return {"files": files, "insertions": added, "deletions": deleted}


def classify_commits(commits: list[dict], cut: dt.datetime) -> tuple[list[dict], list[dict], dict]:
    post_a = []
    pre_a = []
    counters: dict[str, Any] = defaultdict(int)
    excluded: dict[str, int] = defaultdict(int)
    for commit in commits:
        try:
            when = parse_date(commit["committer_date"])
        except ValueError:
            continue
        post = when >= cut
        if post:
            counters["post_t_non_merge"] += 1
        if is_bot(commit["author_name"], commit["author_email"]):
            if post:
                counters["post_t_bot"] += 1
            continue
        reason = exclusion_reason(commit["message"], commit["paths"])
        test_paths = [p for p in commit["paths"] if is_test_path(p)]
        is_fix = bool(FIX_LIKE.search(commit["message"]))
        if post and test_paths:
            counters["post_t_changes_tests"] += 1
        if reason:
            if post:
                excluded[reason] += 1
            continue
        rec = {
            **commit,
            "test_paths": test_paths,
            "issue_refs": issue_numbers(commit["message"]),
            "when": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        if test_paths and is_fix:
            if post:
                post_a.append(rec)
            else:
                pre_a.append(rec)
    counters["post_t_excluded"] = dict(excluded)
    return post_a, pre_a, dict(counters)



def qualname_leaf(name: str) -> str:
    return name.split(".")[-1]


def region_key(r: dict) -> tuple:
    return (r["path"], r["qualname"], r["start_line"], r["end_line"])


def apply_region_cap(regions_meta: list[dict], cap: int = REGION_CAP) -> tuple[list[dict], list[dict]]:
    """Keep at most cap regions. Preference: more intersecting mapped lines,
    then span over fallback, then (path, qualname, start_line).
    """
    if len(regions_meta) <= cap:
        for r in regions_meta:
            r["capped_out"] = False
        return regions_meta, []
    def sort_key(r: dict):
        span_first = 0 if r.get("attribution") == "span" else 1
        return (
            -int(r.get("intersection") or 0),
            span_first,
            r["path"],
            r["qualname"],
            r["start_line"],
        )
    ranked = sorted(regions_meta, key=sort_key)
    kept, discarded = ranked[:cap], ranked[cap:]
    for r in kept:
        r["capped_out"] = False
    for r in discarded:
        r["capped_out"] = True
    return kept, discarded


def changed_functions_in_file(
    repo: str,
    parent: str,
    sha: str,
    file_entry: dict,
) -> list[dict]:
    """Functions in the parent (or post-image for additions) that contain hunk lines."""
    ppath = file_entry.get("old_path") or file_entry.get("new_path")
    npath = file_entry.get("new_path") or file_entry.get("old_path")
    minus: set[int] = set()
    plus: set[int] = set()
    insert_pts: set[int] = set()
    for h in file_entry.get("hunks") or []:
        minus.update(h.get("minus_lines") or [])
        plus.update(h.get("plus_lines") or [])
        if h.get("old_count") == 0 and h.get("old_start"):
            insert_pts.add(h["old_start"])
    found: dict[str, dict] = {}
    if ppath and (minus or insert_pts):
        src = run_git(repo, ["show", f"{parent}:{ppath}"], check=False)
        for r in extract_functions(src, ppath):
            start, end = r["start_line"], r["end_line"]
            if any(start <= ln <= end for ln in minus | insert_pts):
                found[r["qualname"]] = r
    if npath and plus:
        src = run_git(repo, ["show", f"{sha}:{npath}"], check=False)
        for r in extract_functions(src, npath):
            start, end = r["start_line"], r["end_line"]
            if any(start <= ln <= end for ln in plus):
                found.setdefault(r["qualname"], r)
    return list(found.values())


def fallback_match_file(
    changed: list[dict],
    t_path: str,
    t_regions: list[dict],
) -> list[dict]:
    """Exact qualname, then unique-leaf, same T file only."""
    if not changed or not t_regions:
        return []
    t_by_qn = {}
    leaf_count: dict[str, int] = defaultdict(int)
    leaf_to_region: dict[str, dict] = {}
    for r in t_regions:
        t_by_qn[r["qualname"]] = r
        lf = qualname_leaf(r["qualname"])
        leaf_count[lf] += 1
        leaf_to_region[lf] = r
    changed_leaf_count: dict[str, int] = defaultdict(int)
    for c in changed:
        changed_leaf_count[qualname_leaf(c["qualname"])] += 1
    hits: dict[tuple, dict] = {}
    for c in changed:
        qn = c["qualname"]
        if qn in t_by_qn:
            r = t_by_qn[qn]
            rec = {
                "path": t_path,
                "qualname": r["qualname"],
                "start_line": r["start_line"],
                "end_line": r["end_line"],
                "intersection": 0,
                "attribution": "fallback_qualname",
                "fallback_kind": "exact",
                "changed_qualname": qn,
            }
            hits[region_key(rec)] = rec
            continue
        lf = qualname_leaf(qn)
        if leaf_count.get(lf) == 1 and changed_leaf_count.get(lf) == 1:
            r = leaf_to_region[lf]
            rec = {
                "path": t_path,
                "qualname": r["qualname"],
                "start_line": r["start_line"],
                "end_line": r["end_line"],
                "intersection": 0,
                "attribution": "fallback_qualname",
                "fallback_kind": "unique_leaf",
                "changed_qualname": qn,
            }
            hits[region_key(rec)] = rec
    return list(hits.values())


def attribute_commit(
    repo: str,
    commit: dict,
    t_sha: str,
    regions_by_path: dict[str, list[dict]],
) -> dict:
    sha = commit["sha"]
    parent = commit_parent(repo, sha)
    reasons: list[str] = []
    if not parent:
        return {"sha": sha, "regions": [], "unattributable": True, "reasons": ["no-parent"]}
    diff = run_git(repo, ["diff", "-U0", "--find-renames", "--find-copies", parent, sha], check=False)
    parsed = parse_diff(diff)
    source_files = []
    native_only = True
    had_source = False
    for f in parsed:
        path = f["new_path"] or f["old_path"]
        if not path:
            continue
        if is_test_path(path) or is_doc_path(path):
            continue
        if is_native_path(path):
            had_source = True
            reasons.append("native-source-only-or-present")
            continue
        native_only = False
        if not path.endswith(".py"):
            had_source = True
            continue
        if NON_CANDIDATE_SOURCE.search(path):
            continue
        had_source = True
        source_files.append(f)
    if not source_files:
        if any(is_native_path((f["new_path"] or f["old_path"] or "")) for f in parsed if (f["new_path"] or f["old_path"])):
            return {
                "sha": sha,
                "regions": [],
                "unattributable": True,
                "reasons": ["c-extension-or-native-hunks-only"],
            }
        return {
            "sha": sha,
            "regions": [],
            "unattributable": True,
            "reasons": ["no-non-test-python-source-hunks"],
        }

    parent_paths = [f["old_path"] or f["new_path"] for f in source_files if (f["old_path"] or f["new_path"])]
    # Pre-image lives on the parent (old_path of the fix diff).
    parent_paths = []
    preimage: dict[str, set[int]] = defaultdict(set)
    for f in source_files:
        ppath = f["old_path"] or f["new_path"]
        if not ppath:
            continue
        parent_paths.append(ppath)
        for h in f["hunks"]:
            for ln in h["minus_lines"]:
                preimage[ppath].add(ln)
            # If a hunk only adds lines (old_count==0), there is no pre-image line.
            # Attribute to nearby context by mapping the insertion point.
            if h["old_count"] == 0 and h["old_start"]:
                preimage[ppath].add(h["old_start"])
    packs = build_t_parent_maps(repo, t_sha, parent, sorted(set(parent_paths)))
    hit_keys: dict[tuple, dict] = {}
    files_with_span: set[str] = set()
    mapped_any = False
    unmapped_added_after = 0
    unmapped_other = 0
    no_span = 0
    mapped_to_noncandidate = 0
    t_path_by_parent: dict[str, str | None] = {}
    for ppath, lines in preimage.items():
        pack = packs.get(ppath)
        t_path = t_path_for_parent_path(packs, ppath)
        t_path_by_parent[ppath] = t_path
        t_lines: set[int] = set()
        for ln in lines:
            tln = map_parent_line(pack, ln)
            if tln is None:
                if pack == "added-after-T":
                    unmapped_added_after += 1
                else:
                    unmapped_other += 1
                continue
            t_lines.add(tln)
            mapped_any = True
        if not t_path:
            unmapped_added_after += 1
            continue
        if not is_candidate_source(t_path):
            if t_lines:
                mapped_to_noncandidate += 1
            continue
        hits = regions_intersecting(regions_by_path, t_path, t_lines)
        if t_lines and not hits:
            no_span += 1
        for region in hits:
            rec = {
                "path": region["path"],
                "qualname": region["qualname"],
                "start_line": region["start_line"],
                "end_line": region["end_line"],
                "intersection": sum(
                    1 for ln in t_lines if region["start_line"] <= ln <= region["end_line"]
                ),
                "attribution": "span",
                "fallback_kind": None,
            }
            key = region_key(rec)
            prev = hit_keys.get(key)
            if prev:
                prev["intersection"] = max(prev["intersection"], rec["intersection"])
            else:
                hit_keys[key] = rec
            files_with_span.add(ppath)

    # Fallback only on Path A Python files with no line-mapped region.
    fallback_applied = 0
    for f in source_files:
        ppath = f.get("old_path") or f.get("new_path")
        if not ppath or ppath in files_with_span:
            continue
        t_path = t_path_by_parent.get(ppath)
        if t_path is None:
            t_path = resolve_path_at_t(repo, t_sha, parent, ppath)
            t_path_by_parent[ppath] = t_path
        if not t_path or not is_candidate_source(t_path):
            continue
        changed = changed_functions_in_file(repo, parent, sha, f)
        matches = fallback_match_file(changed, t_path, regions_by_path.get(t_path, []))
        for rec in matches:
            key = region_key(rec)
            if key not in hit_keys:
                hit_keys[key] = rec
                fallback_applied += 1

    pre_cap = list(hit_keys.values())
    kept, discarded = apply_region_cap(pre_cap, REGION_CAP)
    regions = kept
    reasons_out = []
    if not regions:
        if unmapped_added_after and not mapped_any:
            reasons_out.append("changed-lines-introduced-after-T")
        if no_span:
            reasons_out.append("mapped-but-outside-function-span")
        if mapped_to_noncandidate:
            reasons_out.append("mapped-to-non-candidate-path")
        if unmapped_other and not mapped_any:
            reasons_out.append("line-map-failed")
        if not reasons_out:
            reasons_out.append("unattributable-other")
    return {
        "sha": sha,
        "regions": regions,
        "regions_before_cap": pre_cap,
        "regions_capped_out": discarded,
        "unattributable": not regions,
        "reasons": reasons_out,
        "fallback_regions": sum(1 for r in regions if r.get("attribution") == "fallback_qualname"),
        "span_regions": sum(1 for r in regions if r.get("attribution") == "span"),
        "debug": {
            "mapped_any": mapped_any,
            "unmapped_added_after": unmapped_added_after,
            "unmapped_other": unmapped_other,
            "no_span": no_span,
            "mapped_to_noncandidate": mapped_to_noncandidate,
            "fallback_applied": fallback_applied,
            "n_before_cap": len(pre_cap),
            "n_capped_out": len(discarded),
        },
    }



def pre_t_features(
    repo: str,
    t_sha: str,
    cut: dt.datetime,
    regions: list[dict],
    pre_a_shas: set[str],
    commits_by_sha: dict[str, dict],
) -> None:
    """Fill churn, recency, last-bugfix-recency, file_size onto each region.

    One `git log --follow -U0` per file, walking newest-to-oldest and
    composing a post-image-to-T line map. This is span intersection on
    surviving lineage (a deletion that left no T line is a known miss).
    """
    stamp = cut.strftime("%Y-%m-%d %H:%M:%S +0000")
    by_path: dict[str, list[dict]] = defaultdict(list)
    for r in regions:
        r["churn"] = 0
        r["recency_ts"] = None
        r["bugfix_recency_ts"] = None
        by_path[r["path"]].append(r)
        r["file_size"] = r.get("file_size") or 0

    def post_to_t(ln: int, tmap: dict[int, int] | None) -> int | None:
        if tmap is None:
            return ln
        return tmap.get(ln)

    def compose_pre_map(parsed: list[dict], tmap: dict[int, int] | None) -> dict[int, int]:
        pre_to_t: dict[int, int] = {}
        # Use the first followed file entry; git log --follow should be one file.
        hunks = []
        for f in parsed:
            hunks.extend(f["hunks"])
        hunks.sort(key=lambda h: (h["old_start"], h["new_start"]))
        pre_cursor = 1
        post_cursor = 1
        for h in hunks:
            t_start, t_count = h["old_start"], h["old_count"]  # pre-image
            p_start, p_count = h["new_start"], h["new_count"]  # post-image
            pre_begin = t_start if t_count > 0 else t_start + 1
            post_begin = p_start if p_count > 0 else p_start + 1
            while pre_cursor < pre_begin and post_cursor < post_begin:
                tln = post_to_t(post_cursor, tmap)
                if tln is not None:
                    pre_to_t[pre_cursor] = tln
                pre_cursor += 1
                post_cursor += 1
            pre_cursor = t_start + t_count if t_count > 0 else t_start + 1
            post_cursor = p_start + p_count if p_count > 0 else p_start + 1
        # Identity tail: map a reasonable further stretch of unchanged lines.
        if hunks:
            for i in range(0, 20000):
                tln = post_to_t(post_cursor + i, tmap)
                if tln is None and tmap is not None and (post_cursor + i) not in (tmap or {}):
                    # Still allow identity-at-T for the first step (tmap is None).
                    if tmap is not None:
                        break
                if tmap is None:
                    pre_to_t[pre_cursor + i] = post_cursor + i
                elif tln is not None:
                    pre_to_t[pre_cursor + i] = tln
                else:
                    break
        return pre_to_t

    for path_i, (path, path_regions) in enumerate(by_path.items(), 1):
        if path_i == 1 or path_i % 10 == 0:
            print(f"    features file {path_i}/{len(by_path)} {path}", flush=True)
        out = run_git(
            repo,
            [
                "log",
                "--follow",
                "-U0",
                "--format=%x1e%H%x09%cI",
                "--before=" + stamp,
                t_sha,
                "--",
                path,
            ],
            check=False,
        )
        records = []
        for rec in out.split("\x1e"):
            rec = rec.strip("\n")
            if not rec.strip():
                continue
            first, _, rest = rec.partition("\n")
            first = first.strip()
            if "\t" not in first:
                continue
            sha, cdate = first.split("\t", 1)
            parsed = parse_diff(rest) if rest.strip() else []
            records.append((sha.strip(), cdate.strip(), parsed))
        tmap: dict[int, int] | None = None  # None = post line is already a T line
        seen: dict[tuple, set[str]] = defaultdict(set)
        for sha, cdate, parsed in records:
            touched: set[int] = set()
            for f in parsed:
                for h in f["hunks"]:
                    if h["new_count"] > 0:
                        for i in range(h["new_count"]):
                            tln = post_to_t(h["new_start"] + i, tmap)
                            if tln is not None:
                                touched.add(tln)
                    elif h["new_start"]:
                        tln = post_to_t(h["new_start"], tmap)
                        if tln is not None:
                            touched.add(tln)
            if parsed:
                tmap = compose_pre_map(parsed, tmap if tmap is not None else None)
                # After the first commit, post-image of older commits maps through tmap.
            if not touched:
                continue
            hits = regions_intersecting({path: path_regions}, path, touched)
            for region in hits:
                key = (region["path"], region["qualname"], region["start_line"])
                if sha in seen[key]:
                    continue
                seen[key].add(sha)
                region["churn"] += 1
                if region["recency_ts"] is None or cdate > region["recency_ts"]:
                    region["recency_ts"] = cdate
                if sha in pre_a_shas:
                    if region["bugfix_recency_ts"] is None or cdate > region["bugfix_recency_ts"]:
                        region["bugfix_recency_ts"] = cdate



def precision_at_k(ranked: list[dict], k: int) -> float:
    top = ranked[:k]
    if not top:
        return 0.0
    return sum(1 for r in top if r.get("positive")) / float(k)


def rank_regions(regions: list[dict], key_fn, reverse: bool, random_order: dict | None = None) -> list[dict]:
    def sort_key(r: dict):
        primary = key_fn(r)
        path, q, start = r["path"], r["qualname"], r["start_line"]
        return (primary, path, q, start)

    # For random, use a precomputed order integer (higher = earlier if reverse).
    return sorted(regions, key=sort_key, reverse=reverse)


def seeded_rng(repo: str, cut_iso: str) -> random.Random:
    raw = f"{RANDOM_SEED_PREFIX}|{repo}|{cut_iso}".encode("utf-8")
    digest = hashlib.sha256(raw).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def region_id(r: dict) -> str:
    return f"{r['path']}:{r['qualname']}:{r['start_line']}-{r['end_line']}"


def process_repo(github_repo: str, repo_dir: str, cut: dt.datetime) -> dict:
    guard_repo(github_repo)
    if not os.path.isdir(repo_dir):
        raise SystemExit(f"clone missing for {github_repo}: directory not found")
    print(f"== {github_repo} ==", flush=True)
    t_sha = snapshot_at_cut(repo_dir, cut)
    print(f"  snapshot {t_sha[:12]}", flush=True)
    commits = load_commits(repo_dir)
    print(f"  loaded {len(commits)} non-merge commits", flush=True)
    post_a, pre_a, counters = classify_commits(commits, cut)
    print(f"  post-T Path A candidates: {len(post_a)}; test-changing: {counters.get('post_t_changes_tests')}", flush=True)

    tree_files = list_tree_files(repo_dir, t_sha)
    native_files = [p for p in tree_files if is_native_path(p)]
    cand_files = [p for p in tree_files if is_candidate_source(p)]
    regions: list[dict] = []
    parse_failures = 0
    file_sizes: dict[str, int] = {}
    for path in cand_files:
        src = run_git(repo_dir, ["show", f"{t_sha}:{path}"], check=False)
        file_sizes[path] = src.count("\n") + (0 if not src or src.endswith("\n") else 1)
        extracted = extract_functions(src, path)
        if not extracted and src.strip():
            # Parsed or not: if syntax failed, extract_functions returns [].
            try:
                ast.parse(src, filename=path)
            except SyntaxError:
                parse_failures += 1
        for r in extracted:
            r["file_size"] = file_sizes[path]
            regions.append(r)
    regions_by_path: dict[str, list[dict]] = defaultdict(list)
    for r in regions:
        regions_by_path[r["path"]].append(r)
    print(f"  {len(cand_files)} candidate py files, {len(regions)} regions, {len(native_files)} native files (excluded as units)", flush=True)

    attributed = []
    unattributable = []
    positive_keys: set[tuple] = set()
    attr_records = []
    for i, commit in enumerate(post_a, 1):
        if i % 10 == 0 or i == 1:
            print(f"  attributing {i}/{len(post_a)}", flush=True)
        result = attribute_commit(repo_dir, commit, t_sha, regions_by_path)
        stats = diff_numstat(repo_dir, commit["sha"])
        def slim_region(r):
            return {
                "path": r["path"],
                "qualname": r["qualname"],
                "start_line": r["start_line"],
                "end_line": r["end_line"],
                "intersection": r.get("intersection", 0),
                "attribution": r.get("attribution", "span"),
                "fallback_kind": r.get("fallback_kind"),
                "changed_qualname": r.get("changed_qualname"),
                "capped_out": r.get("capped_out", False),
            }
        rec = {
            "sha": commit["sha"],
            "subject": commit["subject"][:200],
            "committer_date": commit["committer_date"],
            "issue_refs": commit["issue_refs"],
            "test_paths": commit["test_paths"],
            "diff": stats,
            "regions": [slim_region(r) for r in result["regions"]],
            "regions_capped_out": [slim_region(r) for r in result.get("regions_capped_out") or []],
            "n_regions_before_cap": result.get("debug", {}).get("n_before_cap", len(result["regions"])),
            "unattributable": result["unattributable"],
            "reasons": result["reasons"],
            "fallback_regions": result.get("fallback_regions", 0),
            "span_regions": result.get("span_regions", 0),
        }
        attr_records.append(rec)
        if result["unattributable"]:
            unattributable.append(rec)
        else:
            attributed.append(rec)
            for r in result["regions"]:
                positive_keys.add((r["path"], r["qualname"], r["start_line"], r["end_line"]))

    for r in regions:
        key = (r["path"], r["qualname"], r["start_line"], r["end_line"])
        r["positive"] = key in positive_keys

    print(f"  attributed {len(attributed)}; unattributable {len(unattributable)}", flush=True)
    pre_a_shas = {c["sha"] for c in pre_a}
    commits_by_sha = {c["sha"]: c for c in commits}
    print("  computing pre-T features (training only)...", flush=True)
    pre_t_features(repo_dir, t_sha, cut, regions, pre_a_shas, commits_by_sha)

    cut_iso = cut.strftime("%Y-%m-%dT%H:%M:%SZ")
    rng = seeded_rng(github_repo, cut_iso)
    order = list(range(len(regions)))
    rng.shuffle(order)
    rand_index = {region_id(r): i for r, i in zip(regions, order)}

    def recency_key(r: dict):
        # Missing recency sorts last when reverse=True (use empty string).
        return r["recency_ts"] or ""

    def bugfix_key(r: dict):
        return r["bugfix_recency_ts"] or ""

    baselines = {
        "random": rank_regions(regions, lambda r: -rand_index[region_id(r)], reverse=True),
        "churn": rank_regions(regions, lambda r: r["churn"], reverse=True),
        "file_size": rank_regions(regions, lambda r: r["file_size"], reverse=True),
        "recency": rank_regions(regions, recency_key, reverse=True),
        "last_modified_by_bugfix": rank_regions(regions, bugfix_key, reverse=True),
    }
    k = 20
    p_at_k = {name: precision_at_k(ranked, k) for name, ranked in baselines.items()}

    reason_counts: dict[str, int] = defaultdict(int)
    for rec in unattributable:
        for reason in rec["reasons"] or ["unattributable-other"]:
            reason_counts[reason] += 1

    fallback_commits = sum(1 for a in attributed if a.get("fallback_regions", 0) > 0)
    fallback_only_commits = sum(
        1 for a in attributed if a.get("fallback_regions", 0) > 0 and a.get("span_regions", 0) == 0
    )
    exact_pairs = 0
    unique_leaf_pairs = 0
    fallback_pairs = []
    capped_commits = 0
    capped_regions = 0
    for a in attributed:
        if a.get("regions_capped_out"):
            capped_commits += 1
            capped_regions += len(a["regions_capped_out"])
        for r in a["regions"]:
            if r.get("attribution") != "fallback_qualname":
                continue
            pair = {
                "github_repo": github_repo,
                "sha": a["sha"],
                "subject": a["subject"],
                "path": r["path"],
                "qualname": r["qualname"],
                "changed_qualname": r.get("changed_qualname"),
                "fallback_kind": r.get("fallback_kind"),
                "start_line": r["start_line"],
                "end_line": r["end_line"],
            }
            fallback_pairs.append(pair)
            if r.get("fallback_kind") == "exact":
                exact_pairs += 1
            elif r.get("fallback_kind") == "unique_leaf":
                unique_leaf_pairs += 1

    meets_floor_15 = len(attributed) >= 15
    meets_floor = len(attributed) >= ATTRIBUTED_FLOOR
    return {
        "github_repo": github_repo,
        "role": "training",
        "cut_t": cut_iso,
        "snapshot_sha": t_sha,
        "scored_prospector": False,
        "commit_records_loaded": len(commits),
        "candidate_py_files_at_t": len(cand_files),
        "native_files_at_t": len(native_files),
        "regions_at_t": len(regions),
        "parse_failures": parse_failures,
        "counts": {
            "post_t_non_merge_commits": counters.get("post_t_non_merge", 0),
            "post_t_bot_commits_skipped": counters.get("post_t_bot", 0),
            "post_t_excluded": counters.get("post_t_excluded", {}),
            "post_t_commits_that_change_tests": counters.get("post_t_changes_tests", 0),
            "candidate_verified_fixes_path_a": len(post_a),
            "attributed_to_pre_t_region": len(attributed),
            "attributed_via_fallback_commits": fallback_commits,
            "attributed_fallback_only_commits": fallback_only_commits,
            "fallback_exact_pairs": exact_pairs,
            "fallback_unique_leaf_pairs": unique_leaf_pairs,
            "commits_with_regions_capped": capped_commits,
            "regions_discarded_by_cap": capped_regions,
            "unattributable": len(unattributable),
            "unattributable_reasons": dict(reason_counts),
            "positive_regions": len(positive_keys),
            "pre_t_path_a_commits": len(pre_a),
            "meets_15_attributed_floor": meets_floor_15,
            "meets_10_attributed_floor": meets_floor,
        },
        "fallback_pairs": fallback_pairs,
        "baseline_p_at_20": p_at_k,
        "random_seed_material": f"{RANDOM_SEED_PREFIX}|{github_repo}|{cut_iso}",
        "attributed": attributed,
        "unattributable": unattributable,
        "regions_compact": [
            {
                "path": r["path"],
                "qualname": r["qualname"],
                "start_line": r["start_line"],
                "end_line": r["end_line"],
                "churn": r["churn"],
                "file_size": r["file_size"],
                "recency_ts": r["recency_ts"],
                "bugfix_recency_ts": r["bugfix_recency_ts"],
                "positive": r["positive"],
            }
            for r in regions
        ],
    }


def pick_sample(results: list[dict], sample_size: int) -> list[dict]:
    triples = []
    for repo in results:
        for item in repo["attributed"]:
            if not item["regions"]:
                continue
            # Diversify: one region per commit, first by (path, qualname).
            region = sorted(
                item["regions"],
                key=lambda r: (r["path"], r["qualname"], r["start_line"]),
            )[0]
            triples.append(
                {
                    "github_repo": repo["github_repo"],
                    "sha": item["sha"],
                    "subject": item["subject"],
                    "committer_date": item["committer_date"],
                    "issue_refs": item["issue_refs"],
                    "test_paths": item["test_paths"],
                    "diff": item["diff"],
                    "region": region,
                }
            )
    rng = random.Random(int.from_bytes(hashlib.sha256(SAMPLE_SEED.encode()).digest()[:8], "big"))
    by_repo: dict[str, list[dict]] = defaultdict(list)
    for t in triples:
        by_repo[t["github_repo"]].append(t)
    # Stratify: shuffle within repo, take a round-robin share, then fill.
    for repo, items in by_repo.items():
        rng.shuffle(items)
        by_repo[repo] = items
    chosen: list[dict] = []
    repos = sorted(by_repo)
    if not repos:
        return []
    # At least one from each repo that has attributions, then fill to sample_size.
    for repo in repos:
        if by_repo[repo] and len(chosen) < sample_size:
            item = by_repo[repo].pop(0)
            item["sample_id"] = len(chosen) + 1
            chosen.append(item)
    leftover = []
    for repo in repos:
        leftover.extend(by_repo[repo])
    rng.shuffle(leftover)
    for item in leftover:
        if len(chosen) >= sample_size:
            break
        item["sample_id"] = len(chosen) + 1
        chosen.append(item)
    return chosen


def render_sample_markdown(sample: list[dict], seed: str, sample_size: int) -> str:
    lines = [
        "# E101 training verification rehearsal sample",
        "",
        "- **Date:** 2026-11-29",
        "- **Status:** Training rehearsal only. No prospector or baseline",
        "  scores are included. Evaluation repositories are not in this",
        "  sample and were not inspected.",
        "- **Protocol:** [E101](E101-real-repo-replay.md), [DR-006](../decisions/DR-006-e101-pre-census-defaults.md)",
        f"- **Sample seed:** `{seed}`",
        f"- **Target size:** {sample_size}; **drawn:** {len(sample)}",
        "",
        "## Who should review this",
        "",
        "A **separate agent** — not the agent that implemented the",
        "training census, attribution prototype, or any later scores —",
        "should re-judge each item: does it meet the official Path A",
        "definition (a post-T bug-fix commit that adds or changes a",
        "regression test, after the exclusion list)? Answer yes, no, or",
        "unsure. The reviewer must not be shown prospector or baseline",
        "scores or ranks.",
        "",
        "The implementing agent that prepared this sheet must **not**",
        "carry out or dispatch that review. Kevin should hand the sheet",
        "to the separate reviewing agent.",
        "",
        "Agreement will later be scored against the official automated",
        "labels (all items below were automatically labelled Path A and",
        "attributed to the listed pre-T region). Thresholds remain",
        "Cohen's κ ≥ 0.70, or simple yes/no agreement ≥ 90% under the",
        "E101 treatment of \"unsure\".",
        "",
        "## Items",
        "",
    ]
    for item in sample:
        r = item["region"]
        issues = ", ".join(f"#{n}" for n in item["issue_refs"]) if item["issue_refs"] else "(none recorded in the commit message)"
        tests = ", ".join(f"`{p}`" for p in item["test_paths"][:12])
        if len(item["test_paths"]) > 12:
            tests += f", … ({len(item['test_paths'])} test paths)"
        d = item["diff"]
        lines.extend(
            [
                f"### Item {item['sample_id']}: `{item['github_repo']}` `{item['sha'][:12]}`",
                "",
                f"- Repository: `{item['github_repo']}`",
                f"- Commit: `{item['sha']}`",
                f"- Committer date: {item['committer_date']}",
                f"- Subject: {item['subject']}",
                f"- Diff stats: {d.get('files', 0)} files, +{d.get('insertions', 0)} / −{d.get('deletions', 0)}",
                f"- Attributed pre-T region: `{r['path']}` `{r['qualname']}` lines {r['start_line']}–{r['end_line']} at cut T",
                f"- Linked issue numbers parsed from the message: {issues}",
                f"- Test paths changed: {tests or '(none listed)'}",
                f"- Verdict (yes / no / unsure): _pending review_",
                "",
            ]
        )
    lines.extend(
        [
            "## Reviewer notes",
            "",
            "Please record a verdict for every item. Do not look up or",
            "ask for prospector scores. Additional comments may be",
            "attached under each item.",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clones-dir", required=True, help="Directory containing training-repo clones (name = repo name)")
    parser.add_argument("--cut-t", default=CUT_DEFAULT)
    parser.add_argument("--json-out", required=True)
    parser.add_argument("--sample-out", default=None)
    parser.add_argument("--sample-size", type=int, default=20)
    parser.add_argument(
        "--only-repo",
        action="append",
        default=None,
        help="Limit to this owner/name (repeatable). Still refused if it is an eval repo.",
    )
    args = parser.parse_args(argv)
    cut = parse_cut(args.cut_t)
    selected = TRAINING_REPOS
    if args.only_repo:
        selected = args.only_repo
    results = []
    for github_repo in selected:
        guard_repo(github_repo)
        dirname = CLONE_DIR_NAME.get(github_repo, github_repo.split("/", 1)[1])
        repo_dir = os.path.join(args.clones_dir, dirname)
        results.append(process_repo(github_repo, repo_dir, cut))

    sample = pick_sample(results, args.sample_size) if args.sample_out else []
    slim_repos = []
    for repo in results:
        rec = dict(repo)
        rec.pop("regions_compact", None)
        slim_repos.append(rec)
    summary = {
        "schema_version": 1,
        "study": "E101",
        "kind": "training-census-attribution-baselines-dr007",
        "scored_prospector": False,
        "evaluation_repos_inspected": False,
        "cut_t": cut.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "amendment": "DR-007",
        "outcome": "path_a_only",
        "k": 20,
        "retrieved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "retrieved_at_zone_note": "UTC; report in America/Vancouver (UTC-7)",
        "script": "scripts/e101_training_census.py",
        "note": (
            "Training only, under DR-007 (floor 10; exact then unique-leaf "
            "fallback; cap of 8). No prospector composite was scored or "
            "tuned. Evaluation repositories were not cloned or inspected. "
            "The original verification sample file was not regenerated."
        ),
        "repos": slim_repos,
    }
    if args.sample_out:
        summary["verification_sample_seed"] = SAMPLE_SEED
        summary["verification_sample_ids"] = [
            {"sample_id": s["sample_id"], "github_repo": s["github_repo"], "sha": s["sha"]}
            for s in sample
        ]
    out_dir = os.path.dirname(os.path.abspath(args.json_out))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(args.json_out, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
        fh.write("\n")
    print(f"wrote {args.json_out}", flush=True)
    if args.sample_out:
        text = render_sample_markdown(sample, SAMPLE_SEED, args.sample_size)
        with open(args.sample_out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"wrote {args.sample_out}", flush=True)
    # stdout table
    print("\nPER-REPO COUNTS", flush=True)
    for r in results:
        c = r["counts"]
        print(
            f"{r['github_repo']:32} tests={c['post_t_commits_that_change_tests']:4} "
            f"pathA={c['candidate_verified_fixes_path_a']:3} attr={c['attributed_to_pre_t_region']:3} "
            f"fb={c.get('attributed_via_fallback_commits', 0)}/{c.get('attributed_fallback_only_commits', 0)} "
            f"unattr={c['unattributable']:3} floor10={c.get('meets_10_attributed_floor')} "
            f"P@20 {r['baseline_p_at_20']}",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
