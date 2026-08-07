# Registry: tool name -> actual Python function
TOOL_REGISTRY = {}

def run_tool(name, input):
    """Executes a registered tool by name with the provided input."""
    if name in TOOL_REGISTRY:
        tool_function = TOOL_REGISTRY[name]
        return tool_function(**input)
    else:
        raise ValueError(f"Tool '{name}' is not registered.")

def register_tool(name):
    def decorator(fn):
        TOOL_REGISTRY[name] = fn
        return fn
    return decorator