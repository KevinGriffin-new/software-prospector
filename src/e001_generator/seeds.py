"""Seed-range helpers and hard guards (DR-002)."""

from __future__ import annotations

from e001_generator.constants import (
    EVAL_SEED_MAX,
    EVAL_SEED_MIN,
    TRAINING_SEED_MAX,
    TRAINING_SEED_MIN,
)
from e001_generator.labels import is_eval_seed


class SeedGuardError(ValueError):
    """Raised when a training-only or eval-guard rule would be violated."""


def is_training_seed(seed: int) -> bool:
    return TRAINING_SEED_MIN <= int(seed) <= TRAINING_SEED_MAX


def parse_seed_list(spec) -> list[int]:
    """Parse '101-130', '101,102', [101, 102], or a mix like '101-103,110'."""
    if isinstance(spec, (list, tuple, range, set)):
        seeds = [int(s) for s in spec]
    else:
        seeds = []
        for part in str(spec).split(","):
            part = part.strip()
            if not part:
                continue
            if "-" in part:
                a, b = part.split("-", 1)
                lo, hi = int(a), int(b)
                if lo > hi:
                    raise SeedGuardError(f"bad seed range {part!r}")
                seeds.extend(range(lo, hi + 1))
            else:
                seeds.append(int(part))
    if not seeds:
        raise SeedGuardError("empty seed list")
    if any(s < 0 for s in seeds):
        raise SeedGuardError("seeds must be non-negative")
    # stable unique
    seen = set()
    out = []
    for s in seeds:
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def assert_training_only(seeds, *, purpose: str = "tuning") -> list[int]:
    """Hard guard: only training seeds 101-130 may be used for *purpose*."""
    seeds = parse_seed_list(seeds)
    bad_eval = [s for s in seeds if is_eval_seed(s)]
    if bad_eval:
        raise SeedGuardError(
            f"{purpose} is restricted to training seeds {TRAINING_SEED_MIN}-{TRAINING_SEED_MAX}; "
            f"refusing evaluation seeds {bad_eval} (DR-002: never tune or peek at 1-10)"
        )
    bad_other = [s for s in seeds if not is_training_seed(s)]
    if bad_other:
        raise SeedGuardError(
            f"{purpose} is restricted to training seeds {TRAINING_SEED_MIN}-{TRAINING_SEED_MAX}; "
            f"refusing {bad_other}"
        )
    return seeds


def has_eval_seeds(seeds) -> bool:
    return any(is_eval_seed(s) for s in parse_seed_list(seeds))
