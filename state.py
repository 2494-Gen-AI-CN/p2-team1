"""Shared model outputs and graph state for MigrateCheck."""

from typing import Literal, Required

from pydantic import BaseModel
from typing_extensions import TypedDict

Route = Literal["guideline_question", "assessment_request", "missing_details", "other"]
Outcome = Literal[
    "answered",
    "cannot_answer",
    "needs_details",
    "task_created_simulated",
    "rejected_by_person",
    "sent_to_person",
    "error",
]


class AnswerOut(BaseModel):
    answer: str
    cited_ids: list[str]
    can_answer: bool


class Draft(BaseModel):
    system_id: str
    strategy: str
    rationale: str
    cited_ids: list[str]
    hosting_region: Literal["in_country", "overseas"]


class ReviewOut(BaseModel):
    approved: bool
    feedback: str
    issues: list[str]


class State(TypedDict, total=False):
    # The app masks input before invoking the graph. Keep history masked too.
    conversation_id: Required[str]
    masked_message: Required[str]
    history: list[dict[str, str]]  # role and content
    last_system_id: str  # Survives turn resets in this conversation.
    route: Route
    retrieved_ids: list[str]
    retrieved_text: str
    sources: dict[str, str]  # Valid cited guideline ID -> title
    system_record: dict[str, str]  # Raw CSV columns
    answer: AnswerOut
    flagged_citations: list[str]
    draft: Draft
    review: ReviewOut
    attempts: int
    pending_action: dict[str, object] | None
    human_decision: Literal["approve", "reject"] | None
    outcome: Outcome | None  # No final outcome while waiting for approval.
    user_message: str
    path: list[str]