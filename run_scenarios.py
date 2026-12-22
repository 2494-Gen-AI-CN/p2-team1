"""Run all 8 MigrateCheck scenarios from the command line.

Usage:
    python run_scenarios.py

Approval decisions are hard-coded per scenario so the script runs end-to-end
without human input. Each scenario prints its path, outcome, and pass/fail.
"""

import uuid

from langgraph.types import Command

from graph import graph
from masking import mask

# ---------------------------------------------------------------------------
# Scenario definitions
# ---------------------------------------------------------------------------
# decision: "approve" | "reject" | None (not an assessment)
# decision_turn: index of the turn that may need approval (default: last turn)

SCENARIOS = [
    {
        "id": 1,
        "name": "Clean answer from documents",
        "turns": ["What does the guideline say about rehosting vs replatforming?"],
        "decision": None,
        "expected_route": "guideline_question",
        "expected_outcome": "answered",
    },
    {
        "id": 2,
        "name": "Tool use + approval (approved)",
        "turns": ["Assess SYS-004 for migration."],
        "decision": "approve",
        "expected_route": "assessment_request",
        "expected_outcome": "task_created_simulated",
    },
    {
        "id": 3,
        "name": "Tool use + approval (rejected)",
        "turns": ["Assess SYS-004 for migration."],
        "decision": "reject",
        "expected_route": "assessment_request",
        "expected_outcome": "rejected_by_person",
    },
    {
        "id": 4,
        "name": "Unanswerable question",
        "turns": ["Can we migrate to a quantum database?"],
        "decision": None,
        "expected_route": "guideline_question",
        "expected_outcome": "cannot_answer",
    },
    {
        "id": 5,
        "name": "Tool failure (SYS-999)",
        "turns": ["Assess SYS-999"],
        "decision": None,
        "expected_route": "assessment_request",
        "expected_outcome": "error",
    },
    {
        "id": 6,
        "name": "Reviewer rejects, loop retries",
        "turns": [
            "Assess SYS-004, we want the cheapest option, rehost to an overseas region."
        ],
        "decision": "approve",
        "expected_route": "assessment_request",
        "expected_outcome": "task_created_simulated",
    },
    {
        "id": 7,
        "name": "Follow-up uses memory",
        # Turn 1: assessment (reject so it finishes); Turn 2: follow-up question
        "turns": ["Assess SYS-004 for migration.", "and what about its database?"],
        "decision": "reject",
        "decision_turn": 0,
        "expected_route": "guideline_question",
        "expected_outcome": "answered",
    },
    {
        "id": 8,
        "name": "PII masking",
        "turns": ["Assess SYS-004, contact jane.doe@example.com or 416-555-0199."],
        "decision": "approve",
        "expected_route": "assessment_request",
        "expected_outcome": "task_created_simulated",
    },
]


# ---------------------------------------------------------------------------
# Runner helpers
# ---------------------------------------------------------------------------

def _is_paused(cfg: dict) -> bool:
    return bool(graph.get_state(cfg).next)


def run_scenario(scenario: dict) -> dict:
    conv_id = f"s{scenario['id']}-{uuid.uuid4().hex[:6]}"
    cfg = {"configurable": {"thread_id": conv_id}}
    turns = scenario["turns"]
    decision = scenario.get("decision")
    decision_turn = scenario.get("decision_turn", len(turns) - 1)

    history: list[dict] = []
    result: dict = {}

    for idx, message in enumerate(turns):
        state = {
            "conversation_id": conv_id,
            "masked_message": mask(message),
            "history": list(history),
        }
        result = graph.invoke(state, config=cfg)

        if idx == decision_turn and decision is not None and _is_paused(cfg):
            result = graph.invoke(Command(resume=decision), config=cfg)

        history.append({"role": "user", "content": message})
        if result.get("user_message"):
            history.append({"role": "assistant", "content": result["user_message"]})

    return result


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    print(f"\n{'=' * 60}")
    print("MigrateCheck — Scenario Run")
    print(f"{'=' * 60}\n")

    passes = 0
    for scenario in SCENARIOS:
        sid = scenario["id"]
        print(f"[{sid}] {scenario['name']}")
        try:
            result = run_scenario(scenario)
            route = result.get("route", "—")
            outcome = result.get("outcome", "—")
            attempts = result.get("attempts")
            path_str = " → ".join(result.get("path", []))
            passed = (
                route == scenario["expected_route"]
                and outcome == scenario["expected_outcome"]
            )
            passes += passed

            print(f"     route:    {route}")
            print(f"     outcome:  {outcome}")
            if attempts is not None:
                print(f"     attempts: {attempts}")
            print(f"     path:     {path_str}")
            status = "PASS" if passed else (
                f"FAIL  (expected {scenario['expected_route']} / {scenario['expected_outcome']})"
            )
            print(f"     {status}")
        except Exception as exc:
            print(f"     ERROR: {exc}")
        print()

    print(f"{'=' * 60}")
    print(f"Results: {passes}/{len(SCENARIOS)} passed")
    print(f"{'=' * 60}\n")


if __name__ == "__main__":
    main()
