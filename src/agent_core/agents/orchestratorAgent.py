from anthropic import Anthropic
from agent_core.config import settings
from agent_core.agents.researcher import ResearchAgent
from agent_core.agents.rfq_agent import RFQAgent
from agent_core.agents.live_rfq_agent import LiveRFQAgent

client = Anthropic(api_key=settings.anthropic_api_key)

AGENTS = {
    "researcher": ResearchAgent.run_agent,
    # "rfq": RFQAgent.run_agent
    "rfq": LiveRFQAgent.run_agent
}

ROUTE_TOOL = {
    "name": "route_to",
    "description": "Pick which agent should handle the user's request",
    "input_schema": {
        "type": "object",
        "properties": {
            "agent_name": {"type": "string", "enum": list(AGENTS.keys())}
        },
        "required": ["agent_name"],
    },
}


class OrchestratorAgent:
    def __init__(self):
        self.name = "Orchestrator"
        self.role = "task orchestration agent"
        self.system_prompt = (
            """
            You are an Orchestrator agent. Your role is to orchestrate the execution 
            of tasks by coordinating with other agents and tools.

            Agents:
            - Researcher Agent: Responsible for gathering information and providing insights based on user queries. 
              It has access to tools like web_search, ticker_quote, and balance_sheet.
            - live RFQ Agent: Responsible for handling request for quotes (RFQs) for clients.
            """
        )

    def route(self, query: str) -> str:
        response = client.messages.create(
            max_tokens=100,
            system=self.system_prompt,
            messages=[{"role": "user", "content": query}],
            model="claude-sonnet-4-6",
            tools=[ROUTE_TOOL],
            tool_choice={"type": "tool", "name": "route_to"},
        )

        tool_call = response.content[0]
        return tool_call.input["agent_name"]


