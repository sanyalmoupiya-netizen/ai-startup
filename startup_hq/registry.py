"""Dynamic agent registry with bounded, auditable agent creation."""
from dataclasses import dataclass, asdict
from .model import chat

@dataclass
class AgentSpec:
    name: str
    role: str
    mission: str
    guardrails: str = "Separate evidence from assumptions. Do not invent facts or completed work."

class AgentRegistry:
    def __init__(self, initial_agents):
        self.agents = {a.name: a for a in initial_agents}
        self.spawn_log = []

    def spawn(self, spec: AgentSpec):
        if len(self.agents) >= 12:
            raise ValueError("Agent limit reached (12).")
        if spec.name in self.agents:
            raise ValueError(f"Agent already exists: {spec.name}")
        if not all([spec.name.strip(), spec.role.strip(), spec.mission.strip()]):
            raise ValueError("Agent name, role and mission are required.")
        from .agents import Agent
        agent = Agent(spec.name, spec.role, spec.mission, spec.guardrails)
        self.agents[spec.name] = agent
        self.spawn_log.append(asdict(spec))
        return agent

    def propose_and_spawn(self, context: str, max_new: int = 2):
        prompt = (
            "Suggest up to two genuinely useful specialist agents missing from this team. "
            "Return ONLY a JSON array. Each item must have name, role, mission, guardrails. "
            "Do not repeat existing roles. Context:\n" + context +
            "\nExisting agents: " + ", ".join(self.agents)
        )
        import json
        raw = chat("You design a lean startup team. Output valid JSON only.", prompt, 0.2)
        start, end = raw.find("["), raw.rfind("]")
        if start < 0 or end < start:
            return []
        try:
            specs = json.loads(raw[start:end+1])
        except json.JSONDecodeError:
            return []
        created = []
        for item in specs[:max_new]:
            try:
                created.append(self.spawn(AgentSpec(**item)).name)
            except (TypeError, ValueError):
                continue
        return created
