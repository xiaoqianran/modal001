# ---
# 可部署的 MCP（Model Context Protocol）HTTP 服务
#
# 部署: modal deploy apps/04_mcp_tools.py
# 测试: modal run apps/04_mcp_tools.py::test_tool
# Inspector: npx @modelcontextprotocol/inspector  → Streamable HTTP → $URL/mcp/
# ---
"""给 Claude Code / 其它 Agent 用的云端工具箱。

MCP 让模型「调工具」而不是只聊天。这里提供:
  - current_date_and_time: 时区时间
  - echo_text: 回显（连通性探测）
  - list_modal101_services: 返回本教程各服务用途说明

对接 Claude Code 见 docs/05-对接Claude-Code.md
"""

from __future__ import annotations

import modal

app = modal.App("modal101-mcp")

image = modal.Image.debian_slim(python_version="3.12").uv_pip_install(
    "fastapi==0.115.14",
    "fastmcp==2.10.6",
    "pydantic==2.11.10",
)


def make_mcp_server():
    from fastmcp import FastMCP

    mcp = FastMCP("Modal101 Tools MCP")

    @mcp.tool()
    async def current_date_and_time(timezone: str = "Asia/Shanghai") -> str:
        """获取指定时区的当前日期时间（ISO8601）。"""
        from datetime import datetime
        from zoneinfo import ZoneInfo

        try:
            tz = ZoneInfo(timezone)
        except Exception as e:
            raise ValueError(f"无效时区 {timezone}: {e}") from e
        return datetime.now(tz).isoformat()

    @mcp.tool()
    async def echo_text(text: str) -> str:
        """回显文本，用于探测 MCP 是否连通。"""
        if not text or not str(text).strip():
            raise ValueError("text 不能为空")
        return f"echo: {text.strip()}"

    @mcp.tool()
    async def list_modal101_services() -> str:
        """列出 Modal101 教程里推荐部署的服务与用途。"""
        return (
            "1) modal101-hello-url — 验证 HTTPS URL\n"
            "2) modal101-embedding — 云端向量 /embed\n"
            "3) modal101-llm-openai — OpenAI 兼容 chat，给 Claude Code base_url\n"
            "4) modal101-mcp — 本 MCP 工具服务\n"
            "5) modal101-rss — RSS 抓取 + AI 摘要自动化\n"
        )

    return mcp


@app.function(image=image, scaledown_window=300)
@modal.asgi_app()
def web():
    """MCP over Streamable HTTP，挂在 /mcp/ 。"""
    from fastapi import FastAPI

    mcp = make_mcp_server()
    mcp_app = mcp.http_app(transport="streamable-http", stateless_http=True)
    fastapi_app = FastAPI(lifespan=mcp_app.router.lifespan_context)
    fastapi_app.mount("/", mcp_app, "mcp")
    return fastapi_app


@app.function(image=image)
async def test_tool(tool_name: str = "echo_text"):
    """部署后在云端用 FastMCP Client 探测工具（尽量用 async API）。"""
    from fastmcp import Client
    from fastmcp.client.transports import StreamableHttpTransport

    # 优先 aio，避免 async 上下文里阻塞警告
    try:
        base = await web.get_web_url.aio()
    except Exception:
        base = web.get_web_url()
    url = f"{base}/mcp/"
    print(f"MCP URL: {url}")
    transport = StreamableHttpTransport(url=url)
    client = Client(transport)
    async with client:
        tools = await client.list_tools()
        names = [t.name for t in tools]
        print("tools:", names)
        if tool_name not in names:
            raise RuntimeError(f"找不到工具 {tool_name}, 现有={names}")
        # 连续测三个工具，尽量多覆盖
        results = {}
        results["echo"] = str(
            (await client.call_tool("echo_text", {"text": "modal101-ok"})).data
        )
        results["time"] = str(
            (
                await client.call_tool(
                    "current_date_and_time", {"timezone": "Asia/Shanghai"}
                )
            ).data
        )
        results["list"] = str(
            (await client.call_tool("list_modal101_services")).data
        )[:200]
        print("results:", results)
        if tool_name == "echo_text" and "modal101-ok" not in results["echo"]:
            raise RuntimeError(f"echo 失败: {results['echo']}")
        return {"tools": names, "results": results}


@app.local_entrypoint()
def main():
    print("部署: modal deploy apps/04_mcp_tools.py")
    print("探测: modal run apps/04_mcp_tools.py::test_tool")
