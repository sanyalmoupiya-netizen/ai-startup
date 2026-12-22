"""Research-led multi-agent venture discovery and decision workflow."""
from datetime import datetime, timezone
from .agents import TEAM
from .registry import AgentRegistry
from .research import market_search
from .workspace import Workspace

SCORING = (
    "Score each dimension from 0 to 100 and justify it with evidence quality: "
    "customer demand (25%), willingness to pay and profitability potential (20%), "
    "ease and cost of customer acquisition (15%), competitive gap/differentiation "
    "opportunity (15%), reachable market scope (10%), technical feasibility (10%), "
    "and speed to a testable MVP (5%). Calculate the weighted total using these weights. "
    "A higher competitive-gap score means a clearer underserved position, not simply "
    "fewer competitors. State confidence separately and list missing evidence. "
    "Never fabricate market sizes, margins, CAC, customer counts or willingness to pay."
)

def run_board_meeting(problem_space: str = "Find an underserved, profitable software business we can launch with near-zero cash",
                      region: str = "India", log_dir: str = "runs", event_callback=None) -> dict:
    def emit(agent, phase, detail):
        if event_callback:
            event_callback(agent, phase, detail)

    emit("Research", "research_started", f"Searching market evidence in {region}")
    evidence = market_search(problem_space, region=region, max_results=4)
    emit("Research", "research_completed", f"Collected {len(evidence)} evidence leads")
    evidence_text = "\n".join(
        f"- {e['title']} | {e['url']} | {e['snippet']}" for e in evidence if e["url"]
    ) or "No usable search results were returned. Mark market evidence as insufficient."

    registry = AgentRegistry(TEAM)
    context = f"Problem space: {problem_space}\nRegion: {region}\nSearch evidence:\n{evidence_text}"
    emit("CEO", "team_design_started", "Evaluating specialist roles")
    spawned = registry.propose_and_spawn(context, max_new=2)
    emit("CEO", "team_ready", f"Team size {len(registry.agents)}; added: {spawned}")

    specialist_names = ["CSO", "CTO", "CMO", "CFO"] + spawned
    contributions = {}
    for name in specialist_names:
        emit(name, "analysis_started", "Preparing opportunity assessment")
        contributions[name] = registry.agents[name].respond(
            context + "\n\n" + SCORING +
            "\n\nPropose one product/business candidate, identify evidence and gaps, "
            "and state the cheapest customer validation experiment."
        )
        emit(name, "analysis_completed", "First-pass assessment completed")

    first_packet = "\\n\\n".join(f"## {n}\\n{v}" for n, v in contributions.items())
    peer_reviews = {}
    for name in specialist_names:
        emit(name, "peer_review_started", "Reviewing colleagues' proposals")
        peer_reviews[name] = registry.agents[name].respond(
            context + "\\n\\nColleagues' first-pass reports:\\n" + first_packet +
            "\\n\\nCoordinate with the team: identify one disagreement, one dependency "
            "on another function, and one revision to your recommendation. Do not repeat "
            "the entire first report."
        )
        emit(name, "peer_review_completed", "Cross-functional review completed")
    packet = first_packet + "\\n\\n## Cross-functional coordination round\\n" + (
        "\\n\\n".join(f"### {n} response\\n{v}" for n, v in peer_reviews.items())
    )
    emit("CEO", "decision_started", "Synthesizing candidate ranking and experiment")
    ceo = registry.agents["CEO"].respond(
        context + "\n\n" + SCORING + "\n\nTeam analyses:\n" + packet +
        "\n\nSelect and rank up to three business/product candidates. Explain the "
        "trade-offs, choose one first experiment, and list assumptions that could kill it."
    )
    emit("CEO", "decision_completed", "CEO recommendation drafted")
    emit("Auditor", "audit_started", "Checking evidence and unsupported claims")
    audit = registry.agents["Auditor"].respond(
        context + "\n\nTeam analyses:\n" + packet + "\n\nCEO decision:\n" + ceo +
        "\n\nCheck source quality, recency, unsupported claims, missing competitor/customer "
        "evidence and scoring bias. Return PASS, CONDITIONAL or REJECT. Do not treat search "
        "snippets as proof of demand or profitability."
    )
    emit("Auditor", "audit_completed", "Independent review completed")
    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "problem_space": problem_space,
        "region": region,
        "evidence": evidence,
        "team": list(registry.agents),
        "spawned_agents": spawned,
        "spawned_agent_specs": registry.spawn_log,
        "specialist_analyses": contributions,
        "peer_reviews": peer_reviews,
        "ceo_decision": ceo,
        "independent_audit": audit,
        "status": "RESEARCH_HYPOTHESES_ONLY",
        "limitations": [
            "Public search snippets are leads, not verified primary research.",
            "No customer interviews, payments or product-market fit are implied.",
            "Agent scores are model judgments, not measured probabilities."
        ]
    }
    record["log_file"] = Workspace(log_dir).save(record)
    emit("Worker", "report_saved", record["log_file"])
    return record
