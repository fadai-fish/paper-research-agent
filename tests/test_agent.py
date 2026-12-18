import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from harness.agent import MAX_MODEL_CALLS, agent_loop
from harness.tool_registry import ToolRegistry
from harness.tools import register_builtin_tools


@pytest.fixture
def registry():
    """为每个测试创建独立的 Registry，并注册内置工具，避免测试之间互相影响。"""
    registry = ToolRegistry()
    register_builtin_tools(registry)
    return registry


def make_tool_call(call_id, arguments=None, name="calculator"):
    """构造与 OpenAI Responses API function_call 相似的模拟对象。"""
    if arguments is None:
        arguments = {"a": 10, "b": 20}

    return SimpleNamespace(
        type="function_call",
        name=name,
        arguments=json.dumps(arguments),
        call_id=call_id,
    )


def make_response(output, output_text="", status="completed"):
    """构造 Agent Loop 所需的最小模型响应。"""
    return SimpleNamespace(
        status=status,
        output=output,
        output_text=output_text,
    )


def test_no_tool_call_returns_model_text(registry):
    """模型直接回答时，Loop 应返回文本，并且只调用一次模型。"""
    response = make_response(output=[], output_text="你好")

    with patch("harness.agent.chat", return_value=response) as mock_chat:
        messages = [{"role": "user", "content": "你好"}]

        result = agent_loop(messages, registry)

    assert result == "你好"
    # 确认只调用了一次模型，并且传入了 Registry 中的工具 Schema。
    mock_chat.assert_called_once_with(messages, registry.get_schemas())


def test_tool_call_result_is_added_to_history(registry):
    """一次工具调用后，工具结果应按 call_id 写回，再由模型生成最终答案。"""
    tool_call = make_tool_call("call_001")
    first_response = make_response(output=[tool_call])
    final_response = make_response(output=[], output_text="计算结果是30")

    with patch(
        "harness.agent.chat",
        side_effect=[first_response, final_response],
    ) as mock_chat:
        messages = [{"role": "user", "content": "计算10+20"}]

        result = agent_loop(messages, registry)

    assert result == "计算结果是30"
    assert mock_chat.call_count == 2
    assert messages[-1] == {
        "type": "function_call_output",
        "call_id": "call_001",
        "output": "30",
    }


def test_continuous_tool_calls_continue_until_model_answers(registry):
    """模型连续两轮请求工具时，Loop 应逐轮回填结果并继续请求模型。"""
    first_call = make_tool_call("call_001", {"a": 1, "b": 2})
    second_call = make_tool_call("call_002", {"a": 3, "b": 4})
    responses = [
        make_response(output=[first_call]),
        make_response(output=[second_call]),
        make_response(output=[], output_text="两次计算完成"),
    ]

    with patch("harness.agent.chat", side_effect=responses) as mock_chat:
        messages = [{"role": "user", "content": "连续做两次计算"}]

        result = agent_loop(messages, registry)

    assert result == "两次计算完成"
    assert mock_chat.call_count == 3
    # 历史中每轮先保存模型的 function_call，再追加对应的工具结果；
    # 因此先筛出工具结果，再按顺序检查两个调用的回填内容。
    tool_outputs = [
        item for item in messages
        if isinstance(item, dict) and item.get("type") == "function_call_output"
    ]
    assert tool_outputs == [
        {
            "type": "function_call_output",
            "call_id": "call_001",
            "output": "3",
        },
        {
            "type": "function_call_output",
            "call_id": "call_002",
            "output": "7",
        },
    ]


def test_tool_error_is_returned_to_model_as_tool_output(registry):
    """工具执行失败也要回填对应调用 ID，让模型有机会解释或继续处理。"""
    tool_call = make_tool_call("call_error")
    tool_response = make_response(output=[tool_call])
    final_response = make_response(output=[], output_text="计算器执行失败")

    with (
        patch(
            "harness.agent.chat",
            side_effect=[tool_response, final_response],
        ),
        # 模拟 Registry 执行工具时抛出异常，检查 Loop 能否处理错误。
        patch.object(
            registry,
            "execute",
            side_effect=ValueError("参数错误"),
        ),
    ):
        messages = [{"role": "user", "content": "计算一个数"}]

        result = agent_loop(messages, registry)

    assert result == "计算器执行失败"
    assert messages[-1] == {
        "type": "function_call_output",
        "call_id": "call_error",
        "output": "Error: 参数错误",
    }


def test_loop_stops_after_maximum_model_calls_and_pairs_tool_results(registry):
    """模型一直请求工具时，Loop 应在上限停止且不留下未配对的工具请求。"""
    responses = [
        make_response(output=[make_tool_call(f"call_{index}")])
        for index in range(MAX_MODEL_CALLS)
    ]

    with (
        patch("harness.agent.chat", side_effect=responses) as mock_chat,
        patch.object(registry, "execute", return_value="ok"),
    ):
        messages = [{"role": "user", "content": "持续调用工具"}]

        result = agent_loop(messages, registry)

    assert mock_chat.call_count == MAX_MODEL_CALLS
    assert result == (
        f"本轮已达到最大模型调用次数（{MAX_MODEL_CALLS}），未生成最终回答。"
    )

    # 确认每个 function_call 都有相同 call_id 的 function_call_output。
    function_call_ids = {
        item.call_id
        for item in messages
        if getattr(item, "type", None) == "function_call"
    }
    tool_outputs = [
        item for item in messages
        if isinstance(item, dict) and item.get("type") == "function_call_output"
    ]
    output_call_ids = {item["call_id"] for item in tool_outputs}

    assert len(tool_outputs) == MAX_MODEL_CALLS
    assert output_call_ids == function_call_ids


def test_non_completed_model_response_raises_error(registry):
    """非正常结束的模型响应不能被误认为成功回答。"""
    response = make_response(output=[], status="incomplete")

    with patch("harness.agent.chat", return_value=response):
        with pytest.raises(RuntimeError, match="incomplete"):
            agent_loop([{"role": "user", "content": "测试异常状态"}], registry)
