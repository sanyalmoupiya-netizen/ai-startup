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
        """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Workflow Planner</title>
  <meta name="description" content="Organise a repeatable team workflow.">
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <main>
    <h1>Workflow Planner</h1>
    <p>Capture a task, assign a priority, and track its progress.</p>
    <form id="task-form">
      <label for="task-name">Task name</label>
      <input id="task-name" name="task-name" required>
      <button type="submit">Add task</button>
    </form>
    <ul id="task-list" aria-live="polite"></ul>
    <p id="status" role="status"></p>
  </main>
  <script src="app.js"></script>
</body>
</html>""",
        encoding="utf-8",
    )
    (tmp_path / "styles.css").write_text(
        "body { font-family: sans-serif; } main { max-width: 48rem; margin: 2rem auto; }",
        encoding="utf-8",
    )
    (tmp_path / "app.js").write_text(
        """const form = document.querySelector("#task-form");
const input = document.querySelector("#task-name");
const list = document.querySelector("#task-list");
const status = document.querySelector("#status");

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const name = input.value.trim();
  if (!name) {
    status.textContent = "Enter a task name first.";
    return;
  }
  const item = document.createElement("li");
  item.textContent = name;
  list.append(item);
  input.value = "";
  status.textContent = "Task added.";
  input.focus();
});""",
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(
        "# Workflow Planner\n\nA small browser tool for adding and tracking workflow tasks.\n",
        encoding="utf-8",
    )
    assert validate_bundle(tmp_path)["static_contract"] == "PASS"


def test_bundle_rejects_missing_assets(tmp_path):
    (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
    with pytest.raises(ValueError):
        validate_bundle(tmp_path)
