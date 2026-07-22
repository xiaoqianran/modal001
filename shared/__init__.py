"""可单元测试的纯逻辑模块（不依赖 Modal 运行时）。"""

from .config import (
    DEFAULT_GPU,
    DEFAULT_LLM_MODEL,
    DEFAULT_EMBED_MODEL,
    GPU_FALLBACK_ORDER,
    resolve_gpu,
    known_gpu,
)
from .embed_utils import extract_embedding_vector, build_embed_request
from .openai_payloads import build_chat_completion_payload, extract_chat_text
from .rss_utils import normalize_feed_entries, format_summary_record

__all__ = [
    "DEFAULT_GPU",
    "DEFAULT_LLM_MODEL",
    "DEFAULT_EMBED_MODEL",
    "GPU_FALLBACK_ORDER",
    "resolve_gpu",
    "known_gpu",
    "extract_embedding_vector",
    "build_embed_request",
    "build_chat_completion_payload",
    "extract_chat_text",
    "normalize_feed_entries",
    "format_summary_record",
]
