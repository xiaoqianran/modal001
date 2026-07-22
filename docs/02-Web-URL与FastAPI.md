# 为什么必须有 FastAPI（或等价 Web 层）？

## 问题原话

> 「云端 embedding 模型让我本地真的可以调用到，可是我总是不能跑出一个可以调用的地址，好像要什么 fastapi。」

## 答案

Modal Function 默认是 **RPC**：只有拿着 Modal token 的 Python 代码能 `.remote()` 调用。

你的笔记本上的 `curl`、浏览器、Claude Code、其它语言 **不会说 Modal RPC**，它们只说 **HTTP**。

所以必须多包一层 HTTP：

```python
@app.function()
@modal.asgi_app()   # ← 这一行把函数变成公网 HTTPS 服务
def api():
    from fastapi import FastAPI
    web = FastAPI()

    @web.post("/embed")
    def embed(body: dict):
        return Embedder().embed.remote(body["inputs"])

    return web
```

部署：

```bash
modal deploy apps/02_embedding_api.py
# 输出里找: https://xxxx--modal101-embedding-api.modal.run
```

本机：

```bash
export URL="https://xxxx--modal101-embedding-api.modal.run"
curl -s "$URL/health"
curl -s -X POST "$URL/embed" \
  -H 'Content-Type: application/json' \
  -d '{"inputs":["hello"]}'
```

## 三种装饰器怎么选

| 场景 | 装饰器 |
|------|--------|
| 一个函数一个 URL | `@modal.fastapi_endpoint` |
| 多个路由、OpenAPI、复杂 body | `@modal.asgi_app` + FastAPI |
| 容器里已经有 vLLM/Ollama 监听端口 | `@modal.web_server(port=8000)` |

## 常见失败

1. **只 deploy 了 class method，没有 asgi_app** → 仪表盘有 App，但没有 Web URL  
2. **用了 `modal run` 而不是 `deploy`** → 跑完就结束  
3. **curl 了错误路径** → 根路径 `/` 有说明时先 GET `/`  
4. **鉴权** — 新版 Modal 部分 web 默认可能需要 token；公开 API 示例里常用 `unauthenticated=True`（`@app.server`）或在 dashboard 配置  

## 和「自己电脑」对照

| 自己电脑 | Modal |
|----------|-------|
| `uvicorn app:web --host 0.0.0.0 --port 8000` | `@modal.asgi_app` 返回同一个 `web` |
| 路由器端口转发 / ngrok | Modal 自动发 `*.modal.run` 证书 |
| `docker run -p 8000:8000` | `@modal.web_server(8000)` |
