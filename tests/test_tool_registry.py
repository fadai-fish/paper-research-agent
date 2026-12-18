import pytest

from harness.tool_registry import ToolRegistry
from harness.tools import calculator, calculator_schema, register_builtin_tools


def test_empty_registry_returns_no_schemas():
    """刚创建的 Registry 中没有工具，应返回空列表。"""
    registry = ToolRegistry()

    assert registry.get_schemas() == []


def test_register_tool_and_get_schema():
    """注册 Schema 和 Handler 后，应能获取这个工具的完整 Schema。"""
    registry = ToolRegistry()

    registry.register(calculator_schema, calculator)

    assert registry.get_schemas() == [calculator_schema]


def test_register_builtin_tools():
    """入口注册内置工具后，模型可以获得 calculator 的 Schema，Registry 也能执行它。"""
    registry = ToolRegistry()
    register_builtin_tools(registry)

    assert calculator_schema in registry.get_schemas()
    assert registry.execute("calculator", {"a": 10, "b": 20}) == 30


def test_dispatch_multiple_tools_by_name():
    """注册多个工具后，Registry 应根据工具名找到正确的 Handler。"""
    registry = ToolRegistry()
    registry.register(calculator_schema, calculator)

    # 构造一个仅用于测试的乘法工具，复用计算器的数字参数定义。
    multiply_schema = {
        **calculator_schema,
        "name": "multiply",
        "description": "计算两个数字的乘积",
    }

    def multiply(a, b):
        return a * b

    registry.register(multiply_schema, multiply)

    # 两个工具使用相同参数，但应该分别执行对应的加法和乘法函数。
    assert registry.get_schemas() == [calculator_schema, multiply_schema]
    assert registry.execute("calculator", {"a": 3, "b": 4}) == 7
    assert registry.execute("multiply", {"a": 3, "b": 4}) == 12


def test_duplicate_tool_name_is_rejected():
    """重复注册同名工具应抛出异常，而且不能覆盖原先注册的工具。"""
    registry = ToolRegistry()
    registry.register(calculator_schema, calculator)

    # 故意使用相同名称、不同实现，检查重复注册是否会被拒绝。
    with pytest.raises(ValueError, match="Duplicate tool: calculator"):
        registry.register(calculator_schema, lambda a, b: a * b)

    assert registry.get_schemas() == [calculator_schema]
    assert registry.execute("calculator", {"a": 3, "b": 4}) == 7


def test_unknown_tool_raises_error():
    """执行未注册的工具时，应明确报告未知工具错误。"""
    registry = ToolRegistry()
    register_builtin_tools(registry)

    with pytest.raises(ValueError, match="Unknown tool: unknown"):
        registry.execute("unknown", {})
