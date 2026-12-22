"""Classify incoming messages into routing categories."""

from langchain_aws import ChatBedrockConverse
from pydantic import BaseModel

import config
from state import Route, State


class _ClassifyOut(BaseModel):
    route: Route


_RULES = """Classify the message into exactly one category:

guideline_question  — a question about migration policies or guidelines
assessment_request  — a request to assess a named system (must include a SYS-NNN id or a clear system name)
missing_details     — an assessment-like request that lacks a system identifier
other               — anything unrelated to application migration

Use conversation history to resolve follow-ups before classifying.
Return only the category label."""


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
    result: _ClassifyOut = model.with_structured_output(_ClassifyOut).invoke(
        [("system", _RULES), ("human", prompt)]
    )
    return result.route
