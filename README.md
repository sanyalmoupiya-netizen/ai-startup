# AI Startup HQ

A Colab-first multi-agent startup operations prototype with a Drive-backed task queue, live remote Founder Console, engineering draft workflow, prospect research CRM, outreach approval inbox and manual business metrics.

## Departments and current workflows

- **CEO / research:** board meetings, public-web evidence collection, specialist analysis, peer review and independent audit.
- **Engineering:** queued coding requests generate bounded code drafts under the Drive-backed `engineering_drafts/` folder, with a test plan and risks. Drafts are not executed. After founder approval, an optional scoped GitHub token can publish them as a draft pull request; they are never merged or deployed automatically.
- **Sales / customer discovery:** public-web prospect research saves company/site results to a simple CRM. It does not scrape private contact details or contact prospects.
- **Outreach:** creates personalized draft messages and sends them to a human approval inbox. No email sending integration is enabled.
- **Finance / operations:** manual business metrics, task queue state, append-only activity events and approval records.
- **Founder Console:** password-gated Streamlit dashboard with live queue/activity refresh, task submission forms, CRM, engineering drafts, approval inbox, metrics and board reports.

## Colab
Open [AI Startup HQ Colab notebook](https://colab.research.google.com/github/sanyalmoupiya-netizen/ai-startup/blob/main/notebooks/AI_Startup_HQ_Colab.ipynb) and run cells from top to bottom. It installs Ollama, pulls `qwen2.5:3b`, mounts Drive, starts the worker and launches a temporary password-protected remote dashboard through a Cloudflare quick tunnel.

The dashboard asks for a unique password (at least 12 characters). Keep the URL and password private. Colab runtimes are temporary; this is not a 24/7 service. The SQLite task queue, CRM, approvals and JSON reports are persisted in mounted Drive. Restarting the worker can resume queued work.

## Queue task examples
```python
from startup_hq.runtime_store import RuntimeStore
store = RuntimeStore("runs")

store.enqueue("board_meeting", {
    "problem_space": "Find an underserved software product opportunity",
    "region": "India"
})
store.enqueue("build_spec", {
    "request": "Create a minimal responsive landing page with a lead capture form",
    "context": "Small SaaS MVP; no external dependencies"
})
store.enqueue("prospect_research", {
    "niche": "independent clinics",
    "region": "India"
})
store.enqueue("draft_outreach", {
    "company": "Example Clinic",
    "website": "https://example.org",
    "product": "A scheduling workflow prototype",
    "pain_hypothesis": "Appointment coordination may be time-consuming"
})
```

## Local Windows
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
ollama pull qwen2.5:3b
$env:STARTUP_HQ_DATA_DIR = "runs"
python -m startup_hq.worker
```
In another terminal:
```powershell
$env:STARTUP_HQ_DASHBOARD_TOKEN = "use-a-long-random-private-token"
streamlit run startup_hq/dashboard.py
```

## Safety and limitations
- Generated code is written as a draft for human review and is not executed by the worker. A founder-approved draft can optionally be published as a GitHub draft PR using a fine-grained token scoped to this repository with Contents and Pull Requests read/write. PRs are never merged or deployed automatically.
- Prospect research uses public search results and creates hypotheses, not verified customer leads. It does not obtain private contact details.
- Outreach drafts are not sent. Approval records only record a human decision; they do not trigger an external action.
- No payments, purchases, bulk campaigns, production changes or customer communications are executed.
- Dashboard approval is not an execution authorization for connected services; no such external action integration is currently installed.
- Agents must not receive unrestricted account credentials. Keep tokens out of source code and model prompts.
- The Cloudflare quick tunnel is temporary and publicly reachable. The dashboard password is a basic access gate, not enterprise identity management.
- Colab may disconnect or recycle the runtime. The queue persists in Drive, but the worker and dashboard must be restarted.
- Search snippets are leads, not verified primary research. Model scores are judgments, not measured probabilities. Validate demand with customer interviews and real willingness-to-pay evidence.

## Next hardening steps
Before unattended operation, add isolated code execution (container sandbox), scoped GitHub App credentials and stronger PR validation, a real CRM/email provider with explicit per-message approval, durable cloud worker hosting, authentication beyond a shared password, backups, rate limits, monitoring and spend caps.


## Autonomous Product Factory

A scheduled GitHub Actions workflow can independently research a product opportunity, select a narrow MVP, generate a static browser application, validate it on an isolated runner, open a GitHub PR and deploy the validated artifact to GitHub Pages.

- Workflow: `.github/workflows/autonomous-product-factory.yml`
- Implementation: `scripts/autonomous_factory.py`
- Setup and limitations: [docs/AUTONOMOUS_PRODUCT_FACTORY.md](docs/AUTONOMOUS_PRODUCT_FACTORY.md)
- Cadence: weekly, with manual dispatch available.
- One product per run; generated products use vanilla HTML, CSS and JavaScript.

**Default setup uses GitHub Models** through the short-lived Actions token with `models: read`; no personal token or model API secret is needed. Optionally set `FACTORY_MODEL`. GitHub Models has free-use limits. To use Qwen instead, configure a reachable HTTPS Ollama endpoint in `OLLAMA_BASE_URL` (and optional `OLLAMA_API_KEY` / `OLLAMA_MODEL`); the temporary Colab-local server is not reachable from GitHub-hosted runners. Enable GitHub Pages with **GitHub Actions** as its deployment source.

After configuration, the workflow can run without a per-product brief. It creates a PR trail and deploys the validated static artifact automatically. It does not auto-merge generated PRs, send customer outreach, spend money, or claim that search snippets prove customer demand. A successful smoke test is not proof of production readiness or product-market fit.
