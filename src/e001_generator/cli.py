"""CLI: generate, inspect, score, tune, evaluate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from e001_generator.constants import GENERATOR_VERSION, TUNABLES_RELPATH


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="e001_generator")
    parser.add_argument("--version", action="store_true", help="print generator version")
    sub = parser.add_subparsers(dest="cmd")

    g = sub.add_parser("generate", help="write a fixture for a seed")
    g.add_argument("--seed", type=int, required=True)
    g.add_argument("--out", required=True, help="output fixture directory")
    g.add_argument("--config", help="optional JSON config file")

    i = sub.add_parser("inspect", help="print cut SHA and regions (does not open labels)")
    i.add_argument("fixture")

    s = sub.add_parser("score", help="rank regions; does not read labels")
    s.add_argument("fixture")
    s.add_argument("--tunables", default=TUNABLES_RELPATH)

    t = sub.add_parser("tune", help="fit weights on training seeds 101-130 only")
    t.add_argument("--seeds", default="101-130")
    t.add_argument("--fixtures-dir", required=True, help="directory of seed-N fixtures or to write them")
    t.add_argument("--generate", action="store_true", help="generate missing fixtures in --fixtures-dir")
    t.add_argument("--out", default=TUNABLES_RELPATH)

    e = sub.add_parser("evaluate", help="precision@5 runner; eval seeds 1-10 require e001-frozen")
    e.add_argument("--seeds", required=True)
    e.add_argument("--fixtures-dir", required=True)
    e.add_argument("--tunables", default=TUNABLES_RELPATH)
    e.add_argument("--generate", action="store_true", help="generate missing fixtures (any listed seed)")
    e.add_argument("--config", help="optional JSON config used only when --generate creates fixtures")

    args = parser.parse_args(argv)
    if args.version:
        print(GENERATOR_VERSION)
        return 0
    if args.cmd == "generate":
        from e001_generator.generator import generate

        cfg = None
        if args.config:
            cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
        generate(args.seed, config=cfg, out_dir=args.out)
        print(args.out)
        return 0
    if args.cmd == "inspect":
        from e001_generator.scorer import inspect

        print(json.dumps(inspect(args.fixture), indent=2, sort_keys=True))
        return 0
    if args.cmd == "score":
        from e001_generator.ranking import load_tunables, score_fixture

        tunables = load_tunables(args.tunables)
        result = score_fixture(args.fixture, tunables)
        # Drop raw feature dump size if huge — keep features, they have no labels.
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    if args.cmd == "tune":
        from e001_generator.seeds import assert_training_only
        from e001_generator.tune import generate_training_fixtures, tune

        seeds = assert_training_only(args.seeds, purpose="tuning")
        root = Path(args.fixtures_dir)
        fixtures = {}
        missing = []
        for seed in seeds:
            dest = root / f"seed-{seed}"
            if dest.is_dir() and (dest / "manifest.json").is_file():
                fixtures[seed] = dest
            else:
                missing.append(seed)
        if missing:
            if not args.generate:
                print(f"missing fixtures for {missing}; pass --generate", file=sys.stderr)
                return 2
            generated = generate_training_fixtures(missing, root)
            fixtures.update(generated)
        payload = tune(seeds, fixtures, args.out)
        print(json.dumps({k: payload[k] for k in payload if k != "cv"}, indent=2, sort_keys=True))
        return 0
    if args.cmd == "evaluate":
        from e001_generator.evaluate import evaluate_seeds
        from e001_generator.generator import generate
        from e001_generator.seeds import parse_seed_list, has_eval_seeds

        seeds = parse_seed_list(args.seeds)
        root = Path(args.fixtures_dir)
        fixtures = {}
        for seed in seeds:
            dest = root / f"seed-{seed}"
            if dest.is_dir() and (dest / "manifest.json").is_file():
                fixtures[seed] = dest
            elif args.generate:
                # Allowed to *generate* eval seeds; evaluate_seeds will refuse
                # to score them unless e001-frozen is present.
                cfg = None
                if args.config:
                    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
                generate(seed, config=cfg, out_dir=dest)
                fixtures[seed] = dest
            else:
                print(f"missing fixture for seed {seed}", file=sys.stderr)
                return 2
        result = evaluate_seeds(seeds, fixtures, args.tunables)
        # Compact print: drop per-seed feature noise; keep per-seed metrics.
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
