"""CSV lookup and task creation for the MigrateCheck workflow."""

import csv
import json
import uuid
from datetime import UTC, datetime

import config


def _load_csv() -> dict[str, dict]:
    with config.SYSTEMS_CSV.open(encoding="utf-8") as f:
        return {row["system_id"]: row for row in csv.DictReader(f)}


def _split_deps(raw: str) -> list[str]:
    return [
        d.strip()
        for d in raw.split(";")
        if d.strip() and d.strip().lower() != "none"
    ]


def lookup_system(system_id: str) -> dict:
    """Return the CSV row for system_id with dependencies as a list.

    Raises LookupError for unknown ids.
    """
    systems = _load_csv()
    if system_id not in systems:
        raise LookupError(f"System not found: {system_id!r}")
    row = dict(systems[system_id])
    row["dependencies"] = _split_deps(row.get("dependencies", ""))
    return row


def find_dependents(system_id: str) -> list[str]:
    """Return ids of systems that list system_id in their dependencies."""
    systems = _load_csv()
    return [
        sid
        for sid, row in systems.items()
        if system_id in _split_deps(row.get("dependencies", ""))
    ]


def create_assessment_task(
    system_id: str,
    strategy: str,
    rationale: str,
    cited_ids: list[str],
    hosting_region: str,
    conversation_id: str,
) -> dict:
    """Append a SIMULATED task record to data/tasks.jsonl and return it."""
    task = {
        "task_id": f"TASK-{uuid.uuid4().hex[:8].upper()}",
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "conversation_id": conversation_id,
        "system_id": system_id,
        "strategy": strategy,
        "rationale": rationale,
        "cited_ids": cited_ids,
        "hosting_region": hosting_region,
        "status": "SIMULATED",
    }
    tasks_file = config.ROOT / "data" / "tasks.jsonl"
    tasks_file.parent.mkdir(parents=True, exist_ok=True)
    with tasks_file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(task) + "\n")
    return task
