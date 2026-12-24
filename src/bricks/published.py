"""Real growth of the area prices printed in Aqarmap's yearly trend reports.

Run with: uv run python -m bricks.published

The printed prices stay in data/private/. Only growth rates leave this module.
"""

from datetime import date
from pathlib import Path

import pandas as pd

from bricks.db import get_engine

PRICES = Path("data/private/published_prices.csv")
MAR_2019, MAY_2022, AUG_2023 = date(2019, 3, 1), date(2022, 5, 1), date(2023, 8, 1)
WINDOWS = [(MAR_2019, MAY_2022), (MAY_2022, AUG_2023), (MAR_2019, AUG_2023)]


def verdict(real: float, band: float = 0.01) -> str:
    """Within one point of zero is too close to call: the reports give no sample sizes."""
    if abs(real) <= band:
        return "too_close"
    return "beat" if real > 0 else "lost"


def real_growth(prices: pd.DataFrame, cpi: pd.Series, start: date, end: date) -> pd.DataFrame:
    """Growth after inflation for each area printed at both dates."""
    key = ["city", "area"]
    first = prices.loc[prices["month"] == start, [*key, "egp_per_m2"]]
    last = prices.loc[prices["month"] == end, [*key, "egp_per_m2"]]
    both = first.merge(last, on=key, suffixes=("_start", "_end"), validate="one_to_one")
    nominal = both["egp_per_m2_end"] / both["egp_per_m2_start"] - 1
    real = (1 + nominal) / (cpi[end] / cpi[start]) - 1
    return both[key].assign(nominal=nominal, real=real, verdict=real.map(verdict))


def load_cpi() -> pd.Series:
    """Monthly inflation index from the database, indexed by month."""
    engine = get_engine()
    try:
        rows = pd.read_sql(
            "select month, value from raw.macro_monthly where series = 'cpi_urban'", engine
        )
    finally:
        engine.dispose()
    return rows.set_index("month")["value"]


def main() -> None:
    prices = pd.read_csv(PRICES, parse_dates=["month"])
    prices["month"] = prices["month"].dt.date
    cpi = load_cpi()
    for start, end in WINDOWS:
        growth = real_growth(prices, cpi, start, end)
        print(f"\n{start:%b %Y} to {end:%b %Y}: inflation {cpi[end] / cpi[start] - 1:+.1%}")
        summary = growth.groupby("city").agg(
            areas=("area", "count"), nominal=("nominal", "median"), real=("real", "median")
        )
        counts = pd.crosstab(growth["city"], growth["verdict"])
        counts = counts.reindex(columns=["beat", "too_close", "lost"], fill_value=0)
        print(summary.join(counts).round(3).to_string())


if __name__ == "__main__":
    main()
