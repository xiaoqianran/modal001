# ---
# 调度 Cron/Period + Retries + 超时
#
# 部署定时: modal deploy apps/09_cron_and_retries.py
# 手动一次: modal run apps/09_cron_and_retries.py
# ---
"""自动化任务的基础:

  modal.Period(hours=1)     固定间隔
  modal.Cron("0 8 * * *")   cron 表达式（可加 timezone）
  modal.Retries(...)        输入级失败重试
  timeout=...               单次执行上限

部署后定时函数会在云端自己跑；modal run 只触发 local_entrypoint / 手动函数。
"""

from __future__ import annotations

import time
from datetime import datetime, timezone

import modal

image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install("fastapi==0.115.14")  # fastapi_endpoint 必须显式安装
)
app = modal.App("modal101-cron-retries", image=image)

vol = modal.Volume.from_name("modal101-cron-log", create_if_missing=True)


@app.function(
    schedule=modal.Period(hours=6),  # 部署后每 6 小时
    volumes={"/log": vol},
    timeout=120,
)
def heartbeat():
    """定时心跳：写一行到 Volume。"""
    from pathlib import Path

    p = Path("/log/heartbeat.log")
    line = f"{datetime.now(timezone.utc).isoformat()} ok\n"
    with p.open("a", encoding="utf-8") as f:
        f.write(line)
    vol.commit()
    print(line.strip())
    return line.strip()


@app.function(
    # 每天 UTC 0 点；可改 timezone="Asia/Shanghai"
    schedule=modal.Cron("0 0 * * *"),
    timeout=60,
)
def daily_cron():
    msg = f"daily cron fired at {datetime.now(timezone.utc).isoformat()}"
    print(msg)
    return msg


@app.function(
    retries=modal.Retries(max_retries=3, backoff_coefficient=2.0, initial_delay=1.0),
    timeout=30,
)
def flaky_once(seed: int = 0) -> str:
    """演示重试：用 volume-less 内存无法跨容器记状态，这里用时间奇偶模拟偶发错误。"""
    # 生产中应对外部 API 超时/5xx 使用 Retries
    if seed < 0:
        raise RuntimeError("invalid seed")
    return f"ok seed={seed}"


@app.function(volumes={"/log": vol})
@modal.fastapi_endpoint(method="GET")
def recent_heartbeats():
    """部署后 HTTP 查看心跳日志。"""
    from pathlib import Path

    p = Path("/log/heartbeat.log")
    if not p.exists():
        return {"lines": [], "hint": "等 cron 或 modal run 触发 heartbeat"}
    lines = p.read_text(encoding="utf-8").strip().splitlines()[-20:]
    return {"lines": lines}


@app.local_entrypoint()
def main():
    hb = heartbeat.remote()
    print(hb)
    assert "ok" in hb, hb
    r = flaky_once.remote(1)
    print(r)
    assert r == "ok seed=1", r
    print("已部署定时后，可在 dashboard 看 schedule 历史；HTTP: recent_heartbeats URL")
    print("ALL ASSERTIONS PASSED")
