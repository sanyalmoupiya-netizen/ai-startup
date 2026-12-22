# AI Startup HQ

A zero-budget, Colab-first multi-agent startup operating system.

## First milestone
Six role-based agents (CEO, CSO, CTO, CMO, CFO and Auditor) collaborate on a business opportunity using one local Ollama model. The workflow is evidence-aware: the Auditor checks claims and flags assumptions.

## Architecture
- `startup_hq/agents.py`: six specialised agent roles
- `startup_hq/model.py`: Ollama model adapter
- `startup_hq/orchestration.py`: board meeting, CEO synthesis and independent audit
- `runs/`: JSON decision logs (kept out of Git by default)
- `notebooks/AI_Startup_HQ_Colab.ipynb`: Colab launcher
- `tests/`: initial role-definition test

## Google Colab
1. Open `notebooks/AI_Startup_HQ_Colab.ipynb` in Colab.
2. Select Runtime → Change runtime type → T4 GPU if available.
3. Run cells from top to bottom.
4. The notebook installs Ollama, downloads `qwen2.5:3b`, installs this project and runs a sample board meeting.

The model download may take time and consume the Colab disk/RAM. If the free runtime cannot fit it, try `qwen2.5:1.5b`.

## Local development (Windows PowerShell)
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
ollama pull qwen2.5:3b
python -m startup_hq
```
Install Ollama separately from https://ollama.com/download/windows.

## Safety boundaries
Agents can research, draft, debate and propose code changes. This starter does not perform real-world outreach, spend money, merge pull requests or deploy production systems. Keep human approval for external communications, spending, merges and production deployments.

## Honest status
- Model-generated research is not verified live market research.
- An Auditor pass is not proof that a claim is true.
- No customer validation or revenue is claimed.
- Colab sessions are temporary; download your `runs/` folder before disconnecting.
