from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from investment_ranker.settings import get_settings


class Base(DeclarativeBase):
    pass


def build_engine(database_url: str | None = None):
    url = database_url or get_settings().database_url
    if url.startswith("sqlite:///"):
        db_path = Path(url.replace("sqlite:///", "", 1))
        if db_path.parent != Path("."):
            db_path.parent.mkdir(parents=True, exist_ok=True)
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, future=True)


def build_session_factory(database_url: str | None = None):
    return sessionmaker(bind=build_engine(database_url), autoflush=False, expire_on_commit=False)


def init_db(database_url: str | None = None) -> None:
    from investment_ranker import models  # noqa: F401

    engine = build_engine(database_url)
    Base.metadata.create_all(engine)
    if engine.url.get_backend_name() == "sqlite":
        _upgrade_sqlite_schema(engine)


def _upgrade_sqlite_schema(engine) -> None:
    additions = {
        "assets": {
            "listing_segment": "VARCHAR(128)",
            "government_controlling_shareholder": "BOOLEAN",
        },
        "metric_snapshots": {
            "net_margin": "FLOAT",
            "profitable_years": "INTEGER",
            "shareholders_equity": "FLOAT",
        },
    }
    inspector = inspect(engine)
    with engine.begin() as connection:
        for table_name, columns in additions.items():
            existing = {column["name"] for column in inspector.get_columns(table_name)}
            for column_name, column_type in columns.items():
                if column_name not in existing:
                    connection.execute(
                        text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}")
                    )
