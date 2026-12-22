"""Password-gated founder console: venture execution, live operations and approvals."""
import os, hmac, json
from pathlib import Path
import streamlit as st
from startup_hq.runtime_store import RuntimeStore
from startup_hq.workspace import Workspace
from startup_hq.product_ops import ProductOps

st.set_page_config(page_title="AI Startup HQ", page_icon="🚀", layout="wide")
st.title("🚀 AI Startup HQ — Founder Console")
st.caption("Autonomous venture discovery and planning. Customer contact, spending, publishing and deployment remain approval-gated.")

expected = os.getenv("STARTUP_HQ_DASHBOARD_TOKEN", "")
if expected:
    supplied = st.text_input("Dashboard access token", type="password")
    if not hmac.compare_digest(supplied, expected):
        st.info("Enter the access token configured in the runtime.")
        st.stop()
elif os.getenv("STARTUP_HQ_ALLOW_UNAUTHENTICATED") != "1":
    st.error("Dashboard locked: configure STARTUP_HQ_DASHBOARD_TOKEN.")
    st.stop()

data_dir = os.getenv("STARTUP_HQ_DATA_DIR", "runs")
store = RuntimeStore(data_dir)
product_ops = ProductOps(data_dir)

with st.sidebar:
    st.header("Founder controls")
    st.caption("Tasks are queued for the worker. Keep Colab running.")
    st.subheader("Autonomous venture creation")
    with st.form("venture_cycle"):
        st.write("Let the AI board choose one opportunity, create a 30-day business plan, audit it and draft the MVP.")
        venture_space = st.text_area(
            "Opportunity search brief",
            "Find a profitable, underserved software product opportunity that a tiny team can validate and build with zero starting cash. Explore any industry.",
            height=120,
        )
        venture_region = st.text_input("Market region", "India", key="venture_region")
        if st.form_submit_button("Start autonomous venture cycle", type="primary"):
            tid = store.enqueue("venture_cycle", {
                "problem_space": venture_space,
                "region": venture_region,
                "budget": 0,
                "product_category": "any",
                "decision_mode": "autonomous",
            })
            st.success("Venture cycle queued: " + tid)

    with st.expander("Other founder tasks"):
        with st.form("board_task"):
            space = st.text_area("Market / problem space", "Find an underserved software product opportunity in India", height=90)
            region = st.text_input("Region", "India", key="board_region")
            if st.form_submit_button("Queue market research"):
                tid = store.enqueue("board_meeting", {"problem_space": space, "region": region})
                st.success("Queued " + tid)

        with st.form("engineering_task"):
            request = st.text_area("Engineering request", "Build a minimal MVP landing page and lead-capture form", height=90)
            context = st.text_area("Relevant project context", "Python package; Streamlit dashboard; Colab worker", height=60)
            if st.form_submit_button("Generate code draft"):
                tid = store.enqueue("build_spec", {"request": request, "context": context})
                st.success("Queued " + tid)

        with st.form("build_product_task"):
            st.subheader("Full product engineering team")
            product_name = st.text_input("Product name", "First MVP")
            product_brief = st.text_area(
                "Product specification",
                "Describe the user, problem, core workflow, required pages and success criteria.",
                height=110,
            )
            product_stack = st.text_input(
                "Preferred stack",
                "Choose a free stack; Python FastAPI, SQLite and a lightweight frontend where appropriate.",
            )
            product_repo = st.text_input(
                "Target GitHub repository (owner/name)",
                os.getenv("STARTUP_HQ_GITHUB_REPO", ""),
            )
            if st.form_submit_button("Build product with engineering team", type="primary"):
                if not product_brief.strip():
                    st.error("Provide a product specification.")
                else:
                    tid = store.enqueue("build_product", {
                        "product_name": product_name,
                        "product_brief": product_brief,
                        "stack": product_stack,
                        "repository": product_repo,
                    })
                    st.success("Engineering team queued: " + tid + ". Generated code will not execute in Colab.")

        with st.form("prospect_task"):
            niche = st.text_input("Customer segment / niche", "small clinics and diagnostic centres")
            prospect_region = st.text_input("Prospect region", "India", key="prospect_region")
            if st.form_submit_button("Research prospective customers"):
                tid = store.enqueue("prospect_research", {"niche": niche, "region": prospect_region})
                st.success("Queued " + tid)

        with st.form("outreach_task"):
            company = st.text_input("Company for outreach draft")
            website = st.text_input("Public company website")
            product = st.text_area("Product being validated", "A small software product currently being validated", height=60)
            pain = st.text_area("Unverified pain hypothesis", "A possible workflow problem to ask about", height=60)
            if st.form_submit_button("Draft outreach for approval"):
                if not company.strip():
                    st.error("Enter a company name.")
                else:
                    tid = store.enqueue("draft_outreach", {"company": company, "website": website, "product": product, "pain_hypothesis": pain})
                    st.success("Queued outreach draft " + tid + "; nothing will be sent.")

        with st.form("metric_task"):
            metric = st.text_input("Business metric", "interviews_completed")
            value = st.number_input("Value", value=0.0)
            unit = st.text_input("Unit", "count")
            note = st.text_input("Context / source")
            if st.form_submit_button("Record metric"):
                store.add_metric(metric, value, unit, note)
                st.success("Metric recorded")

@st.fragment(run_every=5)
def live_panel():
    tasks = store.tasks()
    events = store.events()
    queued = sum(t["status"] == "queued" for t in tasks)
    running = sum(t["status"] == "running" for t in tasks)
    completed = sum(t["status"] == "completed" for t in tasks)
    failed = sum(t["status"] == "failed" for t in tasks)
    a, b, c, d = st.columns(4)
    a.metric("Queued", queued)
    b.metric("Running", running)
    c.metric("Completed", completed)
    d.metric("Failed", failed)
    st.subheader("Task queue")
    if tasks:
        st.dataframe([{k: t.get(k) for k in ("id", "kind", "status", "created_at", "started_at", "finished_at", "result_path", "error")} for t in tasks], use_container_width=True, hide_index=True)
    else:
        st.info("No tasks yet.")
    st.subheader("Agent activity feed")
    if events:
        st.dataframe([{k: e.get(k) for k in ("created_at", "agent", "event", "detail", "task_id")} for e in events], use_container_width=True, hide_index=True)
    else:
        st.info("No activity events yet.")


live_panel()

st.divider()
tab_venture, tab_approvals, tab_crm, tab_engineering, tab_finance, tab_reports, tab_products = st.tabs(
    ["Venture plan", "Approvals", "Customer pipeline", "Engineering drafts", "Business metrics", "Board reports", "Products & pilots"]
)

with tab_venture:
    st.subheader("Current venture")
    venture_path = Path(data_dir) / "ventures" / "current_venture.json"
    if venture_path.exists():
        try:
            venture = json.loads(venture_path.read_text(encoding="utf-8"))
            plan = venture.get("plan", {})
            st.title(plan.get("venture_name", "Selected venture"))
            st.write("**Product:**", plan.get("product", ""))
            st.write("**Target customer:**", plan.get("target_customer", ""))
            st.write("**Problem:**", plan.get("problem", ""))
            st.write("**Value proposition:**", plan.get("value_proposition", ""))
            st.write("**Revenue model (hypothesis):**", plan.get("revenue_model", ""))
            st.write("**Auditor review:**")
            st.code(venture.get("auditor_review", "Not available"))
            st.write("**30-day milestones and execution plan**")
            st.json(plan.get("milestones", []))
            st.write("**MVP scope**")
            st.json(plan.get("mvp_scope", []))
            st.write("**Customer validation experiments**")
            st.json(plan.get("validation_experiments", []))
            st.write("**First-week tasks**")
            st.json(plan.get("first_week_tasks", []))
            st.write("**Risks and assumptions**")
            st.json({"risks": plan.get("risks", []), "assumptions": plan.get("assumptions", [])})
            st.caption("A plan and code draft are not proof of customer demand, revenue or product-market fit.")
        except (OSError, json.JSONDecodeError) as exc:
            st.error("Could not read current venture plan: " + str(exc))
    else:
        st.info("No venture has been selected yet. Start the autonomous venture cycle from the sidebar.")

with tab_approvals:
    st.subheader("Approval inbox")
    st.warning("Approval records do not themselves send email, publish code, merge a PR, spend money or deploy.")
    for item in store.approvals():
        with st.expander(f'{item["category"].upper()} · {item["title"]} · {item["status"]}'):
            st.json(item["payload"])
            st.caption("Created " + item["created_at"])
            if item["category"] in {"code_review", "product_code_review"} and item["status"] == "approved":
                if st.button("Publish approved draft as GitHub pull request", key="publish_" + item["id"]):
                    tid = store.enqueue("publish_code", {"approval_id": item["id"], "repository": item["payload"].get("repository", "")})
                    st.success("Queued GitHub PR creation " + tid + "; it will not merge.")
            if item["status"] == "pending":
                note = st.text_input("Review note", key="note_" + item["id"])
                left, right = st.columns(2)
                if left.button("Approve record", key="approve_" + item["id"]):
                    store.review_approval(item["id"], "approved", note)
                    st.rerun()
                if right.button("Reject record", key="reject_" + item["id"]):
                    store.review_approval(item["id"], "rejected", note)
                    st.rerun()

with tab_crm:
    st.subheader("Prospect research CRM")
    prospects = store.prospects()
    st.metric("Public web prospects saved", len(prospects))
    if prospects:
        st.dataframe(prospects, use_container_width=True, hide_index=True)
        st.subheader("Update prospect stage")
        choices = {f'{p["company"]} · {p["website"]}': p["id"] for p in prospects}
        selected = st.selectbox("Prospect", list(choices), key="crm_selected")
        new_status = st.selectbox("New stage", ["uncontacted", "researching", "draft_ready", "contacted", "replied", "qualified", "disqualified"], key="crm_status")
        if st.button("Save prospect stage"):
            store.update_prospect_status(choices[selected], new_status)
            st.success("CRM stage updated.")
            st.rerun()
    else:
        st.info("Queue a prospect research task from the sidebar. This discovers public company pages; it does not find private contact details or contact anyone.")
    st.subheader("Draft outreach")
    st.caption("Drafts are approval-only and are never sent automatically.")

with tab_engineering:
    st.subheader("Engineering draft artifacts")
    st.caption("Generated files are reviewed by the engineering team. The worker does not execute generated code. Approved drafts can be published as GitHub draft PRs; CI runs in GitHub Actions.")
    root = Path(data_dir) / "engineering_drafts"
    if root.exists():
        for p in sorted(root.rglob("*")):
            if p.is_file():
                with st.expander(str(p.relative_to(root))):
                    st.code(p.read_text(encoding="utf-8", errors="replace")[:30000], language=p.suffix.lstrip(".") or "text")
                    st.download_button("Download draft", p.read_bytes(), file_name=p.name, key="download_" + str(p))
    else:
        st.info("No engineering drafts yet.")

with tab_finance:
    st.subheader("Manually recorded business metrics")
    metrics = store.metrics()
    if metrics:
        st.dataframe(metrics, use_container_width=True, hide_index=True)
    else:
        st.info("No metrics recorded. Do not treat model-generated projections as actual revenue.")

with tab_reports:
    reports = Workspace(data_dir).list_reports()
    st.metric("Saved board reports", len(reports))
    for report in reports:
        with st.expander(f'{report.get("timestamp_utc", "Board meeting")} — {report.get("status", "unknown")}'):
            st.write("**CEO decision**")
            st.write(report.get("ceo_decision", ""))
            st.write("**Independent audit**")
            st.write(report.get("independent_audit", ""))
            st.write("**Evidence**")
            for item in report.get("evidence", []):
                if item.get("url"):
                    st.markdown(f'- [{item.get("title", "Source")}]({item["url"]})')
            for name, answer in report.get("specialist_analyses", {}).items():
                st.markdown("**" + name + "**")
                st.write(answer)


with tab_products:
    st.subheader("Product portfolio and free-pilot controls")
    st.caption("This area records product candidates, invitation approvals, real feedback entered by the founder, backlog items and release decisions. It does not send invitations or deploy releases.")
    with st.expander("Register a product", expanded=not bool(product_ops.products())):
        with st.form("register_product"):
            product_name = st.text_input("Product name")
            product_summary = st.text_area("What it does")
            product_repo = st.text_input("GitHub repository URL")
            product_demo = st.text_input("Preview / demo URL")
            if st.form_submit_button("Register product"):
                try:
                    product_ops.create_product(product_name, product_summary, product_repo, product_demo)
                    st.success("Product registered.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))

    products = product_ops.products()
    if not products:
        st.info("Register the first product to open a pilot and feedback record.")
    else:
        product_options = {f'{p["name"]} · {p["id"][:8]}': p["id"] for p in products}
        selected_label = st.selectbox("Active product", list(product_options), key="pilot_product")
        selected_product = product_options[selected_label]
        st.dataframe(products, use_container_width=True, hide_index=True)

        left, right = st.columns(2)
        with left:
            st.markdown("**Prepare a free-pilot invitation**")
            with st.form("pilot_invite"):
                org = st.text_input("Organisation / prospect")
                website = st.text_input("Public website")
                rationale = st.text_area("Why this prospect may fit (hypothesis)")
                draft = st.text_area("Invitation draft")
                if st.form_submit_button("Queue invitation for founder approval"):
                    try:
                        product_ops.add_invitation(selected_product, org, website, rationale, draft)
                        st.success("Invitation queued. Nothing has been sent.")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
        with right:
            st.markdown("**Record pilot feedback**")
            with st.form("pilot_feedback"):
                reviewer = st.text_input("Reviewer label (optional)")
                rating = st.selectbox("Rating", ["Not provided", 1, 2, 3, 4, 5])
                feedback_text = st.text_area("Feedback / review")
                source = st.selectbox("Source", ["founder-entered", "user-submitted-offline", "interview-notes"])
                if st.form_submit_button("Save feedback"):
                    try:
                        product_ops.add_feedback(
                            selected_product, feedback_text, reviewer, source,
                            None if rating == "Not provided" else int(rating)
                        )
                        st.success("Feedback saved as a human-provided record.")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))

        st.markdown("**Invitation approval queue**")
        invitations = [x for x in product_ops.invitations() if x["product_id"] == selected_product]
        for item in invitations:
            with st.expander(f'{item["organisation"]} · {item["status"]}'):
                st.write(item["website"])
                st.write(item["rationale"])
                st.text_area("Draft (manual copy only)", item["message_draft"], key="invite_draft_" + item["id"])
                if item["status"] == "pending":
                    a, b = st.columns(2)
                    if a.button("Approve for manual sending", key="invite_ok_" + item["id"]):
                        product_ops.review_invitation(item["id"], "approved_for_manual_send", "Founder approved; founder must send manually.")
                        st.rerun()
                    if b.button("Reject invitation", key="invite_no_" + item["id"]):
                        product_ops.review_invitation(item["id"], "rejected")
                        st.rerun()
                elif item["status"] == "approved_for_manual_send":
                    st.warning("Approved for the founder to send manually. No message has been sent by this app.")

        st.markdown("**Feedback and improvement backlog**")
        feedback_items = product_ops.feedback(selected_product)
        if feedback_items:
            st.dataframe(feedback_items, use_container_width=True, hide_index=True)
            feedback_options = {"No linked feedback": None}
            feedback_options.update({f'{x["created_at"][:19]} · {x["feedback"][:65]}': x["id"] for x in feedback_items})
            with st.form("backlog_item"):
                linked_feedback = st.selectbox("Link to feedback", list(feedback_options))
                backlog_title = st.text_input("Improvement / bug to investigate")
                priority = st.selectbox("Priority", ["low", "medium", "high", "critical"], index=1)
                if st.form_submit_button("Add to product backlog"):
                    try:
                        product_ops.add_backlog_item(selected_product, backlog_title, priority, feedback_options[linked_feedback])
                        st.success("Backlog item saved. It is proposed, not implemented.")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
        else:
            st.info("No human feedback has been recorded for this product yet.")
        backlog = product_ops.backlog(selected_product)
        if backlog:
            st.dataframe(backlog, use_container_width=True, hide_index=True)

        st.markdown("**Release approval gate**")
        with st.form("release_request"):
            commit_url = st.text_input("Reviewed GitHub commit / PR URL")
            preview_url = st.text_input("Preview deployment URL")
            release_notes = st.text_area("QA / security evidence and release notes")
            if st.form_submit_button("Request release approval"):
                product_ops.request_release(selected_product, commit_url, preview_url, release_notes)
                st.success("Release request recorded. Nothing has been deployed.")
                st.rerun()
        for release in [x for x in product_ops.releases() if x["product_id"] == selected_product]:
            with st.expander(f'Release · {release["status"]} · {release["created_at"][:19]}'):
                st.write("Commit / PR:", release["commit_url"])
                st.write("Preview:", release["preview_url"])
                st.write(release["notes"])
                if release["status"] == "pending":
                    a, b = st.columns(2)
                    if a.button("Approve for manual deployment", key="release_ok_" + release["id"]):
                        product_ops.review_release(release["id"], "approved_for_manual_deploy", "Founder approved; deployment remains a separate manual action.")
                        st.rerun()
                    if b.button("Reject release", key="release_no_" + release["id"]):
                        product_ops.review_release(release["id"], "rejected")
                        st.rerun()
                elif release["status"] == "approved_for_manual_deploy":
                    st.warning("Approved for a founder-run deployment. This app has not deployed it.")
