"""Iteration-1 guards, default-path stability, and analysis helpers."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from e001_generator.constants import GENERATOR_VERSION  # noqa: E402
from e001_generator.generator import config_hash, generate, variant_label  # noqa: E402
from e001_generator.iteration1 import (  # noqa: E402
    _ols_residuals,
    bootstrap_ci,
    n_for_paired_power,
)
from e001_generator.seeds import SeedGuardError, assert_training_only  # noqa: E402

# Pinned from generator 0.2.1 default generate(101) before iteration-1 variants.
DEFAULT_CONFIG_HASH = "f3775a25f8c1ab5453e9bcc5479633d7189406e40c0f360062e153ac9690a4b8"
DEFAULT_SEED101_CUT = "e3762d640c2a18ca3218f05fcd4c8227b1766052"


class DefaultPathStabilityTests(unittest.TestCase):
    def test_default_config_hash_unchanged(self):
        self.assertEqual(config_hash(None), DEFAULT_CONFIG_HASH)
        self.assertIsNone(variant_label(None))
        self.assertEqual(GENERATOR_VERSION, "0.2.1")

    def test_default_seed_101_cut_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "s101"
            generate(101, out_dir=dest)
            man = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(man["generator_version"], "0.2.1")
        self.assertNotIn("generator_variant", man)
        self.assertNotIn("activity_policy", man["config"])
        self.assertEqual(man["config_hash"], DEFAULT_CONFIG_HASH)
        self.assertEqual(man["cut_commit"], DEFAULT_SEED101_CUT)

    def test_neutral_variant_is_labelled_and_differs(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "s101n"
            generate(101, config={"activity_policy": "neutral"}, out_dir=dest)
            man = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(man["generator_version"], "0.2.1")
        self.assertEqual(man["generator_variant"], "0.3.0-neutral-activity")
        self.assertEqual(man["config"]["activity_policy"], "neutral")
        self.assertNotEqual(man["config_hash"], DEFAULT_CONFIG_HASH)
        self.assertNotEqual(man["cut_commit"], DEFAULT_SEED101_CUT)

    def test_large_variant_label(self):
        self.assertEqual(
            variant_label(
                {
                    "region_count": 30,
                    "injection_count": 12,
                    "decoy_count": 12,
                    "history_length": 40,
                }
            ),
            "0.3.0-large-fixture",
        )


class GuardAndHelperTests(unittest.TestCase):
    def test_iteration_refuses_eval_seeds(self):
        with self.assertRaises(SeedGuardError):
            assert_training_only([1], purpose="iteration-1")

    def test_bootstrap_is_deterministic(self):
        vals = [0.2, 0.4, 0.6, 0.4, 0.8]
        a = bootstrap_ci(vals, b=200)
        b = bootstrap_ci(vals, b=200)
        self.assertEqual(a, b)
        self.assertLessEqual(a["ci95"][0], a["mean"])
        self.assertGreaterEqual(a["ci95"][1], a["mean"])

    def test_ols_residuals_perfect_fit(self):
        x1 = [0.0, 1.0, 2.0, 3.0]
        x2 = [1.0, 1.0, 2.0, 2.0]
        y = [2.0 + 3.0 * a - 1.0 * b for a, b in zip(x1, x2)]
        resid = _ols_residuals(y, x1, x2)
        self.assertTrue(all(abs(r) < 1e-9 for r in resid))

    def test_power_n_increases_with_sd(self):
        n_small = n_for_paired_power(0.05)
        n_large = n_for_paired_power(0.20)
        self.assertGreater(n_large, n_small)
        self.assertGreaterEqual(n_small, 2)


if __name__ == "__main__":
    unittest.main()
