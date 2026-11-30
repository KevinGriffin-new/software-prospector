"""Official E001 evaluation on seeds 1-10. Run only after tag e001-frozen.

Scores each family exactly once per invocation. Does not retune, does not
edit tunables, and does not create the tag. If a run fails mid-way, stop
and report; do not rerun with changes.
"""

from __future__ import annotations

import json
from pathlib import Path

from e001_generator.constants import TUNABLES_RELPATH
from e001_generator.evaluate import evaluate_seeds
from e001_generator.freeze import assert_eval_permitted, frozen_tag_exists, tunables_match_frozen_tag
from e001_generator.freeze_tune import PLANTED_CONFIG
from e001_generator.generator import generate
from e001_generator.seeds import parse_seed_list

EVAL_SEEDS = list(range(1, 11))
PRIMARY_NAME = "primary-default-0.2.1"
SECONDARY_NAME = "secondary-planted-0.70"


def _generate(seeds, root: Path, config) -> dict:
    fixtures = {}
    root.mkdir(parents=True, exist_ok=True)
    for seed in seeds:
        dest = root / f"seed-{seed}"
        if dest.is_dir() and (dest / "manifest.json").is_file():
            fixtures[seed] = dest
            continue
        generate(seed, config=config, out_dir=dest)
        fixtures[seed] = dest
    return fixtures


def main(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="e001_generator.e001_eval")
    parser.add_argument("--seeds", default="1-10")
    parser.add_argument("--fixtures-root", required=True)
    parser.add_argument("--tunables", default=TUNABLES_RELPATH)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    seeds = parse_seed_list(args.seeds)
    if seeds != EVAL_SEEDS:
        raise SystemExit(f"official E001 eval uses seeds 1-10; got {seeds}")
    if not frozen_tag_exists():
        raise SystemExit("refusing official E001 eval: tag e001-frozen is missing")
    if not tunables_match_frozen_tag(args.tunables):
        raise SystemExit(
            f"refusing official E001 eval: {args.tunables} does not match e001-frozen"
        )
    assert_eval_permitted(seeds, args.tunables)
    root = Path(args.fixtures_root)
    results = {
        "status": "E001 official evaluation (DR-004)",
        "experiment": "E001-eval",
        "seeds": seeds,
        "tunables": str(args.tunables),
        "families": {},
    }
    for name, cfg in (
        (PRIMARY_NAME, None),
        (SECONDARY_NAME, PLANTED_CONFIG),
    ):
        fixtures = _generate(seeds, root / name, cfg)
        results["families"][name] = evaluate_seeds(seeds, fixtures, args.tunables)
        results["families"][name]["family"] = name
        results["families"][name]["config"] = cfg
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    # Compact stdout without machine paths.
    compact = {
        "status": results["status"],
        "seeds": seeds,
        "families": {},
    }
    for name, fam in results["families"].items():
        compact["families"][name] = {
            "mean_precision_at_k": fam["mean_precision_at_k"],
            "best_baseline": fam["best_baseline"],
            "best_baseline_precision_at_k": fam["best_baseline_precision_at_k"],
            "prospector_minus_best_baseline": fam["prospector_minus_best_baseline"],
            "per_seed": [
                {
                    "seed": s["seed"],
                    "n_attributed_positives": s["n_attributed_positives"],
                    "attributed_positive_ids": s["attributed_positive_ids"],
                    "precision_at_k": {
                        m: s["methods"][m]["precision_at_k"] for m in s["methods"]
                    },
                }
                for s in fam["per_seed"]
            ],
        }
    print(json.dumps(compact, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
