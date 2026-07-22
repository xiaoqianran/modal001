# 当前已部署 URL（profile: seachenxyt）

> `modal profile current` 应为 `seachenxyt`。

## 核心服务

| 服务 | URL |
|------|-----|
| Hello | https://seachenxyt--modal101-hello-url-fastapi-app.modal.run |
| Embedding | https://seachenxyt--modal101-embedding-api.modal.run |
| **LLM (L40S)** | https://seachenxyt--modal101-llm-openai-api.modal.run |
| MCP | https://seachenxyt--modal101-mcp-web.modal.run |
| Cron heartbeats | https://seachenxyt--modal101-cron-retries-recent-heartbeats.modal.run |

## Web 四件套（apps/11）

| 端点 | URL |
|------|-----|
| fastapi_endpoint ping | https://seachenxyt--modal101-web-surface-ping.modal.run |
| asgi /hello | https://seachenxyt--modal101-web-surface-asgi.modal.run/hello |
| wsgi /hello | https://seachenxyt--modal101-web-surface-wsgi.modal.run/hello |
| web_server | https://seachenxyt--modal101-web-surface-staticserver-serve.modal.run |

## GPU 状态

**L40S 可用**（新 token 后实测 `NVIDIA L40S`）。详见 `docs/12-GPU账号与配额.md`。

## 快速验证

```bash
curl -s https://seachenxyt--modal101-llm-openai-api.modal.run/health
# 应含 "gpu":"L40S"

curl -s --max-time 600 https://seachenxyt--modal101-llm-openai-api.modal.run/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"llm","messages":[{"role":"user","content":"你好"}],"max_tokens":32}'
```
