"""CLI: generate a fixture, or inspect cut SHA and region spans (no labels)."""

from __future__ import annotations

import argparse
import json
import sys

from e001_generator.constants import GENERATOR_VERSION
from e001_generator.generator import generate
from e001_generator.scorer import inspect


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

    args = parser.parse_args(argv)
    if args.version:
        print(GENERATOR_VERSION)
        return 0
    if args.cmd == "generate":
        cfg = None
        if args.config:
            from pathlib import Path

            cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
        generate(args.seed, config=cfg, out_dir=args.out)
        print(args.out)
        return 0
    if args.cmd == "inspect":
        print(json.dumps(inspect(args.fixture), indent=2, sort_keys=True))
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
