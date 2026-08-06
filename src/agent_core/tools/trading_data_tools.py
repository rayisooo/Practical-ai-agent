import json
import requests
from agent_core.config import settings
from agent_core.agents.registry import register_tool


trading_api_key = settings.stock_api_key

@register_tool("web_search")
def web_search(query: str) -> str:
    """simulate a web search"""
    print("Web search tool is executing......")

    mock_result = {
        "query":query,
        "result": [
            {
                "title": "Latest AI Update",
                "snippet":"autonomous agents"
            }
        ]
    }
    return json.dumps(mock_result)

@register_tool("ticker_quote")
def ticker_quote(ticker:str)-> str:
    """This endpoint returns the latest price and volume information for a ticker of your choice. You can specify one ticker per API request."""
    print("ticker quote tool is executing......")

    try: 
        r = requests.get(f'https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={ticker}&apikey={trading_api_key}')
        data = r.json()
        # print(data)

        # I could strip out useless payload metadata to save agent tokens but that will be for the future since as of right now i have no idea what the data will look like.
        return json.dumps(data)
    except Exception as e:
        print(f"Error fetching ticker quote: {e}")
        return json.dumps({"error": str(e)})

@register_tool("balance_sheet")
def balance_sheet(ticker:str)-> str:
    """This API returns the annual and quarterly balance sheets for the company of interest, with normalized fields mapped 
    to GAAP and IFRS taxonomies of the SEC. Data is generally refreshed 
    on the same day a company reports its latest earnings and financials."""

    print("balance sheet tool is executing......")
    try:
        url = f'https://www.alphavantage.co/query?function=BALANCE_SHEET&symbol={ticker}&apikey={trading_api_key}'
        r = requests.get(url)
        data = r.json()

        return json.dumps(data)

    except Exception as e:
        print(f"Error fetching balance sheet: {e}")
        return json.dumps({"error": str(e)})