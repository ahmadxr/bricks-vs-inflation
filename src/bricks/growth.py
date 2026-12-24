"""Like-for-like price growth of each area, with a 90% range.

Run with: uv run python -m bricks.growth

The same compounds are compared at both dates, holding size and bedrooms
constant. The range comes from resampling whole compounds, because ads in one
compound move together. It is then widened, because a plain resampling range is
too narrow when a few compounds hold most of the ads.
"""

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm, t

from bricks.db import get_engine, write_table

WINDOWS_FILE = Path("dbt/seeds/windows.csv")
# Keep prices within 1/k to k times the city median. 5 is the main rule.
PRICE_RULES = (5, 4, 3)
MAX_BEDROOMS = 5
COLUMNS = [
    "area_id", "start_month", "end_month", "n_start", "n_end", "n_compounds", "n_effective",
    "growth", "growth_lo", "growth_hi", "median_growth",
]


def within_price_rule(df: pd.DataFrame, k: float) -> pd.DataFrame:
    """Drop ads priced below 1/k or above k times their city's median that month."""
    median = df.groupby(["city", "snapshot_month"])["egp_per_m2"].transform("median")
    return df[df["egp_per_m2"].between(median / k, median * k)]


def _matched(ads: pd.DataFrame) -> pd.DataFrame:
    """Ads of compounds that appear at both dates."""
    ads = ads.dropna(subset=["compound", "bedrooms", "size_m2", "egp_per_m2"])
    return ads[ads.groupby("compound")["is_end"].transform("nunique") == 2]


def _compound_sums(ads: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Each compound's part of the regression sums X'X and X'y.

    Subtracting each compound's own averages does the same job as giving every
    compound its own dummy variable. A resample then only has to re-add parts.
    """
    bedrooms = ads["bedrooms"].astype(int).clip(upper=MAX_BEDROOMS)
    x = np.column_stack(
        [ads["is_end"].to_numpy(float), np.log(ads["size_m2"].to_numpy(float))]
        + [(bedrooms == n).to_numpy(float) for n in range(1, MAX_BEDROOMS + 1)]
    )
    y = np.log(ads["egp_per_m2"].to_numpy(float))
    group = ads.groupby("compound").ngroup().to_numpy()
    xx, xy = [], []
    for g in range(group.max() + 1):
        xg, yg = x[group == g], y[group == g]
        xg, yg = xg - xg.mean(axis=0), yg - yg.mean()
        xx.append(xg.T @ xg)
        xy.append(xg.T @ yg)
    return np.array(xx), np.array(xy)


def _growth(xx: np.ndarray, xy: np.ndarray) -> np.ndarray:
    """Solve the regression and return the growth between the two dates."""
    beta = np.linalg.pinv(xx, hermitian=True) @ xy[..., None]
    return np.exp(beta[..., 0, 0]) - 1


def _widening(weight: np.ndarray) -> tuple[float, float]:
    """How much to stretch a resampling range, and the effective compound count.

    Ten compounds where one holds most of the ads tell us little more than one
    compound. In simulations with this project's ad counts, a plain "90%" range
    held the true value 63% to 88% of the time, and this one 88% to 92%.
    """
    n = len(weight)
    effective = weight.sum() ** 2 / (weight**2).sum()
    if n < 2:
        return np.nan, effective
    student = t.ppf(0.95, max(effective - 1, 1)) / norm.ppf(0.95)
    return student * np.sqrt(n / (n - 1)), effective


def area_growth(
    df: pd.DataFrame, start: date, end: date, n_boot: int = 1000, seed: int = 42, min_n: int = 30
) -> pd.DataFrame:
    """Growth per area_id. Areas with under min_n matched ads at a date are left out."""
    rows = []
    for area_id, ads in df[df["snapshot_month"].isin([start, end])].groupby("area_id"):
        ads = ads.assign(is_end=ads["snapshot_month"] == end)
        both = _matched(ads)
        n_end = int(both["is_end"].sum())
        n_start = len(both) - n_end
        if min(n_start, n_end) < min_n:
            continue
        xx, xy = _compound_sums(both)
        n_compounds = len(xx)
        # How often each compound is drawn in each resample.
        draws = np.random.default_rng(seed).multinomial(
            n_compounds, np.full(n_compounds, 1 / n_compounds), size=n_boot
        )
        resampled = _growth(np.tensordot(draws, xx, axes=1), draws @ xy)
        growth = float(_growth(xx.sum(axis=0), xy.sum(axis=0)))
        # xx[:, 0, 0] is how much each compound says about the change over time.
        stretch, effective = _widening(xx[:, 0, 0])
        middle = np.log1p(growth)
        lo, hi = np.expm1(
            middle + stretch * (np.log1p(np.percentile(resampled, [5, 95])) - middle)
        )
        median = ads.groupby("is_end")["egp_per_m2"].median()
        rows.append((
            area_id, start, end, n_start, n_end, n_compounds, effective,
            growth, lo, hi,
            median[True] / median[False] - 1,
        ))
    return pd.DataFrame(rows, columns=COLUMNS)


def load_sales() -> pd.DataFrame:
    engine = get_engine()
    try:
        return pd.read_sql(
            """
            select l.snapshot_month, l.area_id, a.city, l.compound, l.egp_per_m2,
                   l.size_m2, l.bedrooms, l.payment_method
            from staging.stg_listings l
            join marts.dim_area a using (area_id)
            where l.purpose = 'sale'
            """,
            engine,
        )
    finally:
        engine.dispose()


def main() -> None:
    sales = load_sales()
    # A city's id is the part of the district id before the double underscore.
    cities = sales.assign(area_id=sales["area_id"].str.split("__").str[0])
    windows = pd.read_csv(WINDOWS_FILE, parse_dates=["start_month", "end_month"])
    parts = []
    for window in windows.itertuples():
        start, end = window.start_month.date(), window.end_month.date()
        for level, ads in [("city", cities), ("district", sales)]:
            for k in PRICE_RULES:
                growth = area_growth(within_price_rule(ads, k), start, end)
                parts.append(growth.assign(level=level, price_rule=k))
    result = pd.concat(parts, ignore_index=True)
    count = write_table(result, "raw", "area_growth")
    show = result[result["level"] == "city"].sort_values(["start_month", "end_month", "area_id"])
    print(show.drop(columns="level").round(3).to_string(index=False))
    print(f"{count} rows written to raw.area_growth")


if __name__ == "__main__":
    main()
