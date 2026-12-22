import json

import pytest

from scripts.autonomous_factory import (
    ALLOWED_FILES,
    extract_json,
    validate_generated_file,
    validate_bundle,
)


def test_extract_json_ignores_surrounding_prose():
    assert extract_json('Here: {"ok": true} done') == {"ok": True}


def test_extract_json_rejects_non_object():
    with pytest.raises(ValueError):
        extract_json('["not", "an object"]')


def test_only_fixed_product_files_are_allowed():
    with pytest.raises(ValueError):
        validate_generated_file("../secrets.txt", "hello")


def test_rejects_likely_hardcoded_secret():
    with pytest.raises(ValueError):
        validate_generated_file("app.js", 'const api_key = "supersecretvalue123";')


def test_bundle_requires_interactive_product_contract(tmp_path):
    (tmp_path / "index.html").write_text(
        '<html><head><title>Tool</title><link rel="stylesheet" href="styles.css"></head>'
        '<body><main>Useful workflow</main><script src="app.js"></script></body></html>',
        encoding="utf-8",
    )
    (tmp_path / "styles.css").write_text("body { font-family: sans-serif; }", encoding="utf-8")
    (tmp_path / "app.js").write_text(
        "document.querySelector('main').addEventListener('click', () => {});", encoding="utf-8"
    )
    (tmp_path / "README.md").write_text("# Product\n", encoding="utf-8")
    assert validate_bundle(tmp_path)["static_contract"] == "PASS"


def test_bundle_rejects_missing_assets(tmp_path):
    (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
    with pytest.raises(ValueError):
        validate_bundle(tmp_path)
