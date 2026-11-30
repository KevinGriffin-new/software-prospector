"""Scorer, baselines, precision@5, and DR-002 seed guards."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from e001_generator.evaluate import (  # noqa: E402
    attributed_positive_ids,
    evaluate_fixture,
    evaluate_seeds,
    precision_at_k,
)
from e001_generator.freeze import EvalGuardError, assert_eval_permitted  # noqa: E402
from e001_generator.generator import generate  # noqa: E402
from e001_generator.ranking import load_tunables, score_fixture  # noqa: E402
from e001_generator.seeds import SeedGuardError, assert_training_only  # noqa: E402
from e001_generator.tune import tune  # noqa: E402

EQUAL_WEIGHTS = {
    "k": 5,
    "weights": {
        "churn": 0.0,
        "co_change": 0.0,
        "fix_after_change_lag": 0.0,
        "fix_after_change_lag_region": 0.0,
        "coverage_gap": 1.0,
        "assertion_density": 1.0,
    },
}


class PrecisionMathTests(unittest.TestCase):
    def test_precision_at_k(self):
        self.assertEqual(precision_at_k(["R0", "R1", "R2", "R3", "R4"], {"R0", "R4"}, k=5), 0.4)
        self.assertEqual(precision_at_k(["R9", "R8", "R7", "R6", "R5"], {"R0"}, k=5), 0.0)
        self.assertEqual(precision_at_k(["A", "B"], {"A", "B", "C"}, k=2), 1.0)


class SeedGuardTests(unittest.TestCase):
    def test_tune_refuses_eval_seeds(self):
        with self.assertRaises(SeedGuardError) as ctx:
            assert_training_only([101, 1], purpose="tuning")
        self.assertIn("1", str(ctx.exception))

    def test_tune_refuses_eval_range(self):
        with self.assertRaises(SeedGuardError):
            assert_training_only("1-10", purpose="tuning")

    def test_tune_accepts_training_range(self):
        seeds = assert_training_only("101-130", purpose="tuning")
        self.assertEqual(seeds[0], 101)
        self.assertEqual(seeds[-1], 130)
        self.assertEqual(len(seeds), 30)

    def test_eval_guard_refuses_without_frozen_tag(self):
        # Use an isolated repo so this assertion stays valid after the
        # project repository itself is tagged e001-frozen (DR-004).
        import subprocess
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            (repo / "config").mkdir()
            tun = repo / "config" / "e001_tunables.json"
            tun.write_text(json.dumps(EQUAL_WEIGHTS), encoding="utf-8")
            subprocess.check_call(["git", "init", "-b", "main", str(repo)], stdout=subprocess.DEVNULL)
            with self.assertRaises(EvalGuardError) as ctx:
                assert_eval_permitted([1, 2, 3], tun, repo=repo)
            self.assertIn("e001-frozen", str(ctx.exception))
            # Training seeds do not require the tag.
            assert_eval_permitted([101, 102], tun, repo=repo)


class ScorerNoLabelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="e001-scorer-")
        cls.fx = Path(cls._tmp.name) / "s101"
        generate(101, out_dir=cls.fx)
        cls.tunables = EQUAL_WEIGHTS

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_score_fixture_does_not_open_labels(self):
        opened = []
        real_open = open

        def tracing_open(file, *args, **kwargs):
            path = os.fspath(file)
            if str(path).endswith("labels.json"):
                opened.append(path)
            return real_open(file, *args, **kwargs)

        import builtins

        builtins.open = tracing_open
        try:
            result = score_fixture(self.fx, self.tunables)
        finally:
            builtins.open = real_open
        self.assertFalse(opened, f"scorer opened labels.json: {opened}")
        self.assertEqual(result["seed"], 101)
        for name in ("prospector", "churn_only", "file_size_only", "recency_only", "random"):
            self.assertIn(name, result["methods"])
            self.assertEqual(len(result["methods"][name]), len(result["features"]))
            ranks = [row["rank"] for row in result["methods"][name]]
            self.assertEqual(ranks, list(range(1, len(ranks) + 1)))

    def test_random_baseline_is_deterministic(self):
        a = score_fixture(self.fx, self.tunables)
        b = score_fixture(self.fx, self.tunables)
        self.assertEqual(a["methods"]["random"], b["methods"]["random"])

    def test_evaluate_training_seed_and_attribution(self):
        ev = evaluate_fixture(self.fx, self.tunables)
        self.assertEqual(ev["seed"], 101)
        self.assertGreaterEqual(ev["n_attributed_positives"], 1)
        hits = attributed_positive_ids(self.fx)
        self.assertTrue(hits)
        from e001_generator.labels import load_labels
        labels = load_labels(self.fx)
        label_ids = {p["region_id"] for p in labels["positives"]}
        decoy_ids = {d["region_id"] for d in labels["decoys"]}
        self.assertEqual(hits, label_ids)
        self.assertFalse(hits & decoy_ids)
        self.assertEqual(
            getattr(attributed_positive_ids, "last_overlaps", []),
            [],
        )
        for name in ev["methods"]:
            p = ev["methods"][name]["precision_at_k"]
            self.assertGreaterEqual(p, 0.0)
            self.assertLessEqual(p, 1.0)
            self.assertEqual(len(ev["methods"][name]["top_k"]), 5)

    def test_evaluate_seeds_refuses_eval_list(self):
        with tempfile.TemporaryDirectory() as td:
            tun = Path(td) / "t.json"
            tun.write_text(json.dumps(EQUAL_WEIGHTS), encoding="utf-8")
            with self.assertRaises(EvalGuardError):
                evaluate_seeds([1], {1: self.fx}, tun)

    def test_tune_hard_guard_on_eval_seed(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "t.json"
            with self.assertRaises(SeedGuardError):
                tune([1, 101], {101: self.fx}, out)


class TuneSmokeTests(unittest.TestCase):
    def test_tune_on_two_training_seeds(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            from e001_generator.generator import generate

            fx = {}
            for s in (101, 102):
                dest = td / f"s{s}"
                generate(s, out_dir=dest)
                fx[s] = dest
            out = td / "tunables.json"
            payload = tune([101, 102], fx, out)
            self.assertTrue(out.is_file())
            loaded = load_tunables(out)
            self.assertEqual(set(loaded["weights"]), set(EQUAL_WEIGHTS["weights"]))
            self.assertIn("in_sample_mean_precision_at_5", payload)
            # Re-evaluate with the fit weights.
            summary = evaluate_seeds([101, 102], fx, out)
            self.assertEqual(summary["n_seeds"], 2)
            self.assertIn("prospector", summary["mean_precision_at_k"])
            self.assertIn(summary["best_baseline"], summary["mean_precision_at_k"])



class FrozenTagMatchTests(unittest.TestCase):
    """Exercise the match path in an isolated repo. Never tags this project repo."""

    def test_eval_permitted_when_temp_repo_tag_matches(self):
        import subprocess
        from e001_generator.freeze import assert_eval_permitted, EvalGuardError

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            (repo / "config").mkdir()
            tun = repo / "config" / "e001_tunables.json"
            tun.write_text(json.dumps(EQUAL_WEIGHTS, indent=2) + "\n", encoding="utf-8")
            def git(*args):
                subprocess.check_call(["git", "-C", str(repo), *args], stdout=subprocess.DEVNULL)
            git("init", "-b", "main")
            git("config", "user.name", "E001 Tests")
            git("config", "user.email", "e001-tests@example.com")
            git("add", "config/e001_tunables.json")
            git("commit", "-m", "tunables")
            git("tag", "e001-frozen")
            # Matching bytes: allowed.
            assert_eval_permitted([1], tun, repo=repo)
            # Mismatch: refused.
            tun.write_text(json.dumps({**EQUAL_WEIGHTS, "note": "changed"}) + "\n", encoding="utf-8")
            with self.assertRaises(EvalGuardError) as ctx:
                assert_eval_permitted([1], tun, repo=repo)
            self.assertIn("does not match", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
