"""E003 region-scoped lag and no-added-line plant: default path, controls, guards."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from e001_generator.constants import GENERATOR_VERSION  # noqa: E402
from e001_generator.e002 import footprint_config as e002_footprint_config  # noqa: E402
from e001_generator.e003 import (  # noqa: E402
    DEFAULT_CONFIG_HASH,
    DEFAULT_SEED101_CUT,
    footprint_config,
    planted_ids_for_fixture,
)
from e001_generator.features import compute_region_features  # noqa: E402
from e001_generator.generator import (  # noqa: E402
    _apply_same_length_whitespace_move,
    config_hash,
    core_config_hash,
    generate,
    variant_label,
)
from e001_generator.labels import load_labels  # noqa: E402
from e001_generator.ranking import score_fixture  # noqa: E402
from e001_generator.scorer import inspect, load_fixture  # noqa: E402
from e001_generator.seeds import SeedGuardError, assert_training_only  # noqa: E402
from e001_generator.templates import TEMPLATES, render_function  # noqa: E402


def _cut_text(fixture: Path, cut: str, path: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(fixture / "repo"), "show", f"{cut}:{path}"],
        text=True,
    )


class DefaultPathAndNolinePlantTests(unittest.TestCase):
    def test_default_hash_and_version_unchanged(self):
        self.assertEqual(GENERATOR_VERSION, "0.2.1")
        self.assertEqual(config_hash(None), DEFAULT_CONFIG_HASH)
        self.assertEqual(core_config_hash(None), DEFAULT_CONFIG_HASH)
        self.assertIsNone(variant_label(None))

    def test_noline_strength_zero_matches_default_cut(self):
        cfg = footprint_config(0.0)
        self.assertEqual(core_config_hash(cfg), DEFAULT_CONFIG_HASH)
        self.assertNotEqual(config_hash(cfg), DEFAULT_CONFIG_HASH)
        self.assertEqual(variant_label(cfg), "0.5.0-delayed-verification-noline")
        with tempfile.TemporaryDirectory() as td:
            generate(101, out_dir=Path(td) / "d")
            generate(101, config=cfg, out_dir=Path(td) / "z")
            md = json.loads((Path(td) / "d" / "manifest.json").read_text(encoding="utf-8"))
            mz = json.loads((Path(td) / "z" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(md["cut_commit"], DEFAULT_SEED101_CUT)
        self.assertEqual(mz["cut_commit"], DEFAULT_SEED101_CUT)
        self.assertNotIn("generator_variant", md)
        self.assertNotIn("planted_footprint", md)
        self.assertEqual(mz["generator_variant"], "0.5.0-delayed-verification-noline")
        self.assertEqual(mz["planted_footprint"]["kind"], "delayed_verification_noline")
        self.assertEqual(mz["planted_footprint"]["region_ids"], [])
        self.assertEqual(mz["planted_footprint"]["strength"], 0.0)

    def test_strength_one_plants_without_changing_span_or_size(self):
        cfg = footprint_config(1.0)
        with tempfile.TemporaryDirectory() as td:
            default = Path(td) / "d"
            planted = Path(td) / "h"
            generate(101, out_dir=default)
            generate(101, config=cfg, out_dir=planted)
            md = json.loads((default / "manifest.json").read_text(encoding="utf-8"))
            mh = json.loads((planted / "manifest.json").read_text(encoding="utf-8"))
            labels = load_labels(planted)
            feats = compute_region_features(planted)
            self.assertEqual(mh["generator_version"], "0.2.1")
            self.assertEqual(mh["generator_variant"], "0.5.0-delayed-verification-noline")
            self.assertNotEqual(mh["cut_commit"], DEFAULT_SEED101_CUT)
            pos = {p["region_id"] for p in labels["positives"]}
            planted_ids = set(mh["planted_footprint"]["region_ids"])
            self.assertEqual(planted_ids, pos)
            self.assertEqual(planted_ids_for_fixture(planted), planted_ids)

            default_spans = {
                r["id"]: (r["path"], r["start_line"], r["end_line"]) for r in md["regions"]
            }
            planted_spans = {
                r["id"]: (r["path"], r["start_line"], r["end_line"]) for r in mh["regions"]
            }
            self.assertEqual(planted_spans, default_spans)

            for path in sorted({r["path"] for r in md["regions"]}):
                d_text = _cut_text(default, md["cut_commit"], path)
                h_text = _cut_text(planted, mh["cut_commit"], path)
                self.assertEqual(len(d_text.splitlines()), len(h_text.splitlines()), path)
                self.assertEqual(len(d_text.encode("utf-8")), len(h_text.encode("utf-8")), path)

            by_id = {f["region_id"]: f for f in feats}
            path_of = {r["id"]: r["path"] for r in mh["regions"]}
            sibling_pub_spill = 0
            for f in feats:
                rid = f["region_id"]
                if rid in planted_ids:
                    self.assertGreater(f["fix_after_change_lag_region"], 0, rid)
                    self.assertGreater(f["fix_after_change_lag"], 0, rid)
                else:
                    self.assertEqual(f["fix_after_change_lag_region"], 0, rid)
                    if f["fix_after_change_lag"] > 0 and any(
                        path_of[p] == path_of[rid] for p in planted_ids
                    ):
                        sibling_pub_spill += 1
            self.assertGreater(sibling_pub_spill, 0)

            pre = subprocess.check_output(
                ["git", "-C", str(planted / "repo"), "log", "--format=%s", mh["cut_commit"]],
                text=True,
            )
            for rid in sorted(planted_ids):
                self.assertIn(f"fix: deferred verification for {rid}", pre)
            self.assertNotIn("fix: correct", pre)

            for f in feats:
                self.assertIn("fix_after_change_lag_region", f)
                self.assertNotIn("oracle_planted", f)
                self.assertNotIn("planted", f)
            default_feats = {f["region_id"]: f for f in compute_region_features(default)}
            for rid, f in by_id.items():
                self.assertEqual(f["size"], default_feats[rid]["size"], rid)
                self.assertEqual(f["file_size"], default_feats[rid]["file_size"], rid)

    def test_same_length_move_succeeds_on_every_defect_template(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            for tmpl in TEMPLATES:
                for with_assert in (False, True):
                    name = f"{tmpl['kind_name']}_fn"
                    src = render_function(name, tmpl, defect=True, with_assert=with_assert)
                    path = repo / "mod.py"
                    path.write_text(src, encoding="utf-8")
                    before = path.read_text(encoding="utf-8")
                    ok = _apply_same_length_whitespace_move(
                        repo, {"path": "mod.py", "name": name, "id": "R0"}
                    )
                    after = path.read_text(encoding="utf-8")
                    self.assertTrue(ok, (tmpl["kind_name"], with_assert))
                    self.assertNotEqual(after, before)
                    self.assertEqual(after.count("\n"), before.count("\n"))
                    self.assertEqual(len(after.encode("utf-8")), len(before.encode("utf-8")))
                    compile(after, "mod.py", "exec")

    def test_scorer_does_not_read_planted_ids_or_labels(self):
        cfg = footprint_config(1.0)
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "h"
            generate(101, config=cfg, out_dir=dest)
            labels_path = dest / "labels.json"
            saved = labels_path.read_text(encoding="utf-8")
            labels_path.unlink()
            info = load_fixture(dest)
            view = inspect(dest)
            tunables = {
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
            scored = score_fixture(dest, tunables)
            self.assertNotIn("planted_footprint", view)
            self.assertIn("planted_footprint", info["manifest"])
            for method, ranking in scored["methods"].items():
                self.assertNotEqual(method, "oracle")
                for row in ranking:
                    self.assertNotIn("planted", row)
                    self.assertNotIn("oracle_planted", row)
            for f in scored["features"]:
                self.assertNotIn("oracle_planted", f)
                self.assertNotIn("planted", f)
            # Official scorer must work without labels.json present.
            self.assertFalse(labels_path.exists())
            labels_path.write_text(saved, encoding="utf-8")

    def test_e002_insert_line_plant_still_works(self):
        cfg = e002_footprint_config(1.0)
        self.assertEqual(variant_label(cfg), "0.4.0-planted-footprint")
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "h"
            generate(101, config=cfg, out_dir=dest)
            man = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
            pos = {p["region_id"] for p in load_labels(dest)["positives"]}
            planted = set(man["planted_footprint"]["region_ids"])
            self.assertEqual(man["generator_variant"], "0.4.0-planted-footprint")
            self.assertEqual(man["planted_footprint"]["kind"], "delayed_verification")
            self.assertEqual(planted, pos)
            by_id = {f["region_id"]: f for f in compute_region_features(dest)}
            for rid in planted:
                self.assertGreater(by_id[rid]["fix_after_change_lag"], 0)
                self.assertGreater(by_id[rid]["fix_after_change_lag_region"], 0)

    def test_oracle_is_not_in_feature_rows(self):
        cfg = footprint_config(1.0)
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "h"
            generate(102, config=cfg, out_dir=dest)
            feats = compute_region_features(dest)
        for f in feats:
            self.assertNotIn("oracle_planted", f)
            self.assertNotIn("planted", f)
            self.assertIn("fix_after_change_lag_region", f)

    def test_e003_refuses_eval_seeds(self):
        with self.assertRaises(SeedGuardError):
            assert_training_only([1], purpose="E003")


if __name__ == "__main__":
    unittest.main()
