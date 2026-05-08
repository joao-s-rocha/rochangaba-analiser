from datetime import date

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from investment_ranker.models import Asset, MetricSnapshot


def build_ranking(session: Session) -> pd.DataFrame:
    latest_metrics = (
        select(
            MetricSnapshot.asset_id,
            func.max(MetricSnapshot.as_of).label("latest_as_of"),
        )
        .group_by(MetricSnapshot.asset_id)
        .subquery()
    )

    rows = session.execute(
        select(Asset, MetricSnapshot)
        .join(MetricSnapshot, MetricSnapshot.asset_id == Asset.id)
        .join(
            latest_metrics,
            (latest_metrics.c.asset_id == MetricSnapshot.asset_id)
            & (latest_metrics.c.latest_as_of == MetricSnapshot.as_of),
        )
    ).all()

    records = []
    for asset, metric in rows:
        records.append(
            {
                "ticker": asset.ticker,
                "asset_class": asset.asset_class.value,
                "name": asset.name,
                "listing_segment": asset.listing_segment,
                "government_controlling_shareholder": asset.government_controlling_shareholder,
                "as_of": metric.as_of,
                "price": metric.price,
                "dividend_yield": metric.dividend_yield,
                "trailing_pe": metric.trailing_pe,
                "price_to_book": metric.price_to_book,
                "net_margin": (
                    metric.net_margin if metric.net_margin is not None else metric.profit_margin
                ),
                "profitable_years": metric.profitable_years,
                "shareholders_equity": metric.shareholders_equity,
                "market_cap": metric.market_cap,
                "source": metric.source,
            }
        )

    frame = pd.DataFrame(records)
    if frame.empty:
        return frame

    frame["score"] = 0.0
    frame["score"] += _percentile_score(frame["dividend_yield"], higher_is_better=True, weight=35)
    frame["score"] += _percentile_score(frame["trailing_pe"], higher_is_better=False, weight=25)
    frame["score"] += _percentile_score(frame["price_to_book"], higher_is_better=False, weight=20)
    frame["score"] += _percentile_score(frame["net_margin"], higher_is_better=True, weight=20)
    frame["ranked_at"] = date.today()
    return frame.sort_values(["score", "dividend_yield"], ascending=[False, False]).reset_index(
        drop=True
    )


def _percentile_score(series: pd.Series, higher_is_better: bool, weight: float) -> pd.Series:
    numeric = pd.to_numeric(series, errors="coerce")
    if numeric.notna().sum() <= 1:
        return pd.Series([0.0] * len(series), index=series.index)
    ranks = numeric.rank(pct=True, ascending=higher_is_better)
    return ranks.fillna(0.0) * weight
