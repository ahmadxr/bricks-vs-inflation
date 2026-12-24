from datetime import date

import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from bricks.growth import area_growth, within_price_rule

START, END = date(2023, 11, 1), date(2026, 2, 1)


def ads(counts, growth=0.50, area="a", seed=1):
    """Made-up ads. counts: compound -> (price per m², ads at the start, ads at the end)."""
    rng = np.random.default_rng(seed)
    rows = []
    for compound, (price, n_start, n_end) in counts.items():
        for month, n, level in [(START, n_start, 1.0), (END, n_end, 1.0 + growth)]:
            for _ in range(n):
                size, beds = rng.uniform(80, 250), int(rng.integers(1, 5))
                noise = np.exp(rng.normal(0, 0.05))
                egp = price * level * (size / 150) ** -0.2 * (1 + 0.03 * beds) * noise
                rows.append((area, compound, month, egp, size, beds))
    return pd.DataFrame(
        rows, columns=["area_id", "compound", "snapshot_month", "egp_per_m2", "size_m2", "bedrooms"]
    )


# Every home rose 50%, but the end has more ads in the expensive compounds.
MIX_SHIFT = ads(
    {f"cheap {i}": (20_000 + 500 * i, 30, 6) for i in range(8)}
    | {f"dear {i}": (60_000 + 500 * i, 6, 30) for i in range(8)}
)


def test_recovers_true_growth_when_mix_shifts():
    r = area_growth(MIX_SHIFT, START, END).iloc[0]
    assert r.growth == pytest.approx(0.50, abs=0.03)
    assert abs(r.median_growth - 0.50) > 0.05
    assert r.growth_lo < 0.50 < r.growth_hi


def test_compounds_seen_at_one_date_only_are_ignored():
    new = ads({"new luxury": (200_000, 0, 60)}, seed=2)
    r = area_growth(pd.concat([MIX_SHIFT, new]), START, END).iloc[0]
    assert r.growth == pytest.approx(0.50, abs=0.03)
    assert r.n_end == 8 * 6 + 8 * 30
    assert r.n_compounds == 16


def test_thin_areas_are_left_out():
    thin = ads({"x": (30_000, 29, 100)}, area="thin", seed=3)
    out = area_growth(pd.concat([MIX_SHIFT, thin]), START, END)
    assert out["area_id"].tolist() == ["a"]


def test_same_seed_same_answer():
    assert_frame_equal(area_growth(MIX_SHIFT, START, END), area_growth(MIX_SHIFT, START, END))


def test_same_answer_as_a_plain_regression_with_compound_dummies():
    d = MIX_SHIFT
    x = pd.concat(
        [
            (d["snapshot_month"] == END).rename("end"),
            np.log(d["size_m2"]),
            pd.get_dummies(d["bedrooms"], drop_first=True),
            pd.get_dummies(d["compound"]),
        ],
        axis=1,
    ).astype(float)
    beta = np.linalg.lstsq(x.to_numpy(), np.log(d["egp_per_m2"]).to_numpy(), rcond=None)[0]
    assert area_growth(d, START, END).iloc[0].growth == pytest.approx(np.exp(beta[0]) - 1)


def test_range_covers_differences_between_compounds():
    # Half the compounds rose 20% and half 80%. Many ads each, so only the
    # choice of compounds is uncertain, and the range must show it.
    low = ads({f"low {i}": (30_000, 40, 40) for i in range(6)}, growth=0.20)
    high = ads({f"high {i}": (30_000, 40, 40) for i in range(6)}, growth=0.80)
    r = area_growth(pd.concat([low, high]), START, END).iloc[0]
    assert r.growth_hi - r.growth_lo > 0.20


def test_price_rule_compares_with_the_city_median_of_each_month():
    d = pd.DataFrame({
        "city": ["c"] * 6,
        "snapshot_month": [START] * 3 + [END] * 3,
        "egp_per_m2": [100, 100, 30, 200, 200, 60],
    })
    assert len(within_price_rule(d, 5)) == 6
    assert within_price_rule(d, 3)["egp_per_m2"].tolist() == [100, 100, 200, 200]


def test_ninety_percent_range_is_honest_with_few_compounds():
    # 200 made-up cities with 5 compounds, whose own growth differs around 50%.
    rng = np.random.default_rng(7)
    cities = []
    for i in range(200):
        for c, growth in enumerate(1.5 * np.exp(rng.normal(0, 0.15, 5)) - 1):
            cities.append(ads({f"c{c}": (30_000, 8, 8)}, growth, area=f"city {i:03}", seed=10 * i + c))
    out = area_growth(pd.concat(cities), START, END, n_boot=300)
    covered = out["growth_lo"].lt(0.50) & out["growth_hi"].gt(0.50)
    assert len(out) == 200
    assert 0.84 <= covered.mean() <= 0.96
