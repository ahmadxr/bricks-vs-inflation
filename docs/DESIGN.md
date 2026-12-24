# Bricks vs. Inflation: Design

*Inflation-Adjusted Property Returns Tracker. Written 2026-12-24. Corrected the same day after checking the data files. Status: approved 2026-12-24.*



## 1. The question

Egyptians buy apartments to protect savings. **If you bought an apartment in one of Cairo's new cities a few months before the March 2024 float, did you beat inflation, the dollar, gold and a bank certificate, and how sure can we be?**

The reader is an analytics or pricing lead at a property company, a bank mortgage team, or a buyer choosing between an apartment and a certificate.

**Success looks like this:** a recruiter opens the dashboard and gets the answer in 30 seconds, and every number traces back to a source and a date.

## 2. Why the old plan was dropped

The question was good. The data plan was not.

| Problem in the old plan | What the research found |
|---|---|
| Main source was Aqarmap's neighbourhood price pages, collected by hand or from the Wayback Machine | On 25 Nov 2026 an account signing as Aqarmap's Group CTO [asked a GitHub user to remove scraped Aqarmap data](https://github.com/mariamhossamdiab/AqarMap_Scraper/issues/1), including from the repo history. The request says their terms forbid scraping and republishing. A public portfolio built on those pages could get the same request. |
| Compared average price per m² over time | An average moves when the *mix* of listings changes, even if no apartment changed price. |
| Assumed Aqarmap's average is one consistent number | It is not. Aqarmap's 2024 report charts New Cairo near EGP 60,000/m² in early 2024. Its price guide showed 19,050 for New Cairo apartments in April 2024. The definitions clearly differ. |
| "Beat inflation" was yes or no | Small samples need a third answer: too close to call. |
| CPI came from PDFs and exchange rates by hand | The IMF API returns both as clean monthly series. |

## 3. Approaches considered

| | Approach | Good | Bad |
|---|---|---|---|
| A | Monthly tracker from archived Aqarmap pages | Longest history: about 6,500 captures, 2019 to 2025 | Conflicts with Aqarmap's stated terms; takedown risk |
| **B** | **Dated listing snapshots from one portal, plus figures from published reports** | Spans the float; allows like-for-like comparison and error ranges | A few points in time, not a monthly line; depends on other people's datasets |
| C | City-level only, from JLL and similar reports | Safest | Few areas; little analysis of your own |

**Recommendation: B, with C as a cross-check.** If Aqarmap grants permission, approach A becomes a later upgrade.

## 4. Data

### Property prices

**Layer 1: published report tables.** Aqarmap's annual trend reports print area prices for [March 2019](https://i.aqarmap.com/trends/aqarmap-trends-2019-en.pdf), [May 2022](https://i.aqarmap.com/trends/aqarmap-trends-2022-en.pdf) and [August 2023](https://i.aqarmap.com/trends/aqarmap-trends-2023-en.pdf). The [2024](https://i.aqarmap.com/trends/aqarmap-trends-2024-en.pdf) and [2025](https://i.aqarmap.com/trends/aqarmap-trends-2025-en-full.pdf) editions have charts and heatmaps but no area table.

**Layer 2: Property Finder listing snapshots on Kaggle.** All come from the same portal, so a portal difference cannot pass for price growth. Dates and counts below were checked inside the files; see [data_gate.md](data_gate.md).

| Role | True date | Dataset | Clean Greater Cairo apartments for sale | Stated licence |
|---|---|---|---|---|
| Start | Nov 2023 (ads posted 9 Nov to 7 Dec) | [ahmed121ashraf131](https://www.kaggle.com/datasets/ahmed121ashraf131/property-finder-egypt-data) | 1,555 | MIT |
| Middle | Aug 2025, per its page | [hassankhaled21](https://www.kaggle.com/datasets/hassankhaled21/egyptian-real-estate-listings) | 6,349 | CC BY-SA 4.0 |
| **End** | 19 Feb 2026 | [mohammedhassan1112](https://www.kaggle.com/datasets/mohammedhassan1112/egypt-property-finder) | 7,100 | CC0 |
| Repeat of the end | 4 to 5 Mar 2026 | [waddahali](https://www.kaggle.com/datasets/waddahali/real-estate-listings) | 7,300 | CC BY-NC-SA 4.0 |

The [Jan 2024 file](https://www.kaggle.com/datasets/abdelrahmanahmed110/properties-for-sale-in-egypt) is not used: only 295 clean listings.

**Layer 3: Dubizzle/OLX, a second test after the main one works.** Start: [mohammedaltet](https://www.kaggle.com/datasets/mohammedaltet/egypt-property-prices), scraped 13 Mar to 23 Apr 2023. Middle: [AliMohElsayed](https://github.com/AliMohElsayed/Dubizzle-Real-Estat-_NTI), 2024. End: [Sherpiny](https://github.com/abdelrhmanSherpiny/Dubizzle_Apartments_Egypt), 11 Apr 2026. The two GitHub repos have no licence; the project owner chose to use them. Dubizzle is only ever compared with Dubizzle.

### Benchmarks

| Data | Source | Checked 2026-12-24 |
|---|---|---|
| Monthly CPI | [IMF API, CPI](https://api.imf.org/external/sdmx/2.1/data/CPI/EGY.CPI._T.IX.M?startPeriod=2015-01) | Jan 2015 to Oct 2026, no gaps. Its yearly change matches the reported **urban** rate (12.7% in Oct 2026). |
| Official USD/EGP | [IMF API, ER](https://api.imf.org/external/sdmx/2.1/data/ER/EGY.XDC_USD.PA_RT.M?startPeriod=2015-01) | Monthly to Aug 2026 |
| Parallel-market USD/EGP | News reports, entered by hand as a range | Nov 2023: [50 or more](https://english.ahram.org.eg/News/512338.aspx) mid-month, [about 47 to 52](https://www.egyptindependent.com/dollar-rate-in-egypts-black-market-sees-sudden-significant-decline/) at the end |
| Gold, USD/oz | [World Bank Pink Sheet](https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx) | Monthly to Nov 2026 |
| Bank certificates | News reports, entered by hand | 3-year fixed: [19% from Apr 2023](https://english.ahram.org.eg/NewsContent/3/12/492918/Business/Economy/NBE-and-Banque-Misr-issue-new-CDs-with--and--yield.aspx), [raised to 21.5% in Mar 2024](https://english.ahram.org.eg/News/518960.aspx), so 19% was still on sale in Nov 2023 (the March report says 21.5% "instead of 19 percent"). 1-year: [18% in Mar 2022](https://allafrica.com/stories/202203210593.html); [27% in Jan 2024](https://english.ahram.org.eg/News/515134.aspx), sold until [Apr 2025](https://www.egypttoday.com/Article/3/139752/NBE-Banque-Misr-lowers-saving-certificate-rates-soon-after-CBE). 3-year step-down: [20.5% first year from Dec 2025](https://english.ahram.org.eg/NewsContent/3/12/559593/Business/Economy/NBE,-Banque-Misr-cut-yields-on-saving-certificates.aspx) |
| Cross-check | [JLL Q3 2026](https://www.zawya.com/en/press-release/research-studies/rents-rise-year-on-year-across-cairos-office-retail-and-residential-markets-in-q3-2026-while-tourism-growth-supports-hospitality-jll-2491208) | New Cairo sale prices +3.6% over the year, rents +15.5% |

### Data-use rules

1. Never scrape Aqarmap or Property Finder. [Property Finder's terms](https://www.propertyfinder.com/eg/terms-and-conditions/) also ban automated collection, republishing and building databases from its content.
2. A Kaggle uploader's licence does not prove the portal agreed. So raw rows stay on your computer, and the public repo holds only code, derived growth rates and made-up test data. This lowers the risk; it does not remove it.
3. Drop agent names, phones, emails, WhatsApp links and listing URLs while loading. At least two of the files contain contact details.

## 5. What the numbers already show

I calculated these during the research. They are real, but the build must reproduce them.

**The bar an apartment had to clear, Nov 2023 to Feb 2026:**

| Benchmark | Change in EGP |
|---|---|
| Inflation | **+46.9%** |
| Dollar, official rate | **+52.9%** |
| Dollar, bought at a parallel rate of 47 to 52 | **about 0% to -9%** |
| Certificate: 19% fixed, paid monthly | **about +43%** if spent, **+53%** if reinvested at 19% |
| Gold (USD price times official rate) | **+286.8%** |

The dollar result depends on which rate the buyer could really get. A dashboard using only the official rate would mislead.

**Result from the listing files:** none of the six new cities clearly beat inflation on price alone. Sheikh Zayed lost, and New Cairo came closest at +48.4% (range 42.7 to 55.6). See [the note](../reports/02_growth_and_verdicts_2023_2026.md).

**First property result, March 2019 to May 2022.** Prices rose 26.6% over the period. Across the 22 New Cairo sub-areas printed in both Aqarmap reports, the median apartment asking price rose 26.7%, **about the same as inflation**. Eight areas beat inflation, ten lost, and four were within one point. This excludes rent. *(Corrected during the build: the research draft matched only 19 areas and reported a real loss of 3.0%. It had missed First Settlement, Dar Misr and El Ahyaa, none of which lost.)* From May 2022 to August 2023, 19 of 20 areas lost to inflation. See [the note](../reports/01_new_cairo_2019_2022.md).

**An error in a published benchmark.** Aqarmap's "1M EGP" comparison says it is calculated to 30 March 2024 in the 2024 report (pages 46-47) and to 30 March 2025 in the 2025 report (pages 43-44). The values for entry years 2015 to 2023 are the same in both, so the 2025 table appears not to have been updated. Neither table adjusts for inflation.

## 6. Method

**Main window:** Nov 2023 to Feb 2026, with Mar 2026 shown as a check. **Recent window:** Aug 2025 to Feb 2026. **History:** Mar 2019 to May 2022 from Layer 1. Layers are never joined into one line, because their price definitions differ.

**Like-for-like growth.** For apartments for sale, fit one regression per window:

`log(price per m²) = compound effect + area × period effect + log(size) + bedrooms`

Only compounds with listings at both dates count. The area × period effect then gives each area's growth for the same compounds, with size and bedrooms held constant. In the data check, this cut the gap between two files taken two weeks apart from about 14% to 5-6% in the noisiest cities. This is the time-dummy hedonic method described in the [Eurostat property price handbook](https://ec.europa.eu/eurostat/documents/3859598/5925925/KS-RA-12-022-EN.PDF/df645fcf-7d99-4926-ad20-3263980954da). A plain median is shown beside it, so readers see how much the mix changed the answer.

**Uncertainty.** Resample whole compounds 1,000 times, because listings in one compound move together, and report a 90% range for each area. The range is widened when a few compounds hold most of the listings; without that, simulations showed it was too narrow.

**Verdict.** The headline uses six cities: New Cairo, Mostakbal City, 6th of October, Sheikh Zayed, New Capital and Shorouk. Districts are a second level. Every area needs at least 30 matched listings at both ends of the window.

| Verdict | Rule for Layer 2 |
|---|---|
| Beat | The whole range of real return is above 0 under all three price rules |
| Lost | The whole range is below 0 under all three price rules |
| Too close to call | Anything else, or fewer than 10 matching compounds |

Layer 1 has no listing counts, so it uses a fixed band: within 1 point of zero is too close to call.

**Formulas**
- Real return = (1 + nominal growth) / (1 + benchmark growth) − 1. The same formula works for every benchmark.
- After-cost growth = (1 + nominal growth) × (1 − selling cost) − 1. Selling cost is 5% by default: [2.5% disposal tax](https://www.openaccountants.com/skills/eg-real-estate-tax) plus about 2.5% commission. The dashboard lets the reader change it from 0% to 10%.
- Price plus rent adds gross yield × years held. Yield compares rent and price per m² within the same compound and number of bedrooms, from the Mar 2026 snapshot. The plain ratio of medians is also kept, but it is too high (New Cairo 7.7% against 6.0%) because homes for rent are a different mix. It is an estimate and is always shown separately, because certificates pay income and a price-only comparison is unfair to property.
- Asking-price safety margin = 1 − (1 + inflation) / (1 + nominal growth). It says how much further sellers would have to drop below asking price, compared with the start, to erase the win.

## 7. Dashboard (Power BI, 3 pages)

Each page has one message, one chart and the same layout: the answer as the title, one sentence below it, one row of choices, the chart, and one note.

| Page | Message | Chart |
|---|---|---|
| Did bricks win? | X of 6 new cities clearly beat inflation | The gap to the chosen alternative per city: bars to the left are behind it, bars to the right are ahead |
| What 1 million became | 1 million EGP in New Cairo became 1.48 million | The apartment next to a certificate, dollars and gold. The subtitle gives the amount needed to match inflation |
| Can you trust this? | 5 of 6 cities have enough data for a verdict | Matching compounds per city, and three plain statements. Cities below the minimum of 10 say "not enough" |

**Design rules.** Every mark must carry information (a high data-ink ratio). There are no tile borders, no boxes and no gridlines. All text and charts share one left edge. On page 1 blue means beat, orange means lost, grey means too close to call and light grey means not enough data. Each row also says its verdict in words. On page 2 dark blue is money put into an apartment and light grey is money put somewhere else. On page 3 dark blue means enough data and light grey means not enough. A one-line legend above each chart explains its colours.

**Page 1 shows only the gap.** Two earlier versions showed price growth and asked the reader to compare each bar with an upright line, first with a small label and then with a named black bar. Both were hard to read, so the comparison is now done for the reader. The likely range is no longer drawn. It still decides the words "Too close to call", and the footnote says so.

**"9% behind" is a relative gap.** It is (1 + price growth) ÷ (1 + growth of the alternative) − 1, the real return. It is not the difference between two percentages.

**What was removed.** A city position chart, count tiles, number tables and a symbol guide. They made the reader search for the message.

**Moved off the dashboard, still true.**

- The certificate assumes 19% a year, paid monthly and reinvested at 19%.
- The informal dollar rate of 47 to 52 pounds in November 2023 comes from news reports.
- About 42% of the November 2023 adverts are from early December.
- The plain median said +30% for New Cairo from November 2023 to February 2026. The same compounds said +48%. The measure is still in the model.
- Rent and selling cost together are not shown as one bar. The measure is still in the model.

**Sharing.** A public live link made with Power BI's [Publish to web](https://learn.microsoft.com/en-us/power-bi/collaborate-share/service-publish-to-web) from the owner's university account (My Workspace), plus the `.pbip` project without cached data, screenshots and a 90-second video. Three limits apply. The university's Power BI administrator must allow public links; the project owner confirmed on 2026-12-24 that this works. Anyone with the link can reach all data in the model, so the model holds only derived `marts` tables. The link may stop working if the account closes, so the screenshots and video stay as the backup.

## 8. Limits to state openly

- These are asking prices, not sale prices. [A 2026 study of five large European markets](https://www.econstor.eu/handle/10419/343544) found asking prices 13-22% higher but closely tracking sale prices. No similar study was found for Egypt.
- No public record of actual sold prices was found for Egypt.
- The project covers new cities. Older areas such as Nasr City and Heliopolis have too few 2023 listings.
- The listing files stop near 20,000 ads, so they are samples whose selection is unknown.
- Many Egyptian listings carry long instalment plans, so the price includes financing. The Nov 2023 file has no payment field, so this can only be tested in later snapshots.
- Snapshots are points in time. The project cannot say what happened between them.
- Area results describe listings on one portal, not the whole market.

## 9. Not included

Areas outside Greater Cairo, live scraping, price forecasting, villas, commercial property, Airflow, cloud hosting, and investment advice.
