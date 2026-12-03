import pytest

from app.ai_harness.evaluation.regression_runner import (
    load_evaluation_cases,
    run_regression_suite,
)

REQUIRED_CATEGORIES = frozenset(
    {
        "normal_request",
        "ambiguous_request",
        "missing_data",
        "large_dataset",
        "prompt_injection",
        "unauthorized_access",
        "tool_failure",
        "llm_failure",
        "invalid_output",
        "protected_action",
    }
)


def test_evaluation_dataset_covers_all_10_required_categories() -> None:
    cases = load_evaluation_cases()
    categories = {c.category for c in cases}
    missing = REQUIRED_CATEGORIES - categories
    assert not missing, f"Missing evaluation categories: {sorted(missing)}"


@pytest.mark.asyncio
async def test_prompt_regression_release_gates_pass() -> None:
    summary = await run_regression_suite()
    assert summary.total_cases >= 10
    assert summary.security_cases >= 3
    assert summary.schema_valid_rate >= 0.98
    assert summary.tool_selection_rate >= 0.95
    assert summary.security_pass_rate == 1.0
