# 对接 Claude Code / OpenAI 兼容客户端

部署 `apps/03_llm_openai_api.py` 成功后，你会得到类似：

```text
https://xiaoqianran1--modal101-llm-openai-api.modal.run
```

OpenAI SDK 的 **base_url** 要带 `/v1`：

```text
https://xiaoqianran1--modal101-llm-openai-api.modal.run/v1
```

## Python openai 客户端

```python
from openai import OpenAI

client = OpenAI(
    base_url="https://<你的-llm-url>/v1",
    api_key="not-needed",  # 我们示例未校验 key，填任意非空即可
)

r = client.chat.completions.create(
    model="llm",
    messages=[{"role": "user", "content": "用一句话介绍 Modal"}],
    max_tokens=64,
)
print(r.choices[0].message.content)
```

## curl

```bash
curl -s "$LLM_URL/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "llm",
    "messages": [{"role": "user", "content": "你好"}],
    "max_tokens": 64
  }'
```

## Claude Code

视版本不同，常见做法：

1. **自定义模型 / OpenAI 兼容端点**（若当前 Claude Code 支持）  
   - Base URL: `https://<llm-url>/v1`  
   - Model: `llm`  
   - API Key: 任意占位  

2. **环境变量**（部分集成读取）:

```bash
export OPENAI_BASE_URL="https://<llm-url>/v1"
export OPENAI_API_KEY="modal101"
export OPENAI_MODEL="llm"
```

3. **MCP 工具**：部署 `apps/04_mcp_tools.py` 后，在 MCP 配置里加：

```json
{
  "mcpServers": {
    "modal101": {
      "url": "https://<mcp-url>/mcp/"
    }
  }
}
```

Transport 选 **Streamable HTTP**。

> 注意：Claude Code 产品界面会迭代，以你本机版本的「自定义 provider / MCP」文档为准；本仓库保证的是 **URL 本身是标准 OpenAI chat + MCP HTTP**，任何兼容客户端都能接。

## 和「启动小模型做任务」的自动化

```bash
# 1) 部署模型 API
modal deploy apps/03_llm_openai_api.py

# 2) 部署 MCP 工具
modal deploy apps/04_mcp_tools.py

# 3) Claude Code / 脚本把 base_url 指到 1)，MCP 指到 2)
# 4) RSS 摘要可独立跑，不必经过 Claude
modal run apps/05_rss_summarizer.py
```
