from datetime import date

from investment_ranker.db import build_session_factory, init_db
from investment_ranker.models import AssetClass
from investment_ranker.ranking import build_ranking
from investment_ranker.repository import upsert_asset, upsert_metric


def test_build_ranking_includes_equity_fields(tmp_path):
    database_url = f"sqlite:///{tmp_path.as_posix()}/ranking.sqlite"
    init_db(database_url)
    Session = build_session_factory(database_url)

    with Session() as session:
        asset = upsert_asset(
            session,
            ticker="TEST3.SA",
            asset_class=AssetClass.BR_EQUITY,
            name="Empresa Teste",
            listing_segment="Novo Mercado",
            government_controlling_shareholder=False,
        )
        upsert_metric(
            session,
            asset,
            {
                "as_of": date(2026, 5, 8),
                "price": 10.0,
                "dividend_yield": 6.5,
                "trailing_pe": 8.0,
                "price_to_book": 1.2,
                "profit_margin": 0.18,
                "net_margin": 0.18,
                "profitable_years": 5,
                "shareholders_equity": 1_000_000_000.0,
                "market_cap": 2_500_000_000.0,
                "source": "test",
            },
        )
        session.commit()

    with Session() as session:
        ranking = build_ranking(session)

    assert len(ranking) == 1
    row = ranking.iloc[0]
    assert row["ticker"] == "TEST3.SA"
    assert row["listing_segment"] == "Novo Mercado"
    assert not bool(row["government_controlling_shareholder"])
    assert row["net_margin"] == 0.18
    assert row["profitable_years"] == 5
    assert row["shareholders_equity"] == 1_000_000_000.0
