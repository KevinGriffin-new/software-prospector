#!/usr/bin/env python3
"""Count post-cut-T verified useful-maintenance candidates for E101.

Feasibility helper only. This script does not score a prospector or
any baseline. In the design-and-setup round it must be pointed only
at training-repository clones.

Usage:
  python3 scripts/e101_count_verified_candidates.py \\
    --repo-dir PATH/TO/CLONE \\
    --cut-t 2024-01-01T00:00:00Z \\
    [--github-repo owner/name] \\
    [--sample-features N] \\
    [--json-out PATH]
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import json
import os
import re
import subprocess
import sys
from collections import Counter

CUT_DEFAULT = "2024-01-01T00:00:00Z"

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
    r"\b(autoformat|reformat|apply (black|ruff|isort|prettier)|format.?only)\b",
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
BUG_LABEL = re.compile(r"^(bug|defect|type:\s*bug|kind/bug)$", re.IGNORECASE)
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


def parse_cut(value: str) -> dt.datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    stamp = dt.datetime.fromisoformat(text)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=dt.timezone.utc)
    return stamp.astimezone(dt.timezone.utc)


def run_git(repo: str, args: list[str], check: bool = True) -> str:
    proc = subprocess.run(
        ["git", "-C", repo, *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if check and proc.returncode != 0:
        raise SystemExit(
            f"git {' '.join(args)} failed ({proc.returncode}): {proc.stderr.strip()}"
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


NON_CANDIDATE_SOURCE = re.compile(
    r"(^|/)(examples?|benchmarks?|asv_bench|ci|ci_tools|\.github|devtools|tools|scripts)(/|$)"
    r"|(^|/)(setup\.py|versioneer\.py|conftest\.py|noxfile\.py)$",
    re.IGNORECASE,
)


def is_candidate_source(path: str) -> bool:
    if is_test_path(path) or is_doc_path(path) or NON_CANDIDATE_SOURCE.search(path):
        return False
    return path.endswith(".py")


def issue_numbers(message: str) -> list[int]:
    found = []
    for match in ISSUE_REF.finditer(message):
        raw = match.group(1) or match.group(2)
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
    if FORMAT_ONLY.search(message) and not any(is_test_path(p) for p in paths):
        return "format-or-refactor-only"
    if DEPS.search(message):
        if not non_docs or all(
            p.endswith((".lock", ".txt", ".in", ".toml", ".cfg", "yarn.lock", "package-lock.json"))
            or "requirements" in p.lower()
            or p.endswith("pyproject.toml")
            or p.endswith("setup.py")
            or p.endswith("setup.cfg")
            or "/_vendor/" in p
            or p.endswith(".yaml")
            or p.endswith(".yml")
            for p in non_docs
        ):
            return "dependency-bump"
    return None


def load_commits(repo: str) -> list[dict]:
    """Load non-merge commits with paths. Uses a stable two-step git log."""
    fmt = "%H%x09%cI%x09%an%x09%ae%x09%P%x09%s"
    lines = run_git(repo, ["log", "--format=" + fmt, "--no-merges"]).splitlines()
    commits = []
    for line in lines:
        if not line.strip():
            continue
        sha, cdate, an, ae, parents, subject = line.split("\t", 5)
        if parents.strip() and len(parents.split()) > 1:
            continue
        body = run_git(repo, ["log", "-1", "--format=%B", sha])
        names = run_git(repo, ["diff-tree", "--no-commit-id", "--name-only", "-r", sha])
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


def parse_date(value: str) -> dt.datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    stamp = dt.datetime.fromisoformat(text)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=dt.timezone.utc)
    return stamp.astimezone(dt.timezone.utc)


def snapshot_at_cut(repo: str, cut: dt.datetime) -> str:
    # The last commit with committer date strictly before T.
    stamp = cut.strftime("%Y-%m-%d %H:%M:%S")
    sha = run_git(
        repo,
        ["rev-list", "-1", "--before=" + stamp + " +0000", "HEAD"],
    ).strip()
    if not sha:
        raise SystemExit("no commit found strictly before cut T")
    return sha


def extract_functions(source: str, path: str) -> list[dict]:
    try:
        tree = ast.parse(source, filename=path)
    except SyntaxError:
        return []
    regions = []

    def walk(node, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                walk(child, f"{prefix}{child.name}.")
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                regions.append(
                    {
                        "path": path,
                        "qualname": f"{prefix}{child.name}",
                        "start_line": child.lineno,
                        "end_line": getattr(child, "end_lineno", child.lineno),
                    }
                )
                walk(child, f"{prefix}{child.name}.")
            elif isinstance(child, (ast.Module, ast.If, ast.Try)):
                walk(child, prefix)

    walk(tree, "")
    return regions


def list_py_files(repo: str, treeish: str) -> list[str]:
    out = run_git(repo, ["ls-tree", "-r", "--name-only", treeish])
    files = []
    for path in out.splitlines():
        if is_candidate_source(path):
            files.append(path)
    return files


def sample_pre_t_features(repo: str, cut: dt.datetime, sample_n: int) -> dict:
    snap = snapshot_at_cut(repo, cut)
    files = sorted(list_py_files(repo, snap))
    # Deterministic spread: take evenly spaced files, then regions from those.
    if not files:
        return {"snapshot": snap, "files_considered": 0, "regions_extracted": 0, "regions_sampled": []}
    take_files = files
    if len(files) > max(sample_n, 1):
        step = max(1, len(files) // sample_n)
        take_files = files[::step][:sample_n]
    regions: list[dict] = []
    parse_failures = 0
    for path in take_files:
        source = run_git(repo, ["show", f"{snap}:{path}"], check=False)
        extracted = extract_functions(source, path)
        if not extracted and not source.strip():
            parse_failures += 1
            continue
        if not extracted:
            # File parsed but had no functions; skip.
            continue
        regions.extend(extracted)
    sampled = regions[:sample_n]
    # File-level pre-T churn as a coarse feasibility check (not the official region-span feature).
    cut_stamp = cut.strftime("%Y-%m-%d %H:%M:%S +0000")
    for region in sampled:
        # --follow needs git log, not rev-list, and a single path.
        log = run_git(
            repo,
            [
                "log",
                "--follow",
                "--format=%H",
                "--before=" + cut_stamp,
                "HEAD",
                "--",
                region["path"],
            ],
        )
        region["pre_t_file_churn_commits"] = len([ln for ln in log.splitlines() if ln.strip()])
        last = run_git(
            repo,
            [
                "log",
                "--follow",
                "-1",
                "--format=%cI",
                "--before=" + cut_stamp,
                "HEAD",
                "--",
                region["path"],
            ],
        ).strip()
        region["pre_t_file_last_committer_date"] = last or None
    churns = [r["pre_t_file_churn_commits"] for r in sampled]
    churns_sorted = sorted(churns)
    mid = churns_sorted[len(churns_sorted) // 2] if churns_sorted else None
    return {
        "snapshot_sha": snap,
        "source_py_files_at_t": len(files),
        "files_opened_for_sample": len(take_files),
        "regions_extracted_from_sample_files": len(regions),
        "parse_or_empty_failures": parse_failures,
        "regions_sampled": sampled,
        "sample_file_churn_min": churns_sorted[0] if churns_sorted else None,
        "sample_file_churn_median": mid,
        "sample_file_churn_max": churns_sorted[-1] if churns_sorted else None,
        "note": (
            "Sampled churn is file-level commit count before T, not the "
            "official region-span intersection feature. No model is scored."
        ),
    }


def fetch_issue(github_repo: str, number: int) -> dict | None:
    proc = subprocess.run(
        ["gh", "api", f"repos/{github_repo}/issues/{number}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return None
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None


def bug_like_labels(issue: dict) -> list[str]:
    names = [lab.get("name", "") for lab in issue.get("labels", [])]
    return [n for n in names if BUG_LABEL.search(n.strip()) or "bug" in n.lower()]


def classify(commits: list[dict], cut: dt.datetime, github_repo: str | None) -> dict:
    post = []
    for commit in commits:
        when = parse_date(commit["committer_date"])
        if when < cut:
            continue
        post.append(commit)

    counters = Counter()
    path_a = []
    path_b = []
    excluded = Counter()
    issue_cache: dict[int, dict | None] = {}

    for commit in post:
        counters["post_t_non_merge"] += 1
        if is_bot(commit["author_name"], commit["author_email"]):
            counters["bot"] += 1
            continue
        reason = exclusion_reason(commit["message"], commit["paths"])
        if reason:
            excluded[reason] += 1
            continue
        test_paths = [p for p in commit["paths"] if is_test_path(p)]
        if test_paths:
            counters["post_t_changes_tests"] += 1
        message = commit["message"]
        rec = {
            "sha": commit["sha"],
            "committer_date": commit["committer_date"],
            "subject": commit["subject"][:200],
            "test_paths_count": len(test_paths),
            "issue_refs": issue_numbers(message),
        }
        if test_paths and FIX_LIKE.search(message):
            path_a.append(rec)
        if github_repo and test_paths:
            for number in rec["issue_refs"]:
                if number not in issue_cache:
                    issue_cache[number] = fetch_issue(github_repo, number)
                issue = issue_cache[number]
                if not issue:
                    continue
                if str(issue.get("state", "")).lower() != "closed":
                    continue
                labels = bug_like_labels(issue)
                if labels:
                    rec_b = dict(rec)
                    rec_b["issue"] = number
                    rec_b["issue_labels"] = labels
                    path_b.append(rec_b)
                    break

    shas_a = {r["sha"] for r in path_a}
    shas_b = {r["sha"] for r in path_b}
    union = shas_a | shas_b
    return {
        "post_t_non_merge_commits": counters["post_t_non_merge"],
        "post_t_bot_commits_skipped": counters["bot"],
        "post_t_excluded": dict(excluded),
        "post_t_commits_that_change_tests": counters["post_t_changes_tests"],
        "path_a_fix_message_and_test_change": len(shas_a),
        "path_b_closed_bug_issue_and_test_change": len(shas_b),
        "verified_candidate_commits_union": len(union),
        "path_a_shas": sorted(shas_a),
        "path_b_shas": sorted(shas_b),
        "union_shas": sorted(union),
        "path_b_looked_up": github_repo is not None,
        "issues_queried": len(issue_cache),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-dir", required=True, help="Path to a local git clone")
    parser.add_argument("--cut-t", default=CUT_DEFAULT, help="Cut T as an ISO-8601 UTC timestamp")
    parser.add_argument("--github-repo", default=None, help="owner/name, used only for Path B issue labels")
    parser.add_argument("--sample-features", type=int, default=0, help="If >0, extract a small pre-T feature sample")
    parser.add_argument("--json-out", default=None, help="Optional path to write the JSON report")
    args = parser.parse_args(argv)

    repo = os.path.abspath(args.repo_dir)
    if not os.path.isdir(os.path.join(repo, ".git")) and not os.path.isfile(os.path.join(repo, ".git")):
        raise SystemExit(f"not a git repository: {args.repo_dir}")
    cut = parse_cut(args.cut_t)
    origin = run_git(repo, ["remote", "get-url", "origin"], check=False).strip()
    head = run_git(repo, ["rev-parse", "HEAD"]).strip()
    commits = load_commits(repo)
    counts = classify(commits, cut, args.github_repo)
    report = {
        "study": "E101",
        "kind": "training-feasibility-smoke",
        "scored": False,
        "cut_t": cut.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "github_repo": args.github_repo,
        "origin_url": origin or None,
        "head": head,
        "commit_records_loaded": len(commits),
        "counts": {k: v for k, v in counts.items() if not k.endswith("_shas")},
        "union_sha_count": counts["verified_candidate_commits_union"],
    }
    if args.sample_features > 0:
        report["feature_sample"] = sample_pre_t_features(repo, cut, args.sample_features)
    # SHA lists can be large; keep them only in the JSON file, not required in stdout.
    report_full = dict(report)
    report_full["path_a_shas"] = counts["path_a_shas"]
    report_full["path_b_shas"] = counts["path_b_shas"]
    report_full["union_shas"] = counts["union_shas"]
    print(json.dumps(report, indent=2))
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as fh:
            json.dump(report_full, fh, indent=2)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
