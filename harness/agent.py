
import json

from harness.provider import chat
from harness.tool_registry import ToolRegistry
MAX_MODEL_CALLS = 10


def agent_loop(messages: list, registry: ToolRegistry):

    for _ in range(MAX_MODEL_CALLS):

        # 1. 调用模型
        response = chat(messages, registry.get_schemas())

        # 2. 检查响应状态
        if response.status != "completed":
            raise RuntimeError(
                f"Model response status: {response.status}"
            )
        #{"type": "function_call", "call_id": "call_abc123", "name": "calculator", "arguments": "{\"expr\": \"2 + 3\"}"}
        #{"type": "function_call_output", "call_id": "call_abc123", "output": "{\"result\": 5}"}
        # 3. 保存模型返回的所有 Items
        messages.extend(response.output)

        # 4. 提取工具调用请求
        tool_calls = [
            item for item in response.output
            if item.type == "function_call"
        ]

        # 5. 没有工具调用，结束循环
        if not tool_calls:
            return response.output_text

        # 6. 执行工具
        for tool_call in tool_calls:

            try:
                arguments = json.loads(tool_call.arguments)#OpenAI 接口把参数打包成 JSON 字符串

                result = registry.execute(
                    tool_call.name,
                    arguments
                )

            except Exception as e:
                result = f"Error: {e}"

            # 7. 将工具执行结果加入历史
            messages.append({
                "type": "function_call_output",
                "call_id": tool_call.call_id,
                "output": str(result)
            })

    return f"本轮已达到最大模型调用次数（{MAX_MODEL_CALLS}），未生成最终回答。"
