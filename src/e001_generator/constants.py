"""Pinned constants for the E001 fixture generator."""

GENERATOR_VERSION = "0.2.1"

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


# Primary metric (pre-registered; do not change after e001-frozen).
PRECISION_AT_K = 5
REVIEWER_MINUTES_PER_FLAG = 5.0

# Composite prospector features (E001). Baselines use churn / file_size / recency
# separately; random is a fourth baseline. Weights are stored in the tunables file,
# not here, and must be frozen at e001-frozen before any eval-seed scoring.
# Official E001 composite under DR-004: published lag is retained with a
# (possibly zero) frozen weight; region-scoped lag is the added variant.
PROSPECTOR_FEATURE_KEYS = (
    "churn",
    "co_change",
    "fix_after_change_lag",
    "fix_after_change_lag_region",
    "coverage_gap",
    "assertion_density",
)

FROZEN_TAG = "e001-frozen"
TUNABLES_RELPATH = "config/e001_tunables.json"
