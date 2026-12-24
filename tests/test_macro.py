from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import Workbook

from bricks.macro import load_gold, parse_imf, require_complete

FIXTURES = Path(__file__).parent / "fixtures"
CPI_XML = (FIXTURES / "imf_cpi.xml").read_text(encoding="utf-8")
ER_XML = (FIXTURES / "imf_er.xml").read_text(encoding="utf-8")


def test_cpi_values():
    s = parse_imf(CPI_XML).set_index("month")["value"]
    assert s[date(2024, 1, 1)] == 193.0
    assert s[date(2026, 6, 1)] == 290.5


def test_usd_values():
    s = parse_imf(ER_XML).set_index("month")["value"]
    assert s[date(2024, 1, 1)] == pytest.approx(30.84112)
    assert s[date(2026, 6, 1)] == pytest.approx(50.6727)


def test_cpi_has_no_missing_months():
    m = parse_imf(CPI_XML)["month"]
    assert len(m) == len(pd.date_range(m.min(), m.max(), freq="MS"))


def test_imf_reply_without_data_is_an_error():
    with pytest.raises(ValueError, match="no observations"):
        parse_imf("<Data><Series/></Data>")


def test_gold_column_is_found_by_name(tmp_path):
    # Same layout as the World Bank file: title rows, names, units, then months.
    book = Workbook()
    sheet = book.active
    sheet.title = "Monthly Prices"
    for row in [
        ["World Bank Commodity Price Data"],
        [None, "Silver", "Gold", "Platinum"],
        [None, "($/troy oz)", "($/troy oz)", "($/troy oz)"],
        ["2023M11", 23.0, 1984.0, 900.0],
        ["2023M12", 24.0, 2026.0, 940.0],
    ]:
        sheet.append(row)
    path = tmp_path / "prices.xlsx"
    book.save(path)

    gold = load_gold(path)

    assert gold["month"].tolist() == [date(2023, 11, 1), date(2023, 12, 1)]
    assert gold["value"].tolist() == [1984.0, 2026.0]


def test_missing_month_is_an_error():
    df = pd.DataFrame({"month": [date(2024, 1, 1), date(2024, 3, 1)], "value": [1.0, 2.0]})
    with pytest.raises(ValueError, match="cpi_urban.*2024-02"):
        require_complete(df, "cpi_urban")
