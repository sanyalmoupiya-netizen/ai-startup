import pytest

from startup_hq.engineering_team import _safe_relative_path, _validate_content, build_product_task


def test_generated_paths_reject_traversal_and_absolute_paths():
    with pytest.raises(ValueError):
        _safe_relative_path("../outside.py")
    with pytest.raises(ValueError):
        _safe_relative_path("/tmp/outside.py")
    with pytest.raises(ValueError):
        _safe_relative_path("app.exe")
    assert str(_safe_relative_path("src/main.py")) == "src/main.py"


def test_generated_content_rejects_secrets_and_binary_data():
    with pytest.raises(ValueError):
        _validate_content(_safe_relative_path("settings.py"), 'API_KEY = "this-is-a-fake-secret-value"')
    with pytest.raises(ValueError):
        _validate_content(_safe_relative_path("data.txt"), "hello\x00world")


def test_build_product_writes_reviewable_files_and_never_executes_them(tmp_path, monkeypatch):
    import startup_hq.engineering_team as team

    responses = iter([
        '{"summary":"tiny demo","architecture":"Python demo","file_plan":[{"path":"README.md","purpose":"Explain the demo"}],"test_strategy":["Review README"],"security_risks":[],"setup_steps":["Read README"]}',
        '{"content":"# Demo\\n\\nReview-only generated artifact.\\n"}',
        '{"verdict":"PASS","findings":[],"manual_checks":["Review the generated artifact"]}',
    ])
    monkeypatch.setattr(team, "chat", lambda *args, **kwargs: next(responses))
    result = build_product_task(
        {"product_name":"Demo","product_brief":"A tiny demo product","repository":"owner/demo"},
        tmp_path,
        lambda *args: None,
    )
    assert result["tests_executed"] is False
    assert result["deployment_executed"] is False
    assert len(result["files"]) == 2
    assert any(path.endswith(".github/workflows/ci.yml") for path in result["files"])
    assert (tmp_path / "engineering_drafts" / "generated_artifacts" / "README.md").exists()
    assert result["approval_id"]
