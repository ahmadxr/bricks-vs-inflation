import sqlite3
from datetime import date

import pandas as pd
import pytest

from bricks.listings import (
    ALLOWED_COLUMNS,
    SnapshotConfig,
    load_snapshot,
    parse_bedrooms,
    parse_size,
    reject_contacts,
)

MONTH = date(2026, 3, 1)
PLACE = "Test Compound, Test District, New Cairo City, Cairo"
COLUMNS = {
    "category": "purpose",
    "type": "property_type",
    "price": "price_egp",
    "size": "size_m2",
    "beds": "bedrooms",
    "place": "location_raw",
}


def config(tmp_path, rows, columns=COLUMNS):
    """Save made-up listings as a CSV file and describe it."""
    path = tmp_path / "listings.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return SnapshotConfig(MONTH, path, columns)


def listing(**changes):
    row = {"category": "buy", "type": "Apartment", "price": "3,000,000", "size": "150 sqm",
           "beds": "3", "place": PLACE}
    return row | changes


def test_only_allowed_columns_survive(tmp_path):
    row = listing(
        agent_name="Made Up", agent_email="made.up@example.com", phone="01000000000",
        whatsapp="https://wa.me/201000000000", url="https://example.com/1",
        description="Call Made Up on 01000000000",
    )
    out = load_snapshot(config(tmp_path, [row]))
    assert list(out.columns) == ALLOWED_COLUMNS
    text = out.astype(str).to_csv()
    for secret in ("Made Up", "example.com", "1000000000", "wa.me"):
        assert secret not in text


def test_mapping_to_a_column_that_is_not_allowed_is_an_error(tmp_path):
    cfg = config(tmp_path, [listing(phone="1")], COLUMNS | {"phone": "phone"})
    with pytest.raises(ValueError, match="phone"):
        load_snapshot(cfg)


@pytest.mark.parametrize(
    "place", ["Villa, call 0100 000 0000, Cairo", "see www.example.com, Cairo", "a@example.com, Cairo"]
)
def test_contact_details_typed_into_a_location_stop_the_load(place):
    with pytest.raises(ValueError, match="location_raw"):
        reject_contacts(pd.DataFrame({"location_raw": [PLACE, place]}))


def test_normal_locations_are_not_mistaken_for_contacts():
    reject_contacts(pd.DataFrame({"location_raw": ["Street 90, 6 October City, Giza", None]}))


@pytest.mark.parametrize(
    "text,m2",
    [
        ("1,615 sqft / 150 sqm", 150.0),
        ("150 sqm", 150.0),
        ("1,615 sqft", pytest.approx(150.0, abs=0.1)),
        ("150", 150.0),
        ("", None),
    ],
)
def test_parse_size(text, m2):
    assert parse_size(text) == m2


@pytest.mark.parametrize(
    "text,rooms", [("3", 3), ("3.0", 3), ("3+ Maid", 3), ("7+", 7), ("studio", 0), ("", None)]
)
def test_parse_bedrooms(text, rooms):
    assert parse_bedrooms(text) == rooms


def test_rows_outside_egypt_are_dropped(tmp_path):
    rows = [listing(land="Egypt"), listing(land="UAE", price="900,000")]
    out = load_snapshot(config(tmp_path, rows, COLUMNS | {"land": "country"}))
    assert out["price_egp"].tolist() == [3_000_000]


def test_buy_and_rent_become_sale_and_rent(tmp_path):
    out = load_snapshot(config(tmp_path, [listing(), listing(category="rent")]))
    assert out["purpose"].tolist() == ["sale", "rent"]


def test_unknown_purpose_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="auction"):
        load_snapshot(config(tmp_path, [listing(category="auction")]))


def test_price_on_request_becomes_empty_and_the_row_stays(tmp_path):
    out = load_snapshot(config(tmp_path, [listing(price="Ask for price")]))
    assert len(out) == 1
    assert out["price_egp"].isna().all()


def test_compound_is_read_only_from_full_addresses(tmp_path):
    rows = [listing(), listing(place="Test District, New Cairo City, Cairo")]
    out = load_snapshot(config(tmp_path, rows))
    assert out["compound"].tolist() == ["Test Compound", None]


def test_reposted_listings_still_get_different_hashes(tmp_path):
    cfg = config(tmp_path, [listing(), listing()])
    out = load_snapshot(cfg)
    assert out["row_hash"].nunique() == 2
    assert out["row_hash"].tolist() == load_snapshot(cfg)["row_hash"].tolist()


def test_sqlite_snapshot_is_read_with_its_query(tmp_path):
    path = tmp_path / "listings.sqlite"
    with sqlite3.connect(path) as db:
        pd.DataFrame([listing()]).to_sql("ads", db, index=False)
    db.close()
    out = load_snapshot(SnapshotConfig(MONTH, path, COLUMNS, sql="select * from ads"))
    assert out["price_egp"].tolist() == [3_000_000]
    assert list(out.columns) == ALLOWED_COLUMNS


def test_file_without_a_purpose_column_uses_the_config(tmp_path):
    columns = {name: standard for name, standard in COLUMNS.items() if standard != "purpose"}
    cfg = config(tmp_path, [listing()], columns)
    with pytest.raises(ValueError, match="purpose"):
        load_snapshot(cfg)
    out = load_snapshot(SnapshotConfig(cfg.month, cfg.path, columns, purpose="sale"))
    assert out["purpose"].tolist() == ["sale"]
