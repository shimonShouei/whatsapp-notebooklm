import re


# Matches lines like: [DD/MM/YYYY, HH:MM:SS] Sender: Message
_CHAT_LINE_RE = re.compile(
    r"^\[?\d{1,2}/\d{1,2}/\d{2,4},?\s+\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM|am|pm)?\]?\s*-?\s*"
)

_MEDIA_PLACEHOLDER_RE = re.compile(r"<Media omitted>", re.IGNORECASE)

# System messages that WhatsApp inserts (not from a user)
_SYSTEM_PATTERNS = [
    "Messages and calls are end-to-end encrypted",
    "created group",
    "added you",
    "changed the subject",
    "changed this group",
    "changed the group description",
    "left",
    "removed",
    "joined using this group",
    "security code changed",
    "disappeared",
    "You were added",
]


def _is_system_message(text: str) -> bool:
    lower = text.lower()
    return any(p.lower() in lower for p in _SYSTEM_PATTERNS)


def parse_whatsapp_chat(raw_text: str) -> str:
    """Parse a WhatsApp chat export into clean readable text.

    Strips timestamps, media placeholders, and system messages.
    Returns a plain-text conversation suitable as a NotebookLM source.
    """
    lines: list[str] = []

    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue

        # Skip media-only lines
        if _MEDIA_PLACEHOLDER_RE.search(line):
            continue

        # Remove the timestamp prefix if present
        cleaned = _CHAT_LINE_RE.sub("", line)
        if not cleaned.strip():
            continue

        # Skip system messages
        if _is_system_message(cleaned):
            continue

        lines.append(cleaned)

    return "\n".join(lines)
