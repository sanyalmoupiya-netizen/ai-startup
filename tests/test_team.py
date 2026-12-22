from startup_hq.agents import TEAM

def test_team_has_six_distinct_roles():
    assert len(TEAM) == 6
    assert [a.name for a in TEAM] == ["CEO", "CSO", "CTO", "CMO", "CFO", "Auditor"]
