from dataclasses import dataclass, fields
from typing import Optional
import re

class ParsedRFQ:
    raw_text: str
    ticker: Optional[str] = None
    option_type: Optional[str] = None # "call" or "put"
    notional: Optional[str] = None # number of contracts
    strike: Optional[float] = None
    tenor: Optional[str] = None  # e.g. "Dec", "30-day"
    client_id: Optional[str] = None 

    def missing_fields(self):
        """Returns a message if any required fields are missing."""
        required = ["ticker", "option_type", "notional"]
        for x in required:
            # Using None as a default prevents the code from crashing
            if getattr(self, x, None) is None: 
                return f"Field {x} is missing"
        return None  # Returns None if all fields exist

NUMBER_WORD_MULTIPLIERS = {"k": 1_000, "m": 1_000_000}
 
#Helper function for the tool
def _parse_notional(text: str) -> Optional[int]:
    match = re.search(r"(\d+(?:\.\d+)?)\s*([km]?)\s*(?:contracts|cts)?", text, re.IGNORECASE)
    if not match:
        return None
    number, suffix = match.groups()
    multiplier = NUMBER_WORD_MULTIPLIERS.get(suffix.lower(), 1)
    return int(float(number) * multiplier)

def _parse_option_type(text: str) -> Optional[str]:
    if re.search(r"\bcalls?\b", text, re.IGNORECASE):
        return "call"
    if re.search(r"\bputs?\b", text, re.IGNORECASE):
        return "put"
    return None

def _parse_ticker(text: str) -> Optional[str]:
    # crude heuristic: an all-caps 2-5 letter token that isn't a known keyword
    stopwords = {"RFQ", "ATM", "OTM", "ITM"}
    for token in re.findall(r"\b[A-Z]{2,5}\b", text):
        if token not in stopwords:
            return token
    return None

def _parse_strike(text: str) -> Optional[float]:
    match = re.search(r"strike\s*(\d+(?:\.\d+)?)|\b(\d+(?:\.\d+)?)\s*(?:calls?|puts?)\b", text, re.IGNORECASE)
    if match:
        value = match.group(1) or match.group(2)
        return float(value) if value else None
    return None

def _parse_tenor(text: str) -> Optional[str]:
    months = r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
    match = re.search(months, text)
    if match:
        return match.group(1)
    match = re.search(r"(\d+)[\s-]*day", text, re.IGNORECASE)
    if match:
        return f"{match.group(1)}-day"
    return None

#Tool we will be using 
def parse_rfq(text:str, client_id:Optional[str] = None) -> ParsedRFQ:
    return ParsedRFQ(
        raw_text = text,
        ticker = _parse_ticker(text),
        option_type = _parse_option_type(text),
        notional = _parse_notional(text),
        strike = _parse_strike(text),
        tenor = _parse_tenor(text),
        client_id = client_id
    )