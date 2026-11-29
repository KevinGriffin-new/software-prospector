"""E001 acceptance tests. Training seeds 101-130 only (plus a sealed generate of seed 1)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from e001_generator.constants import (  # noqa: E402
    GENERATOR_VERSION,
    LEAKAGE_AUROC_THRESHOLD,
)
from e001_generator.generator import generate  # noqa: E402
from e001_generator.labels import SealedLabelError, load_labels  # noqa: E402
from e001_generator.leakage import circular_control, detect  # noqa: E402
from e001_generator.scorer import inspect, load_fixture, pre_cut_history  # noqa: E402

TRAIN_SEED = 101
FAMILY_SEEDS = list(range(101, 111))  # training-seed family subset of 101-130
EVAL_PROBE_SEED = 1  # generated only to confirm the seal; never scored


def _archive_tree(repo: Path, sha: str, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    tar = dest / "tree.tar"
    subprocess.check_call(
        ["git", "-C", str(repo), "archive", sha, "-o", str(tar)],
        stdout=subprocess.DEVNULL,
    )
    subprocess.check_call(["tar", "-xf", str(tar), "-C", str(dest)], stdout=subprocess.DEVNULL)
    tar.unlink()


def _run_artifact(tree: Path, test_rel: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(tree)
    return subprocess.run(
        [sys.executable, test_rel],
        cwd=str(tree),
        env=env,
        capture_output=True,
        text=True,
    )


class AcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmpdir = tempfile.TemporaryDirectory(prefix="e001-acc-")
        cls.base = Path(cls._tmpdir.name)
        cls.fx101_a = cls.base / "s101-a"
        cls.fx101_b = cls.base / "s101-b"
        generate(TRAIN_SEED, out_dir=cls.fx101_a)
        generate(TRAIN_SEED, out_dir=cls.fx101_b)
        cls.family = []
        for seed in FAMILY_SEEDS:
            if seed == TRAIN_SEED:
                cls.family.append(cls.fx101_a)
                continue
            path = cls.base / f"s{seed}"
            generate(seed, out_dir=path)
            cls.family.append(path)
        # Eval seed: generate only. Do not load labels or run leakage/features-vs-labels.
        cls.fx_eval = cls.base / "s1"
        generate(EVAL_PROBE_SEED, out_dir=cls.fx_eval)

    @classmethod
    def tearDownClass(cls):
        cls._tmpdir.cleanup()

    def test_determinism(self):
        """Two runs of seed 101 with the same config are identical."""
        a, b = self.fx101_a, self.fx101_b
        man_a = (a / "manifest.json").read_text(encoding="utf-8")
        man_b = (b / "manifest.json").read_text(encoding="utf-8")
        lab_a = (a / "labels.json").read_text(encoding="utf-8")
        lab_b = (b / "labels.json").read_text(encoding="utf-8")
        self.assertEqual(man_a, man_b, "manifest.json differs across identical seed-101 runs")
        self.assertEqual(lab_a, lab_b, "labels.json differs across identical seed-101 runs")
        log_fmt = ["log", "--format=%H %T %an %ae %at %s"]
        log_a = subprocess.check_output(["git", "-C", str(a / "repo"), *log_fmt], text=True)
        log_b = subprocess.check_output(["git", "-C", str(b / "repo"), *log_fmt], text=True)
        self.assertEqual(log_a, log_b, "git history differs across identical seed-101 runs")
        tree_a = subprocess.check_output(
            ["git", "-C", str(a / "repo"), "rev-parse", "HEAD^{tree}"], text=True
        )
        tree_b = subprocess.check_output(
            ["git", "-C", str(b / "repo"), "rev-parse", "HEAD^{tree}"], text=True
        )
        self.assertEqual(tree_a, tree_b)
        manifest = json.loads(man_a)
        self.assertEqual(manifest["generator_version"], GENERATOR_VERSION)
        self.assertEqual(manifest["seed"], TRAIN_SEED)

    def test_split_integrity(self):
        fx = self.fx101_a
        repo = fx / "repo"
        manifest = load_fixture(fx)["manifest"]
        labels = load_labels(fx)
        cut = manifest["cut_commit"]
        pre = set(
            subprocess.check_output(
                ["git", "-C", str(repo), "rev-list", cut], text=True
            ).splitlines()
        )
        for p in labels["positives"]:
            fix = p["fix_commit"]
            self.assertNotIn(fix, pre, f"fix commit for {p['region_id']} appears in pre-T history")
            rc = subprocess.call(
                ["git", "-C", str(repo), "merge-base", "--is-ancestor", cut, fix]
            )
            self.assertEqual(rc, 0, f"{cut[:12]} is not an ancestor of fix {fix[:12]}")
            test_rel = p.get("artifact_repo_path") or "tests/" + Path(p["artifact"]).name
            rc_cat = subprocess.call(
                ["git", "-C", str(repo), "cat-file", "-e", f"{cut}:{test_rel}"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self.assertNotEqual(rc_cat, 0, f"{test_rel} must not exist at T")
        # Post-T commit messages must not appear in pre-T log.
        pre_msg = subprocess.check_output(
            ["git", "-C", str(repo), "log", "--format=%s", cut], text=True
        )
        self.assertNotIn("test: deferred contract for", pre_msg)
        self.assertNotIn("fix: correct", pre_msg)

    def test_regions_at_T(self):
        fx = self.fx101_a
        repo = fx / "repo"
        manifest = load_fixture(fx)["manifest"]
        cut = manifest["cut_commit"]
        self.assertTrue(manifest["regions"], "no regions declared")
        self.assertEqual(manifest.get("overlaps"), [])
        for r in manifest["regions"]:
            text = subprocess.check_output(
                ["git", "-C", str(repo), "show", f"{cut}:{r['path']}"], text=True
            )
            lines = text.splitlines()
            self.assertGreaterEqual(r["start_line"], 1)
            self.assertLessEqual(r["end_line"], len(lines))
            self.assertLessEqual(r["start_line"], r["end_line"])
            first = lines[r["start_line"] - 1]
            self.assertTrue(
                first.startswith(f"def {r['name']}("),
                f"{r['id']} span does not start with def {r['name']} (got {first!r})",
            )

    def test_positive_labels(self):
        fx = self.fx101_a
        repo = fx / "repo"
        manifest = load_fixture(fx)["manifest"]
        labels = load_labels(fx)
        cut = manifest["cut_commit"]
        self.assertTrue(labels["positives"], "no positive labels")
        spans = {r["id"]: r for r in manifest["regions"]}
        for p in labels["positives"]:
            rid = p["region_id"]
            artifact = fx / p["artifact"]
            self.assertTrue(artifact.is_file(), f"missing artifact {p['artifact']}")
            self.assertIn("defect_kind", p)
            test_rel = p.get("artifact_repo_path") or "tests/" + Path(p["artifact"]).name
            # Fail on the T tree (artifact copied in; it is deferred, not in T).
            with tempfile.TemporaryDirectory() as td:
                td = Path(td)
                _archive_tree(repo, cut, td)
                dest = td / test_rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(artifact, dest)
                r1 = _run_artifact(td, test_rel)
                self.assertNotEqual(
                    r1.returncode,
                    0,
                    f"{rid} artifact should fail on T: {r1.stdout}\n{r1.stderr}",
                )
            # Pass after the fix commit (test is in the tree).
            with tempfile.TemporaryDirectory() as td:
                td = Path(td)
                _archive_tree(repo, p["fix_commit"], td)
                r2 = _run_artifact(td, test_rel)
                self.assertEqual(
                    r2.returncode,
                    0,
                    f"{rid} artifact should pass after fix: {r2.stdout}\n{r2.stderr}",
                )
            # Fix intersects the region's span at T.
            region = spans[rid]
            diff = subprocess.check_output(
                ["git", "-C", str(repo), "diff", f"{cut}..{p['fix_commit']}", "--", region["path"]],
                text=True,
            )
            self.assertTrue(diff.strip(), f"{rid} fix does not touch {region['path']}")
            # The changed hunk should mention the function name or overlap line numbers.
            self.assertIn(region["name"], diff + "\n" + region["path"])

    def test_decoys(self):
        fx = self.fx101_a
        repo = fx / "repo"
        manifest = load_fixture(fx)["manifest"]
        labels = load_labels(fx)
        cut = manifest["cut_commit"]
        pos_ids = {p["region_id"] for p in labels["positives"]}
        self.assertTrue(labels["decoys"], "no decoys")
        spans = {r["id"]: r for r in manifest["regions"]}
        for d in labels["decoys"]:
            rid = d["region_id"]
            self.assertNotIn(rid, pos_ids)
            self.assertNotIn("fix_commit", d)
            self.assertNotIn("artifact", d)
            region = spans[rid]
            # Function body at T equals body at HEAD (no useful post-T fix).
            src_t = subprocess.check_output(
                ["git", "-C", str(repo), "show", f"{cut}:{region['path']}"], text=True
            )
            src_h = subprocess.check_output(
                ["git", "-C", str(repo), "show", f"HEAD:{region['path']}"], text=True
            )
            def _body(src: str, name: str, start: int, end: int) -> str:
                # Extract by function name so a same-file repair of another
                # region cannot fail this check via line-number shift.
                lines = src.splitlines()
                for i, line in enumerate(lines):
                    if line.startswith(f"def {name}("):
                        end_i = i
                        for j in range(i + 1, len(lines)):
                            if lines[j].startswith("def "):
                                break
                            if lines[j].strip() and not lines[j].startswith((" ", "\t")):
                                break
                            end_i = j
                        return "\n".join(lines[i : end_i + 1])
                return "\n".join(lines[start - 1 : end])

            self.assertEqual(
                _body(src_t, region["name"], region["start_line"], region["end_line"]),
                _body(src_h, region["name"], region["start_line"], region["end_line"]),
                f"decoy {rid} function body changed after T",
            )
        # No artifact should exist that would pass on T and count as a verified item for a decoy.
        for art in (fx / "artifacts").glob("*.py"):
            # artifacts are named test_region_<positive id>.py
            self.assertTrue(
                any(art.name == Path(p["artifact"]).name for p in labels["positives"]),
                f"unexpected artifact {art.name} not tied to a positive",
            )

    def test_leakage_detector(self):
        # Real training-seed family must not be almost perfectly recoverable.
        family = detect([str(p) for p in self.family])
        self.assertEqual(family["kind"], "real_family")
        self.assertGreaterEqual(family["n_regions"], 10)
        self.assertLess(
            family["max_directed_auroc"],
            LEAKAGE_AUROC_THRESHOLD,
            f"real family flagged as feature-leaking: {json.dumps(family, indent=2)}",
        )
        self.assertFalse(family["flagged"])
        # Known-circular control must fire on a training fixture.
        circ = circular_control(str(self.fx101_a))
        self.assertEqual(circ["kind"], "known_circular_control")
        self.assertGreaterEqual(
            circ["max_directed_auroc"],
            LEAKAGE_AUROC_THRESHOLD,
            f"circular control was not flagged; detector may be broken: {json.dumps(circ, indent=2)}",
        )
        self.assertTrue(circ["flagged"])
        # Never used eval seeds in this test; detect() must refuse them if asked.
        with self.assertRaises(SealedLabelError):
            detect([str(self.fx_eval)])

    def test_sealed_labels(self):
        fx = self.fx101_a
        hidden = fx / "labels.json"
        backup = fx / "labels.json.hidden"
        hidden.rename(backup)
        opened = []
        real_open = open

        def tracing_open(file, *args, **kwargs):
            path = os.fspath(file)
            if path.endswith("labels.json") or path.endswith("labels.json.hidden"):
                opened.append(path)
            return real_open(file, *args, **kwargs)

        try:
            import builtins

            builtins.open = tracing_open
            try:
                info = load_fixture(fx)
                hist = pre_cut_history(fx)
                view = inspect(fx)
            finally:
                builtins.open = real_open
            self.assertTrue(info["cut_commit"])
            self.assertTrue(info["regions"])
            self.assertTrue(hist)
            self.assertEqual(view["cut_commit"], info["cut_commit"])
            self.assertFalse(
                opened,
                f"scorer/inspect opened label files: {opened}",
            )
        finally:
            if backup.exists() and not hidden.exists():
                backup.rename(hidden)

        # Generating an eval seed is allowed; opening or scoring its labels is not.
        ev = load_fixture(self.fx_eval)
        self.assertEqual(ev["manifest"]["seed"], EVAL_PROBE_SEED)
        self.assertTrue(ev["cut_commit"])
        self.assertTrue((self.fx_eval / "labels.json").is_file())
        with self.assertRaises(SealedLabelError):
            load_labels(self.fx_eval)
        # inspect must still work
        ev_view = inspect(self.fx_eval)
        self.assertEqual(ev_view["cut_commit"], ev["cut_commit"])


if __name__ == "__main__":
    unittest.main()
