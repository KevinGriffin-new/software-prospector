"""DR-009 census rules on synthetic git fixtures (no network, no real repos)."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import e101_training_census as c  # noqa: E402

CUT = c.parse_cut("2024-01-01T00:00:00Z")


class GitFixture:
    def __init__(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.path = self.tmp.name
        self._git("init", "-q", "-b", "main")
        self._git("config", "user.name", "Fixture")
        self._git("config", "user.email", "fixture@example.invalid")

    def _git(self, *args: str, env: dict | None = None) -> str:
        full_env = dict(os.environ)
        if env:
            full_env.update(env)
        return subprocess.run(
            ["git", "-C", self.path, *args], check=True, capture_output=True, text=True, env=full_env
        ).stdout

    def write(self, rel: str, text: str) -> None:
        p = Path(self.path, rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def commit(self, msg: str, date: str) -> str:
        self._git("add", "-A")
        env = {"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
        self._git("commit", "-q", "-m", msg, env=env)
        return self._git("rev-parse", "HEAD").strip()

    def mv(self, a: str, b: str) -> None:
        self._git("mv", a, b)

    def close(self) -> None:
        self.tmp.cleanup()


class MessageRules(unittest.TestCase):
    def test_fix_word_in_subject(self):
        self.assertTrue(c.is_fix_message("Fix overflow in mean", "Fix overflow in mean\n"))

    def test_regression_tests_in_body_only_is_not_fix(self):
        msg = "Harden parsing\n\nAdd regression tests and release notes.\n"
        self.assertFalse(c.is_fix_message("Harden parsing", msg))

    def test_regression_test_in_subject_is_not_fix(self):
        self.assertFalse(c.is_fix_message("Add regression tests for x", "Add regression tests for x\n"))

    def test_regression_word_in_subject_is_fix(self):
        self.assertTrue(c.is_fix_message("Regression in 2.1 parser", "Regression in 2.1 parser\n"))

    def test_closing_keyword_in_body(self):
        self.assertTrue(c.is_fix_message("Handle empty input", "Handle empty input\n\nCloses #12\n"))

    def test_fix_word_in_body_only_is_not_fix(self):
        self.assertFalse(c.is_fix_message("Tidy reader", "Tidy reader\n\nThis also fixes a thing.\n"))

    def test_merge_subject_uses_pr_title(self):
        msg = "Merge pull request #5 from a/b\n\nFix wrong offset\n"
        self.assertEqual(c.effective_subject("Merge pull request #5 from a/b", msg), "Fix wrong offset")
        self.assertTrue(c.is_fix_message("Merge pull request #5 from a/b", msg))

    def test_security_broadened(self):
        for text in [
            "Harden expression sanitization with AST validation",
            "Block sandbox escape payloads",
            "Prevent code injection in eval",
            "Address GHSA-xxxx-yyyy",
            "Fix CVE-2024-1234",
            "Patch vulnerability in loader",
        ]:
            self.assertEqual(c.exclusion_reason(text, ["pkg/mod.py"]), "security", text)
        self.assertIsNone(c.exclusion_reason("Fix escape of quotes in output", ["pkg/mod.py"]))

    def test_linked_issue_numbers_same_repo_only(self):
        msg = "Fix x (#10)\n\nSee other/repo#99 and owner/name#11 and https://github.com/owner/name/issues/12"
        self.assertEqual(c.linked_issue_numbers("owner/name", msg), [10, 11, 12])

    def test_linked_issue_cache_refuses_eval_repo(self):
        cache = c.LinkedIssueCache(None, fetch=False)
        with self.assertRaises(SystemExit):
            cache.get("hgrecco/pint", 1)

    def test_linked_issue_title_hit_from_cache(self):
        cache = c.LinkedIssueCache(None, fetch=False)
        cache.data["dateutil/dateutil#7"] = {"title": "Security: crafted input", "labels": []}
        hit, refs = c.linked_issue_security_hit("dateutil/dateutil", "Fix parse (#7)", cache)
        self.assertTrue(hit)
        self.assertEqual(refs, ["#7"])

    def test_api_compat_tag_is_reported(self):
        self.assertTrue(c.api_compat_tag("Fix numpy 2 compatibility", "Fix numpy 2 compatibility\n"))
        self.assertFalse(c.api_compat_tag("Fix wrong mean", "Fix wrong mean\n"))


class TestRules(unittest.TestCase):
    def setUp(self):
        self.g = GitFixture()

    def tearDown(self):
        self.g.close()

    def test_renamed_test_function_is_not_new(self):
        self.g.write("tests/test_a.py", "def test_old():\n    assert f(1) == 2\n")
        self.g.commit("base", "2023-06-01T00:00:00Z")
        self.g.write("tests/test_a.py", "def test_new_name():\n    assert f(1) == 2\n")
        sha = self.g.commit("Fix f", "2024-06-01T00:00:00Z")
        self.assertFalse(c.has_new_test_or_assertion_dr009(self.g.path, sha))

    def test_added_test_function_is_new(self):
        self.g.write("tests/test_a.py", "def test_old():\n    assert f(1) == 2\n")
        self.g.commit("base", "2023-06-01T00:00:00Z")
        self.g.write(
            "tests/test_a.py",
            "def test_old():\n    assert f(1) == 2\n\ndef test_extra():\n    assert f(1) == 2\n",
        )
        sha = self.g.commit("Fix f", "2024-06-01T00:00:00Z")
        self.assertTrue(c.has_new_test_or_assertion_dr009(self.g.path, sha))

    def test_moved_test_file_is_not_new(self):
        body = "def test_one():\n    assert f(1) == 2\n\ndef test_two():\n    assert g(3) == 4\n"
        self.g.write("tests/test_a.py", body)
        self.g.commit("base", "2023-06-01T00:00:00Z")
        self.g.mv("tests/test_a.py", "tests/test_b.py")
        sha = self.g.commit("Fix f", "2024-06-01T00:00:00Z")
        self.assertFalse(c.has_new_test_or_assertion_dr009(self.g.path, sha))

    def test_renamed_parametrized_function_cases_not_new(self):
        pre = (
            "import pytest\n\n@pytest.mark.parametrize('x', [1, 2])\n"
            "def test_a(x):\n    assert f(x)\n"
        )
        post = pre.replace("def test_a", "def test_b")
        self.g.write("tests/test_p.py", pre)
        self.g.commit("base", "2023-06-01T00:00:00Z")
        self.g.write("tests/test_p.py", post)
        sha = self.g.commit("Fix f", "2024-06-01T00:00:00Z")
        self.assertFalse(c.has_new_test_or_assertion_dr009(self.g.path, sha))

    def test_new_parametrize_case_is_new(self):
        pre = (
            "import pytest\n\n@pytest.mark.parametrize('x', [1, 2])\n"
            "def test_a(x):\n    assert f(x)\n"
        )
        self.g.write("tests/test_p.py", pre)
        self.g.commit("base", "2023-06-01T00:00:00Z")
        self.g.write("tests/test_p.py", pre.replace("[1, 2]", "[1, 2, 3]"))
        sha = self.g.commit("Fix f", "2024-06-01T00:00:00Z")
        self.assertTrue(c.has_new_test_or_assertion_dr009(self.g.path, sha))


class PrimaryRegionRules(unittest.TestCase):
    PRE_T = (
        "def area(w, h):\n"
        "    total = w * h\n"
        "    return total\n"
    )

    def setUp(self):
        self.g = GitFixture()
        self.g.write("pkg/geo.py", self.PRE_T)
        self.t_sha = self.g.commit("base", "2023-06-01T00:00:00Z")
        self.anc = c.ancestor_set(self.g.path, self.t_sha)

    def tearDown(self):
        self.g.close()

    def _check(self, sha: str, qualname: str = "area") -> dict:
        parent = c.commit_parent(self.g.path, sha)
        diff = c.run_git(self.g.path, ["diff", "-U0", "--find-renames", "--find-copies", parent, sha])
        entry = [f for f in c.parse_diff(diff) if (f["new_path"] or "").endswith("geo.py")][0]
        region = {"path": "pkg/geo.py", "qualname": qualname, "start_line": 1, "end_line": 3}
        return c.primary_region_checks(self.g.path, parent, sha, region, entry, CUT, self.anc)

    def test_modifying_pre_t_line_passes(self):
        self.g.write("pkg/geo.py", self.PRE_T.replace("w * h", "abs(w * h)"))
        sha = self.g.commit("Fix negative area", "2024-06-01T00:00:00Z")
        res = self._check(sha)
        self.assertTrue(res["ok"], res)

    def test_modifying_post_t_line_fails(self):
        post_t = self.PRE_T.replace("    return total\n", "    total = total + 1\n    return total\n")
        self.g.write("pkg/geo.py", post_t)
        self.g.commit("Add offset", "2024-03-01T00:00:00Z")
        self.g.write("pkg/geo.py", post_t.replace("total + 1", "total + 0"))
        sha = self.g.commit("Fix offset", "2024-06-01T00:00:00Z")
        res = self._check(sha)
        self.assertFalse(res["ok"])
        self.assertEqual(res["detail"], "all-modified-lines-blame-post-T")

    def test_pure_insertion_fails(self):
        self.g.write("pkg/geo.py", self.PRE_T.replace("    total = w * h\n", "    if w < 0:\n        w = -w\n    total = w * h\n"))
        sha = self.g.commit("Fix negative width", "2024-06-01T00:00:00Z")
        res = self._check(sha)
        self.assertFalse(res["ok"])
        self.assertEqual(res["detail"], "pure-insertion")

    def test_typing_only_primary_function_fails(self):
        self.g.write("pkg/geo.py", self.PRE_T.replace("def area(w, h):", "def area(w: float, h: float) -> float:"))
        self.g.write("pkg/other.py", "X = 1\n")
        sha = self.g.commit("Fix types", "2024-06-01T00:00:00Z")
        res = self._check(sha)
        self.assertFalse(res["ok"])
        self.assertEqual(res["reason"], "primary-typing-only")

    def test_no_identical_qualname_in_parent_fails(self):
        self.g.write("pkg/geo.py", self.PRE_T.replace("w * h", "abs(w * h)"))
        sha = self.g.commit("Fix", "2024-06-01T00:00:00Z")
        res = self._check(sha, qualname="Shape.area")
        self.assertFalse(res["ok"])
        self.assertEqual(res["detail"], "no-identical-qualname-in-parent")

    def test_backdated_commit_not_in_t_tree_fails(self):
        # Authored before T but not reachable from the T snapshot.
        post = self.PRE_T.replace("    return total\n", "    total = total * 1\n    return total\n")
        self.g.write("pkg/geo.py", post)
        self.g.commit("Backdated", "2023-09-01T00:00:00Z")
        self.g.write("pkg/geo.py", post.replace("total * 1", "total * 2"))
        sha = self.g.commit("Fix scale", "2024-06-01T00:00:00Z")
        res = self._check(sha)
        self.assertFalse(res["ok"])


class FallbackRules(unittest.TestCase):
    def test_unique_leaf_fallback_withdrawn(self):
        changed = [{"qualname": "ShpReader.iterShapes"}]
        t_regions = [{"qualname": "Reader.iterShapes", "start_line": 1, "end_line": 9}]
        self.assertEqual(c.fallback_match_file(changed, "shapefile.py", t_regions), [])

    def test_exact_fallback_kept(self):
        changed = [{"qualname": "Reader.iterShapes"}]
        t_regions = [{"qualname": "Reader.iterShapes", "start_line": 1, "end_line": 9}]
        hits = c.fallback_match_file(changed, "shapefile.py", t_regions)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["fallback_kind"], "exact")


class SampleSheet(unittest.TestCase):
    def test_sheet_points_only_to_rules_file_and_has_no_history(self):
        text = c.render_sample_markdown([], c.SAMPLE_SEED_3, 20)
        self.assertIn("E101-path-a-rules.md", text)
        for leak in ("DR-008", "DR-009", "65%", "60%", "rehearsal 1", "agreement"):
            self.assertNotIn(leak, text)

    def test_prior_sample_exclusion_has_40_shas(self):
        self.assertEqual(len(c.EXCLUDE_PRIOR_SAMPLE_SHAS), 40)

    def test_rules_file_has_no_review_history(self):
        text = (ROOT / "experiments" / "E101-path-a-rules.md").read_text()
        for leak in ("65%", "60%", "12/20", "13/20", "rehearsal", "rejected", "confirmed"):
            self.assertNotIn(leak, text)


if __name__ == "__main__":
    unittest.main()
