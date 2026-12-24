"""Display a MigrateCheck reply. The graph and app handle approval and actions."""

import re
from html import escape

import frontmatter
import streamlit as st
from yaml import YAMLError

from config import DOCS_DIR
from theme import apply_theme

from masking import mask
from state import AnswerOut, Draft, State


def render_source(key: str, title: str) -> None:
    """Display metadata for a citation already validated by the answer chain."""
    metadata = {}
    if re.fullmatch(r"GL-[0-9]{3}", key):
        try:
            metadata = frontmatter.load(str(DOCS_DIR / f"{key}.md")).metadata
        except (OSError, ValueError, YAMLError):
            pass
    category = escape(str(metadata.get("category", "Unavailable")))
    date = escape(str(metadata.get("last_reviewed", "Unavailable")))
    st.html(f"""
        <div class="source">
            <b>{escape(key)}</b><strong>{escape(mask(title))}</strong>
            <span>Category · {category}</span><span>Reviewed · {date}</span>
        </div>
    """)


def render_reply(state: State) -> None:
    """Draw the current reply without changing the graph state."""
    outcome = state.get("outcome")
    message = mask(state.get("user_message", ""))
    waiting = bool(state.get("__interrupt__")) or (
        outcome is None and state.get("pending_action") is not None
    )

    if waiting:
        st.warning("Awaiting your approval. The proposed task is simulated.")
        record = state.get("draft")
    elif outcome == "task_created_simulated":
        st.success("Simulated assessment task created.")
        record = state.get("draft")
    elif outcome == "rejected_by_person":
        st.info("You declined the proposed action. No task was created.")
        return
    elif outcome == "sent_to_person":
        st.info(message or "This request needs human review.")
        return
    elif outcome == "needs_details":
        st.info(message or "Please provide more information about the system.")
        return
    elif outcome == "error":
        st.error(message or "The request could not be completed. Please try again.")
        return
    elif outcome == "cannot_answer":
        st.write("I do not know")
        record = None
    elif outcome == "answered":
        record = state.get("answer")
    else:
        return

    # Keep only sources that were retrieved and cited for this reply.
    cited = record.cited_ids if record else []
    flagged = state.get("flagged_citations", [])
    retrieved = state.get("retrieved_ids", [])
    sources = {
        key: title for key, title in state.get("sources", {}).items()
        if key in retrieved and key in cited and key not in flagged
    }

    if isinstance(record, Draft):
        st.subheader(mask(f"{record.system_id} · {record.strategy}"))
        st.text(mask(record.rationale))
        st.text(f"Proposed hosting: {record.hosting_region.replace('_', ' ')}")
    if not waiting and outcome == "task_created_simulated" and message:
        st.text(message)
    if not waiting and outcome == "answered":
        if not isinstance(record, AnswerOut) or not record.can_answer or not sources:
            st.write("I do not know")
            sources = {}
        else:
            st.text(mask(record.answer))

    if sources:
        st.markdown("**Sources**")
        for key, title in sources.items():
            render_source(key, title)
    if flagged:
        st.warning("Unverified citations were excluded from the sources.")
        st.text(mask(", ".join(flagged)))


if __name__ == "__main__":
    apply_theme()
    st.title("MigrateCheck · Sample reply")
    render_reply({
        "conversation_id": "demo",
        "masked_message": "Can we retain a system holding regulated data?",
        "outcome": "answered",
        "answer": AnswerOut(
            answer="A system holding regulated data must pass the security baseline to be retained.",
            cited_ids=["GL-001"],
            can_answer=True,
        ),
        "retrieved_ids": ["GL-001", "GL-017"],
        "sources": {"GL-001": "Retain decision guide"},
    })
