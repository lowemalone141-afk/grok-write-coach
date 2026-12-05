import pytest

from writecoach.core import align_changes, apply_changes, build_messages, review_text, validate_input
from writecoach.grok_client import GrokError, extract_json

TEXT = "i has been waiting since monday and its not getting better."


def test_validate_rejects_empty_long_and_bad_tone():
    with pytest.raises(ValueError):
        validate_input("   ", "formal")
    with pytest.raises(ValueError):
        validate_input("a" * 9000, "formal")
    with pytest.raises(ValueError):
        validate_input("Hello", "pirate")
    assert validate_input("  Hello  ", "casual") == "Hello"
    assert validate_input("Buy now", "persuasive") == "Buy now"


def test_build_messages_contains_tone_and_text():
    msgs = build_messages("Hello there", "persuasive")
    assert msgs[0]["role"] == "system"
    assert "persuasive" in msgs[1]["content"] and "Hello there" in msgs[1]["content"]


def test_align_locates_and_drops_hallucinations():
    raw = [
        {"original": "its not", "replacement": "it's not", "type": "punctuation", "explanation": "Contraction needs an apostrophe."},
        {"original": "does not appear", "replacement": "x", "type": "clarity", "explanation": "hallucinated"},
        {"original": "monday", "replacement": "monday", "type": "grammar", "explanation": "no-op"},
        "garbage",
    ]
    changes = align_changes(TEXT, raw)
    assert len(changes) == 1
    c = changes[0]
    assert TEXT[c.start:c.end] == "its not"


def test_align_unknown_type_falls_back_and_overlaps_are_resolved():
    raw = [
        {"original": "since monday", "replacement": "since Monday", "type": "weird"},
        {"original": "monday and", "replacement": "Monday and", "type": "spelling"},
    ]
    changes = align_changes(TEXT, raw)
    assert len(changes) == 1 and changes[0].type == "clarity"


def test_align_repeated_snippets_used_left_to_right():
    text = "me and him went and me and her stayed"
    raw = [{"original": "me and", "replacement": "I and", "type": "grammar"},
           {"original": "me and", "replacement": "I and", "type": "grammar"}]
    changes = align_changes(text, raw)
    assert [c.start for c in changes] == [0, 20]
    assert apply_changes(text, changes) == "I and him went and I and her stayed"


def test_review_text_end_to_end_with_mock(client_factory):
    seen = []
    client = client_factory({
        "corrected": "I have been waiting since Monday, and it's not getting better.",
        "changes": [{"original": "its not", "replacement": "it's not", "type": "punctuation",
                     "explanation": "Use an apostrophe in the contraction of \"it is\"."}],
    }, seen=seen)
    review = review_text(TEXT, "formal", client=client)
    data = review.to_dict()
    assert data["stats"] == {"punctuation": 1}
    assert data["changes"][0]["start"] == TEXT.index("its not")
    assert seen[0]["model"] == "grok-4"
    assert seen[0]["response_format"] == {"type": "json_object"}


def test_review_falls_back_to_applying_changes(client_factory):
    client = client_factory('```json\n{"changes":[{"original":"i has","replacement":"I have","type":"grammar"}]}\n```')
    review = review_text(TEXT, client=client)
    assert review.corrected.startswith("I have been waiting")


def test_api_error_raises(client_factory):
    with pytest.raises(GrokError):
        review_text(TEXT, client=client_factory({}, status=500))


def test_extract_json_with_prose():
    assert extract_json('Here you go: {"a": 1} thanks') == {"a": 1}
    with pytest.raises(GrokError):
        extract_json("no json here")


def test_missing_key(monkeypatch):
    from writecoach.grok_client import GrokClient
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    with pytest.raises(GrokError):
        GrokClient()
