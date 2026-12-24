from datetime import date

import pandas as pd
import pytest

from bricks.published import real_growth, verdict

START, END = date(2019, 3, 1), date(2022, 5, 1)
CPI = pd.Series({START: 100.0, END: 125.0})


def prices(*rows):
    """Made-up prices: (city, area, month, egp_per_m2)."""
    return pd.DataFrame(rows, columns=["city", "area", "month", "egp_per_m2"])


def test_real_growth_deflates():
    # price +50%, CPI +25% gives a real return of +20%
    p = prices(("A", "x", START, 100), ("A", "x", END, 150))
    out = real_growth(p, CPI, START, END)
    assert out.loc[0, "nominal"] == pytest.approx(0.50)
    assert out.loc[0, "real"] == pytest.approx(0.20)
    assert out.loc[0, "verdict"] == "beat"


@pytest.mark.parametrize(
    "real,expected",
    [(0.011, "beat"), (0.0099, "too_close"), (-0.0099, "too_close"), (-0.03, "lost")],
)
def test_verdict(real, expected):
    assert verdict(real) == expected


def test_same_area_name_in_two_cities_stays_separate():
    p = prices(
        ("A", "Ninth", START, 100), ("A", "Ninth", END, 150),
        ("B", "Ninth", START, 200), ("B", "Ninth", END, 220),
    )
    out = real_growth(p, CPI, START, END).set_index("city")
    assert out["nominal"].to_dict() == pytest.approx({"A": 0.50, "B": 0.10})


def test_area_printed_in_one_report_only_is_left_out():
    p = prices(("A", "x", START, 100), ("A", "x", END, 150), ("A", "new", END, 900))
    assert real_growth(p, CPI, START, END)["area"].tolist() == ["x"]


def test_area_printed_twice_in_one_report_is_an_error():
    p = prices(("A", "x", START, 100), ("A", "x", END, 150), ("A", "x", END, 170))
    with pytest.raises(ValueError):
        real_growth(p, CPI, START, END)
