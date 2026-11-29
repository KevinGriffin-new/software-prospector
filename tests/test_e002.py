"""E002 planted-footprint: default path unchanged, controls, training-only guards."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from e001_generator.constants import GENERATOR_VERSION  # noqa: E402
from e001_generator.e002 import footprint_config, planted_ids_for_fixture  # noqa: E402
from e001_generator.features import compute_region_features  # noqa: E402
from e001_generator.generator import (  # noqa: E402
    config_hash,
    core_config_hash,
    generate,
    variant_label,
)
from e001_generator.labels import load_labels  # noqa: E402
from e001_generator.seeds import SeedGuardError, assert_training_only  # noqa: E402

DEFAULT_CONFIG_HASH = "f3775a25f8c1ab5453e9bcc5479633d7189406e40c0f360062e153ac9690a4b8"
DEFAULT_SEED101_CUT = "e3762d640c2a18ca3218f05fcd4c8227b1766052"


class DefaultPathAndFootprintTests(unittest.TestCase):
    def test_default_hash_and_version_unchanged(self):
        self.assertEqual(GENERATOR_VERSION, "0.2.1")
        self.assertEqual(config_hash(None), DEFAULT_CONFIG_HASH)
        self.assertEqual(core_config_hash(None), DEFAULT_CONFIG_HASH)
        self.assertIsNone(variant_label(None))

    def test_strength_zero_tree_matches_default_cut(self):
        cfg = footprint_config(0.0)
        self.assertEqual(core_config_hash(cfg), DEFAULT_CONFIG_HASH)
        self.assertNotEqual(config_hash(cfg), DEFAULT_CONFIG_HASH)
        self.assertEqual(variant_label(cfg), "0.4.0-planted-footprint")
        with tempfile.TemporaryDirectory() as td:
            generate(101, out_dir=Path(td) / "d")
            generate(101, config=cfg, out_dir=Path(td) / "z")
            md = json.loads((Path(td) / "d" / "manifest.json").read_text(encoding="utf-8"))
            mz = json.loads((Path(td) / "z" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(md["cut_commit"], DEFAULT_SEED101_CUT)
        self.assertEqual(mz["cut_commit"], DEFAULT_SEED101_CUT)
        self.assertNotIn("generator_variant", md)
        self.assertNotIn("planted_footprint", md)
        self.assertEqual(mz["generator_variant"], "0.4.0-planted-footprint")
        self.assertEqual(mz["planted_footprint"]["region_ids"], [])
        self.assertEqual(mz["planted_footprint"]["strength"], 0.0)

    def test_strength_one_plants_all_positives_and_lag_is_pre_t(self):
        cfg = footprint_config(1.0)
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "h"
            generate(101, config=cfg, out_dir=dest)
            man = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
            labels = load_labels(dest)
            feats = compute_region_features(dest)
            self.assertEqual(man["generator_version"], "0.2.1")
            self.assertEqual(man["generator_variant"], "0.4.0-planted-footprint")
            self.assertNotEqual(man["cut_commit"], DEFAULT_SEED101_CUT)
            pos = {p["region_id"] for p in labels["positives"]}
            planted = set(man["planted_footprint"]["region_ids"])
            self.assertEqual(planted, pos)
            self.assertEqual(planted_ids_for_fixture(dest), planted)
            # File-level lag: every planted region's file has lag > 0 at T.
            by_id = {f["region_id"]: f for f in feats}
            for rid in planted:
                self.assertGreater(by_id[rid]["fix_after_change_lag"], 0)
            import subprocess

            pre = subprocess.check_output(
                ["git", "-C", str(dest / "repo"), "log", "--format=%s", man["cut_commit"]],
                text=True,
            )
            for rid in sorted(planted):
                self.assertIn(f"fix: deferred verification for {rid}", pre)
            # Official useful fixes remain post-T.
            self.assertNotIn("fix: correct", pre)

    def test_oracle_is_not_in_feature_rows(self):
        cfg = footprint_config(1.0)
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "h"
            generate(102, config=cfg, out_dir=dest)
            feats = compute_region_features(dest)
        for f in feats:
            self.assertNotIn("oracle_planted", f)
            self.assertNotIn("planted", f)

    def test_invalid_footprint_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                generate(101, config={"footprint": "not-a-plant"}, out_dir=Path(td) / "x")

    def test_e002_refuses_eval_seeds(self):
        with self.assertRaises(SeedGuardError):
            assert_training_only([1], purpose="E002")


if __name__ == "__main__":
    unittest.main()
