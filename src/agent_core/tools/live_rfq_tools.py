from dataclasses import dataclass
from typing import  Optional

@dataclass 
class ComplianceResults:
    approved: bool
    reason: str
    requires_escalataion: bool = False

@dataclass 
class PriceQuote:
    ticker: str
    option_type: str
    notional: str
    vol_points: float
    bid_ask_spread: float
    settlements: str


# --- mock "source of truth" data -------------------------------------------
 
RESTRICTED_TICKERS = {"ABC"}
POSITION_LIMITS = {"XYZ": 50_000}
SIGN_OFF_THRESHOLD = 100_000
BASE_VOL = {"XYZ": 22.5, "ABC": 30.0, "DEF": 18.0}


def check_compliance(ticker: str, notional: str):
    if ticker in RESTRICTED_TICKERS:
        return ComplianceResults(
            approved=False,
            reason=f"{ticker} failed to meet compliance requirements"
        )

    limit = POSITION_LIMITS.get(ticker)
    if(limit and notional > limit):
        return ComplianceResults(
            approved=False,
            reason=f"Requested notional {notional:,} exceeds the {limit:,} contract position limit for {ticker}.",
            requires_escalation=True,
        )
    if notional > SIGN_OFF_THRESHOLD: 
        return ComplianceResults(
            approved=True,
            reason=f"Notional {notional:,} exceeds {SIGN_OFF_THRESHOLD} requires second trader sign-off."
        )
    return ComplianceResults(approved=True,reason="Within standard limits.")

def price_option(ticker:str, option_type:str, notional:int, tenor:Optional[str]= None)-> PriceQuote:
    base = BASE_VOL.get(ticker, 25.0)
    # bigger size -> wider spread (illustrative liquidity effect)
    spread = round(0.4 + (notional / 500_000), 2)
    return PriceQuote(
        ticker=ticker,
        option_type=option_type,
        notional=notional,
        vol_points=base,
        bid_ask_spread=spread,
        settlement="end-of-day" if tenor else "T+1",
    )

# if __name__ == "__main__":
#     print(check_compliance("XYZ", 10_000))
#     print(check_compliance("ABC", 1_000))
#     print(check_compliance("XYZ", 60_000))
#     print(price_option("XYZ", "call", 10_000, tenor="Dec"))