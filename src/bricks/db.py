"""Write tables to the project's PostgreSQL database."""

import os

import pandas as pd
from dotenv import find_dotenv, load_dotenv
from sqlalchemy import create_engine, inspect, text


def get_engine():
    """Connect using DATABASE_URL, read from the environment or from .env."""
    load_dotenv(find_dotenv(usecwd=True))
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set. Copy .env.example to .env first.")
    return create_engine(url)


def write_table(df: pd.DataFrame, schema: str, table: str) -> int:
    """Replace the rows of schema.table with df and return the row count.

    The old rows are deleted instead of dropping the table, because dbt views
    depend on it. Everything is one transaction: if the write fails, the old
    rows stay.
    """
    engine = get_engine()
    quote = engine.dialect.identifier_preparer.quote
    try:
        with engine.begin() as conn:
            conn.execute(text(f"create schema if not exists {quote(schema)}"))
            if inspect(conn).has_table(table, schema=schema):
                conn.execute(text(f"delete from {quote(schema)}.{quote(table)}"))
            df.to_sql(table, conn, schema=schema, if_exists="append", index=False)
    finally:
        engine.dispose()
    return len(df)
