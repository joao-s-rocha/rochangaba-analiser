from pathlib import Path

import yaml

from investment_ranker.models import AssetClass

WATCHLIST_MAP = {
    "br_equities": AssetClass.BR_EQUITY,
    "br_fiis": AssetClass.BR_FII,
    "us_stocks": AssetClass.US_STOCK,
    "us_reits": AssetClass.US_REIT,
}


def load_watchlist(path: Path) -> list[tuple[str, AssetClass]]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    rows: list[tuple[str, AssetClass]] = []
    for key, asset_class in WATCHLIST_MAP.items():
        for ticker in raw.get(key, []) or []:
            rows.append((str(ticker).strip().upper(), asset_class))
    return rows
