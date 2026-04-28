import json
import os

import httpx
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Agentic Triage System",
    page_icon="🎯",
    layout="wide",
)


def render_header() -> None:
    st.title("🎯 Agentic Triage System")
    st.caption(
        "Smart customer support workflow: classify → generate → review → (human approval) → respond"
    )
    st.divider()


def submit_message(message: str) -> str:
    response = httpx.post(
        f"{BACKEND_URL}/triage/submit",
        json={"message": message},
        timeout=10.0,
    )
    response.raise_for_status()
    return response.json()["job_id"]


def stream_events(job_id: str) -> None:
    placeholder = st.empty()

    with httpx.Client(timeout=None) as client:
        with client.stream("GET", f"{BACKEND_URL}/triage/stream/{job_id}") as response:
            for line in response.iter_lines():
                if not line or line.startswith(":"):
                    continue
                if line.startswith("data: "):
                    raw = line[len("data: "):]
                    try:
                        event = json.loads(raw)
                    except json.JSONDecodeError:
                        continue

                    st.session_state.events.append(event)
                    node = event.get("node", "")
                    status = event.get("status", "")
                    payload = event.get("payload") or {}

                    if node == "HITL" and status == "waiting":
                        st.session_state.awaiting_hitl = True
                        placeholder.empty()
                        render_node_progress(st.session_state.events)
                        st.rerun()
                        return

                    if node == "Orchestrator" and status in ("done", "error"):
                        st.session_state.final_payload = payload
                        placeholder.empty()
                        render_node_progress(st.session_state.events)
                        return

                    with placeholder.container():
                        render_node_progress(st.session_state.events)


def render_node_progress(events: list[dict]) -> None:
    if not events:
        return

    st.subheader("Workflow Progress")
    node_order = ["Router", "Worker", "Evaluator", "HITL", "Orchestrator"]
    node_data: dict[str, list[dict]] = {n: [] for n in node_order}

    for evt in events:
        node = evt.get("node", "")
        if node in node_data:
            node_data[node].append(evt)

    cols = st.columns(len(node_order))
    status_icons = {
        "started": "⏳",
        "done": "✅",
        "retry": "🔄",
        "waiting": "🕐",
        "error": "❌",
    }

    for col, node in zip(cols, node_order):
        with col:
            evts = node_data[node]
            if not evts:
                st.markdown(f"**{node}**\n\n⬜ Not reached")
                continue

            last = evts[-1]
            icon = status_icons.get(last["status"], "❓")
            st.markdown(f"**{node}**\n\n{icon} {last['status'].upper()}")

            payload = last.get("payload") or {}
            if payload:
                for k, v in payload.items():
                    if v is not None:
                        st.caption(f"{k}: {v}")


def render_hitl_panel(job_id: str) -> None:
    st.warning("⚠️ Human approval required before this response is sent.")

    job_data = None
    try:
        r = httpx.get(f"{BACKEND_URL}/triage/jobs/{job_id}", timeout=5.0)
        if r.status_code == 200:
            job_data = r.json()
    except httpx.HTTPError:
        pass

    if job_data and job_data.get("worker_output"):
        wo = job_data["worker_output"]
        with st.expander("Proposed response", expanded=True):
            if wo.get("content_type") == "text_reply":
                st.write(wo.get("text_reply", ""))
            elif wo.get("content_type") == "github_issue":
                issue = wo.get("github_issue", {})
                st.markdown(f"**Title:** {issue.get('title', '')}")
                st.markdown(issue.get("body", ""))

    comment = st.text_input("Optional comment for the record")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ Approve", type="primary", use_container_width=True):
            try:
                httpx.post(
                    f"{BACKEND_URL}/hitl/{job_id}/approve",
                    json={"comment": comment or None},
                    timeout=5.0,
                ).raise_for_status()
                st.session_state.awaiting_hitl = False
                st.success("Approved! Resuming workflow…")
                stream_events(job_id)
                st.rerun()
            except httpx.HTTPError as e:
                st.error(f"Approval failed: {e}")

    with col2:
        if st.button("❌ Reject", type="secondary", use_container_width=True):
            try:
                httpx.post(
                    f"{BACKEND_URL}/hitl/{job_id}/reject",
                    json={"comment": comment or None},
                    timeout=5.0,
                ).raise_for_status()
                st.session_state.awaiting_hitl = False
                st.error("Rejected. Workflow terminated.")
                st.rerun()
            except httpx.HTTPError as e:
                st.error(f"Rejection failed: {e}")


def render_final_output(payload: dict) -> None:
    st.divider()
    reason = payload.get("reason")

    if reason == "security_blocked":
        st.error("🛡️ Request blocked: potential prompt injection detected.")
        return
    if reason == "spam_blocked":
        st.warning("🚫 Request blocked: classified as spam.")
        return
    if reason == "hitl_rejected":
        st.error("❌ Request rejected by human reviewer.")
        return
    if reason in ("router_failed", "worker_failed", "evaluator_rejected", "max_retries_exceeded", "hitl_timeout"):
        st.error(f"❌ Workflow failed: {reason.replace('_', ' ')}")
        return

    final_response = payload.get("final_response")
    github_url = payload.get("github_issue_url")

    st.subheader("✅ Response")
    if final_response:
        st.success(final_response)
    if github_url:
        st.markdown(f"📎 [View GitHub Issue]({github_url})")


def main() -> None:
    render_header()

    # Initialise session state
    if "job_id" not in st.session_state:
        st.session_state.job_id = None
    if "events" not in st.session_state:
        st.session_state.events = []
    if "awaiting_hitl" not in st.session_state:
        st.session_state.awaiting_hitl = False
    if "final_payload" not in st.session_state:
        st.session_state.final_payload = None

    # Input form (only shown when no active job)
    if st.session_state.job_id is None:
        with st.form("triage_form"):
            message = st.text_area(
                "Describe your issue or question",
                placeholder="e.g. The login button doesn't work on Safari",
                height=120,
            )
            submitted = st.form_submit_button("Submit", type="primary")

        if submitted and message.strip():
            st.session_state.events = []
            st.session_state.awaiting_hitl = False
            st.session_state.final_payload = None

            try:
                job_id = submit_message(message.strip())
                st.session_state.job_id = job_id
                st.rerun()
            except httpx.HTTPError as e:
                st.error(f"Failed to submit: {e}")
        return

    job_id = st.session_state.job_id

    if st.button("↩ New request"):
        st.session_state.job_id = None
        st.session_state.events = []
        st.session_state.awaiting_hitl = False
        st.session_state.final_payload = None
        st.rerun()

    # Active job
    if st.session_state.awaiting_hitl:
        render_node_progress(st.session_state.events)
        render_hitl_panel(job_id)
        return

    if st.session_state.final_payload is not None:
        render_node_progress(st.session_state.events)
        render_final_output(st.session_state.final_payload)
        return

    # Stream not yet started / in progress
    if not st.session_state.events:
        with st.spinner("Processing your request…"):
            stream_events(job_id)
        st.rerun()


if __name__ == "__main__":
    main()
