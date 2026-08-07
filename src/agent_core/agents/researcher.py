from agent_core.tools.trading_data_tools import web_search
from agent_core.tools.trading_data_tools import ticker_quote
from agent_core.tools.trading_data_tools import balance_sheet
from anthropic import Anthropic
from agent_core.config import settings
from agent_core.agents.registry import TOOL_REGISTRY
from agent_core.agents.registry import run_tool
import json

client = Anthropic(api_key=settings.anthropic_api_key)


class ResearchAgent:
    def __init__(self):
        self.name = "Researcher"
        self.role = "information gathering agent"
        self.system_prompt = (
            "You are a Researcher agent. Your role is to gather information and provide insights "
            "based on user queries."
            "Use these tools to fetch real-time data and information as needed."
        )
        self.tools = {
            # "web_search": web_search,
            "ticker_quote": ticker_quote,
            "balance_sheet": balance_sheet
        }

    def get_tool_definitions(self) -> list:
        """Returns the Anthropic-compatible tool schema for the web search tool."""

        return [{
                "name": "web_search",
                "description": "Search the internet for real-time information and facts.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "The exact search terms."
                        }
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "ticker_quote",
                "description": "Fetch the latest price and volume information for a specific stock ticker.",
                "input_schema": {  
                    "type": "object",
                    "properties": {
                        "ticker": {
                            "type": "string",
                            "description": "The stock ticker symbol (e.g., AAPL, GOOGL)."
                        }
                    },
                    "required": ["ticker"] 
                }
            },
            {
                "name": "balance_sheet",
                "description": "Fetch the annual and quarterly balance sheets for a specific company.",
                "input_schema": {
                    "type": "object",
                        "properties": {
                        "ticker": {
                                "type": "string",
                                "description": "The stock ticker symbol (e.g., AAPL, GOOGL)."
                        }
                        },
                    "required": ["ticker"]
                }
        }]

    def run_agent(self, user_prompt):
        print(f"Running ResearchAgent")
        
        messages = [
            {"role": "user", "content": user_prompt},
        ]

        # Step 1: Send user request to the LLM along with tool definitions
        response = client.messages.create(
            max_tokens=1024,
            system=self.system_prompt, #passes agent prompt into the text....
            messages=messages,
            model="claude-sonnet-4-6",
            tools=self.get_tool_definitions(),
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
                system=self.system_prompt,
                messages=messages,
                model="claude-sonnet-4-6",
                tools=self.get_tool_definitions(),
                tool_choice={"type": "auto", "disable_parallel_tool_use": True},
            )

        final_text = next(block for block in response.content if block.type == "text")
            # print(final_text.text)
        return final_text.text