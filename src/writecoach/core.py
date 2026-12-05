"""Prompting, validation and alignment of suggested edits."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Literal

from .grok_client import GrokClient, GrokError

Tone = Literal["keep", "formal", "casual", "persuasive"]
MAX_CHARS = 8000
CHANGE_TYPES = {"grammar", "spelling", "punctuation", "clarity", "word choice", "tone", "conciseness"}

TONE_GUIDE = {
    "formal": "Rewrite in a formal, professional tone (business email, cover letter, academic writing). Avoid slang and contractions.",
    "casual": "Rewrite in a friendly, casual tone (text to a friend, social media, informal email) without becoming sloppy.",
    "persuasive": "Rewrite to be persuasive and confident (sales copy, pitches, op-eds): strong verbs, clear benefits, a clear call to action. Do not exaggerate or invent claims.",
    "keep": "Keep the current tone; only fix errors and improve clarity.",
}

SYSTEM_PROMPT = """You are a careful American English editor. You fix grammar, spelling, punctuation, \
word choice, clarity and tone, and you explain every change briefly in plain English.
Reply ONLY with JSON in this format:
{"corrected": "<the full improved text>",
 "changes": [{"original": "<exact excerpt from the user's text>", "replacement": "<new text>",
              "type": "grammar|spelling|punctuation|clarity|word choice|tone|conciseness",
              "explanation": "<short explanation>"}]}
"original" must be an exact substring of the user's text. Do not invent changes. Use US spelling and conventions."""


@dataclass
class Change:
    original: str
    replacement: str
    type: str
    explanation: str
    start: int = -1
    end: int = -1

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Review:
    original: str
    corrected: str
    tone: str
    changes: list[Change]

    def to_dict(self) -> dict[str, Any]:
        return {
            "original": self.original,
            "corrected": self.corrected,
            "tone": self.tone,
            "changes": [c.to_dict() for c in self.changes],
            "stats": change_stats(self.changes),
        }


def validate_input(text: str, tone: str) -> str:
    text = (text or "").strip()
    if not text:
        raise ValueError("The text is empty.")
    if len(text) > MAX_CHARS:
        raise ValueError(f"The text is too long (max {MAX_CHARS} characters).")
    if tone not in TONE_GUIDE:
        raise ValueError(f"Unknown tone: {tone!r}. Choose formal, casual, persuasive or keep.")
    return text


def build_messages(text: str, tone: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Tone: {TONE_GUIDE[tone]}\n\nText:\n\"\"\"\n{text}\n\"\"\""},
    ]


def align_changes(text: str, raw_changes: list[Any]) -> list[Change]:
    """Validate model changes and locate each one in the original text.

    Changes whose ``original`` is not found are dropped (the model hallucinated).
    Overlapping changes are resolved by keeping the first one in reading order.
    Repeated snippets are matched left-to-right so each occurrence is used once.
    """
    located: list[Change] = []
    cursor_by_snippet: dict[str, int] = {}
    for item in raw_changes or []:
        if not isinstance(item, dict):
            continue
        original = str(item.get("original", ""))
        replacement = str(item.get("replacement", ""))
        if not original or original == replacement:
            continue
        ctype = str(item.get("type", "clarity")).lower().strip()
        if ctype not in CHANGE_TYPES:
            ctype = "clarity"
        start = text.find(original, cursor_by_snippet.get(original, 0))
        if start == -1:
            start = text.find(original)
        if start == -1:
            continue
        cursor_by_snippet[original] = start + len(original)
        located.append(Change(original, replacement, ctype, str(item.get("explanation", "")).strip(),
                              start, start + len(original)))
    located.sort(key=lambda c: c.start)
    result: list[Change] = []
    last_end = -1
    for c in located:
        if c.start >= last_end:
            result.append(c)
            last_end = c.end
    return result


def apply_changes(text: str, changes: list[Change]) -> str:
    """Apply aligned changes to the original text (used as a fallback for ``corrected``)."""
    out, pos = [], 0
    for c in sorted(changes, key=lambda c: c.start):
        out.append(text[pos:c.start])
        out.append(c.replacement)
        pos = c.end
    out.append(text[pos:])
    return "".join(out)


def change_stats(changes: list[Change]) -> dict[str, int]:
    stats: dict[str, int] = {}
    for c in changes:
        stats[c.type] = stats.get(c.type, 0) + 1
    return stats


def review_text(text: str, tone: str = "keep", client: GrokClient | None = None) -> Review:
    text = validate_input(text, tone)
    client = client or GrokClient()
    data = client.chat_json(build_messages(text, tone))
    if not isinstance(data, dict):
        raise GrokError("Unexpected JSON from model")
    changes = align_changes(text, data.get("changes", []))
    corrected = str(data.get("corrected") or "").strip() or apply_changes(text, changes)
    return Review(text, corrected, tone, changes)
