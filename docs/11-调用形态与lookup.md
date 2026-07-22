# 调用形态、lookup、异步

## 六种触发方式

| 方式 | 场景 |
|------|------|
| `f.remote(x)` | Python 同步 RPC |
| `f.map(xs)` | 大数据并行 |
| `f.spawn(x)` → `FunctionCall.get()` | 异步任务 |
| Web URL | 任意语言 HTTP |
| `schedule=Cron/Period` | 平台定时（需 deploy） |
| `Sandbox.create` | 临时隔离执行 |

## 跨进程 lookup

```python
# 需先 modal deploy 对应 App
f = modal.Function.from_name("modal101-map-spawn", "square")
print(f.remote(8))
```

Cls 同理：`modal.Cls.from_name("app", "ClassName")`。

示例：`apps/16_deploy_lookup.py`

## 异步 API

多数方法有 `.aio` 变体：`await f.remote.aio(x)`，在 async 服务里避免阻塞。

## 本地 vs 远程

```python
modal.is_local()  # local_entrypoint 里 True；容器内 False
```
