# modal001：把 Modal 用成可本地调用的云端工作站

简体中文教程 + **可部署**示例。目标：本机 `curl` / OpenAI SDK / Claude Code 打到云端 GPU 与自动化任务。

仓库名 **modal001**（本地目录可叫 modal101）。**不包含**官方 `modal-examples` 子树：运行时只依赖本仓库 `apps/` / `shared/` / Modal SDK；官方示例请自行克隆 [modal-labs/modal-examples](https://github.com/modal-labs/modal-examples) 作只读对照。

**当前 profile 示例：`seachenxyt`** — L40S / A100 等可用（见 [docs/12-GPU账号与配额.md](docs/12-GPU账号与配额.md)）。

---

## 从这里开始

1. **[docs/00-SDK全景索引.md](docs/00-SDK全景索引.md)** ← SDK 几乎全部组成地图  
2. [docs/01-心智模型.md](docs/01-心智模型.md)  
3. [docs/DEPLOYED_URLS.md](docs/DEPLOYED_URLS.md) ← 本环境实测 URL  

一句话：**没有 Web 装饰器 = 没有可 curl 的地址。**

---

## 痛点 → 文档/代码

| 痛点 | 文档/代码 |
|------|-----------|
| 没有 URL / 不懂 FastAPI | `docs/02`、`apps/01`、`apps/11` |
| 云端 embedding | `apps/02` |
| L40S 小模型 OpenAI API | `apps/03`（默认 L40S） |
| 别人 vLLM Docker → URL | `docs/03`、`apps/03b` |
| 冷启动 | `docs/04` |
| MCP + Claude Code | `apps/04`、`docs/05` |
| RSS AI 摘要 | `apps/05` |
| map/spawn 并行 | `apps/06`、`docs/07` |
| Image/Docker 配方 | `apps/07` |
| Secret/Volume/Dict/Queue | `apps/08`、`docs/08` |
| Cron/Retries | `apps/09`、`docs/09` |
| concurrent/batched | `apps/10` |
| Sandbox | `apps/12`、`docs/10` |
| Cls parameter | `apps/13` |
| GPU 矩阵探测 | `apps/14` |
| enter/exit 生命周期 | `apps/15` |
| Function.lookup | `apps/16`、`docs/11` |

---

## apps 一览（01–16）

| # | 文件 | 覆盖 SDK |
|---|------|----------|
| 01 | `01_hello_url.py` | App, Image, asgi_app, FastAPI |
| 02 | `02_embedding_api.py` | Cls, enter, method, Volume, asgi_app |
| 03 | `03_llm_openai_api.py` | **GPU=L40S**, OpenAI 兼容 HTTP |
| 03b | `03b_llm_vllm_docker.py` | from_registry, entrypoint[], web_server, vLLM |
| 04 | `04_mcp_tools.py` | MCP / FastMCP, asgi_app |
| 05 | `05_rss_summarizer.py` | Period schedule, Volume, multi-image |
| 06 | `06_map_spawn.py` | remote, map, starmap, spawn, Retries |
| 07 | `07_image_recipes.py` | debian_slim, apt, uv, from_registry, env |
| 08 | `08_secret_volume_dict_queue.py` | Secret, Volume, Dict, Queue |
| 09 | `09_cron_and_retries.py` | Cron, Period, fastapi_endpoint |
| 10 | `10_concurrent_batched.py` | concurrent, batched |
| 11 | `11_web_surface.py` | fastapi_endpoint, asgi, wsgi, web_server |
| 12 | `12_tunnel_sandbox.py` | Sandbox, exec |
| 13 | `13_cls_parameters.py` | modal.parameter |
| 14 | `14_gpu_matrix.py` | 多 GPU 探测 |
| 15 | `15_lifecycle_hooks.py` | enter/exit, is_local, input_id |
| 16 | `16_deploy_lookup.py` | Function.from_name |

官方更全示例（可选，不在本仓库）：`git clone https://github.com/modal-labs/modal-examples.git`

---

## 5 分钟最短路径

```bash
source .venv/bin/activate   # 项目内已装 modal
modal profile current       # 应为 seachenxyt

modal deploy apps/01_hello_url.py
modal deploy apps/02_embedding_api.py
modal deploy apps/03_llm_openai_api.py   # L40S
# 打印的 URL 见 docs/DEPLOYED_URLS.md

curl -s https://seachenxyt--modal101-llm-openai-api.modal.run/health
```

SDK 扫盲：

```bash
modal run apps/06_map_spawn.py
modal run apps/08_secret_volume_dict_queue.py
modal run apps/12_tunnel_sandbox.py
modal run apps/14_gpu_matrix.py --which L40S
```

---

## 测试（尽量多测）

```bash
source .venv/bin/activate

# 单元测试
pytest tests/ -q

# 全量：unit + modal run + deploy + HTTP + GPU 矩阵 + RSS
python scripts/run_full_suite.py

# 省钱：跳过 GPU 全矩阵与 RSS
python scripts/run_full_suite.py --skip-gpu --skip-heavy

# 单服务 HTTP 冒烟
python scripts/smoke_call.py --kind llm \
  --url https://seachenxyt--modal101-llm-openai-api.modal.run \
  --log /tmp/llm.log --times 2
```

报告见 [docs/13-全量测试报告.md](docs/13-全量测试报告.md)。

---

## 安全提示

不要把 `token_id` / `token_secret` 写进仓库。用：

```bash
modal token set --token-id ... --token-secret ...
```
