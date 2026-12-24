# Bricks vs. Inflation

**Did apartments in Cairo's new cities beat inflation? On price alone, from November 2023 to February 2026, none of the six cities clearly did.** Sheikh Zayed lost, four cities were too close to call, and one had too little data.

**[Open the live dashboard](https://app.powerbi.com/view?r=eyJrIjoiMjE0MTlhMDQtNDE0Mi00ZWM5LThmZTEtM2JkMGFiYzY0MjIwIiwidCI6ImNmNzIyMWNkLTNiYzYtNDEwMS04NzYyLTU0ZjQ0ZjNiYzg5YSIsImMiOjl9&pageName=verdicts)** (no sign-in needed)

[![Page 1 of the dashboard: the gap between apartment prices and inflation in six new cities](reports/screenshots/1_did_bricks_win.png)](https://app.powerbi.com/view?r=eyJrIjoiMjE0MTlhMDQtNDE0Mi00ZWM5LThmZTEtM2JkMGFiYzY0MjIwIiwidCI6ImNmNzIyMWNkLTNiYzYtNDEwMS04NzYyLTU0ZjQ0ZjNiYzg5YSIsImMiOjl9&pageName=verdicts)

## The result

Inflation over the period was 46.9%. The table shows how much asking prices of the same compounds rose, and what is left after inflation.

| City | Price growth | After inflation | Likely range (90%) | Verdict |
|---|---|---|---|---|
| New Cairo | +48.4% | +1.1% | -2.8% to +6.0% | Too close to call |
| New Capital | +34.0% | -8.8% | -15.6% to +8.9% | Too close to call |
| Mostakbal City | +30.3% | -11.3% | -24.1% to +1.1% | Too close to call |
| 6th of October | +26.3% | -14.0% | -23.1% to +1.5% | Too close to call |
| Sheikh Zayed | +20.6% | -17.9% | -26.4% to -8.9% | Lost |
| Shorouk | +17.9% | -19.7% | not reliable | Not enough data (3 compounds) |

- **Gold** rose 286.8% in pounds and beat every city with enough data.
- **The dollar** answer depends on the rate a buyer could get. Apartments beat dollars bought informally at 47 to 52 pounds. No city clearly beat dollars bought at the official rate.
- **With estimated rent** and before costs, New Cairo beat inflation, but not clearly a 19% bank certificate.

More detail: [one-page memo](reports/memo.md), [full results](reports/02_growth_and_verdicts_2023_2026.md), [2019 to 2022](reports/01_new_cairo_2019_2022.md).

## Why not compare average prices?

Because the mix of homes for sale changes. In New Cairo the median price per m² rose 29.6%. The same compounds, with size and bedrooms held constant, rose 48.4%. Judged by the median, New Cairo would look like a loss. It was too close to call.

## How it works

```mermaid
flowchart LR
    A[Listing files and<br>IMF, World Bank data] -->|Python| B[(PostgreSQL<br>raw)]
    B -->|dbt| C[Clean listings]
    C -->|Python| D[Growth of the same<br>compounds, with a range]
    D -->|dbt| E[Returns and<br>verdicts]
    E --> F[Power BI]
```

1. **Load.** Python reads four listing files, 83,357 adverts in total. It reads only the columns it needs, so names, phone numbers and links are never loaded.
2. **Clean.** dbt removes reposts, wrong sizes, impossible prices and areas outside Greater Cairo. 31,254 apartments remain for sale or rent.
3. **Estimate.** A regression compares the same compounds at both dates. Whole compounds are resampled 1,000 times to get a 90% range.
4. **Judge.** A city wins or loses only if its whole range is on one side of zero under three price rules, with at least 10 matching compounds. Anything else is too close to call.
5. **Show.** The Power BI report holds results only, no adverts.

The reasons behind each choice are in [DESIGN.md](docs/DESIGN.md).

## The dashboard

The [live version](https://app.powerbi.com/view?r=eyJrIjoiMjE0MTlhMDQtNDE0Mi00ZWM5LThmZTEtM2JkMGFiYzY0MjIwIiwidCI6ImNmNzIyMWNkLTNiYzYtNDEwMS04NzYyLTU0ZjQ0ZjNiYzg5YSIsImMiOjl9&pageName=verdicts) is on Power BI. It is a copy of the finished results and does not update by itself.

| What 1 million EGP became | Can you trust this? |
|---|---|
| ![Page 2: what 1 million EGP became in an apartment, gold, dollars and a certificate](reports/screenshots/2_what_1_million_became.png) | ![Page 3: matching compounds per city and the limits of the data](reports/screenshots/3_can_you_trust_this.png) |

## Limits

- **These are asking prices, not sale prices.** No public record of sold prices was found for Egypt.
- **The files are samples** from one website, and how they were selected is unknown.
- **The start is a file from 9 November to 7 December 2023.** About 42% of its dated adverts are from December.
- **One month changes some answers.** With March 2026 as the end, four cities lost to inflation.
- **6th of October needs caution.** From August 2025 to February 2026 it rose 15.9% here, while JLL reports 3.6% over a year.
- This describes the past. It is not investment advice.

## Run it

**With made-up data.** This needs no downloads of listing data. You need [uv](https://docs.astral.sh/uv/) and an empty PostgreSQL database named `bricks_test`. Set `DATABASE_URL` and `TEST_DATABASE_URL` to that database, then run:

```
uv sync
uv run python tests/made_up_data.py
uv run python -m bricks.dbt build --select +stg_listings +dim_area --indirect-selection buildable
uv run python -m bricks.growth
uv run python -m bricks.dbt build --exclude tag:real_data
uv run pytest
```

GitHub runs the same steps on every push. The made-up adverts have a known true growth, and the tests check that the pipeline finds it.

**With the real data.** The listing files are not in this repository. Download the four files listed below into `data/raw/`, using the folder names in [listings.py](src/bricks/listings.py). Then run:

```
uv run python scripts/create_db.py
uv run python -m bricks.macro
uv run python -m bricks.listings
uv run python -m bricks.dbt build --select +stg_listings +dim_area --indirect-selection buildable
uv run python -m bricks.growth
uv run python -m bricks.dbt build
```

Then open `powerbi/bricks.pbip` in Power BI Desktop and press Refresh.

## Sources

| Data | Source |
|---|---|
| Listings, Nov 2023 | [ahmed121ashraf131 on Kaggle](https://www.kaggle.com/datasets/ahmed121ashraf131/property-finder-egypt-data) |
| Listings, Aug 2025 | [hassankhaled21 on Kaggle](https://www.kaggle.com/datasets/hassankhaled21/egyptian-real-estate-listings) |
| Listings, Feb 2026 | [mohammedhassan1112 on Kaggle](https://www.kaggle.com/datasets/mohammedhassan1112/egypt-property-finder) |
| Listings and rents, Mar 2026 | [waddahali on Kaggle](https://www.kaggle.com/datasets/waddahali/real-estate-listings) |
| Area prices, 2019 to 2023 | Aqarmap Trends reports for [2019](https://i.aqarmap.com/trends/aqarmap-trends-2019-en.pdf), [2022](https://i.aqarmap.com/trends/aqarmap-trends-2022-en.pdf) and [2023](https://i.aqarmap.com/trends/aqarmap-trends-2023-en.pdf) |
| Inflation and the official dollar | [IMF data API](https://data.imf.org/) |
| Gold | [World Bank commodity prices](https://www.worldbank.org/en/research/commodity-markets) |
| Certificates and the informal dollar | News reports, linked in [DESIGN.md](docs/DESIGN.md) |

No property website was scraped for this project. The repository holds code, calculated growth and made-up test data. It does not hold adverts or the prices printed in the reports.
