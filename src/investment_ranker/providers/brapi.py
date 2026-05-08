from datetime import date

import requests


class BrapiProvider:
    name = "brapi"

    def __init__(self, token: str | None = None) -> None:
        self.token = token

    def fetch_quote(self, ticker: str) -> dict | None:
        clean_ticker = ticker.replace(".SA", "")
        params = {"fundamental": "true", "dividends": "true"}
        if self.token:
            params["token"] = self.token

        response = requests.get(
            f"https://brapi.dev/api/quote/{clean_ticker}", params=params, timeout=30
        )
        response.raise_for_status()
        results = response.json().get("results", [])
        if not results:
            return None

        item = results[0]
        return {
            "ticker": ticker,
            "name": item.get("longName") or item.get("shortName"),
            "currency": item.get("currency"),
            "exchange": "B3",
            "listing_segment": item.get("segment"),
            "government_controlling_shareholder": None,
            "price": item.get("regularMarketPrice"),
            "dividend_yield": item.get("dividendYield"),
            "trailing_pe": item.get("priceEarnings"),
            "price_to_book": item.get("priceToBook"),
            "profit_margin": None,
            "net_margin": None,
            "profitable_years": None,
            "shareholders_equity": item.get("equity"),
            "market_cap": item.get("marketCap"),
            "as_of": date.today(),
            "source": self.name,
        }
