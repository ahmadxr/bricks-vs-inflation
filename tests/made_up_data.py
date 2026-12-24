"""Fill the test database with made-up ads whose true price growth is known.

Run with: uv run python tests/made_up_data.py

It writes only to a database named bricks_test, so it can never replace real
data. The ads go through a CSV file with names, phones and links, exactly like a
real snapshot, to prove that contact details are left behind.
"""

import os
import tempfile
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy.engine import make_url

from bricks.db import write_table
from bricks.listings import SnapshotConfig, load_snapshot

NOV_2023, AUG_2025, FEB_2026, MAR_2026 = (
    date(2023, 11, 1), date(2025, 8, 1), date(2026, 2, 1), date(2026, 3, 1),
)
# place in area_alias, true growth from Nov 2023 to Feb 2026, number of compounds
CITIES = [
    ("Acasa Mia, New Cairo City, Cairo", 0.80, 16),
    ("10th District, Sheikh Zayed City, Giza", 0.20, 16),
    ("11th District, 6 October City, Giza", 0.50, 16),
    ("Boardwalk, New Capital City, Cairo", 0.80, 5),
]
RENT_YIELD = 0.06
# Made-up benchmark values: inflation is exactly 50% from Nov 2023 to Feb 2026.
BENCHMARKS = {
    "cpi_urban": {NOV_2023: 100, AUG_2025: 140, FEB_2026: 150, MAR_2026: 152},
    "usd_official": {NOV_2023: 30, AUG_2025: 48, FEB_2026: 48, MAR_2026: 48},
    "gold_usd_oz": {NOV_2023: 2000, AUG_2025: 3000, FEB_2026: 4000, MAR_2026: 4000},
}
COLUMNS = {
    "purpose": "purpose", "type": "property_type", "price": "price_egp", "size": "size_m2",
    "bedrooms": "bedrooms", "location": "location_raw", "payment": "payment_method",
}


def make_ads(month: date, seed: int) -> pd.DataFrame:
    """Ads of one month. Every home in a city has risen by the same true rate."""
    rng = np.random.default_rng(seed)
    rows = []
    for place, growth, compounds in CITIES:
        level = 1 if month == NOV_2023 else 1 + growth
        for c in range(compounds):
            cheap = c % 2 == 0
            # Later files hold more ads from cheap compounds, which pulls the median down.
            count = 10 if month == NOV_2023 else (24 if cheap else 8)
            base = (30_000 if cheap else 60_000) + 300 * c
            for purpose in ("Buy", "Rent") if month == MAR_2026 else ("Buy",):
                for _ in range(count):
                    size, beds = int(rng.integers(80, 250)), int(rng.integers(1, 5))
                    per_m2 = base * level * (size / 150) ** -0.2 * np.exp(rng.normal(0, 0.04))
                    if purpose == "Rent":
                        per_m2 *= RENT_YIELD / 12
                    rows.append((
                        purpose, "Apartment", round(per_m2 * size), size, beds,
                        f"Made-up Compound {c}, {place}",
                    ))
    return pd.DataFrame(rows, columns=["purpose", "type", "price", "size", "bedrooms", "location"])


def bad_ads() -> pd.DataFrame:
    """One ad for each reason to reject, with a third copy of the first ad."""
    place = f"Made-up Compound 0, {CITIES[0][0]}"
    good = ("Buy", "Apartment", 5_000_001, 150, 3, place)
    return pd.DataFrame(
        [
            good, good, good,
            ("Buy", "Apartment", None, 150, 3, place),
            ("Buy", "Apartment", 5_000_000, None, 3, place),
            ("Buy", "Apartment", 5_000_000, 5_000, 3, place),
            ("Buy", "Apartment", 40_000, 150, 3, place),  # a monthly rent
            ("Buy", "Apartment", 5_000_000, 150, 3, "Made-up Beach, Somewhere, Red Sea"),
        ],
        columns=["purpose", "type", "price", "size", "bedrooms", "location"],
    )


def main() -> None:
    url = make_url(os.environ["DATABASE_URL"])
    if url.database != "bricks_test":
        raise SystemExit(f"Refusing to write made-up data to {url.database!r}. Use bricks_test.")

    parts = []
    with tempfile.TemporaryDirectory() as folder:
        for seed, month in enumerate([NOV_2023, AUG_2025, FEB_2026, MAR_2026]):
            ads = make_ads(month, seed)
            if month == NOV_2023:
                ads = pd.concat([ads, bad_ads()], ignore_index=True)
            ads = ads.assign(
                payment="Cash", agent="Made-up Agent", phone="+20 100 000 0000",
                link="https://example.com/ad",
            )
            path = Path(folder) / f"{month:%Y-%m}.csv"
            ads.to_csv(path, index=False)
            parts.append(load_snapshot(SnapshotConfig(month, path, COLUMNS)))
    listings = pd.concat(parts, ignore_index=True)

    macro = pd.DataFrame(
        [
            (month, series, float(value), "made up", date(2026, 1, 1))
            for series, values in BENCHMARKS.items()
            for month, value in values.items()
        ],
        columns=["month", "series", "value", "source_url", "retrieved_on"],
    )
    print(write_table(listings, "raw", "listings"), "made-up ads written")
    print(write_table(macro, "raw", "macro_monthly"), "made-up benchmark values written")


if __name__ == "__main__":
    main()
