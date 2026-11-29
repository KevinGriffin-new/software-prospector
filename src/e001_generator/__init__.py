"""E001 synthetic fixture generator, scorer, and training-only tuner."""

from e001_generator.constants import (
    GENERATOR_VERSION,
    LEAKAGE_AUROC_THRESHOLD,
    PRECISION_AT_K,
    PROSPECTOR_FEATURE_KEYS,
)
from e001_generator.evaluate import evaluate_fixture, evaluate_seeds, precision_at_k
from e001_generator.freeze import EvalGuardError, assert_eval_permitted
from e001_generator.generator import config_hash, generate, normalize_config
from e001_generator.labels import SealedLabelError, load_labels
from e001_generator.leakage import circular_control, detect
from e001_generator.ranking import load_tunables, score_fixture
from e001_generator.scorer import inspect, load_fixture, pre_cut_history, region_at_cut
from e001_generator.seeds import SeedGuardError, assert_training_only, parse_seed_list

__version__ = GENERATOR_VERSION

__all__ = [
    "GENERATOR_VERSION",
    "LEAKAGE_AUROC_THRESHOLD",
    "PRECISION_AT_K",
    "PROSPECTOR_FEATURE_KEYS",
    "EvalGuardError",
    "SealedLabelError",
    "SeedGuardError",
    "assert_eval_permitted",
    "assert_training_only",
    "circular_control",
    "config_hash",
    "detect",
    "evaluate_fixture",
    "evaluate_seeds",
    "generate",
    "inspect",
    "load_fixture",
    "load_labels",
    "load_tunables",
    "normalize_config",
    "parse_seed_list",
    "pre_cut_history",
    "precision_at_k",
    "region_at_cut",
    "score_fixture",
]
