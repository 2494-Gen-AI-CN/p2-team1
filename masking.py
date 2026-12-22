"""Mask contact details before input enters the graph or logs."""

import re

EMAIL = re.compile(r"[\w.%+'-]+@[\w-]+(?:\.[\w-]+)+")

# Keep standalone dates separate from nearby phone numbers.
DATE = r"\b(?:\d{4}[-.]\d{2}[-.]\d{2}|\d{2}[-.]\d{2}[-.]\d{4})\b"

# Seven or more digits, with optional country code, area code and extension.
PHONE = re.compile(
    rf"(?P<date>{DATE})|"
    r"(?<!\w)(?:\+[ \t]*)?\(?\d(?:[ \t().-]*\d){6,}"
    r"(?:[ \t]*(?:ext\.?|x)[ \t]*\d+)?(?!\w)",
    re.IGNORECASE,
)


def _mask_phone(match: re.Match[str]) -> str:
    return match.group("date") or "[PHONE]"


def mask(text: str) -> str:
    """Return masked text. Calling mask() twice gives the same result."""
    text = EMAIL.sub("[EMAIL]", text)
    return PHONE.sub(_mask_phone, text)
