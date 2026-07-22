# Modal SDK 全景索引（几乎全部常用组成）

> 目标：把 Modal 当成「可编程的云电脑 + 任务系统 + 存储 + 网络」。  
> 本页是**总地图**；每个节点都对应 `docs/` 专节或 `apps/` 可运行示例。

当前账号 profile：`seachenxyt`（以 `modal profile current` 为准）。

---

## 1. SDK 顶层导出版一览（modal 1.5.x）

| 类别 | 符号 | 你要用它做什么 | 本仓库示例 |
|------|------|----------------|------------|
| **应用** | `App` | 部署单元、挂 Function/Cls/Server | 全部 `apps/*` |
| **函数** | `Function` / `@app.function` | 无状态/可并行远程函数 | `06_map_spawn.py` |
| **类** | `Cls` / `@app.cls` / `@modal.enter` / `@modal.method` | 生命周期（加载模型）+ 方法 | `02`/`03` Embedder/LLM |
| **镜像** | `Image` | 环境：apt/pip/uv/registry/dockerfile | `07_image_recipes.py` |
| **密钥** | `Secret` | 环境变量注入（API Key） | `08_secret_volume_dict_queue.py` |
| **卷** | `Volume` | 持久磁盘（模型缓存/输出） | `08_*`、`02`、`03`、`05` |
| **字典** | `Dict` | 分布式 KV（协调/缓存） | `08_*` |
| **队列** | `Queue` | 分布式 FIFO 任务队列 | `08_*` |
| **网络盘** | `NetworkFileSystem` | 旧式 NFS（新项目优先 Volume） | 文档提及 |
| **云桶** | `CloudBucketMount` | 挂 S3/GCS 等到容器 | 文档 + 示例注释 |
| **调度** | `Cron` / `Period` | 定时任务 | `05_rss`、`09_cron_and_retries.py` |
| **重试** | `Retries` | 失败重试策略 | `09_*` |
| **并发** | `@modal.concurrent` / `@modal.batched` | 单容器多输入 / 动态批 | `10_concurrent_batched.py` |
| **Web** | `asgi_app` / `wsgi_app` / `fastapi_endpoint` / `web_server` | **本机可 curl 的 URL** | `01`–`04`、`11_web_surface.py` |
| **Server** | `Server` / `@app.server` | 低延迟端口转发服务 | `11_*` 或官方 `07_web/server.py` |
| **隧道** | `Tunnel` / `forward` | 临时把容器端口透出 | `12_tunnel_sandbox.py` |
| **沙箱** | `Sandbox` | 安全执行任意代码/agent | `12_*` |
| **代理** | `Proxy` | 固定出口 IP 等 | 文档（需账号配置） |
| **参数** | `@modal.parameter` | Cls 参数化多副本配置 | `13_cls_parameters.py` |
| **交互** | `interact` / `enable_output` | 本地交互式调试 | 文档 |
| **计费** | `billing` / Workspace | 工作区信息 | CLI |

---

## 2. 调用形态（必须分清）

```text
.remote() / .remote.aio()     同步等结果（RPC）
.map() / .starmap()           大规模并行 fan-out
.spawn() / FunctionCall       异步 fire-and-forget，稍后 get
Web URL (asgi/web_server)     任何语言 HTTP 客户端
schedule=Cron/Period          平台定时触发
Sandbox.create + exec         临时「云端 shell/解释器」
```

**没有 Web 装饰器 → 没有 `https://...modal.run`。** 这是「本机调云端 API」的唯一正路之一。

---

## 3. 学习路径（建议顺序）

1. `01` Hello URL → 证明有地址  
2. `docs/01-心智模型` + `00` 本页  
3. `06` map/spawn → 理解并行  
4. `07` Image 配方 → Docker 替代  
5. `08` Secret/Volume/Dict/Queue  
6. `02` Embedding + `03` LLM → GPU 服务  
7. `03b` vLLM Docker 模式  
8. `09` Cron + Retries  
9. `10` concurrent/batched  
10. `11` Web 全表面  
11. `12` Sandbox + Tunnel  
12. `13` Cls parameters / with_options  
13. `04` MCP + `05` RSS 自动化  

---

## 4. CLI 必备

| 命令 | 含义 |
|------|------|
| `modal token set` | 登录 |
| `modal profile current` | 当前账号 |
| `modal run app.py` | 跑一次 |
| `modal serve app.py` | 开发热更 Web |
| `modal deploy app.py` | 持久部署 |
| `modal app list / stop / logs` | 管理 |
| `modal volume / secret / dict / queue` | 资源管理 |
| `modal shell app.py` | 进容器排错 |

---

## 5. 与「自己电脑 / compose」对照

| 自己电脑 | Modal |
|----------|-------|
| Dockerfile + compose | `Image` + 多 Function |
| `docker run -p` | `web_server` / `asgi_app` |
| 环境变量文件 | `Secret` |
| 数据盘 | `Volume` |
| Redis | `Dict` / `Queue`（语义相近非完全等价） |
| cron | `Cron` / `Period` |
| systemd 保活 | `min_containers` + `scaledown_window` |
| SSH 进机器 | `modal shell` / Sandbox |

---

## 6. 文档目录

| 文件 | 内容 |
|------|------|
| [00-SDK全景索引.md](./00-SDK全景索引.md) | 本页 |
| [01-心智模型.md](./01-心智模型.md) | 核心对象 |
| [02-Web-URL与FastAPI.md](./02-Web-URL与FastAPI.md) | 为何需要 HTTP |
| [03-Docker与GPU.md](./03-Docker与GPU.md) | 镜像/GPU |
| [04-冷启动与成本.md](./04-冷启动与成本.md) | 暖机与钱 |
| [05-对接Claude-Code.md](./05-对接Claude-Code.md) | base_url / MCP |
| [06-排错手册.md](./06-排错手册.md) | 故障树 |
| [07-并行map与spawn.md](./07-并行map与spawn.md) | map/spawn |
| [08-存储与密钥.md](./08-存储与密钥.md) | Volume/Secret/Dict/Queue |
| [09-调度重试并发.md](./09-调度重试并发.md) | Cron/Retries/concurrent |
| [10-Sandbox与Tunnel.md](./10-Sandbox与Tunnel.md) | 沙箱 |
| [DEPLOYED_URLS.md](./DEPLOYED_URLS.md) | 实测 URL |
| [13-全量测试报告.md](./13-全量测试报告.md) | 测试套件与最近结果 |
