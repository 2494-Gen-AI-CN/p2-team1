"""Write one JSON line when a MigrateCheck request finishes."""

import json
from datetime import UTC, datetime
from typing import get_args

import config
from masking import mask
from state import Outcome, State


def log_request(state: State) -> str | None:
    """Call once in the graph's finish node. Return a warning if writing fails."""
    outcome = state.get("outcome")
    if outcome not in get_args(Outcome) or state.get("__interrupt__"):
        return None  # No final result yet, including a pause for human approval.

    entry = {
        "time": datetime.now(UTC).isoformat(timespec="seconds"),
        "masked_message": mask(state["masked_message"]),
        "route": state.get("route"),  # An error can occur before classification.
        "retrieved_ids": state.get("retrieved_ids", []),
        "outcome": outcome,
    }
    try:
        with config.LOG_FILE.open("a", encoding="utf-8") as log:
            log.write(json.dumps(entry) + "\n")
    except OSError:
        return "Could not save the request log. Check write access to the log file."
    return None
