"""DR-004 freeze plumbing: official keys, core-hash random baseline, training-only guards.

Does not score evaluation seeds 1-10 and does not create the e001-frozen tag.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from e001_generator.constants import PROSPECTOR_FEATURE_KEYS  # noqa: E402
from e001_generator.freeze_tune import splice_official_weights  # noqa: E402
from e001_generator.generator import (  # noqa: E402
    config_hash,
    core_config_hash,
    generate,
)
from e001_generator.ranking import score_fixture  # noqa: E402
from e001_generator.seeds import SeedGuardError, assert_training_only  # noqa: E402

DEFAULT_CONFIG_HASH = "f3775a25f8c1ab5453e9bcc5479633d7189406e40c0f360062e153ac9690a4b8"

TUNABLES = {
    "k": 5,
    "weights": {k: 0.0 for k in PROSPECTOR_FEATURE_KEYS},
}
TUNABLES["weights"]["coverage_gap"] = 1.0
TUNABLES["weights"]["assertion_density"] = 1.0

PLANTED = {
    "footprint": "delayed_verification_noline",
    "footprint_strength": 0.70,
    "footprint_lag_steps": 3,
}


class OfficialCompositeTests(unittest.TestCase):
    def test_region_lag_is_an_official_feature(self):
        self.assertIn("fix_after_change_lag", PROSPECTOR_FEATURE_KEYS)
        self.assertIn("fix_after_change_lag_region", PROSPECTOR_FEATURE_KEYS)

    def test_default_config_hash_unchanged(self):
        self.assertEqual(config_hash(None), DEFAULT_CONFIG_HASH)
        self.assertEqual(core_config_hash(None), DEFAULT_CONFIG_HASH)
        self.assertEqual(core_config_hash(PLANTED), DEFAULT_CONFIG_HASH)
        self.assertNotEqual(config_hash(PLANTED), DEFAULT_CONFIG_HASH)

    def test_splice_takes_lag_weights_from_planted(self):
        unplanted = {k: 0.0 for k in PROSPECTOR_FEATURE_KEYS}
        unplanted["co_change"] = 1.0
        unplanted["coverage_gap"] = -1.0
        planted = {k: 0.0 for k in PROSPECTOR_FEATURE_KEYS}
        planted["churn"] = -1.0
        planted["fix_after_change_lag"] = 0.0
        planted["fix_after_change_lag_region"] = 1.0
        out = splice_official_weights(unplanted, planted)
        self.assertEqual(out["co_change"], 1.0)
        self.assertEqual(out["coverage_gap"], -1.0)
        self.assertEqual(out["churn"], 0.0)
        self.assertEqual(out["fix_after_change_lag"], 0.0)
        self.assertEqual(out["fix_after_change_lag_region"], 1.0)

    def test_random_baseline_ignores_footprint_keys(self):
        with tempfile.TemporaryDirectory() as td:
            default = Path(td) / "d"
            planted = Path(td) / "p"
            generate(101, out_dir=default)
            generate(101, config=PLANTED, out_dir=planted)
            a = score_fixture(default, TUNABLES)
            b = score_fixture(planted, TUNABLES)
            self.assertEqual(a["methods"]["random"], b["methods"]["random"])
            import json

            md = json.loads((default / "manifest.json").read_text(encoding="utf-8"))
            mp = json.loads((planted / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(md["core_config_hash"], DEFAULT_CONFIG_HASH)
            self.assertEqual(mp["core_config_hash"], DEFAULT_CONFIG_HASH)
            self.assertEqual(md["config_hash"], DEFAULT_CONFIG_HASH)
            self.assertNotEqual(mp["config_hash"], md["config_hash"])

    def test_freeze_tune_refuses_eval_seeds(self):
        with self.assertRaises(SeedGuardError):
            assert_training_only([1], purpose="DR-004 freeze tuning")


if __name__ == "__main__":
    unittest.main()
