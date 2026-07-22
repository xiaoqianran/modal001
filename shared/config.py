"""全仓库共享默认配置（纯逻辑，可单测）。

账号 seachenxyt 实测可用: L40S / A100-40GB / A100-80GB / A10G / L4 / T4。
若某次调度失败，优先降级顺序见 GPU_FALLBACK_ORDER。
"""

from __future__ import annotations

# 默认训练/推理卡：显存大、账号已验证
DEFAULT_GPU = "L40S"

# 探测/降级顺序（贵 → 便宜）
GPU_FALLBACK_ORDER: tuple[str, ...] = (
    "L40S",
    "A100-40GB",
    "A100",
    "A100-80GB",
    "A10G",
    "L4",
    "T4",
)

# 常用小模型（公开、无需 HF token）
DEFAULT_LLM_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
DEFAULT_EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# 冷启动相关默认（秒）
DEFAULT_SCALEDOWN_WINDOW = 10 * 60
DEFAULT_TIMEOUT = 15 * 60

# 本 workspace 已部署服务名（App 名）
APP_NAMES = {
    "hello": "modal101-hello-url",
    "embedding": "modal101-embedding",
    "llm": "modal101-llm-openai",
    "mcp": "modal101-mcp",
    "rss": "modal101-rss",
    "map_spawn": "modal101-map-spawn",
    "cron": "modal101-cron-retries",
    "web": "modal101-web-surface",
}


def resolve_gpu(preferred: str | None = None) -> str:
    """返回要用的 GPU 字符串；空则 DEFAULT_GPU。"""
    g = (preferred or DEFAULT_GPU).strip()
    if not g:
        return DEFAULT_GPU
    return g


def known_gpu(name: str) -> bool:
    """是否在我们文档覆盖的 GPU 列表里。"""
    return name in GPU_FALLBACK_ORDER or name in {"H100", "H200", "any"}
