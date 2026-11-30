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
    [--sample-size 20] \\
    [--linked-issue-cache data/e101-linked-issues-training-dr009.json] \\
    [--no-fetch-linked-issues]

Rules: DR-007 + DR-008 + DR-009 (see experiments/E101-path-a-rules.md).
Linked issue/PR lookups are read-only `gh api` calls against training
repositories only, cached on disk; --no-fetch-linked-issues replays the
cache offline.
"""

from __future__ import annotations

import argparse
import copy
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
# DR-009: fallback only on identical fully qualified name.
ALLOW_UNIQUE_LEAF_FALLBACK = False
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
SAMPLE_SEED_2 = "e101-verification-rehearsal-2|2024-01-01T00:00:00Z"
# Full SHAs from experiments/e101-verification-sample-training.md (rehearsal 1).
# The second sample must not reuse any of these commits.
EXCLUDE_SAMPLE1_SHAS = frozenset({
    "d79d5cbcd00ba889081f69255f5bb36a89e9dc5a",
    "0c1fb579e01e9038b1b343a68ca86a241e1b08df",
    "950abb6d1602a87d590a6ce2d139517b96c7603b",
    "f1487d4dc52f141e21eeeaff6fbbdc06755b65da",
    "99e8f248fe3c0ccf6c4f8b1b766032ce4dfc89db",
    "bc88b986797b5d9df4f88b1c5b7f7fe3c01ea9fa",
    "21a770993341eff413e8404db5f96d80ef0830eb",
    "3fec9f129f11affca61ffe4c7460ba39c208b75b",
    "8200a8c1498dcf81312fce9d297d55489a177467",
    "68994217fbe253835989e7c1e3eeef5c653088d1",
    "efa6c93fbe16d8b9104226e1e687ea92966f745f",
    "471801e30a4432a79535e8a3a21685dc19e934c5",
    "d0673488e389b36989f495d5006b78f0b9ff9527",
    "8de05337485a2d7adf430fb78c0adcc6b306eeca",
    "8d9dd2fd697e20026f239660a4fcc9b0d8667164",
    "ddff7e400096bef5d7cb78f9da04aec1870b085e",
    "59b167db1ba364422e1505e8e112f8447764cd22",
    "bfa0edb1112c02e1e466aedd7154f39a6f95c54b",
    "1e7d5bc43b740f56040ed564fac0a7ff56e8858a",
    "7d39785e7a651f8a5fdbd8444909808ef77e69e6",
})
REDOS = re.compile(
    r"\b(redos|re-?dos|catastrophic backtrack(?:ing)?|exponential backtrack(?:ing)?)\b",
    re.IGNORECASE,
)
TYPING_TYPO_MSG = re.compile(
    r"\b(typos?|typographical|typing errors?|type hints?|type annotations?)\b",
    re.IGNORECASE,
)
REFACTOR_MSG = re.compile(
    r"\b(refactor(?:ed|ing|s)?|renames?|renamed|extract(?:ed|ion)?(?:\s+class)?|create \w+ class)\b",
    re.IGNORECASE,
)
ENHANCEMENT_MSG = re.compile(
    r"^feat\b|:feat\b|feat:|\benhancement\b|\bproposal\b|\badds? option\b|\badd option\b|\badded option\b",
    re.IGNORECASE,
)
BUG_WORDS = re.compile(
    r"\b(bug|incorrect|wrong|crash|failure|failed|regression|broken|incorrectly)\b",
    re.IGNORECASE,
)
ISSUE_CLOSE_TOKEN = re.compile(
    r"\b(?:close|closes|closed|fix|fixes|fixed|resolve|resolves|resolved)\s+#\d+\b",
    re.IGNORECASE,
)
TYPING_OR_REFACTOR_PHRASE = re.compile(
    r"\b(typos?|typographical|typing(?:\s+errors?)?|type hints?|type annotations?|"
    r"refactor(?:ed|ing|s)?|renames?|renamed|extract(?:ed|ion)?(?:\s+class)?|"
    r"create \w+ class|enhancement|proposal|adds? option|add option|added option)\b",
    re.IGNORECASE,
)
ASSERT_CALL_NAMES = frozenset({
    "raises", "warns", "deprecated_call", "fail",
    "assert_equal", "assert_allclose", "assert_array_equal",
    "assert_array_almost_equal", "assert_almost_equal",
    "assert_raises", "assertAlmostEqual", "assertEqual",
    "assertRaises", "assertWarns", "assertTrue", "assertFalse",
    "assertIs", "assertIsNone", "assertIsNotNone", "assertIn",
    "assertNotIn", "assertRaisesRegex", "assertWarnsRegex",
})
ASSERT_LINE_RE = re.compile(
    r"\b(assert|pytest\.raises|pytest\.warns|pytest\.fail|self\.assert|self\.fail|"
    r"assert_equal|assert_allclose|assert_array_equal|assertParse|assertRaises)\b"
)
FIX_TYPO_CLAUSE = re.compile(
    r"\b(?:fix(?:ed|es|ing)?|bugfix)\s+(?:a\s+number\s+of\s+minor\s+|more\s+|a\s+few\s+|some\s+|test\s+suite\s+|the\s+)*(?:typos?|typographical(?:\s+errors?)?|typing(?:\s+errors?)?|type\s+hints?|type\s+annotations?)\b",
    re.IGNORECASE,
)
TEST_DEF_RE = re.compile(r"^\s*(?:async\s+)?def\s+(test_\w+|\w+_test)\s*\(", re.MULTILINE)
LIT_IN_LINE = re.compile(r"""('([^'\\]|\\.)*'|"([^"\\]|\\.)*"|\b\d+(?:\.\d+)?\b)""")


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
    # DR-009 section 6: broadened security pattern (replaces SECURITY).
    if SECURITY_DR009.search(message):
        return "security"
    if REDOS.search(message):
        return "redos-or-catastrophic-backtracking"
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



def _strip_locs(node: ast.AST) -> ast.AST:
    for n in ast.walk(node):
        for attr in ("lineno", "col_offset", "end_lineno", "end_col_offset"):
            if hasattr(n, attr):
                try:
                    setattr(n, attr, 0)
                except Exception:
                    pass
        if hasattr(n, "ctx"):
            try:
                n.ctx = ast.Load()
            except Exception:
                pass
    return node


def _dump(node: ast.AST) -> str:
    return ast.dump(_strip_locs(copy.deepcopy(node)), include_attributes=False)


def _call_name(func: ast.AST) -> str:
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ""


def _is_test_function(name: str) -> bool:
    return name.startswith("test") or name.endswith("_test")


def _function_qualname(stack: list[str], name: str) -> str:
    return ".".join(stack + [name]) if stack else name


def _walk_test_functions(tree: ast.AST) -> set[str]:
    found: set[str] = set()

    def visit(node: ast.AST, stack: list[str]) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if _is_test_function(node.name):
                found.add(_function_qualname(stack, node.name))
            for child in ast.iter_child_nodes(node):
                visit(child, stack + [node.name])
            return
        if isinstance(node, ast.ClassDef):
            for child in ast.iter_child_nodes(node):
                visit(child, stack + [node.name])
            return
        for child in ast.iter_child_nodes(node):
            visit(child, stack)

    visit(tree, [])
    return found


def _is_assertion_call(func: ast.AST) -> bool:
    name = _call_name(func)
    if name in ASSERT_CALL_NAMES or name.startswith("assertParse") or name.startswith("assertRaises"):
        return True
    if isinstance(func, ast.Attribute):
        if name.startswith("assert") or name == "fail":
            return True
        # numpy.testing.assert_* / np.testing.assert_*
        if name.startswith("assert_") and _call_name(func.value) in {"testing", "np", "numpy"}:
            return True
        if name.startswith("assert_") and isinstance(func.value, ast.Attribute) and func.value.attr == "testing":
            return True
    return False


def _assertion_nodes(tree: ast.AST) -> list[ast.AST]:
    out: list[ast.AST] = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Assert):
            out.append(n)
        elif isinstance(n, ast.Call) and _is_assertion_call(n.func):
            out.append(n)
        elif isinstance(n, ast.With):
            for item in n.items:
                if isinstance(item.context_expr, ast.Call) and _is_assertion_call(item.context_expr.func):
                    out.append(item.context_expr)
        elif isinstance(n, ast.AsyncWith):
            for item in n.items:
                if isinstance(item.context_expr, ast.Call) and _is_assertion_call(item.context_expr.func):
                    out.append(item.context_expr)
    return out


def _replace_constants(node: ast.AST) -> ast.AST:
    n = _strip_locs(copy.deepcopy(node))
    for c in ast.walk(n):
        if isinstance(c, ast.Constant):
            c.value = "LIT"
    return n


def _replace_ids_and_constants(node: ast.AST) -> ast.AST:
    n = _replace_constants(node)
    for c in ast.walk(n):
        if isinstance(c, ast.Name):
            c.id = "ID"
        elif isinstance(c, ast.Attribute):
            c.attr = "ID"
        elif isinstance(c, ast.arg):
            c.arg = "ID"
    return n


def _const_skel(node: ast.AST) -> str:
    return ast.dump(_replace_constants(node), include_attributes=False)


def _full_skel(node: ast.AST) -> str:
    return ast.dump(_replace_ids_and_constants(node), include_attributes=False)


def _parametrize_cases(tree: ast.AST) -> set[str]:
    found: set[str] = set()

    def deco_is_parametrize(d: ast.AST) -> bool:
        node = d
        if isinstance(node, ast.Call):
            func = node.func
        else:
            func = node
        # pytest.mark.parametrize or parametrize
        name = _call_name(func)
        return name == "parametrize"

    def visit(node: ast.AST, stack: list[str]) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            q = _function_qualname(stack, node.name)
            for d in node.decorator_list:
                if not deco_is_parametrize(d) or not isinstance(d, ast.Call) or len(d.args) < 2:
                    continue
                argnames = _dump(d.args[0])
                cases = d.args[1]
                elements: list[ast.AST] = []
                if isinstance(cases, (ast.List, ast.Tuple)):
                    elements = list(cases.elts)
                else:
                    elements = [cases]
                for el in elements:
                    found.add(f"{q}|{argnames}|{_dump(el)}")
            for child in ast.iter_child_nodes(node):
                visit(child, stack + [node.name])
            return
        if isinstance(node, ast.ClassDef):
            for child in ast.iter_child_nodes(node):
                visit(child, stack + [node.name])
            return
        for child in ast.iter_child_nodes(node):
            visit(child, stack)

    visit(tree, [])
    return found


def _parse_source(src: str, path: str) -> ast.AST | None:
    if not src or not src.strip():
        return ast.parse("", filename=path)
    try:
        return ast.parse(src, filename=path)
    except SyntaxError:
        return None


def _blob(repo: str, treeish: str, path: str) -> str | None:
    out = run_git(repo, ["show", f"{treeish}:{path}"], check=False)
    # git show prints to stderr and empty stdout if missing
    proc_ok = run_git(repo, ["cat-file", "-e", f"{treeish}:{path}"], check=False)
    # run_git doesn't give return code. Use file_exists_at if present.
    return out if file_exists_at(repo, treeish, path) else None


def _line_test_names(src: str) -> set[str]:
    return set(TEST_DEF_RE.findall(src or ""))


def _line_assert_skels(src: str) -> set[str]:
    skels = set()
    for line in (src or "").splitlines():
        if ASSERT_LINE_RE.search(line):
            skels.add(LIT_IN_LINE.sub("LIT", line.strip()))
    return skels


def test_path_has_new_test_or_assertion(repo: str, sha: str, parent: str | None, path: str) -> bool:
    pre_src = _blob(repo, parent, path) if parent else None
    post_src = _blob(repo, sha, path)
    if post_src is None:
        return False
    pre_src = pre_src or ""
    pre_tree = _parse_source(pre_src, path)
    post_tree = _parse_source(post_src, path)
    if pre_tree is None or post_tree is None:
        if _line_test_names(post_src) - _line_test_names(pre_src):
            return True
        if _line_assert_skels(post_src) - _line_assert_skels(pre_src):
            return True
        return False
    if _walk_test_functions(post_tree) - _walk_test_functions(pre_tree):
        return True
    if _parametrize_cases(post_tree) - _parametrize_cases(pre_tree):
        return True
    post_asserts = _assertion_nodes(post_tree)
    pre_asserts = _assertion_nodes(pre_tree)
    pre_const = [ _const_skel(a) for a in pre_asserts ]
    pre_const_set = set(pre_const)
    new_const = any(_const_skel(a) not in pre_const_set for a in post_asserts)
    if not new_const:
        return False
    pre_full = list(_full_skel(a) for a in pre_asserts)
    post_full = list(_full_skel(a) for a in post_asserts)
    # One-to-one: if every post fully-stripped skeleton can be matched to a unique pre, it's rename/literal only.
    pre_counts: dict[str, int] = defaultdict(int)
    for s in pre_full:
        pre_counts[s] += 1
    unmatched = False
    for s in post_full:
        if pre_counts.get(s, 0) > 0:
            pre_counts[s] -= 1
        else:
            unmatched = True
            break
    return unmatched


def has_new_test_or_assertion(repo: str, sha: str, test_paths: list[str]) -> bool:
    parent = commit_parent(repo, sha)
    for path in test_paths:
        if test_path_has_new_test_or_assertion(repo, sha, parent, path):
            return True
    return False


def _is_typing_import(node: ast.AST) -> bool:
    mods = {"typing", "typing_extensions", "collections.abc"}
    if isinstance(node, ast.Import):
        return bool(node.names) and all((a.name.split(".")[0] in mods) for a in node.names)
    if isinstance(node, ast.ImportFrom):
        mod = node.module or ""
        return mod.split(".")[0] in mods or mod in mods
    return False


def _is_type_checking_test(test: ast.AST) -> bool:
    if isinstance(test, ast.Name) and test.id == "TYPE_CHECKING":
        return True
    if isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING":
        return True
    return False


def _drop_docstring(body: list) -> list:
    if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) and isinstance(body[0].value.value, str):
        return body[1:]
    return body


class _TypingStripper(ast.NodeTransformer):
    def visit_Import(self, node: ast.Import) -> ast.AST | None:
        if _is_typing_import(node):
            return None
        return self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> ast.AST | None:
        if _is_typing_import(node):
            return None
        return self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> ast.AST:
        self.generic_visit(node)
        if _call_name(node.func) == "cast" and len(node.args) >= 2:
            return node.args[1]
        return node

    def visit_AnnAssign(self, node: ast.AnnAssign) -> ast.AST | None:
        self.generic_visit(node)
        if node.value is not None:
            return ast.Assign(targets=[node.target], value=node.value)
        return None

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        self.generic_visit(node)
        node.returns = None
        for a in list(node.args.args) + list(node.args.kwonlyargs) + list(node.args.posonlyargs or []):
            a.annotation = None
        if node.args.vararg is not None:
            node.args.vararg.annotation = None
        if node.args.kwarg is not None:
            node.args.kwarg.annotation = None
        node.body = _drop_docstring(node.body)
        return node

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AST:
        self.generic_visit(node)
        node.returns = None
        for a in list(node.args.args) + list(node.args.kwonlyargs) + list(node.args.posonlyargs or []):
            a.annotation = None
        if node.args.vararg is not None:
            node.args.vararg.annotation = None
        if node.args.kwarg is not None:
            node.args.kwarg.annotation = None
        node.body = _drop_docstring(node.body)
        return node

    def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
        self.generic_visit(node)
        node.body = _drop_docstring(node.body)
        return node

    def visit_If(self, node: ast.If) -> ast.AST | list:
        self.generic_visit(node)
        if _is_type_checking_test(node.test):
            return node.orelse
        return node

    def visit_Module(self, node: ast.Module) -> ast.AST:
        self.generic_visit(node)
        node.body = _drop_docstring(node.body)
        return node


def _strip_typing_tree(tree: ast.AST) -> ast.AST:
    stripped = _TypingStripper().visit(copy.deepcopy(tree))
    return _strip_locs(stripped)


def _normalize_ids_tree(tree: ast.AST) -> ast.AST:
    n = copy.deepcopy(tree)
    for c in ast.walk(n):
        if isinstance(c, ast.Name):
            c.id = "ID"
        elif isinstance(c, ast.Attribute):
            c.attr = "ID"
        elif isinstance(c, ast.arg):
            c.arg = "ID"
        elif isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            c.name = "ID"
    return _strip_locs(n)


def _only_string_constants_differ(pre: ast.AST, post: ast.AST) -> bool:
    """True if dumps match after all Constant values are replaced."""
    def scrub(tree):
        t = copy.deepcopy(tree)
        for c in ast.walk(t):
            if isinstance(c, ast.Constant):
                c.value = "LIT"
        return _strip_locs(t)
    return ast.dump(scrub(pre), include_attributes=False) == ast.dump(scrub(post), include_attributes=False)


def product_diff_kind(repo: str, sha: str, paths: list[str]) -> str | None:
    """Return 'typing', 'rename', 'string-constants', or None (behavioural / unknown)."""
    parent = commit_parent(repo, sha)
    product = [p for p in paths if p.endswith(".py") and not is_test_path(p)]
    if not product:
        return None
    all_typing = True
    all_rename = True
    all_strings = True
    any_parsed = False
    for path in product:
        pre_src = (_blob(repo, parent, path) or "") if parent else ""
        post_src = _blob(repo, sha, path)
        if post_src is None and not pre_src:
            continue
        post_src = post_src or ""
        pre_tree = _parse_source(pre_src, path)
        post_tree = _parse_source(post_src, path)
        if pre_tree is None or post_tree is None:
            # Conservative: cannot prove a non-behavioural class.
            return None
        any_parsed = True
        pre_s = _strip_typing_tree(pre_tree)
        post_s = _strip_typing_tree(post_tree)
        if ast.dump(pre_s, include_attributes=False) != ast.dump(post_s, include_attributes=False):
            all_typing = False
        pre_n = _normalize_ids_tree(pre_s)
        post_n = _normalize_ids_tree(post_s)
        if ast.dump(pre_n, include_attributes=False) != ast.dump(post_n, include_attributes=False):
            all_rename = False
        if not _only_string_constants_differ(pre_s, post_s):
            all_strings = False
    if not any_parsed:
        return None
    if all_typing:
        return "typing"
    if all_rename:
        return "rename"
    if all_strings:
        return "string-constants"
    return None


def stripped_fix_message(message: str) -> str:
    text = FIX_TYPO_CLAUSE.sub(" ", message)
    text = ISSUE_CLOSE_TOKEN.sub(" ", text)
    text = TYPING_OR_REFACTOR_PHRASE.sub(" ", text)
    return text


def typo_typing_refactor_reason(message: str, subject: str, kind: str | None) -> str | None:
    if kind == "typing":
        return "typing-or-comment-only"
    if kind == "rename":
        return "rename-only-refactor"
    if kind == "string-constants" and TYPING_TYPO_MSG.search(message):
        return "typo-only-strings"
    subj = subject or message.splitlines()[0] if message else ""
    if TYPING_TYPO_MSG.search(subj):
        return "typing-or-typo-message"
    stripped = stripped_fix_message(message)
    still_fix = bool(FIX_LIKE.search(stripped) or BUG_WORDS.search(stripped))
    if not still_fix and (
        REFACTOR_MSG.search(subj) or ENHANCEMENT_MSG.search(subj) or REFACTOR_MSG.search(message)
        or ENHANCEMENT_MSG.search(message)
        or TYPING_TYPO_MSG.search(message)
        or kind in {"typing", "rename", "string-constants"}
    ):
        return "message-keyword-only"
    return None


def ancestor_set(repo: str, t_sha: str) -> set[str]:
    out = run_git(repo, ["rev-list", t_sha])
    return {line.strip() for line in out.splitlines() if line.strip()}


def function_qualnames_in_blob(repo: str, treeish: str, path: str) -> set[str] | None:
    src = _blob(repo, treeish, path)
    if src is None:
        return set()
    tree = _parse_source(src, path)
    if tree is None:
        return None
    found: set[str] = set()

    def visit(node: ast.AST, stack: list[str]) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found.add(_function_qualname(stack, node.name))
            for child in ast.iter_child_nodes(node):
                visit(child, stack + [node.name])
            return
        if isinstance(node, ast.ClassDef):
            for child in ast.iter_child_nodes(node):
                visit(child, stack + [node.name])
            return
        for child in ast.iter_child_nodes(node):
            visit(child, stack)

    visit(tree, [])
    return found


def apply_primary_region(regions: list[dict]) -> tuple[list[dict], list[dict]]:
    if len(regions) <= 1:
        return list(regions), []
    ordered = sorted(
        regions,
        key=lambda r: (
            -int(r.get("intersection") or 0),
            -(int(r.get("end_line") or 0) - int(r.get("start_line") or 0) + 1),
            r.get("path") or "",
            r.get("qualname") or "",
            int(r.get("start_line") or 0),
        ),
    )
    kept = [ordered[0]]
    discarded = ordered[1:]
    for r in discarded:
        r["capped_out"] = False
        r["not_primary"] = True
    return kept, discarded


# ---------------------------------------------------------------------------
# DR-009 (accepted 2026-11-30): anchored fix message, broadened security,
# rename-aware A1-A4, identical-qualname fallback, blame-at-cut and
# per-function typing check on the primary region.
# ---------------------------------------------------------------------------

MERGE_SUBJECT = re.compile(r"^\s*Merge (pull request #\d+\b|branch\b)", re.IGNORECASE)
FIX_SUBJECT = re.compile(
    r"\b(fix|fixes|fixed|fixing|bugfix|bug-fix|hotfix)\b"
    r"|\bregression\b(?!\s+(?:tests?|testing)\b)",
    re.IGNORECASE,
)
CLOSING_REF = re.compile(
    r"\b(?:close|closes|closed|fix|fixes|fixed|resolve|resolves|resolved):?\s+#\d+\b",
    re.IGNORECASE,
)
SECURITY_DR009 = re.compile(
    r"\b(security|vulnerabilit(?:y|ies)|vulnerable|cve(?:-\d{4}-\d+)?|ghsa(?:-[\w-]+)?|"
    r"advisory|exploit\w*|sandbox\w*|saniti[sz]\w*|injection|arbitrary code|"
    r"code execution|malicious)\b",
    re.IGNORECASE,
)
API_COMPAT = re.compile(
    r"\b(compat\w*|deprecat\w*|api|apis|interop\w*|pep\s?8|synonyms?|alias(?:es)?|"
    r"signatures?|keyword arguments?|kwargs?|numpy\s?2(?:\.\d+)?|python\s?3\.\d+|"
    r"backwards?)\b",
    re.IGNORECASE,
)
SAMPLE_SEED_3 = "e101-verification-rehearsal-3|2024-01-01T00:00:00Z"
# Full SHAs from experiments/e101-verification-sample-training-2.md (rehearsal 2).
EXCLUDE_SAMPLE2_SHAS = frozenset({
    "30d641daa25dbe00a5d069359c18baf12193d2ef",
    "bd2c611aa861032f09f19b20fac8e49df0de2f8f",
    "d23ff760f8448b51579016d96f39590018445724",
    "0577f26eb59eccabf9a43f1aaf2c693048943532",
    "cd15b715182d2f8eb31ea1d511c3f755209ef35f",
    "2682b22f3f2680e53e74d78f349d92c4afb1f721",
    "a6ae98ba59b993d0b6d0475e7cb3b0a33c853f22",
    "4076a18192f107407272002c78804cf1fb0eca4f",
    "16f348651c167f7d557230ecbdf5a678c62e72aa",
    "3c1df70c1caea63f32a4ab3ebe448c8b710b198f",
    "2daf3a469a9e903cc96b9f5a7a2b8afa670a6e06",
    "65d503517d146f83ce3f2ef804ee9448e6a16957",
    "f39d8b395ae56ee519e88382b23275fa72b14ae4",
    "0a2d906a3e6b9a30b6a0701588caec3937ff271f",
    "1b15cc7dd0fc0ac78db393f027b83825c62dc2da",
    "c847bb7a1312d72044dd7a4fd2af606b363547c8",
    "0d3c2d7a28f1314a4d631eaf828119ae68f05524",
    "36533ce58c563a309dba666ba1d6b6b4992a5129",
    "6f1362220007b9d868638630043636e0f3285a3f",
    "4ef2de36fd944690f339520a0c6a20769fa35f3c",
})
EXCLUDE_PRIOR_SAMPLE_SHAS = EXCLUDE_SAMPLE1_SHAS | EXCLUDE_SAMPLE2_SHAS


def effective_subject(subject: str, message: str) -> str:
    """Subject line, or the PR title (first non-empty body line) for merge subjects."""
    subj = (subject or "").strip()
    if not subj and message:
        subj = message.strip().splitlines()[0] if message.strip() else ""
    if MERGE_SUBJECT.search(subj):
        lines = (message or "").splitlines()
        # Body starts after the subject line.
        body = lines[1:] if lines and lines[0].strip() == subj else lines
        for line in body:
            if line.strip():
                return line.strip()
    return subj


def is_fix_message(subject: str, message: str) -> bool:
    """DR-009 section 5: fix word in the effective subject, or closing keyword + #N."""
    if FIX_SUBJECT.search(effective_subject(subject, message)):
        return True
    return bool(CLOSING_REF.search(message or "") or CLOSING_REF.search(subject or ""))


def security_text_hit(text: str) -> bool:
    return bool(SECURITY_DR009.search(text or ""))


def api_compat_tag(subject: str, message: str) -> bool:
    return bool(API_COMPAT.search(effective_subject(subject, message)) or API_COMPAT.search(message or ""))


def linked_issue_numbers(github_repo: str, message: str) -> list[int]:
    """Same-repository #N, owner/repo#N, and issue/PR URLs only."""
    owner, name = github_repo.split("/", 1)
    found: set[int] = set()
    for m in re.finditer(r"(?<![\w/.-])#(\d+)\b", message or ""):
        found.add(int(m.group(1)))
    for m in re.finditer(r"\b([\w.-]+)/([\w.-]+)#(\d+)\b", message or ""):
        if m.group(1).lower() == owner.lower() and m.group(2).lower() == name.lower():
            found.add(int(m.group(3)))
    for m in re.finditer(r"https://github\.com/([^/\s]+)/([^/\s]+)/(?:issues|pull)/(\d+)", message or ""):
        if m.group(1).lower() == owner.lower() and m.group(2).lower() == name.lower():
            found.add(int(m.group(3)))
    return sorted(found)


class LinkedIssueCache:
    """Read-only GitHub issue/PR title+label lookups, cached on disk.

    Only training repositories may be queried (guard_repo is enforced).
    """

    def __init__(self, path: str | None, fetch: bool = True):
        self.path = path
        self.fetch = fetch
        self.data: dict[str, dict] = {}
        self.fetched = 0
        if path and os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                loaded = json.load(fh)
            self.data = loaded.get("items", loaded)

    def get(self, github_repo: str, number: int) -> dict:
        guard_repo(github_repo)
        key = f"{github_repo}#{number}"
        if key in self.data:
            return self.data[key]
        if not self.fetch:
            return {"unavailable": True, "why": "not-in-cache-and-fetch-disabled"}
        proc = subprocess.run(
            ["gh", "api", f"repos/{github_repo}/issues/{number}"],
            capture_output=True, text=True, check=False,
        )
        rec: dict[str, Any]
        if proc.returncode != 0:
            rec = {"unavailable": True, "why": (proc.stderr or "").strip()[:200]}
        else:
            try:
                raw = json.loads(proc.stdout)
                rec = {
                    "title": raw.get("title") or "",
                    "labels": [lab.get("name", "") for lab in raw.get("labels") or []],
                    "is_pull_request": "pull_request" in raw,
                }
            except json.JSONDecodeError:
                rec = {"unavailable": True, "why": "bad-json"}
        rec["retrieved_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self.data[key] = rec
        self.fetched += 1
        return rec

    def save(self) -> None:
        if not self.path:
            return
        out_dir = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(out_dir, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "note": (
                        "DR-009 linked issue/PR titles and labels for post-T training "
                        "candidates (read-only GitHub REST via gh api). Bodies are not "
                        "stored or scanned. retrieved_at is UTC."
                    ),
                    "items": dict(sorted(self.data.items())),
                },
                fh,
                indent=2,
            )
            fh.write("\n")


def linked_issue_security_hit(github_repo: str, message: str, cache: LinkedIssueCache | None) -> tuple[bool, list[str]]:
    if cache is None:
        return False, []
    hits = []
    for n in linked_issue_numbers(github_repo, message):
        rec = cache.get(github_repo, n)
        if rec.get("unavailable"):
            continue
        text = " ".join([rec.get("title") or ""] + list(rec.get("labels") or []))
        if security_text_hit(text):
            hits.append(f"#{n}")
    return bool(hits), hits


def _test_items(tree: ast.AST, path_key: str) -> tuple[set[tuple], set[tuple]]:
    """(test functions keyed by (path, qualname), parametrize cases keyed by (path, argnames, case))."""
    funcs = {(path_key, q) for q in _walk_test_functions(tree)}
    cases = set()
    for c in _parametrize_cases(tree):
        _q, argnames, case = c.split("|", 2)
        cases.add((path_key, argnames, case))
    return funcs, cases


def test_preimage_sources(repo: str, sha: str, parent: str | None) -> list[tuple[str, str | None]]:
    """Changed test files as (post_path, pre_path) using rename/copy detection.

    Deleted test files are returned as (None-post) with their pre path; they
    contribute removed functions and assertions.
    """
    if not parent:
        out = run_git(repo, ["show", "--name-status", "--format=", sha], check=False)
    else:
        out = run_git(
            repo,
            ["diff", "--name-status", "--find-renames", "--find-copies", parent, sha],
            check=False,
        )
    pairs: list[tuple[str, str | None]] = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status = parts[0]
        if status.startswith(("R", "C")) and len(parts) >= 3:
            old, new = parts[1], parts[2]
            if is_test_path(new) or is_test_path(old):
                pairs.append((new, old))
        elif status.startswith("D"):
            if is_test_path(parts[1]):
                pairs.append(("", parts[1]))
        elif status.startswith("A"):
            if is_test_path(parts[1]):
                pairs.append((parts[1], None))
        else:
            if is_test_path(parts[1]):
                pairs.append((parts[1], parts[1]))
    return pairs


def has_new_test_or_assertion_dr009(repo: str, sha: str, parent: str | None = None) -> bool:
    """DR-009 section 4: rename-aware A1-A4 across the commit's changed test files."""
    if parent is None:
        parent = commit_parent(repo, sha)
    pairs = test_preimage_sources(repo, sha, parent)
    pre_funcs: set[tuple] = set()
    post_funcs: set[tuple] = set()
    pre_cases: set[tuple] = set()
    post_cases: set[tuple] = set()
    pre_asserts: list[ast.AST] = []
    post_asserts: list[ast.AST] = []
    for post_path, pre_path in pairs:
        key = post_path or pre_path or ""
        pre_src = (_blob(repo, parent, pre_path) or "") if (parent and pre_path) else ""
        post_src = (_blob(repo, sha, post_path) or "") if post_path else ""
        pre_tree = _parse_source(pre_src, key)
        post_tree = _parse_source(post_src, key)
        if pre_tree is None or post_tree is None:
            # A4: per-file line fallback with the same net-count rule.
            pre_names = _line_test_names(pre_src)
            post_names = _line_test_names(post_src)
            if len(post_names - pre_names) > len(pre_names - post_names):
                return True
            if post_path and (_line_assert_skels(post_src) - _line_assert_skels(pre_src)):
                return True
            continue
        f_pre, c_pre = _test_items(pre_tree, key)
        f_post, c_post = _test_items(post_tree, key)
        pre_funcs |= f_pre
        post_funcs |= f_post
        pre_cases |= c_pre
        post_cases |= c_post
        pre_asserts.extend(_assertion_nodes(pre_tree))
        post_asserts.extend(_assertion_nodes(post_tree))
    # A1: net new test functions.
    if len(post_funcs - pre_funcs) > len(pre_funcs - post_funcs):
        return True
    # A2: new parametrize case (function name ignored).
    if post_cases - pre_cases:
        return True
    # A3: pooled assertion skeletons.
    pre_const_set = {_const_skel(a) for a in pre_asserts}
    if not any(_const_skel(a) not in pre_const_set for a in post_asserts):
        return False
    pre_counts: dict[str, int] = defaultdict(int)
    for a in pre_asserts:
        pre_counts[_full_skel(a)] += 1
    for a in post_asserts:
        s = _full_skel(a)
        if pre_counts.get(s, 0) > 0:
            pre_counts[s] -= 1
        else:
            return True
    return False


def function_nodes_by_qualname(source: str, path: str) -> dict[str, list[ast.AST]] | None:
    try:
        tree = ast.parse(source or "", filename=path)
    except SyntaxError:
        return None
    found: dict[str, list[ast.AST]] = defaultdict(list)

    def visit(node: ast.AST, stack: list[str]) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                visit(child, stack + [child.name])
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                found[_function_qualname(stack, child.name)].append(child)
                visit(child, stack + [child.name])
            else:
                visit(child, stack)

    visit(tree, [])
    return dict(found)


def blame_lines(repo: str, rev: str, path: str, lines: list[int]) -> dict[int, dict]:
    """Plain `git blame --porcelain` (no -w/-M/-C). Returns line -> {sha, author_time}."""
    if not lines:
        return {}
    args = ["blame", "--porcelain"]
    for ln in sorted(set(lines)):
        args += ["-L", f"{ln},{ln}"]
    args += [rev, "--", path]
    out = run_git(repo, args, check=False)
    author_time: dict[str, int] = {}
    result: dict[int, dict] = {}
    cur_sha = None
    header = re.compile(r"^([0-9a-f]{40}) (\d+) (\d+)(?: (\d+))?$")
    pending: list[tuple[str, int]] = []
    for line in out.splitlines():
        m = header.match(line)
        if m:
            cur_sha = m.group(1)
            pending.append((cur_sha, int(m.group(3))))
            continue
        if line.startswith("author-time ") and cur_sha:
            author_time[cur_sha] = int(line.split()[1])
    for sha, final_line in pending:
        result[final_line] = {"sha": sha, "author_time": author_time.get(sha)}
    return result


def primary_region_checks(
    repo: str,
    parent: str,
    sha: str,
    region: dict,
    file_entry: dict | None,
    cut: dt.datetime,
    t_ancestors: set[str],
) -> dict:
    """DR-009 sections 1 and 3 on the primary region. Returns {ok, reason, ...}."""
    if not file_entry:
        return {"ok": False, "reason": "primary-no-pre-T-blamed-line", "detail": "no-file-entry"}
    ppath = file_entry.get("old_path") or file_entry.get("new_path")
    npath = file_entry.get("new_path") or file_entry.get("old_path")
    qn = region["qualname"]
    parent_src = run_git(repo, ["show", f"{parent}:{ppath}"], check=False) if ppath else ""
    parent_nodes = function_nodes_by_qualname(parent_src, ppath or "")
    if not parent_nodes or qn not in parent_nodes:
        return {"ok": False, "reason": "primary-no-pre-T-blamed-line", "detail": "no-identical-qualname-in-parent"}
    spans = [
        (n.lineno, getattr(n, "end_lineno", n.lineno) or n.lineno)
        for n in parent_nodes[qn]
    ]
    minus: set[int] = set()
    for h in file_entry.get("hunks") or []:
        minus.update(h.get("minus_lines") or [])
    in_func = sorted(ln for ln in minus if any(s <= ln <= e for s, e in spans))
    if not in_func:
        return {"ok": False, "reason": "primary-no-pre-T-blamed-line", "detail": "pure-insertion"}
    blamed = blame_lines(repo, parent, ppath, in_func)
    cut_epoch = int(cut.timestamp())
    pre_t_lines = [
        ln for ln, b in blamed.items()
        if b.get("author_time") is not None and b["author_time"] < cut_epoch and b["sha"] in t_ancestors
    ]
    if not pre_t_lines:
        return {
            "ok": False,
            "reason": "primary-no-pre-T-blamed-line",
            "detail": "all-modified-lines-blame-post-T",
            "modified_lines": len(in_func),
        }
    # Section 3: per-function typing-only.
    post_src = run_git(repo, ["show", f"{sha}:{npath}"], check=False) if npath else ""
    post_nodes = function_nodes_by_qualname(post_src, npath or "")
    if post_nodes is not None and qn in post_nodes:
        def stripped(nodes):
            out = []
            for n in nodes:
                s = _TypingStripper().visit(copy.deepcopy(n))
                out.append(ast.dump(_strip_locs(s), include_attributes=False))
            return out
        if stripped(parent_nodes[qn]) == stripped(post_nodes[qn]):
            return {"ok": False, "reason": "primary-typing-only", "detail": "function-unchanged-after-B1-strip"}
    return {
        "ok": True,
        "reason": None,
        "modified_lines": len(in_func),
        "pre_t_blamed_lines": len(pre_t_lines),
    }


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
            "--format=%x1e%H%x1f%cI%x1f%aI%x1f%an%x1f%ae%x1f%s%x1f%B%x1d",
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
        if len(parts) < 7:
            continue
        sha, cdate, adate, an, ae, subject, body = (
            parts[0], parts[1], parts[2], parts[3], parts[4], parts[5], parts[6],
        )
        paths = [p for p in names.splitlines() if p.strip()]
        commits.append(
            {
                "sha": sha,
                "committer_date": cdate,
                "author_date": adate,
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


def classify_commits(
    repo: str,
    commits: list[dict],
    cut: dt.datetime,
    t_sha: str,
    github_repo: str | None = None,
    issue_cache: "LinkedIssueCache | None" = None,
) -> tuple[list[dict], list[dict], dict]:
    post_a = []
    pre_a = []
    counters: dict[str, Any] = defaultdict(int)
    excluded: dict[str, int] = defaultdict(int)
    ancestors = ancestor_set(repo, t_sha)
    for commit in commits:
        try:
            author_when = parse_date(commit["author_date"])
        except (ValueError, KeyError):
            continue
        in_t_tree = commit["sha"] in ancestors
        post = (author_when >= cut) and not in_t_tree
        if post:
            counters["post_t_non_merge"] += 1
        if is_bot(commit["author_name"], commit["author_email"]):
            if post:
                counters["post_t_bot"] += 1
            continue
        reason = exclusion_reason(commit["message"], commit["paths"])
        test_paths = [p for p in commit["paths"] if is_test_path(p)]
        # DR-009 section 5: anchored fix-message rule.
        is_fix = is_fix_message(commit["subject"], commit["message"])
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
            "when": author_when.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "author_when": author_when.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        if not (test_paths and is_fix):
            continue
        # DR-008 Path A tightening (only on otherwise fix+test commits).
        kind = product_diff_kind(repo, commit["sha"], commit["paths"])
        tight = typo_typing_refactor_reason(commit["message"], commit["subject"], kind)
        if tight:
            if post:
                excluded[tight] += 1
            continue
        # DR-009 section 4: rename-aware A1-A4.
        if not has_new_test_or_assertion_dr009(repo, commit["sha"]):
            if post:
                excluded["no-new-test-or-assertion"] += 1
            continue
        if post and github_repo and issue_cache is not None:
            # DR-009 section 6: linked issue / PR titles and labels (post-T only).
            hit, refs = linked_issue_security_hit(github_repo, commit["message"], issue_cache)
            if hit:
                excluded["security-linked-issue-or-pr"] += 1
                continue
        rec["api_compat_tag"] = api_compat_tag(commit["subject"], commit["message"])
        if post:
            post_a.append(rec)
        elif in_t_tree:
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
        # DR-009 section 2: the unique-leaf fallback form is withdrawn.
        if not ALLOW_UNIQUE_LEAF_FALLBACK:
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
    cut: dt.datetime | None = None,
    t_ancestors: set[str] | None = None,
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
                "parent_path": ppath,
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
        # DR-008 C2/C3: fallback only for functions that already existed in the parent tree.
        parent_path_for_qn = f.get("old_path") or ppath
        parent_qns = function_qualnames_in_blob(repo, parent, parent_path_for_qn) if parent else set()
        if parent_qns is None:
            changed = []
        else:
            changed = [c for c in changed if c["qualname"] in parent_qns]
        matches = fallback_match_file(changed, t_path, regions_by_path.get(t_path, []))
        for rec in matches:
            rec["parent_path"] = ppath
            key = region_key(rec)
            if key not in hit_keys:
                hit_keys[key] = rec
                fallback_applied += 1

    pre_cap = list(hit_keys.values())
    kept, discarded = apply_region_cap(pre_cap, REGION_CAP)
    primary, not_primary = apply_primary_region(kept)
    for r in not_primary:
        discarded.append(r)
    regions = primary
    reasons_out = []
    primary_check = None
    if regions and cut is not None and t_ancestors is not None:
        # DR-009 sections 1 and 3: blame-at-cut and per-function typing check.
        # No fall-through to secondary regions.
        entry_by_ppath = {(f.get("old_path") or f.get("new_path")): f for f in source_files}
        prim = regions[0]
        primary_check = primary_region_checks(
            repo, parent, sha, prim, entry_by_ppath.get(prim.get("parent_path")), cut, t_ancestors,
        )
        if not primary_check["ok"]:
            prim["failed_primary_check"] = primary_check["reason"]
            discarded.append(prim)
            regions = []
            reasons_out.append(primary_check["reason"])
    if not regions and not reasons_out:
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
        "primary_check": primary_check,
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


def process_repo(
    github_repo: str,
    repo_dir: str,
    cut: dt.datetime,
    issue_cache: "LinkedIssueCache | None" = None,
) -> dict:
    guard_repo(github_repo)
    if not os.path.isdir(repo_dir):
        raise SystemExit(f"clone missing for {github_repo}: directory not found")
    print(f"== {github_repo} ==", flush=True)
    t_sha = snapshot_at_cut(repo_dir, cut)
    print(f"  snapshot {t_sha[:12]}", flush=True)
    commits = load_commits(repo_dir)
    print(f"  loaded {len(commits)} non-merge commits", flush=True)
    post_a, pre_a, counters = classify_commits(
        repo_dir, commits, cut, t_sha, github_repo=github_repo, issue_cache=issue_cache,
    )
    t_ancestors = ancestor_set(repo_dir, t_sha)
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
        result = attribute_commit(
            repo_dir, commit, t_sha, regions_by_path, cut=cut, t_ancestors=t_ancestors,
        )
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
            "author_date": commit.get("author_date"),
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
            "primary_check": result.get("primary_check"),
            "api_compat_tag": bool(commit.get("api_compat_tag")),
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

    primary_fail_counts: dict[str, int] = defaultdict(int)
    for rec in unattributable:
        pc = rec.get("primary_check") or {}
        if pc and not pc.get("ok"):
            primary_fail_counts[f"{pc.get('reason')}:{pc.get('detail')}"] += 1
    api_compat_attributed = sum(1 for a in attributed if a.get("api_compat_tag"))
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
            "primary_check_failures": dict(primary_fail_counts),
            "api_compat_tagged_attributed": api_compat_attributed,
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


def pick_sample(
    results: list[dict],
    sample_size: int,
    seed: str = SAMPLE_SEED_3,
    exclude_shas: set[str] | frozenset[str] | None = None,
) -> list[dict]:
    exclude_shas = exclude_shas or frozenset()
    triples = []
    for repo in results:
        for item in repo["attributed"]:
            if not item["regions"]:
                continue
            if item["sha"] in exclude_shas:
                continue
            # Official credit is already the primary region only.
            region = item["regions"][0]
            triples.append(
                {
                    "github_repo": repo["github_repo"],
                    "sha": item["sha"],
                    "subject": item["subject"],
                    "committer_date": item["committer_date"],
                    "author_date": item.get("author_date"),
                    "issue_refs": item["issue_refs"],
                    "test_paths": item["test_paths"],
                    "diff": item["diff"],
                    "region": region,
                }
            )
    rng = random.Random(int.from_bytes(hashlib.sha256(seed.encode()).digest()[:8], "big"))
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
        "# E101 training verification sample 3",
        "",
        "- **Date:** 2026-11-30 (America/Vancouver, UTC-7)",
        "- **Status:** Training repositories only. No prospector or baseline",
        "  scores or ranks are included. Evaluation repositories are not in",
        "  this sample.",
        f"- **Sample seed:** `{seed}`",
        "- **Exclusion:** every commit that appeared on an earlier training",
        "  verification sheet is excluded.",
        f"- **Target size:** {sample_size}; **drawn:** {len(sample)}",
        *(["- **Note:** fewer attributed training items were eligible than the target, so the sample is the full eligible set."] if len(sample) < sample_size else []),
        "",
        "## Reviewer instructions",
        "",
        "A **separate agent** that did not build the census, attribution,",
        "this sheet, or any scores should review each item.",
        "",
        "**Read only two files in this repository:** this sheet and",
        "[`experiments/E101-path-a-rules.md`](E101-path-a-rules.md). Do not",
        "open decision records, census files, data files, other experiment",
        "files, earlier verification sheets, or earlier review files. Do not",
        "look up or ask for prospector or baseline scores or ranks. You may",
        "clone and read the upstream repository history for each item.",
        "",
        "For each item judge columns (a), (b), and (c) as defined in",
        "section 7 of the rules file, give an overall verdict (yes / no /",
        "unsure) and a confidence, with a one-line reason.",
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
                f"- Author date: {item.get('author_date') or '(not recorded)'}",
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
    parser.add_argument(
        "--linked-issue-cache",
        default=None,
        help="DR-009 linked issue/PR title+label cache (JSON); created or extended.",
    )
    parser.add_argument(
        "--no-fetch-linked-issues",
        action="store_true",
        help="Use only the cache; uncached references are recorded as unavailable.",
    )
    args = parser.parse_args(argv)
    issue_cache = (
        LinkedIssueCache(args.linked_issue_cache, fetch=not args.no_fetch_linked_issues)
        if args.linked_issue_cache
        else None
    )
    cut = parse_cut(args.cut_t)
    selected = TRAINING_REPOS
    if args.only_repo:
        selected = args.only_repo
    results = []
    for github_repo in selected:
        guard_repo(github_repo)
        dirname = CLONE_DIR_NAME.get(github_repo, github_repo.split("/", 1)[1])
        repo_dir = os.path.join(args.clones_dir, dirname)
        results.append(process_repo(github_repo, repo_dir, cut, issue_cache=issue_cache))
        if issue_cache is not None:
            issue_cache.save()

    sample = (
        pick_sample(
            results,
            args.sample_size,
            seed=SAMPLE_SEED_3,
            exclude_shas=EXCLUDE_PRIOR_SAMPLE_SHAS,
        )
        if args.sample_out
        else []
    )
    slim_repos = []
    for repo in results:
        rec = dict(repo)
        rec.pop("regions_compact", None)
        slim_repos.append(rec)
    summary = {
        "schema_version": 1,
        "study": "E101",
        "kind": "training-census-attribution-baselines-dr009",
        "scored_prospector": False,
        "evaluation_repos_inspected": False,
        "cut_t": cut.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "amendment": "DR-009",
        "linked_issue_lookups": bool(issue_cache is not None),
        "outcome": "path_a_only",
        "k": 20,
        "retrieved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "retrieved_at_zone_note": "UTC; report in America/Vancouver (UTC-7)",
        "script": "scripts/e101_training_census.py",
        "note": (
            "Training only, under DR-007 + DR-008 + DR-009 (floor 10; "
            "fallback only on identical qualified name; cap of 8 as a "
            "backstop; primary-region credit with blame-at-cut and "
            "per-function typing check, no fall-through; rename-aware new "
            "test or assertion; anchored fix message; broadened security "
            "exclusion incl. linked issue/PR titles and labels; ReDoS "
            "excluded; post-T by author date). No prospector composite was "
            "scored or tuned. Evaluation repositories were not cloned or "
            "inspected. Earlier verification sample files were not edited."
        ),
        "repos": slim_repos,
    }
    if args.sample_out:
        summary["verification_sample_seed"] = SAMPLE_SEED_3
        summary["verification_sample_excluded_prior_shas"] = len(EXCLUDE_PRIOR_SAMPLE_SHAS)
        summary["verification_sample_eligible"] = sum(
            1 for r in results for a in r["attributed"]
            if a["regions"] and a["sha"] not in EXCLUDE_PRIOR_SAMPLE_SHAS
        )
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
        text = render_sample_markdown(sample, SAMPLE_SEED_3, args.sample_size)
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
