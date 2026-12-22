from startup_hq.engineering_team import build_product_task

def test_debugger_agent_gets_one_bounded_repair_pass(tmp_path, monkeypatch):
    import startup_hq.engineering_team as team

    responses = iter([
        '{"summary":"tiny demo","architecture":"Python demo","file_plan":[{"path":"README.md","purpose":"Explain the demo"}],"test_strategy":["Review README"],"security_risks":[],"setup_steps":["Read README"]}',
        '{"content":"# Demo\\n\\nInitial version.\\n"}',
        '{"verdict":"NEEDS_WORK","findings":["README needs a run instruction"],"manual_checks":[]}',
        '{"revisions":[{"path":"README.md","content":"# Demo\\n\\nRun with python app.py.\\n"}]}',
        '{"verdict":"PASS","findings":[],"manual_checks":["Review the generated artifact"]}',
    ])
    monkeypatch.setattr(team, "chat", lambda *args, **kwargs: next(responses))
    result = build_product_task(
        {"product_name":"Demo","product_brief":"A tiny demo product","repository":"owner/demo"},
        tmp_path,
        lambda *args: None,
    )
    readme = (tmp_path / "engineering_drafts" / "generated_artifacts" / "README.md").read_text()
    assert "Run with python app.py." in readme
    assert result["qa_review"]["verdict"] == "PASS"
    assert result["qa_review"]["debugger_files_revised"] == 1
