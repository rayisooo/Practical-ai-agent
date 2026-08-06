# Entry point / execution loop
import json

from anthropic import Anthropic

from agent_core.agents.researcher import ResearchAgent
from agent_core.config import settings
from agent_core.agents.registry import TOOL_REGISTRY


client = Anthropic(api_key=settings.anthropic_api_key)

def run_tool(name, input):
    """Executes a registered tool by name with the provided input."""
    if name in TOOL_REGISTRY:
        tool_function = TOOL_REGISTRY[name]
        return tool_function(**input)
    else:
        raise ValueError(f"Tool '{name}' is not registered.")


def run_agent(user_prompt):
    #initalize agent
    agent = ResearchAgent()

    messages = [
        {"role": "user", "content": user_prompt},
    ]

    # Step 1: Send user request to the LLM along with tool definitions
    response = client.messages.create(
        max_tokens=1024,
        system=agent.system_prompt, #passes agent prompt into the text....
        messages=messages,
        model="claude-sonnet-4-6",
        tools=agent.get_tool_definitions(),
        tool_choice={"type": "auto", "disable_parallel_tool_use": True},
    )

    # Loop until Claude stops asking for tools. Each iteration runs the requested
    # tool, appends the result to history, and asks Claude to continue.
    while response.stop_reason == "tool_use":
        tool_use = next(block for block in response.content if block.type == "tool_use")
        result = run_tool(tool_use.name, tool_use.input)

        messages.append({"role": "assistant", "content": response.content})
        messages.append(
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_use.id,
                        "content": json.dumps(result),
                    }
                ],
            }
        )
        response = client.messages.create(
            max_tokens=1024,
            system=agent.system_prompt,
            messages=messages,
            model="claude-sonnet-4-6",
            tools=agent.get_tool_definitions(),
            tool_choice={"type": "auto", "disable_parallel_tool_use": True},
        )

    final_text = next(block for block in response.content if block.type == "text")
    print(final_text.text)

if __name__ == "__main__":
    input_prompt = input("Enter your prompt: ")
    run_agent(input_prompt)