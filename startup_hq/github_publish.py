"""Publish founder-approved engineering drafts as a GitHub pull request (never merge)."""
from pathlib import Path
import ast, os, re, requests

API="https://api.github.com"

def publish_approved_code(payload, root, task_id, emit):
    from .runtime_store import RuntimeStore
    store=RuntimeStore(root)
    approval_id=payload.get("approval_id","")
    approvals={a["id"]:a for a in store.approvals()}
    approval=approvals.get(approval_id)
    if not approval or approval["category"] not in {"code_review", "product_code_review"} or approval["status"]!="approved":
        raise PermissionError("A matching code_review approval is required before publishing.")
    token=os.getenv("STARTUP_HQ_GITHUB_TOKEN","")
    repo=os.getenv("STARTUP_HQ_GITHUB_REPO","")
    repo = str(payload.get("repository") or repo).strip()
    if not token or not repo or "/" not in repo:
        raise RuntimeError("Set STARTUP_HQ_GITHUB_TOKEN and STARTUP_HQ_GITHUB_REPO in the Colab runtime.")
    headers={"Authorization":f"Bearer {token}","Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"}
    def api(method,path,**kwargs):
        response=requests.request(method,API+path,headers=headers,timeout=45,**kwargs)
        if response.status_code>=400:
            raise RuntimeError(f"GitHub API {response.status_code}: {response.text[:1200]}")
        return response.json() if response.text else {}
    owner,name=repo.split("/",1)
    base=api("GET",f"/repos/{owner}/{name}/git/ref/heads/main")
    base_sha=base["object"]["sha"]
    base_commit=api("GET",f"/repos/{owner}/{name}/git/commits/{base_sha}")
    base_tree=base_commit["tree"]["sha"]
    files=approval["payload"].get("files",[])
    if not files: raise ValueError("Approved draft contains no files.")
    root_path=Path(root).resolve()
    tree=[]
    for raw in files:
        path=Path(raw).resolve()
        if root_path not in path.parents or not path.is_file():
            raise ValueError("Draft file is outside the configured workspace or missing.")
        rel=path.relative_to(root_path/"engineering_drafts")
        repo_path=str(rel).replace("\\","/")
        if ".." in Path(repo_path).parts: raise ValueError("Unsafe draft path.")
        content=path.read_text(encoding="utf-8")
        if path.suffix==".py": ast.parse(content,filename=repo_path)
        blob=api("POST",f"/repos/{owner}/{name}/git/blobs",json={"content":content,"encoding":"utf-8"})
        tree.append({"path":repo_path,"mode":"100644","type":"blob","sha":blob["sha"]})
    branch="ai-startup-hq/"+re.sub(r"[^a-zA-Z0-9-]","-",task_id[:12])
    emit("Engineering","github_branch_started",f"Creating {branch}")
    new_tree=api("POST",f"/repos/{owner}/{name}/git/trees",json={"base_tree":base_tree,"tree":tree})
    commit=api("POST",f"/repos/{owner}/{name}/git/commits",json={
        "message":"AI Startup HQ: founder-approved engineering draft",
        "tree":new_tree["sha"],"parents":[base_sha]})
    api("POST",f"/repos/{owner}/{name}/git/refs",json={"ref":"refs/heads/"+branch,"sha":commit["sha"]})
    plan=approval["payload"].get("test_plan",approval["payload"].get("test_strategy",[]))
    qa_review=approval["payload"].get("qa_review",{})
    risks=approval["payload"].get("risks",qa_review.get("findings",[]))
    body=("## AI Startup HQ engineering draft\n\n"
          "This pull request was created from a founder-approved generated draft.\n\n"
          "### Test plan (not yet executed)\n"+"\n".join("- "+str(x) for x in plan)+
          "\n\n### QA review\n"+str(qa_review.get("verdict","Not supplied"))+"\n\n### Risks / findings\n"+"\n".join("- "+str(x) for x in risks)+
          "\n\nPython syntax was parsed where applicable. No runtime tests were executed. Please review before merging.")
    pr=api("POST",f"/repos/{owner}/{name}/pulls",json={
        "title":"AI Startup HQ: review generated engineering draft",
        "head":branch,"base":"main","body":body,"draft":True})
    emit("Engineering","github_pr_created",pr.get("html_url","Draft PR created; not merged"))
    return {"branch":branch,"pull_request":pr.get("html_url"),"merged":False,"files":[x["path"] for x in tree]}
