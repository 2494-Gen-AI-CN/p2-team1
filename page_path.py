"""Display the graph path and handle the human-approval pause in Streamlit."""

from html import escape

import streamlit as st
from langgraph.types import Command

from graph import graph


def render_path(state: dict, cfg: dict) -> None:
    """Draw the execution path and, if paused, the approval panel."""
    path = state.get("path", [])
    if path:
        with st.expander("Workflow path"):
            steps = [f"<span>{escape(step)}</span>" for step in path]
            st.html('<div class="workflow">' + " → ".join(steps) + "</div>")

    snapshot = graph.get_state(cfg)
    if not snapshot.next:
        return

    # --- Paused at human_approval ---
    pending = state.get("pending_action") or {}

    st.subheader("Review assessment")
    st.warning("**Awaiting your approval.** This action is SIMULATED — it writes to a local file only, not any real system.")

    if pending:
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown(f"**System**  \n`{pending.get('system_id', '—')}` — {pending.get('system_name', '')}")
            st.markdown(f"**Strategy**  \n{pending.get('strategy', '—')}")
            st.markdown(f"**Hosting**  \n{pending.get('hosting_region', '—').replace('_', ' ')}")
        with col_b:
            cited = pending.get("cited_ids", [])
            st.markdown(f"**Cites**  \n{', '.join(cited) if cited else '—'}")
        st.markdown("**Rationale**")
        st.text(pending.get("rationale", ""))

    col1, col2 = st.columns(2)
    if col1.button("Approve", type="primary", key="btn_approve", width="stretch"):
        graph.invoke(Command(resume="approve"), config=cfg)
        st.rerun()
    if col2.button("Reject", key="btn_reject", width="stretch"):
        graph.invoke(Command(resume="reject"), config=cfg)
        st.rerun()
