from pathlib import Path
from typing import Annotated

import pandas as pd
import typer

from investment_ranker.db import build_session_factory, init_db
from investment_ranker.providers.brapi import BrapiProvider
from investment_ranker.providers.yahoo import YahooProvider, normalize_brazil_ticker
from investment_ranker.ranking import build_ranking
from investment_ranker.repository import upsert_asset, upsert_metric, upsert_prices
from investment_ranker.settings import get_settings
from investment_ranker.sheets import export_dataframe
from investment_ranker.watchlist import load_watchlist

app = typer.Typer(help="Analise e ranking de investimentos com cache local.")


@app.command("init-db")
def init_database() -> None:
    init_db()
    typer.echo("Banco inicializado.")


@app.command()
def sync(
    watchlist: Annotated[
        Path,
        typer.Option(help="Arquivo YAML de ativos."),
    ] = Path("config/watchlists.yml"),
    period: Annotated[
        str,
        typer.Option(help="Periodo historico aceito pelo yfinance."),
    ] = "5y",
    use_brapi: Annotated[
        bool,
        typer.Option(help="Usa brapi para metricas de ativos brasileiros."),
    ] = False,
) -> None:
    settings = get_settings()
    Session = build_session_factory()
    yahoo = YahooProvider()
    brapi = BrapiProvider(settings.brapi_token)

    rows = load_watchlist(watchlist)
    with Session() as session:
        for raw_ticker, asset_class in rows:
            ticker = normalize_brazil_ticker(raw_ticker, asset_class)
            metrics = None
            if use_brapi and ticker.endswith(".SA"):
                metrics = brapi.fetch_quote(ticker)
            if metrics is None:
                metrics = yahoo.fetch_metrics(ticker)

            asset = upsert_asset(
                session,
                ticker=ticker,
                asset_class=asset_class,
                name=metrics.get("name"),
                currency=metrics.get("currency"),
                exchange=metrics.get("exchange"),
                listing_segment=metrics.get("listing_segment"),
                government_controlling_shareholder=metrics.get(
                    "government_controlling_shareholder"
                ),
            )
            upsert_metric(session, asset, metrics)
            prices = yahoo.fetch_prices(ticker, period=period)
            price_count = upsert_prices(session, asset, prices, yahoo.name)
            typer.echo(f"{ticker}: metricas sincronizadas, {price_count} precos gravados.")

        session.commit()


@app.command()
def rank(
    output: Annotated[
        Path | None,
        typer.Option(help="CSV opcional para salvar o ranking."),
    ] = None,
) -> None:
    Session = build_session_factory()
    with Session() as session:
        frame = build_ranking(session)

    if frame.empty:
        typer.echo("Nenhum dado encontrado. Rode `ranker sync` primeiro.")
        raise typer.Exit(code=1)

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(output, index=False)
        typer.echo(f"Ranking salvo em {output}.")
    else:
        typer.echo(frame.to_string(index=False))


@app.command("export-sheets")
def export_sheets(
    spreadsheet_id: Annotated[
        str | None,
        typer.Option(help="ID da planilha Google."),
    ] = None,
    worksheet: Annotated[
        str,
        typer.Option(help="Aba da planilha."),
    ] = "Ranking",
) -> None:
    settings = get_settings()
    sheet_id = spreadsheet_id or settings.google_sheet_id
    if not sheet_id:
        raise typer.BadParameter("Informe --spreadsheet-id ou GOOGLE_SHEET_ID.")
    if not settings.google_service_account_file:
        raise typer.BadParameter("Configure GOOGLE_SERVICE_ACCOUNT_FILE no .env.")

    Session = build_session_factory()
    with Session() as session:
        frame = build_ranking(session)

    if frame.empty:
        typer.echo("Nenhum dado encontrado. Rode `ranker sync` primeiro.")
        raise typer.Exit(code=1)

    export_dataframe(frame, sheet_id, worksheet, settings.google_service_account_file)
    typer.echo(f"Ranking exportado para a aba {worksheet}.")


@app.command("import-csv")
def import_csv(path: Path) -> None:
    frame = pd.read_csv(path)
    typer.echo(
        f"CSV carregado com {len(frame)} linhas. Importacao customizada sera adicionada depois."
    )
