"""Deterministic synthetic repository-history generator for E001."""

from __future__ import annotations

import hashlib
import json
import random
import shutil
from pathlib import Path

from e001_generator.constants import (
    AUTHOR_EMAIL,
    AUTHOR_NAME,
    BASE_TS,
    DEFAULT_CONFIG,
    FORBIDDEN_CONFIG_KEYS,
    GENERATOR_VERSION,
    TS_STEP,
)
from e001_generator.gitutil import commit, git, init_repo
from e001_generator.templates import TEMPLATES, render_function


# Keys that plant an E002 delayed-verification footprint. They may appear in
# the published config_hash (so strengths differ) but must not key the
# structure / label / history RNG streams (core_config_hash), or a
# strength-0 request would rewrite the 0.2.1 tree.
FOOTPRINT_CONFIG_KEYS = frozenset(
    {"footprint", "footprint_strength", "footprint_lag_steps"}
)


def normalize_config(config: dict | None) -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if config:
        forbidden = FORBIDDEN_CONFIG_KEYS.intersection(config)
        if forbidden:
            raise ValueError(
                f"config must not accept scoring-feature weights or label-from-feature "
                f"rules; forbidden keys: {sorted(forbidden)}"
            )
        cfg.update(config)
    if cfg.get("language", "python") != "python":
        raise ValueError("only language='python' is supported in this version")
    for key in ("history_length", "region_count", "injection_count", "decoy_count"):
        if int(cfg[key]) < 0:
            raise ValueError(f"{key} must be non-negative")
    if cfg["injection_count"] + cfg["decoy_count"] > cfg["region_count"]:
        raise ValueError("injection_count + decoy_count cannot exceed region_count")
    if cfg["region_count"] < 1:
        raise ValueError("region_count must be at least 1")
    # activity_policy is optional. Omitting it preserves the 0.2.1 config_hash
    # and the original decoy-biased activity / test-assignment behaviour.
    if "activity_policy" in cfg:
        if cfg["activity_policy"] not in ("decoy_biased", "neutral"):
            raise ValueError("activity_policy must be 'decoy_biased' or 'neutral'")
    footprint_keys = FOOTPRINT_CONFIG_KEYS.intersection(cfg)
    if footprint_keys:
        if cfg.get("footprint") not in (
            "delayed_verification",
            "delayed_verification_noline",
        ):
            raise ValueError(
                "footprint, if set, must be 'delayed_verification' or "
                "'delayed_verification_noline'; omit all footprint keys for the 0.2.1 default"
            )
        strength = float(cfg.get("footprint_strength", 0.0))
        if strength < 0.0 or strength > 1.0:
            raise ValueError("footprint_strength must be in [0, 1]")
        cfg["footprint_strength"] = strength
        lag = int(cfg.get("footprint_lag_steps", 3))
        if lag < 0:
            raise ValueError("footprint_lag_steps must be non-negative")
        cfg["footprint_lag_steps"] = lag
    return cfg


def _hash_cfg(cfg: dict) -> str:
    payload = json.dumps(cfg, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def config_hash(config: dict | None) -> str:
    """Hash of the full normalized config, including any footprint keys."""
    return _hash_cfg(normalize_config(config))


def core_config_hash(config: dict | None) -> str:
    """Hash of the E001 core config (no footprint keys). Keys 0.2.1 RNGs."""
    cfg = {k: v for k, v in normalize_config(config).items() if k not in FOOTPRINT_CONFIG_KEYS}
    return _hash_cfg(cfg)


def variant_label(config: dict | None) -> str | None:
    """Label a non-default generator variant, or None for the 0.2.1 default path."""
    cfg = normalize_config(config)
    default = DEFAULT_CONFIG
    size_changed = any(int(cfg[k]) != int(default[k]) for k in (
        "history_length", "region_count", "injection_count", "decoy_count"
    ))
    large = (
        int(cfg["region_count"]) == 30
        and int(cfg["injection_count"]) == 12
        and int(cfg["decoy_count"]) == 12
        and int(cfg["history_length"]) == 40
    )
    if cfg.get("footprint") == "delayed_verification_noline":
        return "0.5.0-delayed-verification-noline"
    if cfg.get("footprint") == "delayed_verification":
        return "0.4.0-planted-footprint"
    neutral = cfg.get("activity_policy") == "neutral"
    if neutral and large:
        return "0.3.0-neutral-activity+large-fixture"
    if neutral:
        return "0.3.0-neutral-activity"
    if large:
        return "0.3.0-large-fixture"
    if neutral or size_changed or cfg.get("activity_policy"):
        return "0.3.0-custom"
    return None


def _safe_out_dir(out_dir: Path) -> Path:
    p = out_dir.resolve()
    if p == Path("/") or p == Path.home():
        raise ValueError(f"refusing to write fixtures to {p}")
    return p


def _rng(*parts) -> random.Random:
    return random.Random("|".join(str(p) for p in parts))


def _module_source(mod: dict, defect_keys: set) -> str:
    chunks = ["# synthetic numerical / data-transform module", ""]
    for fn in mod["functions"]:
        key = (mod["index"], fn["index"])
        chunks.append(
            render_function(
                fn["name"],
                fn["template"],
                defect=key in defect_keys,
                with_assert=fn["with_assert"],
            )
        )
    return "\n".join(chunks).rstrip() + "\n"


def _write_modules(repo: Path, modules: list, defect_keys: set) -> None:
    for mod in modules:
        (repo / mod["path"]).write_text(_module_source(mod, defect_keys), encoding="utf-8")


def _append_comment(repo: Path, relpath: str, text: str) -> None:
    path = repo / relpath
    path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")


def _function_block_bounds(lines: list[str], func_name: str) -> tuple[int, int]:
    """Inclusive line indices of a top-level function, excluding trailing comments."""
    for i, line in enumerate(lines):
        if line.startswith(f"def {func_name}("):
            end = i
            for j in range(i + 1, len(lines)):
                if lines[j].startswith("def "):
                    break
                if lines[j].strip() and not lines[j].startswith((" ", "\t")):
                    break
                end = j
            return i, end
    raise ValueError(f"function {func_name!r} not found")


def _repair_function(repo: Path, region: dict) -> None:
    """Replace one function body with the correct template; leave the rest of the file.

    Post-T only. Rewriting whole modules would strip late pre-T comments and
    make every file in a fix commit look touched, which breaks region attribution.
    """
    path = repo / region["path"]
    raw = path.read_text(encoding="utf-8").splitlines()
    start, end = _function_block_bounds(raw, region["name"])
    new_fn = render_function(
        region["name"],
        region["template"],
        defect=False,
        with_assert=region["with_assert"],
    ).rstrip("\n")
    new_lines = new_fn.splitlines()
    had_trailing_blank = raw[start : end + 1][-1].strip() == ""
    follows_def = end + 1 < len(raw) and raw[end + 1].startswith("def ")
    if (had_trailing_blank or follows_def) and (not new_lines or new_lines[-1].strip()):
        new_lines.append("")
    raw[start : end + 1] = new_lines
    path.write_text("\n".join(raw) + "\n", encoding="utf-8")


def _region_span(source: str, func_name: str) -> tuple[int, int]:
    lines = source.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.startswith(f"def {func_name}("):
            start = i + 1  # 1-based
            end = start
            for j in range(i + 1, len(lines)):
                if lines[j].startswith("def "):
                    break
                if lines[j].strip() == "" and j + 1 < len(lines) and lines[j + 1].startswith("def "):
                    break
                end = j + 1
            return start, end
    raise ValueError(f"function {func_name!r} not found")


def _deferred_test_source(module_path: str, func_name: str, test_input, expected) -> str:
    mod = module_path.replace(".py", "")
    return (
        "import unittest\n"
        f"from {mod} import {func_name}\n"
        "\n"
        "class TestDeferredContract(unittest.TestCase):\n"
        "    def test_correct_value(self):\n"
        f"        self.assertEqual({func_name}({test_input!r}), {expected!r})\n"
        "\n"
        "if __name__ == '__main__':\n"
        "    unittest.main()\n"
    )


def _pre_t_existence_test(module_path: str, func_name: str) -> str:
    """A pre-T test that does not check the numerical contract (deferred)."""
    mod = module_path.replace(".py", "")
    return (
        f"from {mod} import {func_name}\n"
        "\n"
        f"def test_{func_name}_exists():\n"
        f"    assert callable({func_name})\n"
    )


def _insert_deferred_note(repo: Path, region: dict) -> None:
    """Append a no-op comment to a function; leave the numerical body unchanged."""
    path = repo / region["path"]
    raw = path.read_text(encoding="utf-8").splitlines()
    _start, end = _function_block_bounds(raw, region["name"])
    raw.insert(end + 1, f"    # deferred verification note for {region['id']}")
    path.write_text("\n".join(raw) + "\n", encoding="utf-8")


_SAFE_SPACE_NEIGHBORS = set("/*+-,=()<>!")


def _apply_same_length_whitespace_move(repo: Path, region: dict) -> bool:
    """Move a non-indent space on an existing line inside the region.

    Line count, span, and byte length of the file are unchanged. Returns
    False if no safe space was found (caller must treat that as a hard error).
    """
    path = repo / region["path"]
    raw = path.read_text(encoding="utf-8").splitlines()
    start, end = _function_block_bounds(raw, region["name"])
    for i in range(start, end + 1):
        line = raw[i]
        code = line.split("#", 1)[0]
        for j in range(1, len(code) - 1):
            if line[j] != " ":
                continue
            # Do not touch leading indentation.
            if line[:j].strip() == "":
                continue
            if line[j - 1] in _SAFE_SPACE_NEIGHBORS or line[j + 1] in _SAFE_SPACE_NEIGHBORS:
                new = line[:j] + line[j + 1 :] + " "
                if new != line and len(new.encode("utf-8")) == len(line.encode("utf-8")):
                    raw[i] = new
                    path.write_text("\n".join(raw) + "\n", encoding="utf-8")
                    return True
    return False


def _plant_deferred_footprint(repo, cfg, seed, cfg_hash, positive_regions, do_commit) -> list[str]:
    """Select positive regions and commit pre-T delayed-verification fixes.

    Returns planted region ids. Strength 0 or a missing footprint key is a no-op
    and does not consume the footprint RNG or advance the clock.
    """
    if cfg.get("footprint") not in (
        "delayed_verification",
        "delayed_verification_noline",
    ):
        return []
    strength = float(cfg.get("footprint_strength") or 0.0)
    if strength <= 0.0:
        return []
    lag_steps = int(cfg.get("footprint_lag_steps", 3))
    rng_fp = _rng(GENERATOR_VERSION, seed, cfg_hash, "footprint")
    planted: list[str] = []
    for r in sorted(positive_regions, key=lambda x: x["id"]):
        if rng_fp.random() < strength:
            # Advance the deterministic clock by lag_steps hours relative to
            # the next slot, so the fix lags the previous commit by
            # lag_steps * TS_STEP seconds (no dummy commits).
            if lag_steps > 1:
                # do_commit uses ts = BASE_TS + commit_index * TS_STEP then
                # increments. We bump commit_index via a wrapped skip.
                do_commit.skip_steps(lag_steps - 1)
            if cfg.get("footprint") == "delayed_verification_noline":
                if not _apply_same_length_whitespace_move(repo, r):
                    raise RuntimeError(
                        f"same-length plant failed for {r['id']} ({r['name']})"
                    )
            else:
                _insert_deferred_note(repo, r)
            do_commit(f"fix: deferred verification for {r['id']}")
            planted.append(r["id"])
    return planted


def generate(seed: int, config: dict | None = None, out_dir=None) -> dict:
    """Write a fixture for *seed* under *out_dir*.

    Evaluation seeds 1-10 are allowed here. This function does not score,
    does not open labels for analysis, and does not create git tags.
    """
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    cfg = normalize_config(config)
    cfg_hash = config_hash(cfg)
    core_hash = core_config_hash(cfg)
    if out_dir is None:
        raise ValueError("out_dir is required")
    out_dir = _safe_out_dir(Path(out_dir))
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    repo = out_dir / "repo"

    # Independent RNG streams so the label process cannot accidentally
    # consume history-process draws (or vice versa). Structure / labels /
    # history use the core hash so footprint keys do not rewrite the 0.2.1
    # prefix. The footprint stream is keyed on the full config_hash.
    rng_struct = _rng(GENERATOR_VERSION, seed, core_hash, "structure")
    rng_labels = _rng(GENERATOR_VERSION, seed, core_hash, "labels")
    rng_history = _rng(GENERATOR_VERSION, seed, core_hash, "history")

    n_regions = cfg["region_count"]
    # A couple of extra functions may exist but not be declared as regions.
    n_funcs = n_regions + (1 if n_regions >= 4 else 0)
    n_modules = min(5, max(3, (n_funcs + 2) // 3))
    # Distribute functions across modules.
    counts = [0] * n_modules
    for i in range(n_funcs):
        counts[i % n_modules] += 1

    modules = []
    all_functions = []  # (mod_index, func_index, fn dict)
    used_names = set()
    fi = 0
    for mi, nfn in enumerate(counts):
        functions = []
        for fj in range(nfn):
            tmpl = TEMPLATES[rng_struct.randrange(len(TEMPLATES))]
            name = f"{tmpl['kind_name']}_{mi}_{fj}"
            if name in used_names:
                name = f"{name}_u{fi}"
            used_names.add(name)
            fn = {
                "index": fj,
                "name": name,
                "template": tmpl,
                "with_assert": rng_struct.random() < 0.5,
            }
            functions.append(fn)
            all_functions.append((mi, fj, fn))
            fi += 1
        modules.append({"index": mi, "path": f"mod_{mi}.py", "functions": functions})

    # Regions are a subset of functions, chosen from structure (not labels, not features).
    declared = list(all_functions)
    rng_struct.shuffle(declared)
    declared = declared[:n_regions]
    # Stable region ids in a deterministic order (by module, then func index).
    declared.sort(key=lambda t: (t[0], t[1]))
    regions = []
    for k, (mi, fj, fn) in enumerate(declared):
        regions.append(
            {
                "id": f"R{k}",
                "module": mi,
                "func": fj,
                "path": modules[mi]["path"],
                "name": fn["name"],
                "template": fn["template"],
                "with_assert": fn["with_assert"],
            }
        )

    # --- Label process (correctness-debt): independent of history / features. ---
    # Modules "own" data transforms; debt is a latent coin over declared regions.
    label_order = list(regions)
    rng_labels.shuffle(label_order)
    positive_regions = label_order[: cfg["injection_count"]]
    remainder = label_order[cfg["injection_count"] :]
    decoy_regions = remainder[: cfg["decoy_count"]]
    positive_ids = {r["id"] for r in positive_regions}
    decoy_ids = {r["id"] for r in decoy_regions}

    # Some non-decoy regions also receive extra surface activity so that
    # "busy / large / recent" is not a perfect decoy detector.
    # Default ("decoy_biased") keeps the 0.2.1 draw order and targeting rule.
    # "neutral" uses the same activity *budget* but samples targets and
    # pre-T test probabilities independently of label class.
    busy_pool = [r for r in regions if r["id"] not in decoy_ids]
    n_extra_busy = min(len(busy_pool), max(1, cfg["decoy_count"] // 2))
    policy = cfg.get("activity_policy", "decoy_biased")
    if policy == "neutral":
        n_targets = min(len(regions), len(decoy_regions) + n_extra_busy)
        activity_targets = rng_history.sample(list(regions), n_targets) if n_targets else []
    else:
        extra_busy = rng_history.sample(busy_pool, n_extra_busy) if n_extra_busy else []
        activity_targets = list(decoy_regions) + list(extra_busy)

    # Pre-T existence tests assigned independently (thin coverage overall).
    # Decoys are *slightly* more likely to be untested, but not exclusively,
    # unless activity_policy=neutral, which uses a common p=0.30.
    tested_pre_t = []
    for r in regions:
        if policy == "neutral":
            p = 0.30
        else:
            p = 0.35 if r["id"] not in decoy_ids else 0.2
        if rng_history.random() < p:
            tested_pre_t.append(r)

    ts = BASE_TS
    commit_index = 0

    def do_commit(message: str) -> str:
        nonlocal ts, commit_index
        ts = BASE_TS + commit_index * TS_STEP
        sha = commit(repo, message, ts)
        commit_index += 1
        return sha

    def _skip_steps(n: int) -> None:
        nonlocal commit_index
        commit_index += max(0, int(n))

    do_commit.skip_steps = _skip_steps  # type: ignore[attr-defined]

    init_repo(repo, BASE_TS)
    defect_keys: set[tuple[int, int]] = set()
    _write_modules(repo, modules, defect_keys)
    do_commit("initial: add synthetic data-transform modules")

    # Baseline history: random file-level comments (touches random modules).
    for i in range(cfg["history_length"]):
        mod = modules[rng_history.randrange(len(modules))]
        _append_comment(repo, mod["path"], f"# baseline history {i}\n")
        do_commit(f"chore: baseline edit on {mod['path']}")

    # Extra surface activity (decoys + a few others): file growth and late edits.
    rng_history.shuffle(activity_targets)
    for r in activity_targets:
        bursts = 2 + rng_history.randrange(2)  # 2 or 3
        for b in range(bursts):
            _append_comment(
                repo,
                r["path"],
                f"# activity burst {b} on {r['name']}\n",
            )
            do_commit(f"chore: activity on {r['path']}")

    # Optional pre-T existence tests (do not encode the numerical contract).
    if tested_pre_t:
        tests_dir = repo / "tests"
        tests_dir.mkdir(exist_ok=True)
        (tests_dir / "__init__.py").write_text("", encoding="utf-8")
        for r in tested_pre_t:
            (tests_dir / f"test_exists_{r['name']}.py").write_text(
                _pre_t_existence_test(r["path"], r["name"]),
                encoding="utf-8",
            )
        do_commit("test: add pre-T existence checks (not the deferred contract)")

    # Inject defects one at a time so each inject commit is a real diff.
    # Order is the label-process order (already shuffled with rng_labels).
    for r in positive_regions:
        defect_keys.add((r["module"], r["func"]))
        _write_modules(repo, modules, defect_keys)
        do_commit(f"inject: defect in {r['id']}")

    # E002 planted delayed-verification (variant only). After injections
    # and before late touches, so the plant is not uniquely most-recent.
    planted_ids = _plant_deferred_footprint(repo, cfg, seed, cfg_hash, positive_regions, do_commit)

    # A few late touches after injections so inject commits are not uniquely
    # the most recent events (mixed recency). Preserve defect bodies.
    late_targets = list(activity_targets)
    rng_history.shuffle(late_targets)
    for r in late_targets[: min(3, len(late_targets))]:
        _append_comment(repo, r["path"], f"# late pre-T touch {r['name']}\n")
        do_commit(f"chore: late edit on {r['path']}")

    cut_commit = git(repo, "rev-parse", "HEAD").strip()

    # Region spans at T (tree after all pre-T commits).
    region_spans = []
    for r in regions:
        source = git(repo, "show", f"{cut_commit}:{r['path']}")
        start, end = _region_span(source, r["name"])
        region_spans.append(
            {
                "id": r["id"],
                "path": r["path"],
                "start_line": start,
                "end_line": end,
                "name": r["name"],
            }
        )

    overlaps = []
    for i, a in enumerate(region_spans):
        for b in region_spans[i + 1 :]:
            if (
                a["path"] == b["path"]
                and a["start_line"] <= b["end_line"]
                and b["start_line"] <= a["end_line"]
            ):
                overlaps.append([a["id"], b["id"]])

    # Cut policy: T must remain after all injections. Official default is
    # end_of_history (HEAD at this point). commit_index / fraction are
    # accepted but clamped so they cannot move T before the last inject.
    policy = cfg.get("cut_policy") or "end_of_history"
    pre_t_hashes = git(repo, "rev-list", "--reverse", "HEAD").strip().splitlines()
    chosen = cut_commit
    if policy == "commit_index" and cfg.get("cut_index") is not None:
        idx = int(cfg["cut_index"])
        idx = min(max(0, idx), len(pre_t_hashes) - 1)
        chosen = pre_t_hashes[idx]
    elif policy == "fraction":
        frac = float(cfg.get("cut_fraction") or 1.0)
        frac = min(max(0.0, frac), 1.0)
        idx = min(len(pre_t_hashes) - 1, max(0, int(round((len(pre_t_hashes) - 1) * frac))))
        chosen = pre_t_hashes[idx]
    # Clamp: chosen must be the current cut (after injects) or we refuse to
    # roll T back through an inject. After the steps above, HEAD is already
    # the post-inject post-late-touch commit, which is the well-defined T.
    # If the policy asked for an earlier commit, we keep HEAD and record that.
    if chosen != cut_commit and policy != "end_of_history":
        # Do not move T earlier than HEAD here: defects must be present at T
        # and fixes must be post-T. Record the request but use HEAD.
        cut_policy_note = (
            f"requested {policy} resolved to {chosen[:12]} but T is clamped "
            "to the post-injection HEAD so defects exist at T"
        )
    else:
        cut_policy_note = None
    # T stays cut_commit (HEAD).

    artifacts_dir = out_dir / "artifacts"
    artifacts_dir.mkdir()
    labels = {"positives": [], "decoys": []}

    remaining_defects = set(defect_keys)
    for r in positive_regions:
        tmpl = r["template"]
        test_name = f"test_region_{r['id']}.py"
        test_rel = f"tests/{test_name}"
        tests_dir = repo / "tests"
        tests_dir.mkdir(exist_ok=True)
        if not (tests_dir / "__init__.py").exists():
            (tests_dir / "__init__.py").write_text("", encoding="utf-8")
        source = _deferred_test_source(
            r["path"], r["name"], tmpl["test_input"], tmpl["expected"]
        )
        (repo / test_rel).write_text(source, encoding="utf-8")
        (artifacts_dir / test_name).write_text(source, encoding="utf-8")
        do_commit(f"test: deferred contract for {r['id']}")
        remaining_defects.remove((r["module"], r["func"]))
        _repair_function(repo, r)
        fix_sha = do_commit(f"fix: correct {r['id']}")
        labels["positives"].append(
            {
                "region_id": r["id"],
                "defect_kind": tmpl["defect_kind"],
                "artifact": f"artifacts/{test_name}",
                "artifact_repo_path": test_rel,
                "fix_commit": fix_sha,
            }
        )

    for r in decoy_regions:
        labels["decoys"].append({"region_id": r["id"]})

    manifest = {
        "generator_version": GENERATOR_VERSION,
        "seed": seed,
        "config_hash": cfg_hash,
        "core_config_hash": core_hash,
        "config": cfg,
        "cut_commit": cut_commit,
        "cut_policy_note": cut_policy_note,
        "regions": region_spans,
        "overlaps": overlaps,
        "author": {"name": AUTHOR_NAME, "email": AUTHOR_EMAIL},
    }
    variant = variant_label(cfg)
    if variant:
        manifest["generator_variant"] = variant
    if cfg.get("footprint") in (
        "delayed_verification",
        "delayed_verification_noline",
    ):
        manifest["planted_footprint"] = {
            "kind": cfg["footprint"],
            "strength": cfg["footprint_strength"],
            "lag_steps": cfg["footprint_lag_steps"],
            "region_ids": list(planted_ids),
        }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (out_dir / "labels.json").write_text(
        json.dumps(labels, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return {"out_dir": str(out_dir), "repo": str(repo), "manifest": manifest, "labels": labels}
