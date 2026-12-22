"""Specialist department workflows: code drafts, prospect research and outreach approval."""
from pathlib import Path
import json
from .model import chat
from .research import DDGS


def build_spec_task(payload, root, emit):
    emit("CTO", "coding_started", "Generating a bounded implementation draft")
    request = str(payload.get("request", "Build a minimal MVP feature"))[:5000]
    context = str(payload.get("context", ""))[:5000]
    prompt = (
        "Return ONLY valid JSON: {\"summary\":string,\"files\":[{\"path\":string,\"content\":string}],"
        "\"test_plan\":[string],\"risks\":[string]}. Generate a small, reviewable code draft. "
        "All paths must be relative and under generated_artifacts/. Do not include secrets, shell commands, "
        "credential handling, network exfiltration, destructive operations, or production deployment. "
        "Do not claim tests were run. If the request is unsafe or underspecified, return no files and explain."
        f"\nRequest: {request}\nProject context: {context}"
    )
    raw = chat(
        "You are a cautious senior software engineer. Produce code artifacts for human review only.",
        prompt, 0.2, max_tokens=1800,
    )
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Engineering agent did not return valid JSON")
    obj = json.loads(raw[start:end + 1])
    out = Path(root) / "engineering_drafts"
    out.mkdir(parents=True, exist_ok=True)
    saved = []
    for item in obj.get("files", [])[:12]:
        rel = Path(str(item.get("path", "")))
        if rel.is_absolute() or ".." in rel.parts or not str(rel).startswith("generated_artifacts/"):
            continue
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(item.get("content", "")), encoding="utf-8")
        saved.append(str(target))
    approval_id = None
    if saved:
        approval_id = RuntimeApproval.create(
            root, "code_review", "Review engineering draft",
            {"files": saved, "summary": obj.get("summary", ""),
             "test_plan": obj.get("test_plan", []), "risks": obj.get("risks", [])},
        )
    emit("CTO", "coding_draft_ready",
         f"Saved {len(saved)} files; tests not executed; approval {approval_id}")
    return {
        "summary": obj.get("summary", ""), "files": saved,
        "test_plan": obj.get("test_plan", []), "risks": obj.get("risks", []),
        "approval_id": approval_id,
    }


class RuntimeApproval:
    @staticmethod
    def create(root, category, title, payload):
        from .runtime_store import RuntimeStore
        return RuntimeStore(root).add_approval(category, title, payload)


def prospect_task(payload, root, emit):
    from .runtime_store import RuntimeStore
    store = RuntimeStore(root)
    niche = str(payload.get("niche", "small businesses with repetitive administrative workflows"))[:500]
    region = str(payload.get("region", "India"))[:100]
    queries = [f"{niche} companies {region}", f"{niche} software providers {region}"]
    found = []
    emit("Sales", "prospect_research_started", f"Searching public company websites for {niche}")
    with DDGS() as ddgs:
        for query in queries:
            try:
                for row in ddgs.text(query, max_results=8):
                    url = row.get("href") or row.get("url") or ""
                    if not url.startswith("http"):
                        continue
                    title = (row.get("title") or url)[:240]
                    snippet = (row.get("body") or row.get("snippet") or "")[:1000]
                    store.add_prospect(title, url, source=query, pain_hypothesis=snippet)
                    found.append({"company": title, "website": url, "snippet": snippet})
            except Exception as exc:
                emit("Sales", "search_warning", str(exc)[:400])
    emit("Sales", "prospect_research_completed", f"Saved {len(found)} public web results; no one was contacted")
    return {"niche": niche, "region": region, "results": found, "external_contacted": False}


def outreach_task(payload, root, emit):
    from .runtime_store import RuntimeStore
    store = RuntimeStore(root)
    company = str(payload.get("company", "Prospective customer"))[:200]
    website = str(payload.get("website", ""))[:500]
    product = str(payload.get("product", "A software product under validation"))[:1500]
    pain = str(payload.get("pain_hypothesis", "A possible workflow challenge"))[:1500]
    draft = chat(
        "You are a respectful B2B sales writer. Draft one concise, truthful, personalized first-contact email. "
        "Do not invent prior contact, customer facts, endorsements or product capabilities. Avoid pressure and tracking.",
        f"Company: {company}\nPublic website: {website}\nProduct: {product}\nPain hypothesis (unverified): {pain}\n"
        "Write subject and body. Label assumptions and ask a low-pressure discovery question.", 0.3,
    )
    aid = store.add_approval(
        "outreach", "Review outreach draft for " + company,
        {"company": company, "website": website, "draft": draft, "send_action": "NOT_CONNECTED"},
    )
    emit("Sales", "outreach_draft_ready", f"Draft prepared for {company}; approval {aid}; not sent")
    return {"company": company, "draft": draft, "approval_id": aid, "sent": False}
