"""Build a migration assessment draft for a given system."""

import re

from langchain_aws import ChatBedrockConverse

import config
from retriever import retrieve
from state import Draft, State
from tools import lookup_system

SYS_RE = re.compile(r"\bSYS-\d{3}\b")

_RULES = """You are a migration assessor. Given the system record and guideline passages,
produce a structured migration assessment.

Choose the best strategy from: retire, rehost, replatform, refactor, rebuild.
Set hosting_region to "in_country" for regulated systems (GL-016 requires it).
Cite only guideline IDs that directly support your recommendation.
Include an effort band (S / M / L / XL) in the rationale, as described in GL-023.
On a retry, address the reviewer feedback before recommitting to a strategy."""


def _load_guideline(gl_id: str) -> tuple[str, str] | None:
    """Load a guideline doc, stripping YAML front matter."""
    path = config.DOCS_DIR / f"{gl_id}.md"
    if not path.exists():
        return None
    raw = path.read_text(encoding="utf-8")
    title = gl_id
    if raw.startswith("---"):
        end = raw.find("---", 3)
        if end != -1:
            front = raw[3:end]
            for line in front.splitlines():
                if line.strip().startswith("title:"):
                    title = line.split(":", 1)[1].strip().strip('"')
                    break
            raw = raw[end + 3:].strip()
    return f"[{gl_id}] {title}\n{raw}", title


def _enrich_evidence(evidence: dict, extra_ids: list[str]) -> dict:
    """Add named guideline docs to evidence if not already present."""
    ids = list(evidence.get("retrieved_ids", []))
    titles = dict(evidence.get("titles", {}))
    passages_parts = [evidence.get("retrieved_text", "")]

    for gl_id in extra_ids:
        if gl_id not in ids:
            result = _load_guideline(gl_id)
            if result:
                passage, title = result
                ids.append(gl_id)
                titles[gl_id] = title
                passages_parts.append(passage)

    return {
        "retrieved_ids": ids,
        "retrieved_text": "\n\n".join(p for p in passages_parts if p),
        "titles": titles,
    }


def build_draft(state: State) -> dict:
    path = state.get("path", []) + ["worker"]

    # Find system id in current message, then fall back to history
    ids = SYS_RE.findall(state["masked_message"])
    if not ids:
        for turn in reversed(state.get("history", [])):
            ids = SYS_RE.findall(turn.get("content", ""))
            if ids:
                break

    if not ids:
        return {
            "outcome": "needs_details",
            "user_message": "Please provide the system ID (e.g. SYS-004) so I can run the assessment.",
            "path": path,
        }

    system_id = ids[0]
    try:
        system_record = lookup_system(system_id)
    except LookupError as exc:
        return {"outcome": "error", "user_message": str(exc), "path": path}

    # Retrieve guideline evidence
    query = f"migration strategy for {system_record['name']}"
    if system_record.get("data_class") == "regulated":
        query += " regulated data residency"
    evidence = retrieve(query)
    if "outcome" in evidence:
        return {**evidence, "path": path}

    # Always inject GL-003 (strategy boundary) and GL-016 for regulated systems
    extra_ids = ["GL-003"]
    if system_record.get("data_class") == "regulated":
        extra_ids.insert(0, "GL-016")
    evidence = _enrich_evidence(evidence, extra_ids)

    # Build retry context from previous reviewer feedback
    feedback_block = ""
    review = state.get("review")
    if review and not review.approved:
        issues_text = "; ".join(review.issues)
        feedback_block = (
            f"\n\nPrevious reviewer feedback: {review.feedback}"
            f"\nIssues to address: {issues_text}"
        )

    history = state.get("history", [])[-4:]
    history_text = "\n".join(f"{t['role']}: {t['content']}" for t in history)
    system_lines = "\n".join(f"{k}: {v}" for k, v in system_record.items())

    model = ChatBedrockConverse(
        model_id=config.CHAT_MODEL_ID,
        region_name=config.AWS_REGION,
        credentials_profile_name=config.AWS_PROFILE,
        temperature=0,
    )

    prompt = (
        f"System record:\n{system_lines}\n\n"
        f"Guidelines:\n{evidence['retrieved_text']}\n\n"
        f"Conversation:\n{history_text}\n\n"
        f"Request: {state['masked_message']}"
        f"{feedback_block}"
    )

    try:
        raw: Draft = model.with_structured_output(Draft).invoke(
            [("system", _RULES), ("human", prompt)]
        )
    except Exception:
        return {
            "outcome": "error",
            "user_message": "Assessment model call failed. Check Bedrock access.",
            "path": path,
        }

    # Force correct system_id and required citations
    cited = list(dict.fromkeys(raw.cited_ids))
    if system_record.get("data_class") == "regulated" and "GL-016" not in cited:
        cited.append("GL-016")
    if raw.strategy == "rehost" and "GL-003" not in cited:
        cited.append("GL-003")

    draft = Draft(
        system_id=system_id,
        strategy=raw.strategy,
        rationale=raw.rationale,
        cited_ids=cited,
        hosting_region=raw.hosting_region,
    )

    pending_action = {
        "system_id": system_id,
        "system_name": system_record["name"],
        "strategy": draft.strategy,
        "rationale": draft.rationale,
        "cited_ids": draft.cited_ids,
        "hosting_region": draft.hosting_region,
    }

    attempts = state.get("attempts", 0) + 1
    return {
        "system_record": system_record,
        "retrieved_ids": evidence["retrieved_ids"],
        "retrieved_text": evidence["retrieved_text"],
        "draft": draft,
        "pending_action": pending_action,
        "attempts": attempts,
        "path": path,
    }
