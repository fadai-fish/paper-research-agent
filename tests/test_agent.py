
from types import SimpleNamespace
from unittest.mock import patch

from harness.agent import agent_loop


# 测试普通对话，不调用工具

def test_no_tool_call():
    response = SimpleNamespace(
        status="completed",
        output=[],
        output_text="你好"
    )
    #mock 具有预设行为的模拟对象替换了原函数。
    with patch("harness.agent.chat", return_value=response) as mock_chat:
        messages = [
            {"role": "user", "content": "你好"}
        ]

        result = agent_loop(messages)

        assert result == "你好"
        assert mock_chat.call_count == 1


# 测试工具调用
def test_tool_call():
    tool_call = SimpleNamespace(
        type="function_call",
        name="calculator",
        arguments='{"a": 10, "b": 20}',
        call_id="call_001"
    )

    response1 = SimpleNamespace(
        status="completed",
        output=[tool_call],
        output_text=""
    )

    response2 = SimpleNamespace(
        status="completed",
        output=[],
        output_text="计算结果是30"
    )

    with patch(
        "harness.agent.chat",
        side_effect=[response1, response2]
    ) as mock_chat:

        messages = [
            {"role": "user", "content": "计算10+20"}
        ]

        result = agent_loop(messages)

        assert result == "计算结果是30"
        assert mock_chat.call_count == 2

        assert messages[-1] == {
            "type": "function_call_output",
            "call_id": "call_001",
            "output": "30"
        }
