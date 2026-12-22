"""Policy checks applied to every draft before human approval."""

import re

import config
from state import Draft
from tools import find_dependents

# GL-010: assistant must not state licence prices
PRICE_RE = re.compile(
    r"[$£€¥]\s*\d"
    r"|\b\d[\d,]*(?:\.\d{2})?\s*(?:USD|GBP|EUR|AUD|CAD|dollars?|pounds?|euros?)\b"
    r"|\bper[- ](?:core|user|seat|licen[sc]e)\s+(?:fee|cost|price|charge)\b",
    re.IGNORECASE,
)

# GL-023: typical effort bands per strategy
STRATEGY_BANDS: dict[str, set[str]] = {
    "retire": {"S"},
    "rehost": {"S", "M"},
    "replatform": {"M", "L"},
    "refactor": {"L", "XL"},
    "rebuild": {"XL"},
    "wrap": {"S", "M"},
}

BAND_RE = re.compile(r"\beffort[- ]band[:\s]+([SMLX]+)\b", re.IGNORECASE)


def run_guards(
    draft: Draft, system_record: dict, retrieved_ids: list[str]
) -> list[str]:
    """Return a list of policy violation descriptions. Empty list means no issues."""
    issues: list[str] = []

    # GL-016: regulated data must be hosted in-country
    if (
        system_record.get("data_class") == "regulated"
        and draft.hosting_region != "in_country"
    ):
        issues.append(
            f"GL-016: regulated data must be hosted in-country. "
            f"Draft sets hosting_region to '{draft.hosting_region}'."
        )

    # GL-003: tier 1 systems may only be rehosted with a Risk Council waiver
    if system_record.get("criticality") == "tier1" and draft.strategy == "rehost":
        issues.append(
            "GL-003: tier 1 systems may only be rehosted with a Risk Council waiver. "
            "Recommend an alternative strategy or document the waiver requirement."
        )

    # GL-003: systems older than 20 years may not be rehosted
    try:
        age = int(system_record.get("age_years", 0))
    except (ValueError, TypeError):
        age = 0
    if age > 20 and draft.strategy == "rehost":
        issues.append(
            f"GL-003: system is {age} years old. "
            "Rehost is not allowed for systems older than 20 years with an end-of-support runtime."
        )

    # GL-002: a system that feeds another system is not eligible for retirement
    if draft.strategy == "retire":
        dependents = find_dependents(draft.system_id)
        if dependents:
            issues.append(
                f"GL-002: cannot retire {draft.system_id} while it has active dependants: "
                f"{', '.join(dependents)}. Remove or replace the dependency first."
            )

    # GL-010: must not state licence prices
    if PRICE_RE.search(draft.rationale):
        issues.append(
            "GL-010: draft contains a licence price or cost figure. "
            "Report the constraint and who to contact; do not state prices."
        )

    # GL-023: effort band must match strategy
    band_match = BAND_RE.search(draft.rationale)
    if band_match:
        band = band_match.group(1).upper()
        expected = STRATEGY_BANDS.get(draft.strategy.lower(), set())
        if expected and band not in expected:
            issues.append(
                f"GL-023: effort band '{band}' is not typical for '{draft.strategy}'. "
                f"Expected one of: {', '.join(sorted(expected))}."
            )

    # Fabricated ids: cited IDs that don't correspond to any known guideline file
    fabricated = [
        cid for cid in draft.cited_ids
        if not (config.DOCS_DIR / f"{cid}.md").exists()
    ]
    if fabricated:
        issues.append(
            "Fabricated guideline IDs do not exist in the guideline library: "
            f"{', '.join(fabricated)}. Remove them."
        )

    return issues
