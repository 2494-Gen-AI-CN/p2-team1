"""Review a migration draft and apply policy guards."""

from langchain_aws import ChatBedrockConverse

import config
from guards import run_guards
from state import ReviewOut, State

_RULES = """You are a migration reviewer. Evaluate the draft assessment against the guidelines.

Check: data residency compliance, strategy fit for the system's tier and age,
citation completeness, and risk considerations.

Return approved=True only if the draft follows all guidelines.
Otherwise set approved=False and explain what needs to change in feedback,
listing each specific issue."""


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

    try:
        review: ReviewOut = model.with_structured_output(ReviewOut).invoke(
            [("system", _RULES), ("human", prompt)]
        )
    except Exception:
        review = ReviewOut(
            approved=False,
            feedback="Reviewer model call failed.",
            issues=["Model error during review"],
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
