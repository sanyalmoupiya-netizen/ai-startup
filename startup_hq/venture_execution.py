"""Autonomous venture discovery, planning and engineering-draft workflow.

The cycle can choose a product and prepare an implementation draft. External actions
(customer contact, spending, publishing, deployment) remain outside this workflow.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .model import chat
from .orchestration import run_board_meeting
from .departments import build_spec_task


def extract_json(raw: str) -> dict[str, Any]:
    """Extract one JSON object from a model response, rejecting malformed output."""
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Venture planner did not return a JSON object")
    value = json.loads(raw[start:end + 1])
    if not isinstance(value, dict):
        raise ValueError("Venture planner response must be a JSON object")
    return value


def normalise_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Apply safe defaults and validate the minimum venture-plan structure."""
    required = ("venture_name", "product", "target_customer", "problem", "value_proposition")
    missing = [key for key in required if not str(plan.get(key, "")).strip()]
    if missing:
        raise ValueError("Venture plan is missing required fields: " + ", ".join(missing))
    # Enforce the founder's operating policy even if the model emits conflicting fields.
    plan["budget_policy"] = "₹0 starting cash; free/open-source tools only; no paid services or purchases."
    plan["decision_mode"] = "autonomous internal decisions; founder approval for external actions"
    plan["external_actions"] = {
        "customer_contact": "requires founder approval",
        "spending_or_purchases": "requires founder approval",
        "publishing_or_deployment": "requires founder approval",
    }
    plan.setdefault("revenue_model", "Unvalidated pricing hypothesis; test willingness to pay")
    plan.setdefault("validation_experiments", [])
    plan.setdefault("mvp_scope", [])
    plan.setdefault("milestones", [])
    plan.setdefault("risks", [])
    plan.setdefault("assumptions", [])
    plan.setdefault("success_metrics", [])
    return plan


def _auditor_blocks_build(audit: str) -> bool:
    """Block engineering only on an explicit REJECT verdict."""
    first = audit.strip().upper().split(maxsplit=1)
    return bool(first and first[0].strip(":,.-") == "REJECT")


def run_venture_cycle(payload: dict[str, Any], root: str | Path, emit) -> dict[str, Any]:
    """Discover a venture, make a structured plan, audit it and draft its MVP."""
    root = Path(root)
    region = str(payload.get("region", "India"))[:100]
    problem_space = str(payload.get(
        "problem_space",
        "Find a profitable, underserved software product opportunity that a tiny team can validate and build with zero starting cash. Explore any industry."
    ))[:3000]

    emit("Venture Manager", "venture_cycle_started",
         "Starting autonomous opportunity discovery; budget policy is ₹0.")
    board = run_board_meeting(
        problem_space=problem_space,
        region=region,
        log_dir=str(root),
        event_callback=emit,
    )

    emit("CEO", "venture_plan_started",
         "Turning the board recommendation into one executable venture plan.")
    plan_prompt = f"""
You are the CEO of a bootstrapped software startup. Choose ONE product to pursue
from the board report below. Do not invent evidence. If the board report is weak,
choose the most testable candidate and label uncertainty. The starting cash budget
is exactly ₹0. Product category is unrestricted. Prefer a narrow B2B or prosumer
problem with reachable customers and a small MVP.

Return ONLY one valid JSON object with these keys:
venture_name, product, target_customer, problem, value_proposition,
why_this_won, evidence_and_confidence, assumptions, revenue_model,
zero_budget_stack, mvp_scope, user_journey, architecture,
milestones, validation_experiments, go_to_market, success_metrics,
risks, first_week_tasks, explicit_non_goals.
Use arrays for lists and strings for prose. Make milestones concrete and ordered.
Include a 30-day plan. Pricing and revenue are hypotheses, not facts.
Do not claim customer validation, revenue, code, or launch has happened.

BOARD REPORT:
CEO DECISION:
{board.get("ceo_decision", "")}

AUDITOR REVIEW:
{board.get("independent_audit", "")}

SPECIALIST SUMMARIES:
{json.dumps(board.get("specialist_analyses", {}), ensure_ascii=False)[:12000]}
"""
    raw_plan = chat(
        "You are a decisive but evidence-conscious startup CEO. Return valid JSON only.",
        plan_prompt,
        temperature=0.2,
        max_tokens=2200,
    )
    plan = normalise_plan(extract_json(raw_plan))

    emit("Auditor", "venture_plan_audit_started",
         "Independently checking the selected product, zero-budget feasibility and risky assumptions.")
    audit = chat(
        "You are an independent startup auditor. Be skeptical. Start with exactly PASS, CONDITIONAL, or REJECT. "
        "Check whether the plan follows ₹0 starting budget, has a narrow MVP, distinguishes evidence from assumptions, "
        "and avoids unapproved external actions. REJECT only if fundamentally incoherent or unsafe. "
        "For CONDITIONAL, state the conditions that must be tested.",
        "BOARD EVIDENCE:\n" + board.get("independent_audit", "") +
        "\n\nPROPOSED VENTURE PLAN:\n" + json.dumps(plan, ensure_ascii=False),
        temperature=0.1,
        max_tokens=900,
    )
    plan["auditor_review"] = audit
    blocked = _auditor_blocks_build(audit)

    venture_dir = root / "ventures"
    venture_dir.mkdir(parents=True, exist_ok=True)
    plan_path = venture_dir / "current_venture.json"
    plan_path.write_text(json.dumps({
        "board_report": board.get("log_file", ""),
        "plan": plan,
        "auditor_review": audit,
        "engineering_status": "blocked_by_auditor" if blocked else "pending",
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    engineering_result = None
    if blocked:
        emit("Auditor", "engineering_blocked",
             "Auditor rejected the venture plan; no engineering draft was generated.")
    else:
        emit("CTO", "mvp_draft_started",
             "Converting the selected venture into a reviewable MVP implementation.")
        engineering_request = (
            f"Build the smallest demonstrable MVP for {plan['venture_name']}: {plan['product']}\n"
            f"Target customer: {plan['target_customer']}\nProblem: {plan['problem']}\n"
            f"Value proposition: {plan['value_proposition']}\n"
            f"MVP scope: {json.dumps(plan.get('mvp_scope', []), ensure_ascii=False)}\n"
            f"User journey: {json.dumps(plan.get('user_journey', []), ensure_ascii=False)}\n"
            f"Architecture: {json.dumps(plan.get('architecture', {}), ensure_ascii=False)}\n"
            "Use only free/open-source dependencies and no paid services. Produce a coherent, "
            "reviewable vertical slice with tests and README. Save paths under generated_artifacts/. "
            "Do not execute, deploy, contact customers, or claim tests were run."
        )
        engineering_result = build_spec_task(
            {"request": engineering_request, "context": "Autonomous venture cycle; zero cash budget."},
            root,
            emit,
        )
        plan_path.write_text(json.dumps({
            "board_report": board.get("log_file", ""),
            "plan": plan,
            "auditor_review": audit,
            "engineering_status": "draft_generated",
            "engineering_result": engineering_result,
        }, indent=2, ensure_ascii=False), encoding="utf-8")

    emit("Venture Manager", "venture_cycle_completed",
         "Venture plan saved; " + ("engineering blocked by Auditor." if blocked else "engineering draft prepared for founder review."))
    return {
        "venture_plan_path": str(plan_path),
        "venture_name": plan["venture_name"],
        "auditor_blocked": blocked,
        "engineering_result": engineering_result,
        "board_report": board.get("log_file", ""),
    }
