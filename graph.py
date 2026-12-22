"""MigrateCheck LangGraph: nodes, edges, and compiled graph."""

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, StateGraph
from langgraph.types import interrupt

import config
from answer_chain import answer_from_docs
from logger import log_request
from roles.assessor import build_draft
from roles.reviewer import review_draft
from roles.triage import classify_message
from routing import (
    route_after_approval,
    route_after_classify,
    route_after_review,
    route_after_worker,
)
from masking import mask
from state import State
from tools import create_assessment_task


# ---------------------------------------------------------------------------
# Node functions
# ---------------------------------------------------------------------------

def mask_input(state: State) -> dict:
    # Reset all turn-scoped fields so stale checkpoint state never bleeds into the
    # new turn. Without this, a previous turn's outcome/user_message persists in
    # InMemorySaver and misdirects routing (e.g. old "error" outcome skips review).
    return {
        "masked_message": mask(state["masked_message"]),
        "path": ["mask_input"],
        "route": None,
        "outcome": None,
        "user_message": "",
        "draft": None,
        "review": None,
        "pending_action": None,
        "human_decision": None,
        "attempts": 0,
        "retrieved_ids": [],
        "retrieved_text": "",
        "system_record": {},
        "answer": None,
        "flagged_citations": [],
        "sources": {},
    }


def classify(state: State) -> dict:
    try:
        route = classify_message(state)
    except Exception as exc:
        return {
            "outcome": "error",
            "user_message": f"Classification failed: {exc}",
            "route": "other",
            "path": state.get("path", []) + ["classify"],
        }
    return {"route": route, "path": state.get("path", []) + ["classify"]}


def worker(state: State) -> dict:
    try:
        return build_draft(state)
    except Exception:
        return {
            "outcome": "error",
            "user_message": "Assessment failed unexpectedly. Please try again.",
            "path": state.get("path", []) + ["worker"],
        }


def review(state: State) -> dict:
    try:
        return review_draft(state)
    except Exception:
        return {
            "outcome": "error",
            "user_message": "Review failed unexpectedly. Please try again.",
            "path": state.get("path", []) + ["review"],
        }


def human_approval(state: State) -> dict:
    """Pause here with a preview of the pending action. No side effects."""
    decision = interrupt(
        {
            "preview": state.get("pending_action"),
            "prompt": "Review the proposed assessment and choose: approve or reject.",
        }
    )
    return {
        "human_decision": decision,
        "path": state.get("path", []) + ["human_approval"],
    }


def create_task(state: State) -> dict:
    draft = state["draft"]
    path = state.get("path", []) + ["create_task"]
    try:
        task = create_assessment_task(
            system_id=draft.system_id,
            strategy=draft.strategy,
            rationale=draft.rationale,
            cited_ids=draft.cited_ids,
            hosting_region=draft.hosting_region,
            conversation_id=state["conversation_id"],
        )
        return {
            "outcome": "task_created_simulated",
            "user_message": f"Simulated task {task['task_id']} created for {draft.system_id}.",
            "path": path,
        }
    except Exception:
        return {
            "outcome": "error",
            "user_message": "Task creation failed. No record was written.",
            "path": path,
        }


def missing_details(state: State) -> dict:
    return {
        "outcome": "needs_details",
        "user_message": state.get("user_message")
            or "Please provide more details, including the system ID (e.g. SYS-004).",
        "path": state.get("path", []) + ["missing_details"],
    }


def other(state: State) -> dict:
    if state.get("outcome") == "error":
        return {}
    return {
        "outcome": "sent_to_person",
        "user_message": "This request is outside migration support. Simulated handoff to a person.",
        "path": state.get("path", []) + ["other"],
    }


def sent_to_person(state: State) -> dict:
    return {
        "outcome": "sent_to_person",
        "user_message": (
            "The assessment could not be approved automatically after "
            f"{config.MAX_TRIES} attempts. It has been escalated for manual review."
        ),
        "path": state.get("path", []) + ["sent_to_person"],
    }


def finish(state: State) -> dict:
    path = state.get("path", []) + ["finish"]
    extra: dict = {}

    # Set rejection outcome when human declined and nothing set it yet
    if state.get("human_decision") == "reject" and not state.get("outcome"):
        extra = {
            "outcome": "rejected_by_person",
            "user_message": "Assessment rejected. No task was created.",
        }

    warning = log_request({**state, **extra})
    if warning:
        extra["user_message"] = warning

    return {"path": path, **extra}


# ---------------------------------------------------------------------------
# Graph assembly
# ---------------------------------------------------------------------------

def build_graph() -> StateGraph:
    builder = StateGraph(State)

    builder.add_node("mask_input", mask_input)
    builder.add_node("classify", classify)
    builder.add_node("answer_from_docs", answer_from_docs)
    builder.add_node("worker", worker)
    builder.add_node("review", review)
    builder.add_node("human_approval", human_approval)
    builder.add_node("create_task", create_task)
    builder.add_node("missing_details", missing_details)
    builder.add_node("other", other)
    builder.add_node("sent_to_person", sent_to_person)
    builder.add_node("finish", finish)

    builder.set_entry_point("mask_input")
    builder.add_edge("mask_input", "classify")

    builder.add_conditional_edges(
        "classify",
        route_after_classify,
        {
            "answer_from_docs": "answer_from_docs",
            "worker": "worker",
            "missing_details": "missing_details",
            "other": "other",
        },
    )

    builder.add_edge("answer_from_docs", "finish")

    builder.add_conditional_edges(
        "worker",
        route_after_worker,
        {"review": "review", "missing_details": "missing_details", "finish": "finish"},
    )

    builder.add_conditional_edges(
        "review",
        route_after_review,
        {
            "human_approval": "human_approval",
            "worker": "worker",
            "sent_to_person": "sent_to_person",
            "finish": "finish",
        },
    )

    builder.add_conditional_edges(
        "human_approval",
        route_after_approval,
        {"create_task": "create_task", "finish": "finish"},
    )

    builder.add_edge("create_task", "finish")
    builder.add_edge("missing_details", "finish")
    builder.add_edge("other", "finish")
    builder.add_edge("sent_to_person", "finish")
    builder.add_edge("finish", END)

    return builder


memory = InMemorySaver()
graph = build_graph().compile(checkpointer=memory)


def run(state: State) -> dict:
    """Invoke the graph. Use thread_id from conversation_id for checkpointing."""
    cfg = {"configurable": {"thread_id": state["conversation_id"]}}
    return graph.invoke(state, config=cfg)
