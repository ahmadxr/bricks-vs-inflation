import os

import pandas as pd
import pytest
from sqlalchemy import create_engine, text

from bricks.db import write_table

SCHEMA = "bricks_test"
URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL is not set")


@pytest.fixture
def engine(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", URL)
    engine = create_engine(URL)
    with engine.begin() as conn:
        conn.execute(text(f"drop schema if exists {SCHEMA} cascade"))
    yield engine
    with engine.begin() as conn:
        conn.execute(text(f"drop schema if exists {SCHEMA} cascade"))
    engine.dispose()


def rows(engine, name):
    with engine.connect() as conn:
        return conn.execute(text(f"select n from {SCHEMA}.{name} order by n")).scalars().all()


def test_second_write_replaces_the_first(engine):
    assert write_table(pd.DataFrame({"n": [1, 2, 3]}), SCHEMA, "t") == 3
    assert write_table(pd.DataFrame({"n": [9]}), SCHEMA, "t") == 1
    assert rows(engine, "t") == [9]


def test_views_on_the_table_survive_a_reload(engine):
    # dbt builds views on raw tables, so a reload must not drop the table.
    write_table(pd.DataFrame({"n": [1]}), SCHEMA, "t")
    with engine.begin() as conn:
        conn.execute(text(f"create view {SCHEMA}.v as select n from {SCHEMA}.t"))
    write_table(pd.DataFrame({"n": [5]}), SCHEMA, "t")
    assert rows(engine, "v") == [5]


def test_failed_write_keeps_the_old_rows(engine):
    write_table(pd.DataFrame({"n": [1]}), SCHEMA, "t")
    with pytest.raises(Exception):
        write_table(pd.DataFrame({"other": [2]}), SCHEMA, "t")
    assert rows(engine, "t") == [1]
