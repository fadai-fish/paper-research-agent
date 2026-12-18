from unittest.mock import patch

import pytest

import main as cli
from harness.tool_registry import ToolRegistry


def test_cli_skips_blank_input_and_keeps_conversation_history(capsys):
    """空白行不发起 Agent 调用；有效输入进入 Agent 并保留在历史中。"""
    conversation = [{"role": "system", "content": "测试用系统提示"}]
    registry = ToolRegistry()

    with (
        patch.object(cli, "messages", conversation),
        patch.object(cli, "registry", registry),
        patch("builtins.input", side_effect=["", "   ", "你好", "q"]),
        patch("main.agent_loop", return_value="你好！") as mock_agent_loop,
    ):
        cli.main()

    # 检查 CLI 是否把消息历史和工具 Registry 一起传给 Agent Loop。
    mock_agent_loop.assert_called_once_with(conversation, registry)
    assert conversation[-1] == {"role": "user", "content": "你好"}
    assert "Agent: 你好！" in capsys.readouterr().out


@pytest.mark.parametrize("exit_command", ["q", "exit", "  Q  ", " EXIT "])
def test_cli_exit_commands_are_case_and_whitespace_insensitive(exit_command):
    """q 和 exit 去除首尾空格并忽略大小写后都应退出，不调用 Agent。"""
    with (
        patch.object(cli, "messages", [{"role": "system", "content": "测试"}]),
        patch("builtins.input", side_effect=[exit_command]),
        patch("main.agent_loop") as mock_agent_loop,
    ):
        cli.main()

    mock_agent_loop.assert_not_called()


@pytest.mark.parametrize("input_exception", [EOFError, KeyboardInterrupt])
def test_cli_exits_cleanly_on_eof_or_keyboard_interrupt(input_exception):
    """终端输入结束或用户按 Ctrl+C 时，CLI 应正常退出。"""
    with (
        patch.object(cli, "messages", [{"role": "system", "content": "测试"}]),
        patch("builtins.input", side_effect=input_exception),
        patch("main.agent_loop") as mock_agent_loop,
    ):
        cli.main()

    mock_agent_loop.assert_not_called()
