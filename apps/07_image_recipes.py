# ---
# Image 配方：debian_slim / uv / apt / run_commands / from_registry / entrypoint
#
# 运行: modal run apps/07_image_recipes.py
# ---
"""Modal 没有 docker-compose，但 Image API ≈ Dockerfile 的链式写法。

铁律:
  1. from_registry 后经常要 .entrypoint([]) 清空 ENTRYPOINT
  2. add_local_* 尽量放构建链最后
  3. 重步骤用 .run_commands 在构建期完成（缓存）
"""

from __future__ import annotations

import modal

app = modal.App("modal101-image-recipes")

# 配方 A：Debian + apt + uv + env + build 标记文件
image_a = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("curl", "ca-certificates")
    .uv_pip_install("httpx")
    .env({"APP_ENV": "demo"})
    .run_commands("echo build-time-ok > /opt/build_marker.txt")
)

# 配方 B：官方 Python 镜像 + 清空 ENTRYPOINT
image_b = (
    modal.Image.from_registry("python:3.12-slim")
    .entrypoint([])
    .pip_install("requests")
)


@app.function(image=image_a)
def recipe_a() -> dict:
    from pathlib import Path
    import os

    return {
        "recipe": "A-debian-uv",
        "marker": Path("/opt/build_marker.txt").read_text().strip(),
        "APP_ENV": os.environ.get("APP_ENV"),
    }


@app.function(image=image_b)
def recipe_b() -> dict:
    import requests

    r = requests.get("https://httpbin.org/get", timeout=30)
    return {"recipe": "B-python-slim", "status": r.status_code}


@app.local_entrypoint()
def main():
    a = recipe_a.remote()
    print(a)
    assert a.get("marker") == "build-time-ok", a
    assert a.get("APP_ENV") == "demo", a
    b = recipe_b.remote()
    print(b)
    # httpbin 偶发 503，只要求请求发出去且有 status 字段
    assert "status" in b, b
    print("Image 配方演示完成。GPU/CUDA 见 apps/03b 与 docs/03-Docker与GPU.md")
    print("ALL ASSERTIONS PASSED")
