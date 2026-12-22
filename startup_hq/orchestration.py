"""A simple sequential board-meeting workflow."""
from datetime import datetime, timezone
import json
from pathlib import Path
from .agents import TEAM

def run_board_meeting(opportunity: str, log_dir: str = "runs") -> dict:
    if not opportunity.strip():
        raise ValueError("opportunity must not be empty")

    brief = (
        "Evaluate this potential business opportunity:\n\n"
        f"{opportunity}\n\n"
        "The company has a zero operating budget. We need a realistic, low-cost "
        "validation path. Do not assume demand exists."
    )
    contributions = {}
    # Specialist agents independently analyse the same brief.
    for agent in TEAM[1:5]:
        contributions[agent.name] = agent.respond(brief)

    board_packet = "\n\n".join(
        f"## {name}\n{answer}" for name, answer in contributions.items()
    )
    ceo = TEAM[0].respond(
        brief + "\n\nSpecialist analyses:\n" + board_packet +
        "\n\nProduce a decision memo, unresolved disagreements, and 3 next actions."
    )
    audit = TEAM[5].respond(
        brief + "\n\nSpecialist analyses:\n" + board_packet +
        "\n\nCEO decision:\n" + ceo +
        "\n\nAudit for unsupported claims, missing evidence, feasibility gaps, "
        "and risky assumptions. Give a PASS, CONDITIONAL or REJECT verdict."
    )
    result = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "opportunity": opportunity,
        "specialist_analyses": contributions,
        "ceo_decision": ceo,
        "independent_audit": audit,
        "status": "MODEL_REVIEW_ONLY",
    }
    path = Path(log_dir)
    path.mkdir(parents=True, exist_ok=True)
    filename = path / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".json")
    filename.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    result["log_file"] = str(filename)
    return result
