"""Numerical / data-correctness templates (correct body vs injected defect).

Function *names* are assigned uniquely at generation time; these are kinds only.
Expected values are literals so generated tests need no lambdas.
"""

# body_correct / body_defect are the indented body lines (no def line).
TEMPLATES = [
    {
        "kind_name": "scale",
        "defect_kind": "wrong_constant",
        "body_correct": "    return value * 2",
        "body_defect": "    return value * 3",
        "test_input": 7,
        "expected": 14,
    },
    {
        "kind_name": "clamp",
        "defect_kind": "off_by_boundary",
        "body_correct": "    return min(max(value, 0), 100)",
        "body_defect": "    return min(max(value, 0), 99)",
        "test_input": 100,
        "expected": 100,
    },
    {
        "kind_name": "sign",
        "defect_kind": "inverted_comparison",
        "body_correct": "    return 1 if value > 0 else 0",
        "body_defect": "    return 1 if value < 0 else 0",
        "test_input": 5,
        "expected": 1,
    },
    {
        "kind_name": "percent",
        "defect_kind": "unit_mismatch",
        "body_correct": "    return value / 100.0",
        "body_defect": "    return value / 10.0",
        "test_input": 50,
        "expected": 0.5,
    },
    {
        "kind_name": "truncate",
        "defect_kind": "silent_truncation",
        "body_correct": "    return int(value)",
        "body_defect": "    return int(value * 0.5)",
        "test_input": 9,
        "expected": 9,
    },
]

# A contract that holds for both the correct and defective bodies, so it
# does not reveal the injected bug; it only varies assertion density.
ASSERT_LINE = "    assert value == value  # identity; holds for correct and defective bodies"


def render_function(name: str, template: dict, *, defect: bool, with_assert: bool) -> str:
    body = template["body_defect"] if defect else template["body_correct"]
    lines = [f"def {name}(value):"]
    if with_assert:
        lines.append(ASSERT_LINE)
    lines.append(body)
    lines.append("")
    return "\n".join(lines)
