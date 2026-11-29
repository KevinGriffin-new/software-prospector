"""Sealed label access.

labels.json is written for every generated seed, including evaluation seeds
1-10, but must not be opened for those seeds until e001-frozen (DR-002).
This module enforces that seal. It never computes scores.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from e001_generator.constants import EVAL_SEED_MAX, EVAL_SEED_MIN


class SealedLabelError(PermissionError):
    """Raised when evaluation-seed labels are requested before e001-frozen."""


def is_eval_seed(seed: int) -> bool:
    return EVAL_SEED_MIN <= int(seed) <= EVAL_SEED_MAX


def _seed_from_manifest(fixture_path: Path) -> int:
    manifest = json.loads((fixture_path / "manifest.json").read_text(encoding="utf-8"))
    return int(manifest["seed"])


def load_labels(fixture_path, *, allow_eval: bool = False) -> dict:
    """Load labels.json, refusing evaluation seeds unless explicitly allowed.

    ``allow_eval=True`` (or env ``E001_ALLOW_EVAL_LABELS=1``) is reserved for
    a future post-freeze evaluation harness. Acceptance tests and the leakage
    detector must not set it.
    """
    fixture_path = Path(fixture_path)
    seed = _seed_from_manifest(fixture_path)
    allowed = allow_eval or os.environ.get("E001_ALLOW_EVAL_LABELS") == "1"
    if is_eval_seed(seed) and not allowed:
        raise SealedLabelError(
            f"labels for evaluation seed {seed} are sealed until e001-frozen; "
            "refusing to open labels.json (this is not a scoring run)"
        )
    return json.loads((fixture_path / "labels.json").read_text(encoding="utf-8"))
