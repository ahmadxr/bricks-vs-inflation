"""Load the monthly benchmarks: Egyptian inflation, the official dollar and gold.

Run with: uv run python -m bricks.macro
"""

import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import pandas as pd

from bricks.db import write_table

START = "2015-01"
IMF = "https://api.imf.org/external/sdmx/2.1/data"
CPI_URL = f"{IMF}/CPI/EGY.CPI._T.IX.M?startPeriod={START}"
USD_URL = f"{IMF}/ER/EGY.XDC_USD.PA_RT.M?startPeriod={START}"
GOLD_URL = (
    "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026"
    "/related/CMO-Historical-Data-Monthly.xlsx"
)
GOLD_FILE = Path("data/raw/benchmarks/CMO-Historical-Data-Monthly.xlsx")


def _month(text: str) -> date:
    """Turn '2024-M01' (IMF) or '2024M01' (World Bank) into 2024-01-01."""
    year, month = re.fullmatch(r"(\d{4})-?M(\d{2})", text).groups()
    return date(int(year), int(month), 1)


def parse_imf(xml: str) -> pd.DataFrame:
    """Read month and value from an IMF SDMX reply."""
    rows = [
        (_month(obs.attrib["TIME_PERIOD"]), float(obs.attrib["OBS_VALUE"]))
        for obs in ET.fromstring(xml).iter("Obs")
    ]
    if not rows:
        raise ValueError("The IMF reply has no observations")
    return pd.DataFrame(rows, columns=["month", "value"]).sort_values("month", ignore_index=True)


def load_gold(xlsx: Path) -> pd.DataFrame:
    """Read the monthly gold price in USD per troy ounce."""
    sheet = pd.read_excel(xlsx, sheet_name="Monthly Prices", header=None)
    is_name = sheet.map(lambda cell: isinstance(cell, str) and cell.strip() == "Gold")
    column = is_name.any().idxmax()
    if not is_name[column].any():
        raise ValueError("No Gold column in the World Bank file")
    data = sheet[sheet[0].astype(str).str.fullmatch(r"\d{4}M\d{2}")]
    return pd.DataFrame(
        {"month": data[0].map(_month), "value": data[column].astype(float)}
    ).reset_index(drop=True)


def require_complete(df: pd.DataFrame, series: str) -> pd.DataFrame:
    """Fail if any month between the first and the last is missing or empty."""
    have = set(df.dropna(subset=["value"])["month"])
    want = pd.date_range(df["month"].min(), df["month"].max(), freq="MS").date
    missing = [f"{m:%Y-%m}" for m in want if m not in have]
    if missing:
        raise ValueError(f"{series} has no value for {', '.join(missing)}")
    return df


def _download(url: str) -> bytes:
    # The World Bank site answers 403 to Python's default client name.
    request = urllib.request.Request(url, headers={"User-Agent": "monthly-data-loader/1.0"})
    with urllib.request.urlopen(request, timeout=60) as reply:
        return reply.read()


def build_macro() -> pd.DataFrame:
    """Download all three series and stack them into one table."""
    GOLD_FILE.parent.mkdir(parents=True, exist_ok=True)
    GOLD_FILE.write_bytes(_download(GOLD_URL))
    gold = load_gold(GOLD_FILE)
    gold = gold[gold["month"] >= date.fromisoformat(f"{START}-01")]
    parts = []
    for series, url, df in [
        ("cpi_urban", CPI_URL, parse_imf(_download(CPI_URL).decode("utf-8"))),
        ("usd_official", USD_URL, parse_imf(_download(USD_URL).decode("utf-8"))),
        ("gold_usd_oz", GOLD_URL, gold),
    ]:
        require_complete(df, series)
        parts.append(df.assign(series=series, source_url=url, retrieved_on=date.today()))
    return pd.concat(parts, ignore_index=True)[
        ["month", "series", "value", "source_url", "retrieved_on"]
    ]


if __name__ == "__main__":
    macro = build_macro()
    count = write_table(macro, "raw", "macro_monthly")
    print(macro.groupby("series")["month"].agg(["count", "min", "max"]).to_string())
    print(f"{count} rows written to raw.macro_monthly")
