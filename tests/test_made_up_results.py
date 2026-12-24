"""Check the whole pipeline on made-up ads whose true growth is known.

Runs only against the database bricks_test, after tests/made_up_data.py, dbt and
bricks.growth have filled it. See .github/workflows/ci.yml.
"""

import os

import pandas as pd
import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from bricks.listings import ALLOWED_COLUMNS

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not URL or make_url(URL).database != "bricks_test",
    reason="needs the made-up data in the database bricks_test",
)


@pytest.fixture(scope="module")
def query():
    engine = create_engine(URL)
    yield lambda sql: pd.read_sql(sql, engine)
    engine.dispose()


@pytest.fixture(scope="module")
def against_inflation(query):
    return query(
        """
        select * from marts.fct_area_returns
        where benchmark = 'cpi' and start_month = '2023-11-01' and end_month = '2026-02-01'
        """
    ).set_index("area_id")


@pytest.mark.parametrize(
    "city, true_growth, verdict",
    [
        ("new_cairo", 0.80, "beat"),
        ("sheikh_zayed", 0.20, "lost"),
        ("6th_of_october", 0.50, "too_close"),
    ],
)
def test_growth_and_verdict_match_the_truth(against_inflation, city, true_growth, verdict):
    row = against_inflation.loc[city]
    assert row.growth == pytest.approx(true_growth, abs=0.03)
    # Made-up inflation is 50%.
    assert row.real_return == pytest.approx((1 + row.growth) / 1.5 - 1, abs=1e-5)
    assert row.verdict == verdict


def test_a_big_rise_in_few_compounds_is_not_a_win(against_inflation):
    row = against_inflation.loc["new_capital"]
    assert row.growth == pytest.approx(0.80, abs=0.05)
    assert row.n_compounds == 5
    assert not row.enough_compounds
    assert row.verdict == "too_close"


def test_the_plain_median_is_fooled_by_the_mix(against_inflation):
    # More ads come from cheap compounds at the end, so the median understates growth.
    row = against_inflation.loc["new_cairo"]
    assert row.median_growth < row.growth - 0.10


def test_bad_ads_are_rejected_with_the_right_reason(query):
    counts = query("select reason, count(*) as n from staging.stg_listings_rejected group by reason")
    assert dict(zip(counts["reason"], counts["n"])) == {
        "duplicate": 2, "missing_price": 1, "missing_size": 1, "out_of_scope": 1,
        "price_out_of_range": 1, "size_out_of_range": 1,
    }


def test_rent_income(query):
    yields = query("select * from marts.fct_area_yield").set_index("area_id")
    assert yields.loc["new_cairo", "matched_yield"] == pytest.approx(0.06, abs=0.005)


def test_contact_details_never_reach_the_database(query):
    listings = query("select * from raw.listings")
    assert list(listings.columns) == ALLOWED_COLUMNS
    text = listings.astype(str).to_csv(index=False)
    assert "Made-up Agent" not in text
    assert "example.com" not in text
