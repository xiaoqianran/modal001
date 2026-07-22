# ---
# Docker / vLLM 模式：清空 ENTRYPOINT → 容器内起 vLLM → 暴露可 curl 的 URL
#
# 部署: modal deploy apps/03b_llm_vllm_docker.py
# 这是「别人封装好的 vLLM Docker 我怎么在 Modal 跑出地址」的标准答法。
# ---
"""核心模式（背下来）:

1. modal.Image.from_registry("你的镜像") 或 nvidia/cuda + pip install vllm
2. .entrypoint([]) 或 .dockerfile_commands("ENTRYPOINT []")
   —— 必须清空！否则镜像默认 CMD 会劫持进程，你的 Python/vLLM 起不来
3. @modal.enter 里 subprocess.Popen(["vllm", "serve", ... , "--port", "8000"])
4. 暴露端口二选一:
   A) @modal.web_server(port=8000)  /  @app.server(port=8000)  ← 端口直通公网
   B) FastAPI 反代 localhost:8000   ← 可加鉴权、路由改写
5. modal deploy 后打印 URL，本机:
   curl $URL/v1/chat/completions ...

冷启动:
  - scaledown_window: 无流量缩容时间
  - min_containers=1: 保活（费钱）
  - Volume 缓存 HF 权重，避免每次重新下载
  - vLLM 还有 JIT/CUDA graph，可用 --enforce-eager 换更快启动
"""

from __future__ import annotations

import socket
import subprocess
import time

import modal

MINUTES = 60
MODEL_NAME = "Qwen/Qwen2.5-0.5B-Instruct"
GPU = "L40S"  # seachenxyt 实测可用；失败时改 A10G/T4
VLLM_PORT = 8000
# 冷启动友好：eager 模式跳过部分编译，启动更快、吞吐略降
FAST_BOOT = True

hf_cache = modal.Volume.from_name("modal101-hf-cache", create_if_missing=True)
vllm_cache = modal.Volume.from_name("modal101-vllm-cache", create_if_missing=True)

# 路线 A：官方 CUDA 镜像 + pip vLLM（不依赖第三方封装镜像的 ENTRYPOINT 坑）
# 路线 B：若你有现成 vLLM Docker，改成:
#   modal.Image.from_registry("vllm/vllm-openai:...", add_python="3.12").entrypoint([])
vllm_image = (
    modal.Image.from_registry(
        "nvidia/cuda:12.4.1-devel-ubuntu22.04",
        add_python="3.12",
    )
    .entrypoint([])  # ★ 清空 ENTRYPOINT —— Docker 在 Modal 上的第一铁律
    .uv_pip_install("vllm==0.8.5", "huggingface_hub")
    .env(
        {
            "HF_HOME": "/root/.cache/huggingface",
            "VLLM_WORKER_MULTIPROC_METHOD": "spawn",
        }
    )
)

app = modal.App("modal101-vllm-docker")


def _wait_port(port: int, proc: subprocess.Popen, timeout: int = 600) -> None:
    """轮询直到 vLLM 监听端口，或子进程挂掉。"""
    start = time.time()
    while time.time() - start < timeout:
        if proc.poll() is not None:
            raise RuntimeError(f"vLLM 异常退出 code={proc.returncode}")
        try:
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
            print(f"vLLM listening on {port}")
            return
        except OSError:
            time.sleep(1)
    raise TimeoutError(f"等待 vLLM 端口 {port} 超时")


@app.cls(
    image=vllm_image,
    gpu=GPU,
    volumes={
        "/root/.cache/huggingface": hf_cache,
        "/root/.cache/vllm": vllm_cache,
    },
    scaledown_window=10 * MINUTES,
    timeout=20 * MINUTES,
    memory=32768,
)
class VLLMServer:
    @modal.enter()
    def start(self):
        cmd = [
            "vllm",
            "serve",
            MODEL_NAME,
            "--host",
            "0.0.0.0",
            "--port",
            str(VLLM_PORT),
            "--served-model-name",
            "llm",
            "--dtype",
            "auto",
            "--max-model-len",
            "2048",
            "--gpu-memory-utilization",
            "0.90",
        ]
        if FAST_BOOT:
            cmd.append("--enforce-eager")
        print("Starting:", " ".join(cmd))
        self.proc = subprocess.Popen(cmd)
        _wait_port(VLLM_PORT, self.proc, timeout=15 * MINUTES)

    @modal.exit()
    def stop(self):
        if getattr(self, "proc", None):
            self.proc.terminate()

    # ★ 把容器内 8000 端口映射成公网 HTTPS URL
    @modal.web_server(port=VLLM_PORT, startup_timeout=15 * MINUTES)
    def serve(self):
        pass


@app.local_entrypoint()
def main():
    print("部署: modal deploy apps/03b_llm_vllm_docker.py")
    print("成功后 URL 类似: https://...-serve.modal.run")
    print("curl $URL/v1/models")
    print("curl $URL/v1/chat/completions -d '{...}'")
