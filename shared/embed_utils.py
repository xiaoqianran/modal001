"""Embedding 请求/响应的纯逻辑：构造 payload、从多种服务响应中抽出向量。"""

from __future__ import annotations

from typing import Any


def build_embed_request(
    texts: str | list[str],
    *,
    model: str = "default",
) -> dict[str, Any]:
    """构造本项目 embedding API 的 JSON 请求体。

    支持单条字符串或字符串列表。
    """
    if isinstance(texts, str):
        inputs = [texts]
    else:
        inputs = list(texts)
    if not inputs:
        raise ValueError("texts 不能为空")
    if any(not isinstance(t, str) or not t.strip() for t in inputs):
        raise ValueError("每条文本必须是非空字符串")
    return {"inputs": inputs, "model": model}


def extract_embedding_vector(response_json: dict[str, Any] | list[Any]) -> list[float]:
    """从多种常见 embedding 响应格式中取出**第一条**非空向量。

    兼容：
    - 本项目: {"embeddings": [[...], ...], "dim": N}
    - OpenAI: {"data": [{"embedding": [...]}]}
    - TEI: 直接是 [[...], ...] 或 {"embeddings": ...}
    """
    if isinstance(response_json, list):
        if not response_json:
            raise ValueError("embedding 响应列表为空")
        first = response_json[0]
        if isinstance(first, list) and first and isinstance(first[0], (int, float)):
            return [float(x) for x in first]
        raise ValueError(f"无法解析 list 响应: {type(first)}")

    if not isinstance(response_json, dict):
        raise ValueError(f"期望 dict 或 list，得到 {type(response_json)}")

    if "embeddings" in response_json:
        emb = response_json["embeddings"]
        if not emb:
            raise ValueError("embeddings 字段为空")
        vec = emb[0]
        if not isinstance(vec, list) or not vec:
            raise ValueError("第一条 embedding 不是非空列表")
        return [float(x) for x in vec]

    if "data" in response_json:
        data = response_json["data"]
        if not data:
            raise ValueError("OpenAI data 为空")
        vec = data[0].get("embedding")
        if not isinstance(vec, list) or not vec:
            raise ValueError("OpenAI embedding 为空")
        return [float(x) for x in vec]

    raise ValueError(f"未知 embedding 响应键: {list(response_json.keys())}")
