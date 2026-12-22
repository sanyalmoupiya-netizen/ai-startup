# AI Startup HQ

A Colab-first, research-led multi-agent venture discovery prototype with a persistent task queue and remote Founder Console.

## Current capabilities
- Six initial agents: CEO, CSO, CTO, CMO, CFO and independent Auditor.
- Public-web market research for customer pain, competitors, pricing, market trends and acquisition channels.
- Up to two dynamically proposed specialist agents per board meeting; maximum team size 12.
- Specialist analyses, cross-functional peer reviews, CEO recommendation and independent audit.
- Drive-backed SQLite task queue and append-only agent activity event log.
- Password-gated Streamlit dashboard with auto-refreshing task status, activity feed and saved reports.
- Worker process can resume queued tasks after a Colab runtime restart, provided Google Drive data remains available.

## Colab setup
Open [AI Startup HQ Colab notebook](https://colab.research.google.com/github/sanyalmoupiya-netizen/ai-startup/blob/main/notebooks/AI_Startup_HQ_Colab.ipynb) and run cells from top to bottom. The notebook installs Ollama, pulls `qwen2.5:3b`, mounts Drive, queues a board meeting, starts the worker, launches the dashboard and creates a temporary Cloudflare quick tunnel.

Create a unique dashboard password of at least 12 characters when prompted. Open the generated temporary URL and enter that password. Keep the URL and password private. The dashboard is read-only.

## Worker commands
Run a single queued task:
```bash
python -m startup_hq.worker --data-dir runs --once
```
Run continuously:
```bash
python -m startup_hq.worker --data-dir runs
```

The worker currently supports only `board_meeting` research tasks. Queue a task from Python:
```python
from startup_hq.runtime_store import RuntimeStore
store = RuntimeStore("runs")
task_id = store.enqueue("board_meeting", {
    "problem_space": "Find an underserved software product opportunity",
    "region": "India"
})
print(task_id)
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
In another terminal, set a private token and launch the dashboard:
```powershell
$env:STARTUP_HQ_DASHBOARD_TOKEN = "use-a-long-random-private-token"
streamlit run startup_hq/dashboard.py
```

## Runtime and security boundaries
- Colab is not an always-on host. The worker, Streamlit app and Cloudflare quick tunnel stop when the runtime disconnects or is recycled. The SQLite queue and JSON reports are stored in mounted Drive and queued tasks can be resumed by starting the worker again.
- Cloudflare quick tunnel URLs are temporary and publicly reachable. The dashboard requires a password, but use a strong unique token and do not share the URL. Do not put secrets in the repository or notebook.
- The dashboard exposes operational events and agent outputs, not hidden chain-of-thought.
- The worker does not yet autonomously write product code, contact customers, send campaigns, spend money, merge pull requests or deploy production services. Those capabilities require additional tools, scoped credentials, sandboxing, and approval workflows.
- Public search snippets are evidence leads, not verified primary research. Model-generated scores are judgments, not measured probabilities. Validate demand with real customers before committing resources.
- Never grant agents unrestricted access to personal accounts, passwords, payment instruments or production credentials.

## Next engineering milestones
1. Add sandboxed coding tasks with branch-per-task GitHub workflow and automated tests.
2. Add a formal approval queue for external messages, merges, purchases and deployments.
3. Add CRM-style prospect records and consent-aware customer discovery; agents should draft outreach before sending.
4. Add deployment, monitoring, cost accounting and business KPI integrations.
