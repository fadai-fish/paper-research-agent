
TOOLS = [
    {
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
]


def calculator(a, b):
    return a + b


def execute_tool(name, arguments):
    if name == "calculator":
        return calculator(**arguments)

    raise ValueError(f"Unknown tool: {name}")
