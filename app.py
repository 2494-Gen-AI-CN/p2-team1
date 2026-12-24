"""MigrateCheck Streamlit app."""

import uuid
from theme import apply_theme

import streamlit as st

from masking import mask
from page_path import render_path
from page_reply import render_reply

st.set_page_config(page_title="MigrateCheck", page_icon=":material/layers:", layout="wide")
apply_theme()


@st.cache_resource
def get_graph():
    from graph import graph  # deferred so Streamlit caches after cold start
    return graph


# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if "conv_id" not in st.session_state:
    st.session_state.conv_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []          # [{role, content}] — full conversation
if "expecting_reply" not in st.session_state:
    st.session_state.expecting_reply = False  # True while waiting for approval result

g = get_graph()
thread_cfg = {"configurable": {"thread_id": st.session_state.conv_id}}

# ---------------------------------------------------------------------------
# Navigation
brand, reset = st.columns([3, 1], vertical_alignment="center")
with brand:
    st.html('<div class="brand"><i></i>Northfield Digital</div>')
if reset.button("New conversation", icon=":material/add:", key="reset"):
    st.session_state.conv_id = str(uuid.uuid4())
    st.session_state.messages = []
    st.session_state.expecting_reply = False
    st.rerun()

welcome = not st.session_state.messages
if welcome:
    st.html("""
    <div class="hero">
      <div class="label">Application modernization</div>
      <h1>MigrateCheck</h1>
      <p>Ask about migration guidelines or assess a legacy system.</p>
    </div>
    """)
else:
    st.html('<div class="wordmark">MigrateCheck</div>')

notice = '<div class="notice"><b>SIMULATED</b><span>Tasks require your approval. No production systems are changed.</span></div>'
if not welcome:
    st.html(notice)

# Check current graph state from checkpointer
# ---------------------------------------------------------------------------
snapshot = g.get_state(thread_cfg)
graph_state: dict = snapshot.values or {}
is_paused = bool(snapshot.next)

# ---------------------------------------------------------------------------
# Post-approval: graph just finished after human clicked Approve / Reject
# ---------------------------------------------------------------------------
if (
    st.session_state.expecting_reply
    and not is_paused
    and graph_state.get("outcome") is not None
):
    reply = graph_state.get("user_message", "")
    if reply:
        st.session_state.messages.append({"role": "assistant", "content": reply})
    st.session_state.expecting_reply = False
    st.rerun()

# ---------------------------------------------------------------------------
# Render conversation history
# Skip the last assistant message when it will be shown via render_reply below
# (keeps sources / flags formatted correctly on the most recent turn).
# ---------------------------------------------------------------------------
skip_last = (
    bool(st.session_state.messages)
    and st.session_state.messages[-1]["role"] == "assistant"
    and graph_state.get("outcome") is not None
)
msgs_to_show = st.session_state.messages[:-1] if skip_last else st.session_state.messages

for msg in msgs_to_show:
    with st.chat_message(msg["role"], avatar=":material/person:" if msg["role"] == "user" else ":material/layers:"):
        st.write(msg["content"])

# ---------------------------------------------------------------------------
# Render the current graph output (pending draft or final reply)
# ---------------------------------------------------------------------------
if graph_state and (is_paused or graph_state.get("outcome") is not None):
    if not is_paused:
        with st.chat_message("assistant", avatar=":material/layers:"):
            render_reply(graph_state)
    render_path(graph_state, thread_cfg)
    if is_paused:
        st.stop()   # hide the input box while approval is pending

# ---------------------------------------------------------------------------
# Chat input
# ---------------------------------------------------------------------------
prompt = None
if welcome:
    with st.container():
        prompt = st.chat_input("Ask a question or assess SYS-004…")
    st.html('<div class="examples">Try an example</div>')
    examples = [
        ("guides", "Guidelines", "Rehost or replatform?"),
        ("assess", "Assessment", "Assess SYS-004 for migration."),
        ("rules", "Data residency", "Can we host regulated data overseas?"),
    ]
    for col, (key, title, example) in zip(st.columns(3), examples):
        if col.button(f"**{title}**\n\n{example}", key=key, width="stretch"):
            prompt = example
    st.html(notice)
else:
    prompt = st.chat_input("Ask a follow-up or assess a system…")


if prompt:
    prompt = mask(prompt)
    with st.chat_message("user"):
        st.write(prompt)

    history = list(st.session_state.messages)
    st.session_state.messages.append({"role": "user", "content": prompt})

    state = {
        "conversation_id": st.session_state.conv_id,
        "masked_message": mask(prompt),
        "history": history,
    }

    with st.spinner("Working…"):
        result = g.invoke(state, config=thread_cfg)

    if g.get_state(thread_cfg).next:
        # Paused for human approval — reply added after approval completes
        st.session_state.expecting_reply = True
    else:
        reply = result.get("user_message", "")
        if reply:
            st.session_state.messages.append({"role": "assistant", "content": reply})

    st.rerun()

