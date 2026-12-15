# V0.1 Agent Loop 学习记录

## 核心原理

Agent Loop 把模型和外部工具连接起来：模型根据当前消息决定是否需要工具、调用哪个工具；Harness 负责执行模型请求的工具，将结果按调用 ID 写回消息历史，再请求模型继续处理。模型不再请求工具时，本轮结束。

本项目有两个不同的循环：

- **Agent Loop（内层）**：一次用户请求内执行“模型 → 工具 → 工具结果 → 模型”，直到模型不再请求工具，或达到本项目设置的模型调用上限。
- **CLI REPL（外层）**：反复读取用户输入、调用一次 Agent Loop、显示回答；用户输入 `q`/`exit` 或终端结束输入时退出。

## 消息协议与源码

参考 [Learn Claude Code s01](https://github.com/shareAI-lab/learn-claude-code/tree/main/s01_agent_loop) 的单 Loop 结构。本项目选择 OpenAI Responses API，使用其原生协议：模型工具请求是 `function_call`，工具结果是带同一 `call_id` 的 `function_call_output`。工具请求与结果必须对应，模型才可以根据结果继续回答。

- `harness/provider.py`：发送一次 Responses API 请求。
- `harness/tools.py`：定义 calculator 的 Function Schema 和执行函数。
- `harness/agent.py`：保存模型输出、识别工具请求、执行工具、按 `call_id` 回填结果并继续循环。
- `main.py`：维护跨用户轮次的消息历史，负责 CLI 输入与退出。

## 与 s01 的实现差异

- s01 使用 Anthropic Messages API 的 `tool_use`/`tool_result`；本项目使用 OpenAI Responses API 的 `function_call`/`function_call_output`，协议结构不同，不能混用。
- s01 用 Bash 作为工具；本项目只提供无副作用的 calculator。
- s01 的 Agent Loop 是 `while True`，模型不请求工具时退出。本项目额外限制每轮最多 10 次模型调用；达到上限时，已请求的工具仍会执行并回填，然后返回未生成最终回答的提示。
- s01 的 REPL 跳过空输入，并支持 `q`、`exit`、EOF 和 Ctrl+C。本项目 CLI 采用相同的基本交互行为。

## 测试记录

- 离线测试命令：`OPENAI_API_KEY=test MODEL_ID=test .venv/bin/python -m pytest -q`
- 结果：`13 passed`。测试通过 mock 模型响应覆盖普通回答、工具调用、连续工具调用、工具错误、模型调用上限、非正常模型状态，以及 CLI 空输入和退出行为。该命令没有请求真实模型 API。

## 真实 API 冒烟测试

2026-12-16 使用项目 `.env` 配置执行以下命令。密钥没有写入此记录。

```bash
.venv/bin/python - <<'PY'
from harness.agent import agent_loop

messages = [
    {
        "role": "system",
        "content": "你是一个智能助手。回答计算问题时必须使用 calculator 工具，不要心算。",
    },
    {
        "role": "user",
        "content": "请调用 calculator 工具计算 123 + 456，并告诉我结果。",
    },
]

answer = agent_loop(messages)
tool_calls = [
    item for item in messages
    if getattr(item, "type", None) == "function_call"
]
tool_outputs = [
    item for item in messages
    if isinstance(item, dict) and item.get("type") == "function_call_output"
]

print("Agent 回答:", answer)
print("工具调用:", [(item.name, item.call_id) for item in tool_calls])
print("工具结果:", [(item["call_id"], item["output"]) for item in tool_outputs])

if not tool_calls or not tool_outputs:
    raise SystemExit("失败：没有观察到完整的 calculator 工具调用与结果回填。")
if any(output["output"] != "579" for output in tool_outputs):
    raise SystemExit("失败：calculator 返回结果不是 579。")
PY
```

实际结果：

```text
Agent 回答: 计算结果为：**123 + 456 = 579**
工具调用: [('calculator', 'call_16e057279b2440c88c3956b2')]
工具结果: [('call_16e057279b2440c88c3956b2', '579')]
```

结论：真实模型调用成功；模型发起 calculator 调用，Harness 执行并按相同 `call_id` 回填 `579`，模型根据工具结果返回最终回答。

## V0.1 复盘

V0.1 实现了单 Provider 调用、一个工具、按模型工具请求驱动的 Agent Loop 和外层 CLI。离线测试验证控制流程，真实 API 冒烟测试验证配置、Provider 与工具调用链路。V0.1 暂不包含通用工具 Registry、持久化会话、状态管理、Hooks 或上下文压缩，这些属于后续版本。
