from startup_hq.agents import TEAM
from startup_hq.registry import AgentRegistry, AgentSpec

def test_registry_can_spawn_a_specialist():
    registry = AgentRegistry(TEAM)
    agent = registry.spawn(AgentSpec(
        name="LegalOps",
        role="Legal Operations Specialist",
        mission="Identify regulatory and legal risks for the proposed product."
    ))
    assert agent.name == "LegalOps"
    assert "LegalOps" in registry.agents
