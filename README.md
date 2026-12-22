# AI Startup HQ

A Colab-first, research-led multi-agent venture discovery prototype.

## What it does
- Six initial agents: CEO, CSO, CTO, CMO, CFO and independent Auditor.
- Runs public-web searches for customer pain, competitors, pricing, market trends and acquisition channels.
- Lets the team propose up to two additional specialist agents per board meeting (bounded registry, maximum 12 agents).
- Produces specialist analyses, a CEO decision, an independent audit and a persistent JSON report.
- Provides a read-only Streamlit Founder Console to inspect saved decisions and source links.

## Colab
Open `notebooks/AI_Startup_HQ_Colab.ipynb`, choose a GPU runtime if available, and execute cells top to bottom. The notebook installs zstd before Ollama, downloads a local model, installs dependencies, mounts Google Drive for persistent reports, and runs a market-discovery board meeting.

## Local Windows
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
ollama pull qwen2.5:3b
python -m startup_hq
```
Install Ollama separately from https://ollama.com/download/windows.

## Founder Console
After a board meeting, run `streamlit run startup_hq/dashboard.py`. It reads JSON reports from `runs/`.

## Evidence and safety
Search results are public-web leads, not verified primary research. Model-generated scores are judgments, not measured probabilities. Customer interviews, payment willingness, revenue and product-market fit must be validated independently. Agent spawning is bounded; agents do not receive arbitrary tools or credentials. Keep human approval for customer outreach, spending, GitHub merges and production deployment.

## Zero-budget caveat
Ollama and the app are open-source/local. Public search availability depends on the search provider and network access; free access is not guaranteed. The DDGS integration may be rate-limited or blocked. Colab sessions are temporary, so reports are written to mounted Drive when available.
