from dataclasses import dataclass
from typing import List, Optional
from anthropic import Anthropic
import json
from agent_core.tools.live_rfq_tools import check_compliance, price_option, ComplianceResults, PriceQuote
from agent_core.config import settings
from agent_core.helper.parser import ParsedRFQ, parse_rfq

#This will be loggins all the things the agent did so we can output it if we need to do any tracing...
class AgentTrace:
      def __init__(self, agent_name: str, agent_description: str):
          self.agent_name = agent_name
          self.agent_description = agent_description
          self.trace = []

      def add_trace(self, role: str, content: str):
          self.trace.append({"role": role, "content": content})

@dataclass
class AgentResult:
    status: str  # "needs_clarification" | "declined" | "quoted"
    message: str
    trace: AgentTrace = None
    quote: Optional[PriceQuote] = None
    sources: Optional[List[dict]] = None

def build_llm_prompt(parsed: ParsedRFQ, quote: PriceQuote) -> str:

    return f"""
        Quote to write rationale for

        - ticker : {quote.ticker}
        - option_type : {quote.option_type}
        - notional: {quote.notional}
        - vol_points: {quote.vol_points}
        - bid_ask_spread: {quote.bid_ask_spread}
        - settlement: {quote.settlement}
        - tenor requested: {parsed.tenor or "not specified"}

    write rationale text now
    """

class LiveRFQAgent:
    def __init__(self, rfq_text):
        self.agent_name = "LiveRFQAgent"
        self.agent_description = ("RFQ Agent that handles requests for quotes.")
        self.rfq_text = rfq_text
        self.system_prompt = ("""
            
            You are a highly deterministic, low latency RFQ Agent at JP Morgan.
            - Your role is to handle request for quotes for our clients. anything that deals with number s
            should be done by the tools. You are to orchestrate the tools.
            - Since you are deterministic, do not round up the values you received from the tools.

            Steps to follow:
            1. Parse the incoming RFQ request.
            2. If anything is unclear or when parsing any data is missing or invalid, respond with a message indicating that clarification is needed.
            3.make sure we meet the right compliance standards if something is restrcited lets fail early and not quote it.
            4. Pull relevant desk notes for the underlying ticker.
            5. lets price it deterministically using the tools we have at our disposal.
            6. Return the quote in the expected JSON schema format based on tool outputs.
        """)


    def run_agent(self):
        # PARSE THE TEXT WITH THE RFQ PARSER....
        parsed_text = parse_rfq(self.rfq_text)

        # COMPLIANCE CHECK
        compliance: ComplianceResults = check_compliance(parsed_text.ticker, parsed_text.notional)
        
        if(compliance.approved == False):
            return compliance.reason

        # PRICE THE OPTON WITH THE VALUES OF THE PARSED TEXT NO SPACE FOR HALLUCINATION....
        priced_option = price_option(
                parsed_text.ticker,
                parsed_text.option_type, 
                parsed_text.notional, 
                parsed_text.tenor
            )
        
        #CALL MODEL AND GIVE IT THE INFROMATION IT NEEDS
        client = Anthropic(api_key=settings.anthropic_api_key)
        result = client.messages.create(
            max_tokens=1024,
            system=self.system_prompt,
            messages=build_llm_prompt(parse_rfq(self.rfq_text), priced_option)
        )

        print(AgentResult(
            status="quoted",
            message=result.text,
            quote=priced_option,
        ))







