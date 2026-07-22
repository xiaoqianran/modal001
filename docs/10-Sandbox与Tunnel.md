# Sandbox 与端口暴露

## Sandbox

隔离执行不信任代码：

```python
app = modal.App.lookup("sb", create_if_missing=True)
sb = modal.Sandbox.create(app=app, image=image, timeout=300)
p = sb.exec("python", "-c", "print(1)")
print(p.stdout.read())
sb.terminate()
```

也支持 `encrypted_ports` / tunnels 把沙箱内服务暴露为 HTTPS。

## Tunnel / forward

在 Function 内临时转发端口（开发调试用）。生产 API 优先 `asgi_app` / `web_server`。

## modal shell

```bash
modal shell apps/02_embedding_api.py
```

进容器手工排错。

示例：`apps/12_tunnel_sandbox.py`
