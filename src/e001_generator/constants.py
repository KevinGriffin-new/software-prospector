"""Pinned constants for the E001 fixture generator."""

GENERATOR_VERSION = "0.2.0"

# Official seed ranges (see DR-002). Other seeds may be generated, but
# acceptance tests and leakage checks use training seeds only.
TRAINING_SEED_MIN = 101
TRAINING_SEED_MAX = 130
EVAL_SEED_MIN = 1
EVAL_SEED_MAX = 10

AUTHOR_NAME = "E001 Generator"
AUTHOR_EMAIL = "e001-generator@example.com"

# 2024-01-01T00:00:00Z, then one hour per commit — pinned for determinism.
BASE_TS = 1704067200
TS_STEP = 3600

# Association above this (max of AUROC and 1-AUROC, over pre-T features)
# is treated as "almost perfectly recoverable" feature-only leakage.
# Chosen to leave room for a later prospector and for baselines to be beaten,
# not guaranteed to win. Documented here and in the package README.
LEAKAGE_AUROC_THRESHOLD = 0.85

DEFAULT_CONFIG = {
    "language": "python",
    "history_length": 12,
    "region_count": 10,
    "injection_count": 4,
    "decoy_count": 4,
    "cut_policy": "end_of_history",
    "cut_index": None,
    "cut_fraction": 1.0,
}

# Keys that would turn the generator into a label-from-feature process.
FORBIDDEN_CONFIG_KEYS = frozenset(
    {
        "weights",
        "feature_weights",
        "scorer_weights",
        "label_from_feature",
        "label_from_features",
        "label_rule",
        "feature_label_rule",
    }
)
