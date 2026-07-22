# ---
# 云端 Embedding HTTP API —— 本机 curl / Python 直接调向量。
#
# 部署:  modal deploy apps/02_embedding_api.py
# 调用:  curl -X POST $URL/embed -H 'Content-Type: application/json' \
#          -d '{"inputs":["hello modal"]}'
# ---
"""Embedding 服务：pip + sentence-transformers + 模块级 FastAPI。

关键心智:
  - 没有 @modal.asgi_app = 没有本机可 curl 的 URL
  - modal deploy 后打印的 https://...modal.run 才是地址
  - Docker/TEI 路线见文件底部注释与 docs/03-Docker与GPU.md
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import modal
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

APP_ROOT = Path(__file__).resolve().parent.parent
MINUTES = 60
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"  # 384 维公开小模型

model_cache = modal.Volume.from_name("modal101-embed-cache", create_if_missing=True)

image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install(
        "fastapi==0.115.14",
        "uvicorn[standard]==0.32.1",
        "pydantic==2.11.10",
        "sentence-transformers==3.4.1",
        "torch==2.5.1",
        "numpy",
    )
    .env({"HF_HOME": "/models", "TRANSFORMERS_CACHE": "/models"})
    .add_local_dir(str(APP_ROOT / "shared"), remote_path="/root/shared")
)

app = modal.App("modal101-embedding", image=image)

# 模块级 FastAPI（与官方 07_web/fastapi_app.py 同一模式，最稳）
web = FastAPI(title="Modal101 Embedding", version="1.0")


@web.get("/")
async def root():
    return {
        "service": "modal101-embedding",
        "endpoints": ["/health", "POST /embed"],
        "model": MODEL_NAME,
    }


@web.get("/health")
async def health():
    return {"status": "ok", "model": MODEL_NAME}


@web.post("/embed")
async def embed_http(request: Request):
    """接受 {"inputs": "文本" | ["文本", ...]}，返回 embeddings 向量列表。"""
    try:
        payload: dict[str, Any] = await request.json()
    except Exception as e:
        raise HTTPException(400, f"JSON 解析失败: {e}") from e

    raw = payload.get("inputs")
    if isinstance(raw, str):
        texts = [raw]
    elif isinstance(raw, list):
        texts = raw
    else:
        raise HTTPException(400, "需要 inputs: string 或 string[]")

    texts = [t.strip() for t in texts if isinstance(t, str) and t.strip()]
    if not texts:
        raise HTTPException(400, "inputs 不能为空")

    # 调到 Embedder 容器（可能冷启动几十秒～几分钟）
    vectors = Embedder().embed.remote(texts)
    if not vectors or not vectors[0]:
        raise HTTPException(500, "模型返回空向量")

    return JSONResponse(
        {
            "embeddings": vectors,
            "dim": len(vectors[0]),
            "model": MODEL_NAME,
            "count": len(vectors),
        }
    )


@app.cls(
    cpu=2.0,
    memory=4096,
    volumes={"/models": model_cache},
    scaledown_window=5 * MINUTES,
    timeout=10 * MINUTES,
)
class Embedder:
    """@modal.enter 时加载模型一次；请求只做 encode。"""

    @modal.enter()
    def load(self):
        from sentence_transformers import SentenceTransformer

        print(f"Loading embedding model: {MODEL_NAME}")
        self.model = SentenceTransformer(MODEL_NAME, cache_folder="/models")
        _ = self.model.encode(["warmup"], show_progress_bar=False)
        print("Embedder ready")

    @modal.method()
    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = self.model.encode(
            texts, show_progress_bar=False, normalize_embeddings=True
        )
        return [v.tolist() for v in vectors]


@app.function(scaledown_window=5 * MINUTES, timeout=10 * MINUTES)
@modal.asgi_app()
def api():
    """挂载模块级 FastAPI → 公网 HTTPS。"""
    return web


@app.local_entrypoint()
def main():
    print("部署: modal deploy apps/02_embedding_api.py")
    print("请求: curl -s -X POST $URL/embed -H 'Content-Type: application/json' \\")
    print('        -d \'{"inputs":["hello modal embedding"]}\'')


# ---------------------------------------------------------------------------
# Docker / TEI 路线（生产可切换，勿与上面同时启用）:
#
# tei_image = (
#     modal.Image.from_registry(
#         "ghcr.io/huggingface/text-embeddings-inference:cpu-1.5",
#         add_python="3.11",
#     )
#     .entrypoint([])  # ★ 清空 ENTRYPOINT
#     .uv_pip_install("httpx", "fastapi")
# )
# 在 @modal.enter 里: subprocess.Popen(["text-embeddings-router", "--model-id", ...])
# 再用 @modal.web_server(port=80) 或 ASGI 反代。
# ---------------------------------------------------------------------------
