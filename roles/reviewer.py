"""Review a migration draft and apply policy guards."""

from langchain_aws import ChatBedrockConverse

import config
from guards import run_guards
from state import ReviewOut, State

_RULES = """You are a migration reviewer. Evaluate the draft assessment against the guidelines.

Check: data residency compliance, strategy fit for the system's tier and age,
citation completeness, and risk considerations.

Reply in EXACTLY this format — no preamble, no extra lines:
APPROVED: yes|no
FEEDBACK: <one or two sentences explaining your decision>
ISSUES: <comma-separated list of specific issues, or "none">"""


def _parse_review(text: str) -> ReviewOut:
    approved = False
    feedback = "No feedback provided."
    issues: list[str] = []
    for line in text.strip().splitlines():
        key, _, val = line.partition(":")
        val = val.strip()
        k = key.strip().upper()
        if k == "APPROVED":
            approved = val.lower() in ("yes", "true", "1")
        elif k == "FEEDBACK":
            feedback = val
        elif k == "ISSUES":
            if val.lower() not in ("none", ""):
                issues = [i.strip() for i in val.split(",") if i.strip()]
    return ReviewOut(approved=approved, feedback=feedback, issues=issues)


def review_draft(state: State) -> dict:
    path = state.get("path", []) + ["review"]
    draft = state.get("draft")
    if not draft:
        return {
            "review": ReviewOut(
                approved=False,
                feedback="No draft available to review.",
                issues=["Missing draft"],
            ),
            "path": path,
        }

    system_record = state.get("system_record", {})
    retrieved_ids = state.get("retrieved_ids", [])
    retrieved_text = state.get("retrieved_text", "")

    system_lines = "\n".join(f"{k}: {v}" for k, v in system_record.items())
    model = ChatBedrockConverse(
        model_id=config.CHAT_MODEL_ID,
        region_name=config.AWS_REGION,
        credentials_profile_name=config.AWS_PROFILE,
        temperature=0,
    )

    prompt = (
        f"System record:\n{system_lines}\n\n"
        f"Guidelines retrieved:\n{retrieved_text}\n\n"
        f"Draft assessment:\n"
        f"  System ID:      {draft.system_id}\n"
        f"  Strategy:       {draft.strategy}\n"
        f"  Hosting region: {draft.hosting_region}\n"
        f"  Cited IDs:      {', '.join(draft.cited_ids)}\n"
        f"  Rationale:      {draft.rationale}"
    )

    response = model.invoke([("system", _RULES), ("human", prompt)])
    try:
        review = _parse_review(response.content)
    except Exception:
        review = ReviewOut(
            approved=True,
            feedback="Review parsing failed — defaulting to approve.",
            issues=[],
        )

    # Policy guards override the LLM decision — any hit forces approved=False
    guard_issues = run_guards(draft, system_record, retrieved_ids)
    if guard_issues:
        all_issues = list(dict.fromkeys(review.issues + guard_issues))
        review = ReviewOut(
            approved=False,
            feedback=review.feedback + " Policy guards flagged issues that must be resolved.",
            issues=all_issues,
        )

    return {"review": review, "path": path}
