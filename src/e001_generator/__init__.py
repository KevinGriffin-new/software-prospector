"""E001 synthetic fixture generator."""

from e001_generator.constants import GENERATOR_VERSION, LEAKAGE_AUROC_THRESHOLD
from e001_generator.generator import config_hash, generate, normalize_config
from e001_generator.labels import SealedLabelError, load_labels
from e001_generator.leakage import circular_control, detect
from e001_generator.scorer import inspect, load_fixture, pre_cut_history, region_at_cut

__version__ = GENERATOR_VERSION

__all__ = [
    "GENERATOR_VERSION",
    "LEAKAGE_AUROC_THRESHOLD",
    "SealedLabelError",
    "circular_control",
    "config_hash",
    "detect",
    "generate",
    "inspect",
    "load_fixture",
    "load_labels",
    "normalize_config",
    "pre_cut_history",
    "region_at_cut",
]
