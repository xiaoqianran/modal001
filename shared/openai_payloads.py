"""OpenAI 兼容 chat/completions 请求与响应的纯逻辑。"""

from __future__ import annotations

from typing import Any


def build_chat_completion_payload(
    message: str,
    *,
    model: str = "llm",
    system: str | None = "你是一个简洁的中文助手。",
    max_tokens: int = 128,
    temperature: float = 0.2,
    stream: bool = False,
) -> dict[str, Any]:
    """构造标准 OpenAI chat/completions 请求体。"""
    if not message or not str(message).strip():
        raise ValueError("message 不能为空")
    messages: list[dict[str, str]] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": str(message).strip()})
    return {
        "model": model,
        "messages": messages,
        "max_tokens": int(max_tokens),
        "temperature": float(temperature),
        "stream": bool(stream),
    }


def extract_chat_text(response_json: dict[str, Any]) -> str:
    """从 OpenAI 兼容 chat/completions JSON 中提取生成文本。"""
    if not isinstance(response_json, dict):
        raise ValueError("响应必须是 dict")

    # 标准 OpenAI 格式
    choices = response_json.get("choices")
    if isinstance(choices, list) and choices:
        c0 = choices[0]
        if isinstance(c0, dict):
            msg = c0.get("message") or {}
            if isinstance(msg, dict) and msg.get("content"):
                text = str(msg["content"]).strip()
                if text:
                    return text
            # 部分兼容接口用 text 字段
            if c0.get("text"):
                text = str(c0["text"]).strip()
                if text:
                    return text

    # 简化自研格式
    if response_json.get("text"):
        text = str(response_json["text"]).strip()
        if text:
            return text

    raise ValueError(f"响应中没有非空生成文本: keys={list(response_json.keys())}")
