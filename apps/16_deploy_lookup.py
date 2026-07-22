# ---
# 部署后跨进程调用：Function.lookup / Cls.lookup
#
# 先: modal deploy apps/01_hello_url.py   # 或任意已部署 app
# 再: modal run apps/16_deploy_lookup.py
# ---
"""把 Modal 当「远程微服务注册表」:

  进程 A: modal deploy 暴露 Function
  进程 B: Function.lookup("app-name", "fn_name").remote(...)

Web URL 适合任意语言；lookup 适合 Python ↔ Python 且不要 HTTP 序列化。
"""

from __future__ import annotations

import modal

app = modal.App("modal101-lookup-client")


@app.function()
def call_deployed_square_if_any() -> dict:
    """尝试 lookup 本教程 map-spawn 里的 square（需先 deploy 06）。"""
    try:
        # deploy 后名字是 app 名 + 函数名
        f = modal.Function.from_name("modal101-map-spawn", "square")
        return {"ok": True, "result": f.remote(9)}
    except Exception as e:
        return {
            "ok": False,
            "error": str(e),
            "hint": "先 modal deploy apps/06_map_spawn.py 或 modal run 不足以 lookup 持久函数",
        }


@app.local_entrypoint()
def main():
    # from_name 在本地也可直接用（需已 deploy 06）
    try:
        f = modal.Function.from_name("modal101-map-spawn", "square")
        local_r = f.remote(8)
        print("lookup local client:", local_r)
        assert local_r["n2"] == 64, local_r
    except Exception as e:
        print("lookup failed:", e)
        print("hint: modal deploy apps/06_map_spawn.py")
        raise
    remote_r = call_deployed_square_if_any.remote()
    print("via function:", remote_r)
    assert remote_r.get("ok") is True, remote_r
    assert remote_r["result"]["n2"] == 81, remote_r
    print("ALL ASSERTIONS PASSED")
