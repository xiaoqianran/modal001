# ---
# 最小可部署示例：证明「本地 curl 到 Modal HTTPS URL」的完整路径。
#
# 部署:  modal deploy apps/01_hello_url.py
# 开发:  modal serve apps/01_hello_url.py
# 一次性: modal run apps/01_hello_url.py
# ---
"""Hello URL —— 理解「为什么需要 FastAPI / ASGI 才能拿到可调用地址」。

心智模型（务必记住）:
1. `modal.App` + `@app.function` 只能让 **Python 调 Python**（SDK / .remote()）。
2. 要从本机 curl / 浏览器 / Claude Code 访问，必须加 **Web 装饰器**:
   - `@modal.fastapi_endpoint`  单端点最简单
   - `@modal.asgi_app`          完整 FastAPI 应用（多路由）
   - `@modal.web_server` / `@app.server`  把容器内某端口转到公网
3. `modal deploy` 会打印 `https://....modal.run` —— 这才是「可调用地址」。
"""

from typing import Optional

import modal
from fastapi import FastAPI, Header
from pydantic import BaseModel

# 镜像：钉版本，避免 fastapi/starlette 漂移；fastapi_endpoint/asgi 都需显式安装
image = modal.Image.debian_slim(python_version="3.12").uv_pip_install(
    "fastapi==0.115.14",
    "uvicorn[standard]==0.32.1",
    "pydantic==2.11.10",
)

app = modal.App("modal101-hello-url", image=image)

# 普通 FastAPI 应用 —— 和你在自己电脑写的一样
web = FastAPI(title="Modal101 Hello", description="证明本机可 curl 的最小服务")


class EchoIn(BaseModel):
    message: str = "你好 Modal"


@web.get("/")
async def root(user_agent: Optional[str] = Header(None)):
    """GET 根路径：浏览器打开就能看到。"""
    return {
        "ok": True,
        "message": "Hello from Modal! 你已经从本机打到了云端。",
        "user_agent": user_agent,
        "hint": "试试 POST /echo 和 GET /health",
    }


@web.get("/health")
async def health():
    return {"status": "ok"}


@web.post("/echo")
async def echo(body: EchoIn):
    return {"echo": body.message, "length": len(body.message)}


@app.function(
    # 空闲多久缩容到 0（秒）。小服务可以短一点省钱。
    scaledown_window=60,
)
@modal.asgi_app()
def fastapi_app():
    """把上面的 FastAPI 挂到公网 HTTPS。

    部署后 Modal 会分配类似:
    https://seachenxyt--modal101-hello-url-fastapi-app.modal.run
    """
    return web


@app.local_entrypoint()
def main():
    """modal run：提示 deploy；也可直接对已部署 URL 自检（若已 deploy）。"""
    print("请用以下命令拿到固定 URL:")
    print("  modal deploy apps/01_hello_url.py")
    print("然后:")
    print("  curl <URL>/")
    print(
        "  curl -X POST <URL>/echo -H 'Content-Type: application/json' "
        "-d '{\"message\":\"hi\"}'"
    )
    print("冒烟脚本: python scripts/smoke_call.py --kind hello --url <URL> --log /tmp/h.log")
