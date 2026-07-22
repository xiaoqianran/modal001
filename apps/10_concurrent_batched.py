# ---
# @modal.concurrent 与 @modal.batched：提高单容器吞吐
#
# 运行: modal run apps/10_concurrent_batched.py
# ---
"""默认: 一个容器同时只处理 1 个输入 → 简单但可能浪费 GPU。

  @modal.concurrent(max_inputs=N)  同容器并发 N 个输入（适合 IO/多请求共享模型）
  @modal.batched(max_batch_size, wait_ms)  把短时间到达的多个输入合成一批（适合 embedding/推理批处理）
"""

from __future__ import annotations

import time

import modal

app = modal.App(
    "modal101-concurrent-batched",
    image=modal.Image.debian_slim(python_version="3.12"),
)


@app.cls(cpu=1.0, scaledown_window=60)
@modal.concurrent(max_inputs=8)  # 单容器最多同时 8 个 method 调用
class EchoPool:
    @modal.enter()
    def setup(self):
        self.started = time.time()

    @modal.method()
    def echo(self, x: str) -> dict:
        time.sleep(0.2)
        return {"x": x, "worker_age": round(time.time() - self.started, 3)}


@app.function()
@modal.batched(max_batch_size=16, wait_ms=100)
def batch_sum(xs: list[int]) -> list[int]:
    """Modal 会把多个 .remote 调用攒成 list 一次进函数，返回等长 list。"""
    # xs 是一批 int；返回每个 +1
    return [x + 1 for x in xs]


@app.local_entrypoint()
def main():
    pool = EchoPool()
    t0 = time.time()
    outs = list(pool.echo.map([f"m{i}" for i in range(6)]))
    dt = time.time() - t0
    print(f"concurrent map 6 → {dt:.2f}s", outs[:2], "...")
    assert len(outs) == 6
    assert all("x" in o for o in outs)

    t1 = time.time()
    results = list(batch_sum.map(range(10)))
    print(f"batched map 10 → {time.time() - t1:.2f}s", results)
    assert results == list(range(1, 11)), results
    print("ALL ASSERTIONS PASSED")
