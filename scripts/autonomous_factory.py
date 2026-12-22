"""Scheduled autonomous product factory.

Uses a reachable Ollama-compatible endpoint to research, choose and generate a
small static web product. Generated code is validated on an isolated GitHub
runner before it is published or deployed.
"""
from __future__ import annotations

import argparse
import html.parser
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ALLOWED_FILES = {"index.html", "styles.css", "app.js", "README.md"}
MAX_FILE_CHARS = 40000
SECRET_RE = re.compile(
    r"(?i)(?:api[_-]?key|secret|password|access[_-]?token)\s*[:=]\s*['\"][^'\"]{8,}['\"]"
)
PRIVATE_KEY_RE = re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")


def extract_json(raw: str) -> dict:
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Model did not return a JSON object")
    value = json.loads(raw[start:end + 1])
    if not isinstance(value, dict):
        raise ValueError("Model response must be a JSON object")
    return value


def validate_generated_file(name: str, content: str) -> None:
    if name not in ALLOWED_FILES:
        raise ValueError(f"Generated path is not allowed: {name}")
    if not isinstance(content, str) or not content.strip():
        raise ValueError(f"Empty generated file: {name}")
    if len(content) > MAX_FILE_CHARS or "\x00" in content:
        raise ValueError(f"Generated file is too large or binary: {name}")
    if SECRET_RE.search(content) or PRIVATE_KEY_RE.search(content):
        raise ValueError(f"Possible hard-coded credential in {name}")


class _HTMLContract(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = False
        self.script = False
        self.stylesheet = False
        self.body = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self.title = True
        if tag == "body":
            self.body = True
        if tag == "script" and attrs.get("src") == "app.js":
            self.script = True
        if tag == "link" and attrs.get("href") == "styles.css":
            self.stylesheet = True


def validate_bundle(output: Path) -> dict:
    missing = sorted(ALLOWED_FILES - {p.name for p in output.iterdir() if p.is_file()})
    if missing:
        raise ValueError("Missing required product files: " + ", ".join(missing))
    contents = {name: (output / name).read_text(encoding="utf-8") for name in ALLOWED_FILES}
    for name, content in contents.items():
        validate_generated_file(name, content)
    parser = _HTMLContract()
    parser.feed(contents["index.html"])
    if not (parser.title and parser.body and parser.script and parser.stylesheet):
        raise ValueError("index.html must include title, body, styles.css and app.js")
    if "addEventListener" not in contents["app.js"]:
        raise ValueError("app.js does not appear to implement an interactive workflow")
    if len(contents["index.html"]) < 300 or len(contents["app.js"]) < 200:
        raise ValueError("Generated product is too skeletal to publish")
    return {"files": sorted(ALLOWED_FILES), "static_contract": "PASS"}


def _research_signals() -> list[dict]:
    """Collect a few public search snippets; failures reduce confidence, not safety."""
    try:
        from ddgs import DDGS
        rows = DDGS().text(
            "small business workflow problems manual repetitive tasks software 2026",
            max_results=6,
        )
        return [
            {"title": str(x.get("title", ""))[:240],
             "url": str(x.get("href", ""))[:1000],
             "snippet": str(x.get("body", ""))[:1200]}
            for x in rows
        ]
    except Exception as exc:
        return [{"research_note": "Search unavailable; opportunity will be a hypothesis.",
                 "error_type": type(exc).__name__}]


def _chat(messages: list[dict], max_tokens: int = 3000) -> str:
    """Use zero-setup GitHub Models in Actions, or an explicitly configured Ollama endpoint."""
    ollama_base = os.getenv("OLLAMA_BASE_URL", "").strip().rstrip("/")
    if ollama_base:
        parsed = urllib.parse.urlparse(ollama_base)
        if parsed.scheme != "https" or not parsed.netloc:
            raise RuntimeError("OLLAMA_BASE_URL must be HTTPS; never expose an unauthenticated local Ollama server.")
        model = os.getenv("OLLAMA_MODEL", "qwen2.5:3b").strip()
        payload = json.dumps({
            "model": model, "stream": False, "messages": messages,
            "options": {"temperature": 0.2, "num_predict": max_tokens},
        }).encode()
        endpoint = ollama_base + "/api/chat"
        api_key = os.getenv("OLLAMA_API_KEY", "").strip()
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = "Bearer " + api_key
    else:
        # GitHub Actions issues a short-lived token with models:read; no PAT or
        # third-party inference secret is needed for the default backend.
        token = os.getenv("GITHUB_TOKEN", "").strip()
        if not token:
            raise RuntimeError("Missing GITHUB_TOKEN. In Actions, grant models: read permission.")
        model = os.getenv("FACTORY_MODEL", "openai/gpt-4.1-mini").strip()
        payload = json.dumps({
            "model": model, "messages": messages, "max_tokens": max_tokens,
            "temperature": 0.2,
        }).encode()
        endpoint = "https://models.github.ai/inference/chat/completions"
        headers = {"Content-Type": "application/json", "Authorization": "Bearer " + token}
    request = urllib.request.Request(endpoint, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=240) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError("Could not reach the configured model inference endpoint.") from exc
    if ollama_base:
        return data["message"]["content"]
    return data["choices"][0]["message"]["content"]


def generate(output: Path) -> dict:
    signals = _research_signals()
    research = json.dumps(signals, ensure_ascii=False)[:7000]
    plan_raw = _chat([
        {"role": "system", "content": "You are an evidence-conscious bootstrapped product founder. Return ONLY JSON."},
        {"role": "user", "content": f"""Select one narrow, genuinely useful software problem for a static browser MVP.
Prefer a tool that solves a frequent task for an identifiable user and works fully offline in the browser.
Use the search signals as leads, not proof. Do not claim interviews, demand or revenue.
Signals: {research}
Return JSON: product_name, target_user, problem, solution, core_workflow, success_metric, assumptions, evidence_notes.
Avoid generic todo lists, calculators and clones. Choose a specific workflow tool with a useful differentiator."""},
    ], 1600)
    plan = extract_json(plan_raw)
    required = ["product_name", "target_user", "problem", "solution", "core_workflow"]
    if any(not str(plan.get(k, "")).strip() for k in required):
        raise ValueError("Product strategy response is missing required fields")

    generated = {}
    for filename, purpose in [
        ("index.html", "Accessible semantic HTML UI. Load styles.css and app.js. Include all core workflow UI."),
        ("styles.css", "Polished responsive visual design, accessible contrast, mobile layout."),
        ("app.js", "Complete interactive client-side product logic. Persist user data locally where appropriate. No remote calls."),
        ("README.md", "Explain product, target user, features, use, limitations and manual verification."),
    ]:
        raw = _chat([
            {"role": "system", "content": "You are a senior product engineer. Return ONLY JSON with one string key named content. No markdown fences."},
            {"role": "user", "content": f"""Build a coherent, usable, static browser MVP.
Product plan: {json.dumps(plan, ensure_ascii=False)}
File: {filename}
Purpose: {purpose}
Requirements:
- Implement the core workflow end-to-end in the browser, not just a landing page.
- Use only vanilla HTML/CSS/JavaScript, no external packages, remote APIs, CDN assets or tracking.
- Do not add login, payments, email sending, uploads or collection of personal data.
- Make the product useful on mobile and desktop; include empty, success and error states.
- Keep other files consistent; use relative asset references.
- Do not invent validation results or customer testimonials.
Return JSON: {{"content":"complete file text"}}"""},
        ], 4500)
        content = extract_json(raw).get("content")
        validate_generated_file(filename, content)
        generated[filename] = content

    output.mkdir(parents=True, exist_ok=True)
    for filename, content in generated.items():
        (output / filename).write_text(content, encoding="utf-8")
    contract = validate_bundle(output)
    report = {
        "product": plan,
        "research_signals": signals,
        "generated_files": contract["files"],
        "static_contract": contract["static_contract"],
        "runtime_tests": "PENDING",
        "deployment": "PENDING",
        "limitations": [
            "Search snippets are leads, not proof of demand.",
            "Static checks do not prove product-market fit or absence of all defects.",
            "The product stores data in the user's browser when implemented by the generated app.",
        ],
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("site"))
    parser.add_argument("--validate", action="store_true")
    args = parser.parse_args()
    if args.validate:
        print(json.dumps(validate_bundle(args.output), indent=2))
        return 0
    report = generate(args.output)
    Path("factory-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"AUTONOMOUS FACTORY FAILED: {exc}", file=sys.stderr)
        raise
