from datetime import date

import pandas as pd
import yfinance as yf

from investment_ranker.models import AssetClass


class YahooProvider:
    name = "yfinance"

    def fetch_metrics(self, ticker: str) -> dict:
        yf_ticker = yf.Ticker(ticker)
        info = yf_ticker.get_info()
        net_margin = _number_or_none(info.get("profitMargins"))
        return {
            "ticker": ticker,
            "name": info.get("longName") or info.get("shortName"),
            "currency": info.get("currency"),
            "exchange": info.get("exchange"),
            "listing_segment": None,
            "government_controlling_shareholder": None,
            "price": _first_number(info, "currentPrice", "regularMarketPrice", "previousClose"),
            "dividend_yield": _normalize_yield(info.get("dividendYield")),
            "trailing_pe": _number_or_none(info.get("trailingPE")),
            "price_to_book": _number_or_none(info.get("priceToBook")),
            "profit_margin": net_margin,
            "net_margin": net_margin,
            "profitable_years": _count_profitable_years(yf_ticker),
            "shareholders_equity": _shareholders_equity(yf_ticker),
            "market_cap": _number_or_none(info.get("marketCap")),
            "as_of": date.today(),
            "source": self.name,
        }

    def fetch_prices(self, ticker: str, period: str = "5y") -> pd.DataFrame:
        history = yf.Ticker(ticker).history(period=period, auto_adjust=False)
        if history.empty:
            return pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume"])

        frame = history.reset_index()
        frame.columns = [str(column).lower().replace(" ", "_") for column in frame.columns]
        return frame.rename(
            columns={
                "date": "date",
                "open": "open",
                "high": "high",
                "low": "low",
                "close": "close",
                "volume": "volume",
            }
        )[["date", "open", "high", "low", "close", "volume"]]


def normalize_brazil_ticker(ticker: str, asset_class: AssetClass) -> str:
    if asset_class in {AssetClass.BR_EQUITY, AssetClass.BR_FII} and not ticker.endswith(".SA"):
        return f"{ticker}.SA"
    return ticker


def _first_number(payload: dict, *keys: str) -> float | None:
    for key in keys:
        value = _number_or_none(payload.get(key))
        if value is not None:
            return value
    return None


def _number_or_none(value) -> float | None:
    try:
        if value is None or pd.isna(value):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalize_yield(value) -> float | None:
    return _number_or_none(value)


def _count_profitable_years(yf_ticker: yf.Ticker) -> int | None:
    income_statement = _safe_statement(yf_ticker, "income_stmt")
    if income_statement.empty:
        return None

    net_income = _first_statement_row(
        income_statement,
        "Net Income",
        "Net Income Common Stockholders",
        "Net Income From Continuing Operation Net Minority Interest",
    )
    if net_income is None:
        return None
    return int((_numeric_series(net_income) > 0).sum())


def _shareholders_equity(yf_ticker: yf.Ticker) -> float | None:
    balance_sheet = _safe_statement(yf_ticker, "balance_sheet")
    if balance_sheet.empty:
        return None

    equity = _first_statement_row(
        balance_sheet,
        "Stockholders Equity",
        "Total Equity Gross Minority Interest",
        "Common Stock Equity",
    )
    if equity is None:
        return None
    values = _numeric_series(equity).dropna()
    if values.empty:
        return None
    return float(values.iloc[0])


def _safe_statement(yf_ticker: yf.Ticker, attribute: str) -> pd.DataFrame:
    try:
        statement = getattr(yf_ticker, attribute)
    except Exception:
        return pd.DataFrame()
    if statement is None:
        return pd.DataFrame()
    return statement


def _first_statement_row(frame: pd.DataFrame, *labels: str) -> pd.Series | None:
    for label in labels:
        if label in frame.index:
            return frame.loc[label]
    return None


def _numeric_series(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")
