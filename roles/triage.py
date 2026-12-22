"""Classify incoming messages into routing categories."""

import re
from typing import get_args

from langchain_aws import ChatBedrockConverse

import config
from state import Route, State

_ALLOWED: tuple[str, ...] = get_args(Route)

_RULES = """Classify the current message. Return exactly one label and nothing else.
other: unrelated topics including weather, sports and cooking, even after a migration discussion.
assessment_request: a request to assess a SYS-NNN ID or a clear reference to the last system.
missing_details: an assessment without an ID or clear reference. A name alone is insufficient.
guideline_question: migration guidance or a question about a system, including follow-ups.
Never infer an assessment target from earlier messages.

Examples:
What's the weather today? -> other
Who won the match? -> other
Assess our billing system -> missing_details
Assess SYS-004 -> assessment_request
Assess it again -> assessment_request
And what about its database? -> guideline_question
Can we migrate to a quantum database? -> guideline_question"""


def resolve_system_id(state: State) -> str | None:
    """An explicit ID wins. Never mine chat history or example replies for IDs."""
    message = state["masked_message"]
    match = re.search(r"\bSYS-[0-9]{3}\b", message, re.I)
    if match:
        return match.group().upper()
    # A later "it" may refer to a newly named system, not the saved one.
    reference = re.search(r"\b(?:it|its|that\s+system)\b", message, re.I)
    if reference and reference.group() != "IT":
        before = message[:reference.start()]
        if re.search(r"\b(?:system|application|app|SYS-)\b", before, re.I):
            return None
        return state.get("last_system_id")
    return None


def classify_message(state: State) -> Route:
    message = state["masked_message"]
    target = resolve_system_id(state)
    if re.match(r"^\s*(?:please\s+)?(?:assess|evaluate|reassess)\b", message, re.I):
        return "assessment_request" if target else "missing_details"
    prompt = f"Current message: {message}"

    model = ChatBedrockConverse(
        model_id=config.CHAT_MODEL_ID,
        region_name=config.AWS_REGION,
        credentials_profile_name=config.AWS_PROFILE,
        temperature=0,
    )
    response = model.invoke([("system", _RULES), ("human", prompt)])
    text = response.content.strip().lower().replace(" ", "_").replace("-", "_")

    if text == "assessment_request" and not target:
        return "missing_details"
    if text in _ALLOWED:
        return text
    return "other"
