# AI Startup HQ

A Colab-first multi-agent startup operations prototype with a Drive-backed task queue, live remote Founder Console, autonomous venture planning, engineering drafts, prospect research CRM, outreach approval inbox and manual business metrics.

## Autonomous venture creation

The Founder Console sidebar includes **Start autonomous venture cycle**. One queued job:

1. Runs a multi-specialist board meeting using public-web evidence leads.
2. Has the CEO select one product opportunity from the board recommendation.
3. Produces a structured venture plan with target customer, problem, value proposition, zero-budget stack, MVP scope, architecture, customer validation experiments, go-to-market hypotheses, success metrics, risks, first-week tasks and a 30-day milestone plan.
4. Has the independent Auditor review the plan. An explicit REJECT blocks engineering; PASS or CONDITIONAL allows a draft to be prepared with caveats recorded.
5. Asks the CTO/engineering workflow to generate a reviewable MVP code draft and test plan.
6. Saves the current venture to ventures/current_venture.json and a task result under ventures/.

The selected venture appears in the **Venture plan** dashboard tab. The product choice is autonomous within the supplied search brief; it is not evidence of product-market fit.

## Departments and current workflows

- **CEO / research:** board meetings, public-web evidence collection, specialist analysis, peer review and independent audit.
- **Venture Manager:** autonomous opportunity-to-plan workflow, zero-cash constraints, audit gate and MVP engineering handoff.
- **Engineering:** queued coding requests generate bounded code drafts under the Drive-backed engineering_drafts/ folder, with a test plan and risks. Drafts are not executed. After founder approval, an optional scoped GitHub token can publish them as a draft pull request; they are never merged or deployed automatically.
- **Sales / customer discovery:** public-web prospect research saves company/site results to a simple CRM. It does not scrape private contact details or contact prospects.
- **Outreach:** creates personalized draft messages and sends them to a human approval inbox. No email sending integration is enabled.
- **Finance / operations:** manual business metrics, task queue state, append-only activity events and approval records.
- **Founder Console:** password-gated Streamlit dashboard with live queue/activity refresh, autonomous venture controls, venture plan, CRM, engineering drafts, approval inbox, metrics and board reports.

## Operating policy

- Decision-making mode: autonomous for internal research, product selection, planning and draft creation.
- Starting cash budget: ₹0. Prefer free and open-source tools; no purchase or paid API is authorized.
- Product category: unrestricted; select based on evidence and feasibility.
- Customer contact, purchases/spending, external publishing, production deployment and other irreversible external actions require founder approval.
- Revenue, demand, pricing, CAC and profitability remain hypotheses until validated with real customers and transactions.

## Colab

Open [AI Startup HQ Colab notebook](https://colab.research.google.com/github/sanyalmoupiya-netizen/ai-startup/blob/main/notebooks/AI_Startup_HQ_Colab.ipynb) and run cells from top to bottom. It installs Ollama, pulls qwen2.5:3b, mounts Drive, starts the worker and launches a temporary password-protected remote dashboard through a Cloudflare quick tunnel.

The dashboard asks for a unique password (at least 12 characters). Keep the URL and password private. Colab runtimes are temporary; this is not a 24/7 service. The SQLite task queue, CRM, approvals and JSON reports are persisted in mounted Drive. Restarting the worker can resume queued work.

## Queue task examples

```python
from startup_hq.runtime_store import RuntimeStore
store = RuntimeStore("runs")

store.enqueue("venture_cycle", {
    "problem_space": "Find a profitable, underserved software product opportunity. Explore any industry.",
    "region": "India",
    "budget": 0,
    "product_category": "any",
    "decision_mode": "autonomous"
})
```

Other supported tasks: board_meeting, build_spec, prospect_research, draft_outreach, and publish_code (approval-gated).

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


## Product portfolio, free pilots and feedback loop (new)

The **Products & pilots** Founder Console tab adds a first durable control plane for running small, founder-supervised product pilots:

- Register each product with its repository and preview URLs.
- Prepare a prospect-specific free-pilot invitation draft and hold it in a pending approval queue.
- Approve an invitation only for **manual sending by the founder**. The application does not send email, DMs or other messages.
- Record human-provided ratings and feedback, keeping the source label visible.
- Convert feedback into proposed, prioritised backlog items. Proposed work is not represented as implemented work.
- Record a release request with commit/PR URL, preview URL and QA/security notes.
- Approve a release only for a **manual deployment by the founder**. The application does not deploy it.

All records use the existing SQLite database in the configured data directory and therefore persist with the Drive-backed Colab runtime when the data directory is on Drive.

### What this does not yet do

This is a control-plane foundation, not an autonomous software factory. The current worker still creates bounded engineering drafts; it does not safely generate and execute a complete production application, run untrusted generated code in an isolated sandbox, repair arbitrary failures, provision Supabase/Cloudflare resources, or deploy a live product. The feedback form in this release is founder-entered; it is not yet a public customer portal. The invitation approval is permission for you to send the draft yourself, not a sent message. A release approval is not a deployment.

Before public pilots, add a separately hosted feedback intake endpoint with product-scoped abuse protection, authenticated customer access, privacy/retention controls and rate limits. Before automated code execution, add an ephemeral isolated sandbox with network disabled by default, resource limits, dependency allowlists, secret scanning and a test-only credential scope. Before deployment automation, add provider-specific free-tier quota checks and a human approval action tied to an exact immutable commit and deployment target.

### Recommended launch sequence

1. Register one narrowly scoped product in Products & pilots.
2. Build and review the MVP in a separate product repository; attach its GitHub PR and preview URL.
3. Test it yourself and document the test/security evidence.
4. Research a small set of relevant organisations using public business information; treat fit as a hypothesis.
5. Add one invitation draft at a time and approve it for manual sending only after reviewing the organisation and message.
6. Enter feedback only when it came from a real person; never label model-generated guesses as customer feedback.
7. Convert feedback into backlog items, implement and test changes in the product repository, then request a new release approval.


## Multi-agent product engineering pipeline

The **Full product engineering team** task adds a bounded, multi-stage engineering workflow:

1. **Engineering Manager** validates the brief and coordinates the build.
2. **Architect** proposes a small architecture, file plan, setup steps and test strategy.
3. **Implementation Agent** generates each planned source file into `runs/engineering_drafts/generated_artifacts/`.
4. **QA Agent** reviews the generated source for concrete defects, missing tests and security risks.
5. **Debugger Agent** gets one bounded repair pass if QA returns NEEDS_WORK, then QA reviews the revised files again. This is model-based review, not proof that the application works.
6. **Founder approval** is required before the generated files can be published.
7. **GitHub Actions** is the execution environment for CI after a draft PR is opened. The Colab worker does not execute generated code.
8. **Release Engineer** is supported by a manual Cloudflare Workers deployment workflow template in `templates/cloudflare-workers-deploy.yml`.

### Run it

In the Founder Console sidebar, open **Full product engineering team**, enter a product name, detailed product brief, preferred stack and target GitHub repository in `owner/name` format, then queue the build. The Ollama worker generates a bounded set of text files and stores a QA review. Review the files and approval record in the Engineering drafts and Approvals tabs.

After approving the `product_code_review` approval, use **Publish approved draft as GitHub pull request**. The worker uses `STARTUP_HQ_GITHUB_TOKEN` and the selected repository (or `STARTUP_HQ_GITHUB_REPO` fallback) to create a branch and draft PR. Use a fine-grained token limited to the intended product repository, with Contents and Pull Requests read/write. Never paste the token into the product brief or model prompt.

### Testing and deployment boundaries

- The generation worker does not run generated code. This avoids executing untrusted model output inside the Colab process or alongside Drive credentials.
- The generated product repository should include its own CI workflow. GitHub Actions runs tests on an ephemeral hosted runner after PR creation. The PR is not merged automatically.
- The current pipeline does not yet read failed CI logs and autonomously patch the PR. Debugger-agent repair iterations are a next implementation stage.
- The Cloudflare deployment template is manual-dispatch only and uses a GitHub Environment named `production`. Configure required reviewers for that environment, then add `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` as protected secrets in the product repository. The template assumes a valid Wrangler project with `wrangler.toml` or `wrangler.jsonc` and a working `npm ci` setup.
- No deployment is performed by the Colab worker. The workflow must be copied to the product repository and manually dispatched after CI and founder review.
- Cloudflare free-tier eligibility and quotas depend on the product's usage and current provider terms. Do not enable billing or upgrade a plan without explicit founder approval.

This is a real code-generation-to-GitHub-PR pipeline, but not yet a hands-off production engineering organisation. The generated source still needs human review, CI evidence, and deployment configuration.

## Autonomous Product Factory

A scheduled GitHub Actions workflow can independently research a product opportunity, select a narrow MVP, generate a static browser application, validate it on an isolated runner, open a GitHub PR and deploy the validated artifact to GitHub Pages.

- Workflow: `.github/workflows/autonomous-product-factory.yml`
- Implementation: `scripts/autonomous_factory.py`
- Setup and limitations: [docs/AUTONOMOUS_PRODUCT_FACTORY.md](docs/AUTONOMOUS_PRODUCT_FACTORY.md)
- Cadence: weekly, with manual dispatch available.
- One product per run; generated products use vanilla HTML, CSS and JavaScript.

**Default setup uses GitHub Models** through the short-lived Actions token with `models: read`; no personal token or model API secret is needed. Optionally set `FACTORY_MODEL`. GitHub Models has free-use limits. To use Qwen instead, configure a reachable HTTPS Ollama endpoint in `OLLAMA_BASE_URL` (and optional `OLLAMA_API_KEY` / `OLLAMA_MODEL`); the temporary Colab-local server is not reachable from GitHub-hosted runners. Enable GitHub Pages with **GitHub Actions** as its deployment source.

After configuration, the workflow can run without a per-product brief. It creates a PR trail and deploys the validated static artifact automatically. It does not auto-merge generated PRs, send customer outreach, spend money, or claim that search snippets prove customer demand. A successful smoke test is not proof of production readiness or product-market fit.
