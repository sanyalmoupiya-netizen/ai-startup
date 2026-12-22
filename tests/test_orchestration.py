from startup_hq import orchestration


def test_peer_review_prompts_use_real_line_breaks(monkeypatch, tmp_path):
    prompts = {}

    class FakeAgent:
        def __init__(self, name):
            self.name = name

        def respond(self, prompt):
            prompts.setdefault(self.name, []).append(prompt)
            return f"{self.name} assessment"

    class FakeRegistry:
        def __init__(self, team):
            self.agents = {
                name: FakeAgent(name)
                for name in ("CEO", "Auditor", "CSO", "CTO", "CMO", "CFO")
            }
            self.spawn_log = []

        def propose_and_spawn(self, context, max_new=2):
            return []

    class FakeWorkspace:
        def __init__(self, root):
            self.root = root

        def save(self, record):
            return str(tmp_path / "board-report.json")

    monkeypatch.setattr(orchestration, "market_search", lambda *a, **k: [
        {"title": "Evidence", "url": "https://example.org", "snippet": "Example"}
    ])
    monkeypatch.setattr(orchestration, "AgentRegistry", FakeRegistry)
    monkeypatch.setattr(orchestration, "Workspace", FakeWorkspace)

    result = orchestration.run_board_meeting(log_dir=str(tmp_path))

    peer_prompt = prompts["CSO"][1]
    assert "Colleagues' first-pass reports:\n## CSO\n" in peer_prompt
    assert "\\n" not in peer_prompt
    assert "## Cross-functional coordination round\n" in prompts["CEO"][0]
    assert result["status"] == "RESEARCH_HYPOTHESES_ONLY"
