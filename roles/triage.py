"""Classify incoming messages into routing categories."""

from typing import get_args

from langchain_aws import ChatBedrockConverse

import config
from state import Route, State

_ALLOWED: tuple[str, ...] = get_args(Route)

_RULES = """Classify the message into exactly one of these labels and reply with ONLY that label — no punctuation, no explanation:

guideline_question
assessment_request
missing_details
other

Definitions:
  guideline_question  — a question about migration policies, guidelines, or a system already mentioned in history
                        (follow-up questions using "it", "its", "this system", "what about" also fall here)
  assessment_request  — a request to ASSESS or MIGRATE a named system; must include a SYS-NNN id or clear system name
  missing_details     — explicitly asks to assess/migrate/evaluate a system but gives NO system identifier at all
                        (do NOT use this for short follow-up questions or pronoun references to prior turns)
  other               — clearly off-topic (personal chat, cooking, sports, etc.)
                        NOT for edge-case or unusual migration questions — those are guideline_question

Use conversation history to resolve pronouns and follow-ups before classifying."""


def classify_message(state: State) -> Route:
    history = state.get("history", [])[-4:]
    history_text = "\n".join(
        f"{t['role']}: {t['content']}" for t in history
    )
    message = state["masked_message"]
    prompt = (
        f"Conversation history:\n{history_text}\n\nCurrent message: {message}"
        if history_text
        else f"Message: {message}"
    )

    model = ChatBedrockConverse(
        model_id=config.CHAT_MODEL_ID,
        region_name=config.AWS_REGION,
        credentials_profile_name=config.AWS_PROFILE,
        temperature=0,
    )
    response = model.invoke([("system", _RULES), ("human", prompt)])
    text = response.content.strip().lower().replace(" ", "_").replace("-", "_")

    for route in _ALLOWED:
        if text == route:
            return route
    for route in _ALLOWED:
        if route in text:
            return route
    return "other"
