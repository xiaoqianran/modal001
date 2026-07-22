# ---
# Web 暴露全表面：fastapi_endpoint / asgi_app / wsgi_app / web_server
#
# 部署: modal deploy apps/11_web_surface.py
# ---
"""四种把云端变成 URL 的方式（背下来）:

1. @modal.fastapi_endpoint  — 单函数 = 单 HTTP 端点（最快上手）
2. @modal.asgi_app          — 完整 FastAPI/Starlette
3. @modal.wsgi_app          — Flask 等 WSGI
4. @modal.web_server(port)  — 容器内已有监听端口（vLLM/Ollama）

还有 @app.server（低延迟 Server 原语，见官方 07_web/server.py）。
"""

from __future__ import annotations

import subprocess
import time

import modal

app = modal.App("modal101-web-surface")

image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install(
        "fastapi==0.115.14",
        "uvicorn==0.32.1",
        "flask==3.0.3",
        "pydantic==2.11.10",
    )
)


# ---------- 1) 单端点 ----------
@app.function(image=image)
@modal.fastapi_endpoint(method="GET", docs=True)
def ping():
    return {"ok": True, "via": "fastapi_endpoint"}


# ---------- 2) ASGI FastAPI（模块内构建会在远程 image 执行）----------
@app.function(image=image)
@modal.asgi_app()
def asgi():
    from fastapi import FastAPI

    web_asgi = FastAPI(title="modal101-asgi")

    @web_asgi.get("/hello")
    def hello():
        return {"ok": True, "via": "asgi_app"}

    return web_asgi


# ---------- 3) WSGI Flask ----------
@app.function(image=image)
@modal.wsgi_app()
def wsgi():
    from flask import Flask

    flask_app = Flask("modal101-wsgi")

    @flask_app.get("/hello")
    def flask_hello():
        return {"ok": True, "via": "wsgi_app"}

    return flask_app


# ---------- 4) web_server：子进程监听端口 ----------
PORT = 8000


@app.cls(image=image, scaledown_window=120)
class StaticServer:
    @modal.enter()
    def start(self):
        self.proc = subprocess.Popen(
            ["python", "-m", "http.server", str(PORT), "--bind", "0.0.0.0"],
            cwd="/tmp",
        )
        time.sleep(0.5)

    @modal.exit()
    def stop(self):
        if getattr(self, "proc", None):
            self.proc.terminate()

    @modal.web_server(port=PORT, startup_timeout=60)
    def serve(self):
        pass


@app.local_entrypoint()
def main():
    print("部署: modal deploy apps/11_web_surface.py")
    print("然后会看到多个 URL：ping / asgi / wsgi / StaticServer.serve")
