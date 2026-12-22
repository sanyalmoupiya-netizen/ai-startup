"""Read-only founder dashboard for saved agent decisions."""
import streamlit as st
from startup_hq.workspace import Workspace

st.set_page_config(page_title="AI Startup HQ", layout="wide")
st.title("AI Startup HQ — Founder Console")
st.caption("Read-only decision archive. Reports are model-generated hypotheses, not verified business outcomes.")
reports = Workspace("runs").list_reports()
st.metric("Saved board meetings", len(reports))
if not reports:
    st.info("No reports yet. Run a board meeting from the Colab notebook.")
else:
    for i, report in enumerate(reports):
        label = report.get("timestamp_utc", f"Board meeting {i+1}")
        with st.expander(f"{label} — {report.get('status', 'unknown')}"):
            st.subheader("Opportunity")
            st.write(report.get("problem_space"))
            st.subheader("Market evidence")
            for item in report.get("evidence", []):
                if item.get("url"):
                    st.markdown(f"- [{item.get('title')}]({item['url']}) — {item.get('snippet','')}")
            st.subheader("Team")
            st.write(", ".join(report.get("team", [])))
            st.subheader("Agent analyses")
            for name, answer in report.get("specialist_analyses", {}).items():
                st.markdown(f"### {name}")
                st.write(answer)
            st.subheader("Cross-functional peer reviews")
            for name, answer in report.get("peer_reviews", {}).items():
                st.markdown(f"### {name}")
                st.write(answer)
            st.subheader("Newly spawned agent specifications")
            st.json(report.get("spawned_agent_specs", []))
            st.subheader("CEO decision")
            st.write(report.get("ceo_decision"))
            st.subheader("Independent audit")
            st.write(report.get("independent_audit"))
