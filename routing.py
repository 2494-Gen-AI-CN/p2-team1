"""Conditional-edge routing functions for the MigrateCheck graph."""

import config
from state import State


def route_after_classify(state: State) -> str:
    route = state.get("route", "other")
    return {
        "guideline_question": "answer_from_docs",
        "assessment_request": "worker",
        "missing_details": "missing_details",
        "other": "other",
    }.get(route, "other")


def route_after_worker(state: State) -> str:
    outcome = state.get("outcome")
    if outcome == "error":
        return "finish"
    if outcome == "needs_details":
        return "missing_details"
    return "review"


def route_after_review(state: State) -> str:
    if state.get("outcome") == "error":
        return "finish"
    review = state.get("review")
    if review and review.approved:
        return "human_approval"
    attempts = state.get("attempts", 1)
    if attempts < config.MAX_TRIES:
        return "worker"
    return "sent_to_person"


def route_after_approval(state: State) -> str:
    if state.get("human_decision") == "approve":
        return "create_task"
    return "finish"
