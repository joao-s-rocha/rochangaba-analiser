from datetime import date

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from investment_ranker.models import Asset, AssetClass, MetricSnapshot, PriceBar


def upsert_asset(
    session: Session,
    ticker: str,
    asset_class: AssetClass,
    name: str | None = None,
    currency: str | None = None,
    exchange: str | None = None,
    listing_segment: str | None = None,
    government_controlling_shareholder: bool | None = None,
) -> Asset:
    asset = session.scalar(select(Asset).where(Asset.ticker == ticker))
    if asset is None:
        asset = Asset(ticker=ticker, asset_class=asset_class)
        session.add(asset)
        session.flush()
    asset.name = name or asset.name
    asset.currency = currency or asset.currency
    asset.exchange = exchange or asset.exchange
    asset.listing_segment = listing_segment or asset.listing_segment
    if government_controlling_shareholder is not None:
        asset.government_controlling_shareholder = government_controlling_shareholder
    return asset


def upsert_metric(session: Session, asset: Asset, payload: dict) -> None:
    existing = session.scalar(
        select(MetricSnapshot).where(
            MetricSnapshot.asset_id == asset.id,
            MetricSnapshot.as_of == payload.get("as_of", date.today()),
        )
    )
    if existing is None:
        existing = MetricSnapshot(asset_id=asset.id, as_of=payload.get("as_of", date.today()))
        session.add(existing)

    for field in [
        "price",
        "dividend_yield",
        "trailing_pe",
        "price_to_book",
        "profit_margin",
        "net_margin",
        "profitable_years",
        "shareholders_equity",
        "market_cap",
        "source",
    ]:
        setattr(existing, field, payload.get(field))


def upsert_prices(session: Session, asset: Asset, prices: pd.DataFrame, source: str) -> int:
    if prices.empty:
        return 0

    count = 0
    for row in prices.to_dict("records"):
        price_date = row["date"]
        if hasattr(price_date, "date"):
            price_date = price_date.date()
        existing = session.scalar(
            select(PriceBar).where(PriceBar.asset_id == asset.id, PriceBar.date == price_date)
        )
        if existing is None:
            existing = PriceBar(asset_id=asset.id, date=price_date)
            session.add(existing)
        existing.open = _clean_float(row.get("open"))
        existing.high = _clean_float(row.get("high"))
        existing.low = _clean_float(row.get("low"))
        existing.close = _clean_float(row.get("close"))
        existing.volume = _clean_float(row.get("volume"))
        existing.source = source
        count += 1
    return count


def _clean_float(value) -> float | None:
    if value is None or pd.isna(value):
        return None
    return float(value)
