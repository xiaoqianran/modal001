# ---
# Secret + Volume + Dict + Queue 一体化演示
#
# 运行:
#   modal secret create modal101-demo DEMO_TOKEN=hello-from-secret  # 若尚未创建
#   modal run apps/08_secret_volume_dict_queue.py
# ---
"""数据面四件套:

  Secret  — 密钥 → 容器环境变量（不会写进镜像层）
  Volume  — 持久文件（模型/输出）；多容器共享读友好
  Dict    — 分布式 KV（协调、缓存、feature flag）
  Queue   — 分布式队列（生产者/消费者）

注意 Dict/Queue 条目有 TTL 策略（见官方安全/保留文档），不适合当永久数据库。
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import modal

app = modal.App("modal101-data-primitives")

# 命名资源：跨 run 仍可存在（Volume）
vol = modal.Volume.from_name("modal101-demo-vol", create_if_missing=True)
# 命名 Dict/Queue
demo_dict = modal.Dict.from_name("modal101-demo-dict", create_if_missing=True)
demo_queue = modal.Queue.from_name("modal101-demo-queue", create_if_missing=True)

# Secret：演示用 inline；生产请 modal secret create modal101-demo DEMO_TOKEN=...
# 命名 Secret: modal.Secret.from_name("modal101-demo")
secret = modal.Secret.from_dict({"DEMO_TOKEN": "inline-demo-token-modal101"})

image = modal.Image.debian_slim(python_version="3.12")


@app.function(
    image=image,
    secrets=[secret],
    volumes={"/data": vol},
    timeout=120,
)
def writer(job_id: str, payload: str) -> dict:
    """读 Secret、写 Volume、写 Dict、推 Queue。"""
    token = os.environ.get("DEMO_TOKEN", "")
    out = Path("/data") / "jobs"
    out.mkdir(parents=True, exist_ok=True)
    record = {
        "job_id": job_id,
        "payload": payload,
        "token_prefix": token[:8] if token else "",
        "ts": time.time(),
    }
    path = out / f"{job_id}.json"
    path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    vol.commit()  # 确保其它容器/后续调用可见

    demo_dict[f"job:{job_id}"] = record
    demo_queue.put({"job_id": job_id, "path": str(path)})
    return {"wrote": str(path), "token_seen": bool(token)}


@app.function(image=image, volumes={"/data": vol}, timeout=120)
def reader() -> dict:
    """从 Queue 取任务，对照 Dict 与 Volume 文件。"""
    try:
        item = demo_queue.get(timeout=5)
    except Exception as e:
        return {"error": f"queue empty or error: {e}"}

    job_id = item["job_id"]
    from_dict = demo_dict.get(f"job:{job_id}")
    path = Path(item["path"])
    from_vol = None
    if path.exists():
        from_vol = json.loads(path.read_text(encoding="utf-8"))
    return {
        "queue_item": item,
        "dict_record": from_dict,
        "volume_record": from_vol,
        "consistent": from_dict == from_vol,
    }


@app.local_entrypoint()
def main(job_id: str = "job-1", payload: str = "hello-volume"):
    w = writer.remote(job_id, payload)
    print("writer:", w)
    assert w.get("token_seen") is True, w
    r = reader.remote()
    print("reader:", r)
    assert r.get("consistent") is True, r
    assert r.get("volume_record", {}).get("payload") == payload, r
    print("ALL ASSERTIONS PASSED")
