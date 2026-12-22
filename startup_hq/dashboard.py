"""Remote-capable, password-gated founder console with live task and event views."""
import os, hmac
import streamlit as st
from startup_hq.runtime_store import RuntimeStore
from startup_hq.workspace import Workspace

st.set_page_config(page_title="AI Startup HQ", page_icon="🚀", layout="wide")
st.title("🚀 AI Startup HQ — Founder Console")
st.caption("Live queue and event history. The worker must be running separately.")
expected = os.getenv("STARTUP_HQ_DASHBOARD_TOKEN", "")
if expected:
    supplied = st.text_input("Dashboard access token", type="password")
    if not hmac.compare_digest(supplied, expected):
        st.info("Enter the access token configured in the Colab runtime.")
        st.stop()
elif os.getenv("STARTUP_HQ_ALLOW_UNAUTHENTICATED") != "1":
    st.error("Dashboard locked: set STARTUP_HQ_DASHBOARD_TOKEN before starting Streamlit.")
    st.stop()

data_dir = os.getenv("STARTUP_HQ_DATA_DIR", "runs")
store = RuntimeStore(data_dir)
@st.fragment(run_every=5)
def live_panel():
    tasks = store.tasks()
    events = store.events()
    queued = sum(t["status"] == "queued" for t in tasks)
    running = sum(t["status"] == "running" for t in tasks)
    completed = sum(t["status"] == "completed" for t in tasks)
    failed = sum(t["status"] == "failed" for t in tasks)
    a,b,c,d = st.columns(4)
    a.metric("Queued", queued); b.metric("Running", running)
    c.metric("Completed", completed); d.metric("Failed", failed)
    st.subheader("Task queue")
    if tasks:
        st.dataframe([{k:t.get(k) for k in ("id","kind","status","created_at","started_at","finished_at","result_path","error")} for t in tasks],
                     use_container_width=True, hide_index=True)
    else:
        st.info("No tasks yet. Enqueue a board meeting from the Colab notebook.")
    st.subheader("Live activity feed")
    if events:
        st.dataframe([{k:e.get(k) for k in ("created_at","agent","event","detail","task_id")} for e in events],
                     use_container_width=True, hide_index=True)
    else:
        st.info("No activity events yet.")
live_panel()

st.divider()
st.subheader("Completed board meeting reports")
reports = Workspace(data_dir).list_reports()
st.metric("Saved reports", len(reports))
for report in reports:
    with st.expander(f'{report.get("timestamp_utc","Board meeting")} — {report.get("status","unknown")}'):
        st.write("**CEO decision**")
        st.write(report.get("ceo_decision", ""))
        st.write("**Independent audit**")
        st.write(report.get("independent_audit", ""))
        st.write("**Evidence**")
        for item in report.get("evidence", []):
            if item.get("url"):
                st.markdown(f'- [{item.get("title","Source")}]({item["url"]})')
        st.write("**Agent analyses**")
        for name, answer in report.get("specialist_analyses", {}).items():
            st.markdown(f"**{name}**")
            st.write(answer)
