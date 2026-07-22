# Docker 镜像 + CUDA/GPU 在 Modal 上怎么跑出 API

## 你的痛点

> 别人 vLLM 封装好的 Docker，我不会在 Modal 用 Docker 并且跑出一个地址，然后 API 请求。

## 标准 5 步

```python
import modal, subprocess

app = modal.App("my-vllm")

image = (
    modal.Image.from_registry("vllm/vllm-openai:v0.8.0", add_python="3.12")
    # ★★★ 铁律：清空 ENTRYPOINT，否则镜像默认入口抢走进程
    .entrypoint([])
    # 或 .dockerfile_commands("ENTRYPOINT []")
)

@app.cls(image=image, gpu="L40S", scaledown_window=600, timeout=1200)
class Server:
    @modal.enter()
    def start(self):
        # 在容器里自己启动服务，监听本地端口
        self.p = subprocess.Popen([
            "vllm", "serve", "Qwen/Qwen2.5-0.5B-Instruct",
            "--host", "0.0.0.0", "--port", "8000",
            "--served-model-name", "llm",
            "--enforce-eager",  # 冷启动更快
        ])
        # 建议轮询端口就绪后再对外服务（见 03b 完整代码）

    @modal.web_server(port=8000, startup_timeout=900)
    def serve(self):
        """这一行 = 公网 URL → 容器 8000。"""
        pass
```

```bash
modal deploy apps/03b_llm_vllm_docker.py
curl "$URL/v1/models"
curl -s "$URL/v1/chat/completions" -H 'Content-Type: application/json' -d '{
  "model":"llm",
  "messages":[{"role":"user","content":"hi"}],
  "max_tokens":32
}'
```

## 为什么 compose 不能原样用

`docker-compose.yml` 描述的是「多容器网络 + volume + 依赖启动」。  
Modal 对应物：

| Compose | Modal |
|---------|-------|
| service.image | `modal.Image.from_registry` / `debian_slim` |
| ports: "8000:8000" | `@modal.web_server(8000)` 或 ASGI |
| volumes | `modal.Volume` |
| depends_on + 多服务 | 多个 Function，`.remote()` 或内部 URL |
| deploy.resources.gpu | `gpu="L40S"` |

## GPU 选型建议（本教程）

| 用途 | 建议 |
|------|------|
| 0.5B~3B 小 LLM | L40S / A10G / L4 |
| embedding 小模型 | CPU 即可，要快用 T4 |
| 大模型 70B | 多卡 H100 — 本教程非目标 |

账号无 L40S 时：改代码里 `GPU = "A10G"` 或 `"T4"` 后重新 deploy。

## HF Token

公开模型一般不需要。若模型页显示 gated：

```bash
modal secret create huggingface HF_TOKEN=hf_xxx
```

并在 function 上 `secrets=[modal.Secret.from_name("huggingface")]`。
