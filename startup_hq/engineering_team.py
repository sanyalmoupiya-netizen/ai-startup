"""Multi-agent product engineering pipeline.

Generated files are written to a review workspace. They are never executed by the
Colab worker. GitHub Actions provides the isolated CI runner after a founder-approved
draft PR is published. Deployment is a separate manual GitHub Actions workflow.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .model import chat
from .runtime_store import RuntimeStore

MAX_FILES = 18
MAX_FILE_CHARS = 18000
ALLOWED_SUFFIXES = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".html", ".css", ".json", ".md",
    ".yml", ".yaml", ".toml", ".txt", ".sql", ".gitignore", ".sh"
}
SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{8,}['\"]"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]


def _json_object(raw: str) -> dict:
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Engineering agent did not return a JSON object")
    obj = json.loads(raw[start:end + 1])
    if not isinstance(obj, dict):
        raise ValueError("Engineering agent output must be an object")
    return obj


def _safe_relative_path(raw: str) -> Path:
    path = Path(str(raw).replace("\\", "/"))
    if path.is_absolute() or not path.parts or ".." in path.parts:
        raise ValueError("Unsafe generated path")
    if path.suffix.lower() not in ALLOWED_SUFFIXES and path.name not in {".gitignore", "Dockerfile"}:
        raise ValueError(f"Unsupported generated file type: {path}")
    if path.parts[0] in {".git", ".github"} and path.name in {".env", "credentials.json"}:
        raise ValueError("Credential files are not allowed")
    return path


def _validate_content(path: Path, content: str) -> None:
    if len(content) > MAX_FILE_CHARS:
        raise ValueError(f"Generated file is too large: {path}")
    if "\x00" in content:
        raise ValueError(f"Binary content is not allowed: {path}")
    for pattern in SECRET_PATTERNS:
        if pattern.search(content):
            raise ValueError(f"Possible hard-coded secret detected in {path}")


def build_product_task(payload: dict, root: str | Path, emit) -> dict:
    """Plan, implement and review a small product, then request founder review."""
    root = Path(root)
    name = str(payload.get("product_name", "Untitled product")).strip()[:120]
    brief = str(payload.get("product_brief", "")).strip()[:7000]
    target_repo = str(payload.get("repository", "")).strip()[:200]
    stack = str(payload.get("stack", "Choose the simplest free stack appropriate to the product; prefer Python FastAPI, SQLite and a lightweight web frontend when suitable."))[:1500]
    if not brief:
        raise ValueError("A product brief is required")

    emit("Engineering Manager", "engineering_plan_started", f"Planning implementation for {name}")
    architecture = chat(
        "You are a principal software architect. Return ONLY valid JSON. Be realistic for a small student-built MVP and Qwen 2.5 3B.",
        f"""Design an implementable MVP for this product.
Product: {name}
Brief: {brief}
Preferred stack: {stack}
Return JSON with keys: summary (string), architecture (string), file_plan (array of objects with path and purpose),
test_strategy (array of strings), security_risks (array of strings), setup_steps (array of strings).
Limit file_plan to at most {MAX_FILES} essential text files. Include README, dependency manifest,
automated tests and a GitHub Actions test workflow. Include actual UI and backend where appropriate.
Do not add secrets, paid services, fake integrations or unsupported claims.""",
        0.15, max_tokens=1800,
    )
    plan = _json_object(architecture)
    file_plan = plan.get("file_plan", [])
    if not isinstance(file_plan, list) or not file_plan:
        raise ValueError("Architect returned no usable file plan")
    file_plan = file_plan[:MAX_FILES]
    for item in file_plan:
        if not isinstance(item, dict) or not item.get("path") or not item.get("purpose"):
            raise ValueError("Architect returned an invalid file plan")
        _safe_relative_path(item["path"])

    emit("Architect", "architecture_ready", f"Approved internally for generation: {len(file_plan)} planned files")
    generated = []
    workspace = root / "engineering_drafts" / "generated_artifacts"
    workspace.mkdir(parents=True, exist_ok=True)

    for index, item in enumerate(file_plan, start=1):
        rel = _safe_relative_path(item["path"])
        emit("Implementation Agent", "file_generation_started", f"{index}/{len(file_plan)} {rel}")
        raw = chat(
            "You are a senior full-stack engineer. Return ONLY valid JSON with one key named content. "
            "The value must be the complete source text of exactly the requested file. No markdown fences.",
            f"""Product: {name}
Product brief: {brief}
Architecture: {plan.get('architecture', '')}
File path: {rel}
File purpose: {item['purpose']}
Other planned files: {json.dumps(file_plan, ensure_ascii=False)[:5000]}
Write a complete, coherent implementation of this file. Use relative local configuration.
Do not include real credentials, API keys, paid services, destructive commands or hidden network calls.
For configuration, use environment variable names and provide safe local defaults.
Do not claim tests were run.""",
            0.15, max_tokens=2600,
        )
        obj = _json_object(raw)
        source = obj.get("content")
        if not isinstance(source, str) or not source.strip():
            raise ValueError(f"Implementation agent returned empty content for {rel}")
        _validate_content(rel, source)
        target = workspace / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source, encoding="utf-8")
        generated.append(str(target))
        emit("Implementation Agent", "file_generation_completed", str(rel))

    # Deterministic CI entry point: tests run on GitHub-hosted runners, never in Colab.
    ci_path = workspace / ".github" / "workflows" / "ci.yml"
    ci_path.parent.mkdir(parents=True, exist_ok=True)
    ci_path.write_text("""name: Product CI
on:
  push:
    branches: ["**"]
  pull_request:
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Install Python dependencies
        run: |
          python -m pip install --upgrade pip
          if [ -f requirements.txt ]; then python -m pip install -r requirements.txt; fi
          python -m pip install pytest
      - name: Run Python tests when present
        run: |
          if [ -d tests ]; then pytest -q; else echo "No Python tests directory supplied"; fi
      - name: Set up Node when a package manifest exists
        if: hashFiles('package.json') != ''
        uses: actions/setup-node@v4
        with:
          node-version: "20"
          cache: npm
      - name: Install and test Node project when lockfile exists
        if: hashFiles('package-lock.json') != ''
        run: |
          npm ci
          npm test --if-present
""", encoding="utf-8")
    generated.append(str(ci_path))
    emit("QA Agent", "ci_workflow_added", "Added deterministic GitHub Actions CI; it has not run yet")

    def collect_file_summaries():
        summaries = []
        for path in generated:
            current = Path(path)
            summaries.append({
                "path": str(current.relative_to(workspace)),
                "content": current.read_text(encoding="utf-8")[:5000],
            })
        return summaries

    emit("QA Agent", "review_started", "Reviewing generated source and proposed tests; code has not been executed")
    qa_prompt = f"""Review this generated MVP source. Identify concrete defects, missing tests and security risks.
Product brief: {brief}
Files: {{files_json}}
Return JSON keys: verdict (PASS or NEEDS_WORK), findings (array), manual_checks (array).
Do not claim you executed the application or tests. If the implementation has major flaws, say NEEDS_WORK."""
    qa = chat(
        "You are a skeptical QA lead and application security reviewer. Return ONLY valid JSON.",
        qa_prompt.replace("{files_json}", json.dumps(collect_file_summaries(), ensure_ascii=False)[:16000]),
        0.1, max_tokens=1200,
    )
    qa_review = _json_object(qa)

    # One bounded debugger pass: only revise files already generated by this task.
    if str(qa_review.get("verdict", "")).upper() == "NEEDS_WORK":
        emit("Debugger Agent", "repair_started", "Attempting one bounded repair pass from QA findings")
        repair = chat(
            "You are a senior debugging engineer. Return ONLY valid JSON with a revisions array. "
            "Each revision must contain path and complete replacement content. Do not add files.",
            f"""Repair the concrete QA findings in this MVP.
Product brief: {brief}
QA findings: {json.dumps(qa_review.get('findings', []), ensure_ascii=False)[:6000]}
Current files: {json.dumps(collect_file_summaries(), ensure_ascii=False)[:14000]}
Return at most four revisions. Each path must exactly match one current file path.
Do not add credentials, paid services, destructive commands or hidden network calls.""",
            0.1, max_tokens=4200,
        )
        repair_obj = _json_object(repair)
        known_paths = {str(Path(path).relative_to(workspace)): Path(path) for path in generated}
        repaired = 0
        for revision in repair_obj.get("revisions", [])[:4]:
            if not isinstance(revision, dict):
                continue
            rel = str(revision.get("path", ""))
            source = revision.get("content")
            target = known_paths.get(rel)
            if target is None or not isinstance(source, str) or not source.strip():
                continue
            _validate_content(Path(rel), source)
            target.write_text(source, encoding="utf-8")
            repaired += 1
        emit("Debugger Agent", "repair_completed", f"Updated {repaired} existing files; no code was executed")
        qa = chat(
            "You are a skeptical QA lead and application security reviewer. Return ONLY valid JSON.",
            qa_prompt.replace("{files_json}", json.dumps(collect_file_summaries(), ensure_ascii=False)[:16000]),
            0.1, max_tokens=1200,
        )
        qa_review = _json_object(qa)
        qa_review["debugger_files_revised"] = repaired
    manifest = {
        "product_name": name,
        "product_brief": brief,
        "target_repository": target_repo,
        "architecture": plan,
        "qa_review": qa_review,
        "files": generated,
        "execution_status": "NOT_EXECUTED",
        "ci_status": "PENDING_GITHUB_ACTIONS",
        "deployment_status": "NOT_DEPLOYED",
    }
    manifest_path = root / "engineering_drafts" / "product_build_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    approval_id = RuntimeStore(root).add_approval(
        "product_code_review", f"Review generated product: {name}",
        {"files": generated, "manifest": str(manifest_path), "repository": target_repo,
         "qa_review": qa_review, "test_strategy": plan.get("test_strategy", [])},
    )
    emit("QA Agent", "review_completed",
         f"QA verdict {qa_review.get('verdict', 'UNKNOWN')}; {len(generated)} files; awaiting founder review")
    return {
        "product_name": name, "files": generated, "manifest": str(manifest_path),
        "architecture": plan, "qa_review": qa_review, "approval_id": approval_id,
        "tests_executed": False, "deployment_executed": False,
    }
