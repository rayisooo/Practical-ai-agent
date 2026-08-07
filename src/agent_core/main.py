# Entry point / execution loop
import json

from anthropic import Anthropic
from agent_core.config import settings
from agent_core.agents.researcher import ResearchAgent
from agent_core.agents.rfq_agent import RFQAgent


client = Anthropic(api_key=settings.anthropic_api_key)


def run_agent(user_prompt):
    #initalize agent
    from agent_core.agents.orchestratorAgent import OrchestratorAgent
    orchestrator_agent = OrchestratorAgent()
    agent_name = orchestrator_agent.route(user_prompt)

    #execute selected agent
    if agent_name == "researcher":
        return ResearchAgent().run_agent(user_prompt)
    elif agent_name == "rfq":
        return RFQAgent().run_agent(user_prompt)


if __name__ == "__main__":

    # input_prompt = input("Enter your prompt: ")
    # result = run_agent(input_prompt)
    # print(result)

    with open("/Users/raymondotoadese/jpm_smart_agent/rfq.json", "r", encoding="utf-8") as f:
        notes = json.load(f)

    for note in notes:
        result = run_agent(note["text"])        # The entire dictionary
        print(result)