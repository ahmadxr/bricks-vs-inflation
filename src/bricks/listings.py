"""Load the listing snapshots without names, phones, emails or links.

Run with: uv run python -m bricks.listings

Safety works by allow-list: only the columns named in a snapshot's config are
read from its file. Contact columns are never loaded, not loaded and dropped.
"""

import hashlib
import re
import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd

from bricks.db import write_table

ALLOWED_COLUMNS = [
    "snapshot_month", "purpose", "property_type", "price_egp", "size_m2",
    "bedrooms", "location_raw", "compound", "payment_method", "row_hash",
]
# What a config may ask for. "country" only filters rows and is not kept.
SOURCE_COLUMNS = {
    "purpose", "property_type", "price_egp", "size_m2", "bedrooms",
    "location_raw", "payment_method", "country",
}
PURPOSES = {"buy": "sale", "sale": "sale", "rent": "rent"}
SQFT_PER_M2 = 10.7639
CONTACT = re.compile(r"@|https?:|www\.|wa\.me|(?:\d[\s().-]*){8,}", re.IGNORECASE)


@dataclass(frozen=True)
class SnapshotConfig:
    month: date
    path: Path
    columns: Mapping[str, str]  # name in the file -> standard name
    sql: str = ""  # only for SQLite files
    purpose: str = ""  # only for files where every ad has the same purpose


def _number(text: str) -> float | None:
    match = re.search(r"\d[\d,]*(?:\.\d+)?", text)
    return float(match.group().replace(",", "")) if match else None


def parse_size(text: str) -> float | None:
    """Size in square metres. A number without a unit is already in m²."""
    metres = re.search(r"([\d,.]+)\s*sqm", text)
    if metres:
        return _number(metres.group(1))
    size = _number(text)
    if size is not None and "sqft" in text:
        return size / SQFT_PER_M2
    return size


def parse_bedrooms(text: str) -> int | None:
    """Bedrooms, not counting a maid's room. A studio has 0."""
    if text.strip().lower() == "studio":
        return 0
    rooms = _number(text)
    return None if rooms is None else int(rooms)


def _compound(location: str) -> str | None:
    """First part of 'compound, district, town, governorate'."""
    parts = [part.strip() for part in location.split(",")]
    return parts[0] if len(parts) > 3 else None


def reject_contacts(df: pd.DataFrame) -> None:
    """Stop if any text looks like a phone number, an email or a link."""
    for column in df.select_dtypes(include=["object", "string"]):
        found = df[column].dropna().astype(str).str.contains(CONTACT)
        if found.any():
            raise ValueError(f"{found.sum()} rows of {column} look like contact details")


def _read(cfg: SnapshotConfig) -> pd.DataFrame:
    """Read only the configured columns, all as text."""
    wanted = list(cfg.columns)
    if cfg.sql:
        db = sqlite3.connect(f"{cfg.path.resolve().as_uri()}?mode=ro", uri=True)
        try:
            raw = pd.read_sql(cfg.sql, db)[wanted]
        finally:
            db.close()
    elif cfg.path.suffix == ".jsonl":
        chunks = pd.read_json(cfg.path, lines=True, chunksize=5_000)
        raw = pd.concat([chunk[wanted] for chunk in chunks], ignore_index=True)
    else:
        raw = pd.read_csv(cfg.path, usecols=wanted, dtype=str)
    raw = raw.rename(columns=dict(cfg.columns))
    return raw.astype(object).where(raw.notna(), "").astype(str)


def load_snapshot(cfg: SnapshotConfig) -> pd.DataFrame:
    """Read one snapshot into the standard, contact-free columns."""
    not_allowed = set(cfg.columns.values()) - SOURCE_COLUMNS
    if not_allowed:
        raise ValueError(f"These columns are not allowed: {sorted(not_allowed)}")
    raw = _read(cfg).reindex(columns=sorted(SOURCE_COLUMNS), fill_value="")
    if "country" in cfg.columns.values():
        raw = raw[raw["country"].str.strip() == "Egypt"]

    purpose = raw["purpose"].str.strip().str.lower().replace("", cfg.purpose)
    unknown = set(purpose) - set(PURPOSES)
    if unknown:
        raise ValueError(f"Unknown purpose: {sorted(unknown)}")

    out = pd.DataFrame({
        "snapshot_month": cfg.month,
        "purpose": purpose.map(PURPOSES),
        "property_type": raw["property_type"].str.strip().str.lower(),
        "price_egp": raw["price_egp"].map(_number).astype(float),
        "size_m2": raw["size_m2"].map(parse_size).astype(float),
        "bedrooms": raw["bedrooms"].map(parse_bedrooms).astype("Int64"),
        "location_raw": raw["location_raw"].str.strip(),
        "compound": raw["location_raw"].map(_compound),
        "payment_method": raw["payment_method"].str.strip().str.lower(),
    })
    text = ["property_type", "location_raw", "compound", "payment_method"]
    out[text] = out[text].astype(object).replace("", None)
    out[text] = out[text].where(out[text].notna(), None)
    # The row's position keeps reposted, otherwise identical ads apart.
    out["row_hash"] = [
        hashlib.sha256(f"{cfg.month}|{position}|{location}".encode()).hexdigest()[:16]
        for position, location in raw["location_raw"].items()
    ]
    reject_contacts(out[text])
    return out[ALLOWED_COLUMNS].reset_index(drop=True)


RAW = Path("data/raw")
SNAPSHOTS = [
    # Ads posted 9 November to 7 December 2023. Sales only.
    SnapshotConfig(
        date(2023, 11, 1),
        RAW / "pf_2023-11/property_data.sqlite",
        {
            "purpose": "purpose", "type": "property_type", "Price": "price_egp",
            "Area": "size_m2", "Bedrooms": "bedrooms", "Location": "location_raw",
        },
        sql="""
            select 'sale' as purpose, t."Property Type" as type, f.Price, f.Area,
                   f.Bedrooms, l.Location
            from facts_buy f
            left join locations_buy l on l."Location ID" = f."Location Id"
            left join property_types_buy t on t."Property Type ID" = f."Property Type Id"
            order by f."Property Id"
        """,
    ),
    # No purpose column. The link of every ad in this file says it is a sale.
    SnapshotConfig(
        date(2025, 8, 1),
        RAW / "pf_2025-08/egypt_real_estate_listings.csv",
        {
            "type": "property_type", "price": "price_egp", "size": "size_m2",
            "bedrooms": "bedrooms", "location": "location_raw",
            "payment_method": "payment_method",
        },
        purpose="sale",
    ),
    SnapshotConfig(
        date(2026, 2, 1),
        RAW / "pf_2026-02/raw/buy_clean.jsonl",
        {
            "category": "purpose", "property_type": "property_type", "price": "price_egp",
            "size": "size_m2", "bedrooms": "bedrooms", "location": "location_raw",
        },
    ),
    # Sales and rents. Rents are used only to estimate the yearly rent income.
    SnapshotConfig(
        date(2026, 3, 1),
        RAW / "pf_2026-03/propertyfinder.csv",
        {
            "category": "purpose", "property_type": "property_type",
            "price_egp": "price_egp", "area_value": "size_m2", "bedrooms": "bedrooms",
            "location_full": "location_raw", "payment_method": "payment_method",
        },
    ),
]


def main() -> None:
    listings = pd.concat([load_snapshot(cfg) for cfg in SNAPSHOTS], ignore_index=True)
    count = write_table(listings, "raw", "listings")
    print(listings.groupby(["snapshot_month", "purpose"]).size().to_string())
    print(f"{count} rows written to raw.listings")


if __name__ == "__main__":
    main()
