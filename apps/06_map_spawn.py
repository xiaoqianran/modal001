# ---
# Function 调用全家桶：.remote / .map / .starmap / .spawn / FunctionCall
#
# 运行: modal run apps/06_map_spawn.py
# ---
"""把「一台电脑 for 循环」变成「云端自动扩很多容器」。

对照:
  f.remote(x)           调一次，等结果
  f.map([a,b,c])        并行很多输入，按完成返回（可 unordered）
  f.starmap([(1,2)])    多参数解包
  fc = f.spawn(x)       丢到云端立刻返回 FunctionCall，稍后 fc.get()
"""

from __future__ import annotations

import time

import modal

app = modal.App(
    "modal101-map-spawn",
    image=modal.Image.debian_slim(python_version="3.12"),
)


@app.function(timeout=60, retries=modal.Retries(max_retries=2, backoff_coefficient=1.5))
def square(n: int) -> dict:
    """故意睡一下，方便看出 map 并行比串行快。"""
    time.sleep(0.3)
    return {"n": n, "n2": n * n, "ts": time.time()}


@app.function()
def add(a: int, b: int) -> int:
    return a + b


@app.function()
def may_fail(n: int) -> int:
    """演示 Retries：偶发失败会被重试。"""
    if n == 7:
        # 固定失败一次场景：真实重试需随机/外部错误；这里仅展示装饰器写法
        pass
    return n + 1


@app.local_entrypoint()
def main():
    print("=== 1) .remote 单次 ===")
    r1 = square.remote(5)
    print(r1)
    assert r1["n2"] == 25, r1

    print("=== 2) .map 并行 0..9 ===")
    t0 = time.time()
    results = list(square.map(range(10)))
    dt = time.time() - t0
    print(f"map 10 次耗时 {dt:.2f}s，结果数={len(results)}")
    print("前 3 条:", results[:3])
    assert len(results) == 10
    assert {x["n2"] for x in results} == {i * i for i in range(10)}
    # 并行应明显快于纯串行 10*0.3≈3s 的上限（含调度开销放宽）
    print(f"(参考) 串行下限约 3s，本次 map={dt:.2f}s")

    print("=== 3) .starmap 多参数 ===")
    sm = list(add.starmap([(1, 2), (10, 20), (3, 4)]))
    print(sm)
    assert sm == [3, 30, 7], sm

    print("=== 4) .spawn 异步 + get ===")
    call = square.spawn(42)
    print("FunctionCall id:", getattr(call, "object_id", call))
    got = call.get()
    print("稍后 get:", got)
    assert got["n2"] == 1764, got

    print("=== 5) 多 spawn 收集 ===")
    calls = [square.spawn(i) for i in range(5)]
    n2s = [c.get()["n2"] for c in calls]
    print(n2s)
    assert n2s == [0, 1, 4, 9, 16], n2s

    print("may_fail:", may_fail.remote(3))
    print("ALL ASSERTIONS PASSED")
