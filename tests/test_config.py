"""shared.config 单元测试。"""

from shared.config import (
    DEFAULT_GPU,
    GPU_FALLBACK_ORDER,
    resolve_gpu,
    known_gpu,
    DEFAULT_LLM_MODEL,
    DEFAULT_EMBED_MODEL,
)


def test_default_gpu_is_l40s():
    assert DEFAULT_GPU == "L40S"
    assert "L40S" in GPU_FALLBACK_ORDER
    assert "A100-40GB" in GPU_FALLBACK_ORDER


def test_resolve_gpu():
    assert resolve_gpu(None) == "L40S"
    assert resolve_gpu("") == "L40S"
    assert resolve_gpu("A100-40GB") == "A100-40GB"
    assert resolve_gpu("  T4  ") == "T4"


def test_known_gpu():
    assert known_gpu("L40S")
    assert known_gpu("A100-80GB")
    assert not known_gpu("RTX4090")


def test_default_models_nonempty():
    assert "Qwen" in DEFAULT_LLM_MODEL or "Instruct" in DEFAULT_LLM_MODEL
    assert "sentence" in DEFAULT_EMBED_MODEL or "MiniLM" in DEFAULT_EMBED_MODEL
