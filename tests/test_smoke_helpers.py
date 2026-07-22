"""确保 smoke_call 依赖的真实模块路径可导入，且 payload 与响应解析串联。"""

from shared.embed_utils import build_embed_request, extract_embedding_vector
from shared.openai_payloads import build_chat_completion_payload, extract_chat_text


def test_embed_roundtrip_logic():
    req = build_embed_request(["a", "b"])
    # 模拟服务响应
    fake = {
        "embeddings": [[0.1] * 8, [0.2] * 8],
        "dim": 8,
        "count": 2,
    }
    vec = extract_embedding_vector(fake)
    assert len(vec) == 8
    assert req["inputs"] == ["a", "b"]


def test_chat_roundtrip_logic():
    req = build_chat_completion_payload("1+1?", max_tokens=16)
    fake = {
        "choices": [{"message": {"role": "assistant", "content": "2"}}],
    }
    assert extract_chat_text(fake) == "2"
    assert req["messages"][-1]["content"] == "1+1?"
