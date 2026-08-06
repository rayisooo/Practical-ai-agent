from agent_core.tools.trading_data_tools import web_search
from agent_core.tools.trading_data_tools import ticker_quote
from agent_core.tools.trading_data_tools import balance_sheet



class ResearchAgent:
    def __init__(self):
        self.name = "Researcher"
        self.role = "information gathering agent"
        self.system_prompt = (
            "You are a Researcher agent. Your role is to gather information and provide insights "
            "based on user queries. You have access to the following tools: web_search and ticker_quote. "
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