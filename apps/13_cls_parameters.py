# ---
# Cls 参数化：同一类不同配置实例
#
# 运行: modal run apps/13_cls_parameters.py
# ---
"""@modal.parameter 把 Cls 变成可配置工厂。

调用: Greeter(name="L40S").greet.remote("GPU")

注意: 不要在本文件使用 `from __future__ import annotations`，
否则注解变成字符串，modal.parameter 无法识别类型。
"""

import modal

app = modal.App(
    "modal101-cls-params",
    image=modal.Image.debian_slim(python_version="3.12"),
)


@app.cls(cpu=0.5, scaledown_window=60)
class Greeter:
    # 无 default 的 str 参数最稳；调用时必须传入
    name: str = modal.parameter()

    @modal.enter()
    def setup(self):
        self.prefix = f"Hello, {self.name}"

    @modal.method()
    def greet(self, whom: str = "world") -> str:
        return f"{self.prefix} → {whom}"


@app.cls(cpu=0.5)
class Multiplier:
    factor: int = modal.parameter()

    @modal.method()
    def apply(self, x: int) -> int:
        return x * self.factor


@app.local_entrypoint()
def main():
    g1 = Greeter(name="Modal")
    s1 = g1.greet.remote("seachenxyt")
    print(s1)
    assert "Modal" in s1 and "seachenxyt" in s1, s1

    g2 = Greeter(name="L40S")
    s2 = g2.greet.remote("GPU")
    print(s2)
    assert "L40S" in s2 and "GPU" in s2, s2

    m = Multiplier(factor=10)
    v = m.apply.remote(3)
    print("3*10=", v)
    assert v == 30, v
    print("ALL ASSERTIONS PASSED")
