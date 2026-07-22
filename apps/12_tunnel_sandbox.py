# ---
# Sandbox：安全云端进程 + 可选加密端口
#
# 运行: modal run apps/12_tunnel_sandbox.py
# ---
"""Sandbox = 临时隔离容器，适合:

  - 跑不信任代码 / Agent 写的脚本
  - 交互式 Python 解释器
  - 带超时的一次性任务

常用 API:
  Sandbox.create(app=..., image=..., timeout=..., secrets=..., volumes=...)
  sb.exec("python", "-c", "...")
  sb.stdout / terminate / terminate
  加密端口: encrypted_ports=[8000] 后 sb.tunnels[8000].url
"""

from __future__ import annotations

import modal

app = modal.App("modal101-sandbox")

image = modal.Image.debian_slim(python_version="3.12").uv_pip_install("httpx")


@app.function(image=image, timeout=300)
def run_sandbox_demo() -> dict:
    # 在 Modal 容器内创建子 Sandbox（也可用 local_entrypoint 本地创建）
    sb = modal.Sandbox.create(
        image=image,
        timeout=120,
        app=app,
    )
    try:
        p = sb.exec("python", "-c", "print(2+2); import sys; print(sys.version.split()[0])")
        p.wait()
        out = p.stdout.read()
        err = p.stderr.read()
        return {"stdout": out, "stderr": err, "returncode": p.returncode}
    finally:
        sb.terminate()


@app.local_entrypoint()
def main():
    # 本地直接开 Sandbox（最常见写法）
    print("=== local Sandbox.create ===")
    with modal.enable_output():
        sb = modal.Sandbox.create(
            "python",
            "-c",
            "print('hello from sandbox', 1+1)",
            image=modal.Image.debian_slim(python_version="3.12"),
            app=app,
            timeout=60,
        )
        sb.wait()
        print("sandbox finished, returncode=", sb.returncode)
        assert sb.returncode == 0, sb.returncode

    print("=== nested demo via function ===")
    nested = run_sandbox_demo.remote()
    print(nested)
    assert nested.get("returncode") == 0, nested
    assert "4" in (nested.get("stdout") or ""), nested
    print("ALL ASSERTIONS PASSED")
