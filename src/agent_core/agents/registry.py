# Registry: tool name -> actual Python function
TOOL_REGISTRY = {}

def register_tool(name):
    def decorator(fn):
        TOOL_REGISTRY[name] = fn
        return fn
    return decorator