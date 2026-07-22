"""结构/入口自检：确保可部署脚本含 Web 装饰器与关键字符串（真实读仓库文件）。"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APPS = ROOT / "apps"


def _read(name: str) -> str:
    p = APPS / name
    assert p.is_file(), f"缺少应用文件: {p}"
    return p.read_text(encoding="utf-8")


def test_hello_has_asgi_and_chinese_docs_hint():
    src = _read("01_hello_url.py")
    assert "@modal.asgi_app()" in src
    assert "modal deploy" in src
    assert "FastAPI" in src


def test_embedding_exposes_embed_route():
    src = _read("02_embedding_api.py")
    assert '@web.post("/embed")' in src
    assert "@modal.asgi_app()" in src
    assert "ENTRYPOINT" in src  # Docker 路线注释


def test_llm_openai_compatible_paths():
    src = _read("03_llm_openai_api.py")
    assert "/v1/chat/completions" in src
    assert "scaledown_window" in src
    assert "GPU" in src


def test_vllm_docker_pattern_clears_entrypoint():
    src = _read("03b_llm_vllm_docker.py")
    assert ".entrypoint([])" in src
    assert "@modal.web_server" in src
    assert "vllm" in src.lower()


def test_mcp_and_rss_exist():
    mcp = _read("04_mcp_tools.py")
    assert "FastMCP" in mcp or "fastmcp" in mcp
    assert "streamable-http" in mcp
    rss = _read("05_rss_summarizer.py")
    assert "schedule" in rss
    assert "feedparser" in rss or "fetch_feed" in rss


def test_chinese_docs_cover_core_topics():
    docs = ROOT / "docs"
    names = {p.name for p in docs.glob("*.md")}
    for required in [
        "00-SDK全景索引.md",
        "01-心智模型.md",
        "02-Web-URL与FastAPI.md",
        "03-Docker与GPU.md",
        "04-冷启动与成本.md",
        "05-对接Claude-Code.md",
        "06-排错手册.md",
        "07-并行map与spawn.md",
        "08-存储与密钥.md",
        "09-调度重试并发.md",
        "10-Sandbox与Tunnel.md",
        "11-调用形态与lookup.md",
        "12-GPU账号与配额.md",
        "13-全量测试报告.md",
    ]:
        assert required in names, f"缺少文档 {required}"
    mind = (docs / "01-心智模型.md").read_text(encoding="utf-8")
    for kw in ["asgi_app", "Volume", "deploy", "冷启动", "Image"]:
        assert kw in mind, f"心智模型文档缺关键字 {kw}"
    panorama = (docs / "00-SDK全景索引.md").read_text(encoding="utf-8")
    for kw in ["Sandbox", "Dict", "Queue", "Cron", "web_server", "Secret"]:
        assert kw in panorama


def test_extended_sdk_apps_exist():
    for name in [
        "06_map_spawn.py",
        "07_image_recipes.py",
        "08_secret_volume_dict_queue.py",
        "09_cron_and_retries.py",
        "10_concurrent_batched.py",
        "11_web_surface.py",
        "12_tunnel_sandbox.py",
        "13_cls_parameters.py",
        "14_gpu_matrix.py",
        "15_lifecycle_hooks.py",
        "16_deploy_lookup.py",
    ]:
        text = _read(name)
        assert "modal" in text
        assert "app" in text.lower()


def test_llm_defaults_to_l40s():
    src = _read("03_llm_openai_api.py")
    assert 'GPU = "L40S"' in src


def test_gpu_matrix_includes_a100():
    src = _read("14_gpu_matrix.py")
    for g in ("L40S", "A100-40GB", "A100-80GB", "A10G"):
        assert g in src


def test_full_suite_script_exists():
    p = ROOT / "scripts" / "run_full_suite.py"
    assert p.is_file()
    text = p.read_text(encoding="utf-8")
    assert "modal-light" in text
    assert "gpu" in text

