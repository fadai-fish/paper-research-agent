#实现工具注册，分发，返回所有工具schema
class ToolRegistry:

    def __init__(self):
        self._tools = {}

    def register(self, schema, handler):
        name = schema["name"]
        #工具名重复校验
        if name in self._tools:
            raise ValueError(f"Duplicate tool: {name}")
        #注册
        self._tools[name] = {
            "schema": schema,
            "handler": handler
        }
    #获取所有工具描述结构
    def get_schemas(self):
        return [
            tool["schema"]
            for tool in self._tools.values()
        ]
    #工具分发
    def execute(self, name, arguments):
        if name not in self._tools:
            raise ValueError(f"Unknown tool: {name}")

        return self._tools[name]["handler"](**arguments)