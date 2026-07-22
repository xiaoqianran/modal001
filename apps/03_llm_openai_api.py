# ---
# GPU 小模型 OpenAI 兼容 API（默认 L40S；可改 A100-40GB / T4）
#
# 部署:  modal deploy apps/03_llm_openai_api.py
# 调用:  curl -s --max-time 600 $URL/v1/chat/completions ...
# 测试:  python scripts/smoke_call.py --kind llm --url $URL --log /tmp/llm.log --times 2
# ---
"""真实部署一条「本机可调的 LLM API」。

你卡住的点通常是:
  1) 只写了 @app.function，没有 Web 装饰器 → 没有 URL
  2) Docker 镜像 ENTRYPOINT 没清空 → 容器起不来
  3) 冷启动（下模型 + 加载 GPU）要几分钟，curl 太早超时

本文件: transformers + 模块级 FastAPI 自研 OpenAI 兼容层。
vLLM Docker 模式见 03b_llm_vllm_docker.py。
换卡: 改 GPU = "A100-40GB" / "A10G" / "T4" 后重新 deploy。
"""

from __future__ import annotations

import time
import uuid
from pathlib import Path
from typing import Any

import modal
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

APP_ROOT = Path(__file__).resolve().parent.parent
MINUTES = 60
MODEL_ID = "Qwen/Qwen2.5-0.5B-Instruct"
# seachenxyt: L40S / A100-40GB 均可用。要更大显存可改 "A100-80GB"。
GPU = "L40S"

hf_cache = modal.Volume.from_name("modal101-hf-cache", create_if_missing=True)

image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install(
        "fastapi==0.115.14",
        "uvicorn[standard]==0.32.1",
        "pydantic==2.11.10",
        "torch==2.5.1",
        "transformers==4.49.0",
        "accelerate==1.4.0",
        "sentencepiece",
        "huggingface_hub",
    )
    .env(
        {
            "HF_HOME": "/root/.cache/huggingface",
            "TRANSFORMERS_CACHE": "/root/.cache/huggingface",
        }
    )
    .add_local_dir(str(APP_ROOT / "shared"), remote_path="/root/shared")
)

app = modal.App("modal101-llm-openai", image=image)

web = FastAPI(title="Modal101 LLM OpenAI-Compatible", version="1.0")


@web.get("/")
async def root():
    return {
        "service": "modal101-llm-openai",
        "model": MODEL_ID,
        "gpu": GPU,
        "openai_base_url_hint": "https://<your-url>/v1",
        "endpoints": ["/health", "/v1/models", "POST /v1/chat/completions"],
    }


@web.get("/health")
async def health():
    return {"status": "ok", "model": MODEL_ID, "gpu": GPU}


@web.get("/v1/models")
async def list_models():
    return {
        "object": "list",
        "data": [{"id": "llm", "object": "model", "owned_by": "modal101"}],
    }


@web.post("/v1/chat/completions")
async def chat_completions(request: Request):
    """OpenAI 兼容 chat/completions（非流式）。"""
    try:
        body: dict[str, Any] = await request.json()
    except Exception as e:
        raise HTTPException(400, f"JSON 解析失败: {e}") from e

    if body.get("stream"):
        raise HTTPException(400, "本示例未实现 stream=true，请设 stream=false")

    messages = body.get("messages") or []
    user_msgs = [
        m.get("content", "")
        for m in messages
        if isinstance(m, dict) and m.get("role") == "user" and m.get("content")
    ]
    if not user_msgs:
        raise HTTPException(400, "需要至少一条 user 消息")

    max_tokens = int(body.get("max_tokens") or 128)
    temperature = float(body.get("temperature") if body.get("temperature") is not None else 0.2)
    model_name = body.get("model") or "llm"

    text = LLM().chat.remote(
        str(user_msgs[-1]),
        max_new_tokens=max_tokens,
        temperature=temperature,
    )
    if not text:
        raise HTTPException(500, "模型返回空文本")

    return JSONResponse(
        {
            "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": model_name,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": text},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
            },
        }
    )


@app.cls(
    gpu=GPU,
    volumes={"/root/.cache/huggingface": hf_cache},
    scaledown_window=10 * MINUTES,
    timeout=15 * MINUTES,
    memory=16384,
)
class LLM:
    @modal.enter()
    def load(self):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        print(f"GPU={GPU} cuda={torch.cuda.is_available()} model={MODEL_ID}")
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
        self.model = AutoModelForCausalLM.from_pretrained(
            MODEL_ID,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            device_map="auto",
        )
        self.model.eval()
        self.generate("hi", max_new_tokens=8)
        print("LLM ready")

    def generate(
        self, user_text: str, max_new_tokens: int = 128, temperature: float = 0.2
    ) -> str:
        import torch

        messages = [
            {"role": "system", "content": "你是一个简洁的中文助手。"},
            {"role": "user", "content": user_text},
        ]
        prompt = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        inputs = self.tokenizer(prompt, return_tensors="pt")
        inputs = {k: v.to(self.model.device) for k, v in inputs.items()}
        do_sample = temperature is not None and float(temperature) > 0
        gen_kwargs: dict[str, Any] = {
            "max_new_tokens": max_new_tokens,
            "do_sample": do_sample,
            "pad_token_id": self.tokenizer.eos_token_id,
        }
        if do_sample:
            gen_kwargs["temperature"] = max(float(temperature), 1e-5)
        with torch.no_grad():
            out = self.model.generate(**inputs, **gen_kwargs)
        gen = out[0][inputs["input_ids"].shape[-1] :]
        return self.tokenizer.decode(gen, skip_special_tokens=True).strip()

    @modal.method()
    def chat(
        self, user_text: str, max_new_tokens: int = 128, temperature: float = 0.2
    ) -> str:
        return self.generate(
            user_text, max_new_tokens=max_new_tokens, temperature=temperature
        )


@app.function(scaledown_window=10 * MINUTES, timeout=15 * MINUTES)
@modal.asgi_app()
def api():
    return web


@app.local_entrypoint()
def main():
    print(f"模型={MODEL_ID} GPU={GPU}")
    print("部署: modal deploy apps/03_llm_openai_api.py")
    print("注意首次冷启动会下载模型，可能 3~10 分钟。curl 请 --max-time 600")
