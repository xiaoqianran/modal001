"""驱动 shared.openai_payloads。"""

import pytest

from shared.openai_payloads import build_chat_completion_payload, extract_chat_text


def test_build_payload_has_messages():
    p = build_chat_completion_payload("你好", model="llm", max_tokens=32)
    assert p["model"] == "llm"
    assert p["max_tokens"] == 32
    assert p["stream"] is False
    assert p["messages"][-1] == {"role": "user", "content": "你好"}
    assert p["messages"][0]["role"] == "system"


def test_build_rejects_empty():
    with pytest.raises(ValueError):
        build_chat_completion_payload("  ")


def test_extract_openai_message():
    text = extract_chat_text(
        {
            "choices": [
                {"message": {"role": "assistant", "content": "  世界  "}}
            ]
        }
    )
    assert text == "世界"


def test_extract_text_field():
    assert extract_chat_text({"text": "简答"}) == "简答"


def test_extract_empty_raises():
    with pytest.raises(ValueError):
        extract_chat_text({"choices": [{"message": {"content": ""}}]})
