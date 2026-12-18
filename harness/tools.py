calculator_schema = {
    "type": "function",
    "name": "calculator",
    "description": "计算两个数字的和",
    "parameters": {
        "type": "object",
        "properties": {
            "a": {"type": "number"},
            "b": {"type": "number"}
        },
        "required": ["a", "b"],
        "additionalProperties": False
    },
    "strict": True
}

def calculator(a, b):
    return a + b


#注册内置工具
def register_builtin_tools(registry):
    registry.register(calculator_schema, calculator)