import json
from anthropic import Anthropic
from agent_core.config import settings
from agent_core.agents.registry import run_tool
from agent_core.tools.request_for_quote_tools import get_market_spot_price
from agent_core.tools.request_for_quote_tools import qtr_derivative_pricing_engine

client = Anthropic(api_key=settings.anthropic_api_key)

class RFQAgent:
    def __init__(self):
        print("Initializing RFQAgent...")
        self.name = "RFQAgent",
        self.role = "Request for Quote Agent",
        self.system_prompt = (
        """
            You are a Hightly determeninsitc, low latency RFQ Agent at JPmorgan.
            Your role is to handle request for quotes for out clients
            You are to never actually do the math yourself! Let the Tools do the math for you. You are to orchestrate the tools.
            Since you are determinstic do not round up the values you received from the tools. You should always return the exact values you received from the tools.

            :
            You should respond with the expected JSON schema i give you and it should be filled with the data you have gathered 
            from the tools.

            #EXPECTED RESPONSE SCHEMA:

            {
                "outbound_rfq_response": {
                    "rfq_id": "",
                    "status": "EXECUTABLE_QUOTE",
                    "client": "",
            
                    "quote_details": {
                    "put_strike": float,
                    "call_strike": float,
                    "premium_net_usd": float,
                    "jpm_execution_fee_usd": float,
                    "total_upfront_cost_usd": float
                    },
                    "greeks": {
                    "delta": float,
                    "vega": float
                    }
                }
            }
        """)
        self.tools = {
            "get_market_spot_price": get_market_spot_price,
            "qtr_derivative_pricing_engine": qtr_derivative_pricing_engine
        }

    def get_tool_definitions(self) -> list:
        """Returns the Anthropic-compatible tool schema for the RFQ tools."""
        return [
            {
                "name": "get_market_spot_price",
                "description": "Fetch the current market spot price for a given underlying basket.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "underlying_basket": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of underlying assets (e.g., ['AAPL', 'MSFT', 'GOOGL'])."
                        }
                    },
                    # "required": ["underlying_basket"]
                }
            },
            {
                "name": "qtr_derivative_pricing_engine",
                "description": "Calculate derivative pricing for a given underlying basket.",
                "input_schema": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        ]

    def run_agent(self, user_prompt)-> str:
                print(f"Running RfqAgent")
                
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