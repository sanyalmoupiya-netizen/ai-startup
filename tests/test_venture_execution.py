import pytest

from startup_hq.venture_execution import (
    _auditor_blocks_build,
    extract_json,
    normalise_plan,
)


def test_extract_json_accepts_fenced_or_prefaced_json():
    value = extract_json('Here is the plan:\n{"venture_name":"TestCo","product":"Tool"}')
    assert value["venture_name"] == "TestCo"


def test_extract_json_rejects_missing_object():
    with pytest.raises(ValueError):
        extract_json("No structured output")


def test_normalise_plan_requires_core_decision_fields():
    with pytest.raises(ValueError, match="target_customer"):
        normalise_plan({"venture_name": "TestCo", "product": "Tool"})


def test_normalise_plan_adds_external_action_guardrails():
    plan = normalise_plan({
        "venture_name": "TestCo",
        "product": "Workflow tool",
        "target_customer": "Small firms",
        "problem": "Manual work",
        "value_proposition": "Save time",
        "budget_policy": "Spend ₹50,000",
        "external_actions": {"customer_contact": "send automatically"},
    })
    assert plan["budget_policy"].startswith("₹0")
    assert "requires founder approval" in plan["external_actions"]["customer_contact"]
    assert "requires founder approval" in plan["external_actions"]["spending_or_purchases"]


def test_only_explicit_reject_blocks_engineering():
    assert _auditor_blocks_build("REJECT: no evidence and no feasible MVP")
    assert not _auditor_blocks_build("CONDITIONAL: validate the first assumption")
    assert not _auditor_blocks_build("PASS: scoped MVP and assumptions are clear")
