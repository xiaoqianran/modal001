# ---
# 生命周期：enter / exit / is_local / current_input_id
#
# 运行: modal run apps/15_lifecycle_hooks.py
# ---
"""容器生命周期钩子:

  @modal.enter()   容器启动时跑一次（加载模型、建连接）
  @modal.exit()    容器销毁前清理
  modal.is_local() 代码在本地还是远程
  current_input_id / current_function_call_id  追踪
"""

from __future__ import annotations

import modal

app = modal.App(
    "modal101-lifecycle",
    image=modal.Image.debian_slim(python_version="3.12"),
)


@app.cls(scaledown_window=30)
class Resource:
    @modal.enter()
    def open(self):
        print("enter: 打开资源")
        self.conn = {"opened": True}

    @modal.exit()
    def close(self):
        print("exit: 关闭资源")
        self.conn = None

    @modal.method()
    def work(self, x: int) -> dict:
        return {
            "x": x,
            "conn": self.conn,
            "is_local": modal.is_local(),
            "input_id": modal.current_input_id(),
            "call_id": modal.current_function_call_id(),
        }


@app.local_entrypoint()
def main():
    print("local?", modal.is_local())
    assert modal.is_local() is True
    r = Resource()
    a = r.work.remote(1)
    b = r.work.remote(2)
    print(a)
    print(b)
    assert a["is_local"] is False, a
    assert a["conn"] == {"opened": True}, a
    assert a["input_id"] and b["input_id"]
    assert a["input_id"] != b["input_id"]
    print("ALL ASSERTIONS PASSED")
