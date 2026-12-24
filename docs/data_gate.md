# Data gate: can the listing files answer the question?

*Checked 2026-12-24 on the six downloaded Kaggle files. The growth figures below are a quick test, not final results.*

**Decision: go ahead with six new cities as the headline, starting from November 2023.** Ten districts pass the 30-listing rule at both ends, which falls in the plan's 5 to 11 band, so results are grouped into cities. Districts become a second level of detail.

## What each file really is

| File | Date shown inside the file | Rows | Clean Greater Cairo apartments for sale |
|---|---|---|---|
| Property Finder, start | Ads posted 9 Nov to 7 Dec 2023 | 3,754 sale | **1,555** |
| Property Finder, Jan 2024 | No date field; uploaded 29 Jan 2024 | 1,211, of which only 695 are in Egypt | 295 |
| Property Finder, middle | No scrape date; page says Aug 2025 | 19,924 sale | 6,349 |
| Property Finder, end | Scraped 19 Feb 2026 | 19,966 sale | 7,100 |
| Property Finder, repeat end | Scraped 4 to 5 Mar 2026 | 19,803 sale | 7,300 |
| OLX | Scraped **13 Mar to 23 Apr 2023**, not Feb 2024 | 15,311 | Not counted; 18% have no city |

Clean means: size 30 to 500 m², duplicates removed, and price per m² within one fifth to five times the town median.

- The Jan 2024 file is too small. Only 4 cities reach 30 listings.
- The Feb and Mar 2026 files share only 2,134 listing ids, so they are close to separate samples.
- Both 2026 files stop near 20,000 sale ads, which suggests a page limit. They are samples, not the full site.

## Listings per city

| City | Nov 2023 | Aug 2025 | Feb 2026 | Mar 2026 |
|---|---|---|---|---|
| New Cairo | 737 | 2,804 | 3,335 | 3,223 |
| Mostakbal City | 214 | 415 | 507 | 383 |
| 6th of October | 211 | 946 | 888 | 896 |
| Sheikh Zayed | 158 | 988 | 1,070 | 1,366 |
| New Capital | 104 | 168 | 261 | 344 |
| Shorouk | 37 | 138 | 143 | 171 |

Older areas such as Nasr City, Heliopolis and Mohandessin do not reach 30 listings in the 2023 file. The project therefore covers **new cities, not all of Cairo**.

## Method test: which comparison is stable?

The Feb and Mar 2026 files were taken two weeks apart, so prices should barely differ.

| City | Raw median, Mar vs Feb | Same compounds, Mar vs Feb |
|---|---|---|
| New Cairo | -5.2% | -1.1% |
| Mostakbal City | +0.5% | -3.3% |
| 6th of October | -14.8% | -4.5% |
| Sheikh Zayed | -13.9% | -6.4% |
| New Capital | -1.3% | +0.5% |
| Shorouk | -4.2% | -1.4% |

Comparing apartments only within compounds that appear at both dates is steadier overall, most clearly in the two noisiest cities. Up to 6% of noise remains, so results near the inflation line must stay "too close to call".

## Quick growth test, Nov 2023 to Feb 2026

**Replaced by [the final results](../reports/02_growth_and_verdicts_2023_2026.md).** The final ranges are wider, so only Sheikh Zayed is still "lost". This table is kept as a record.

Same compounds, holding size and bedrooms constant. Inflation over this window was **+46.9%**. Prices only, before rent and costs.

| City | Growth | 90% range | Matched listings (start, end) | Against inflation |
|---|---|---|---|---|
| New Cairo | +48.9% | 45.4 to 53.2 | 623, 2,303 | Too close to call |
| New Capital | +35.1% | 23.3 to 48.7 | 89, 91 | Too close to call |
| 6th of October | +26.4% | 19.6 to 32.5 | 189, 523 | Lost |
| Mostakbal City | +24.2% | 13.4 to 34.4 | 173, 214 | Lost |
| Sheikh Zayed | +20.8% | 14.1 to 27.5 | 156, 515 | Lost |
| Shorouk | +17.9% | 6.5 to 32.5 | 35, 53 | Lost |

With March as the end point (inflation +51.6%), New Capital changes to lost (+25.5%, range 17.3 to 35.3) and Shorouk to too close to call (+33.3%, range 18.1 to 53.2). The other four verdicts stay the same. The two smallest cities are therefore not settled.

**Do not quote these yet.** The test used 200 resamples of single listings. Listings in one compound move together, so the final version must resample whole compounds, which will probably widen the ranges.

## Cleaning results

Apartments only. Out-of-scope rows are places outside Greater Cairo. The loss is measured against in-scope rows.

| Snapshot | All | Out of scope | Missing price | Size out of range | Odd price | Duplicate | **Clean** | Loss |
|---|---|---|---|---|---|---|---|---|
| Nov 2023, sale | 1,856 | 79 | 4 | 0 | 119 | 97 | **1,557** | 12.4% |
| Aug 2025, sale | 8,355 | 1,227 | 59 | 6 | 83 | 589 | **6,391** | 10.3% |
| Feb 2026, sale | 10,277 | 1,521 | 1 | 725 | 47 | 855 | **7,128** | 18.6% |
| Mar 2026, sale | 10,509 | 1,431 | 0 | 832 | 63 | 869 | **7,314** | 19.4% |
| Mar 2026, rent | 14,702 | 174 | 0 | 55 | 81 | 5,528 | **8,864** | 39.0% |

The clean sale counts are within 1% of the first count (1,555, 6,349, 7,100 and 7,300). Part of the small rise comes from Obour and New Obour, which are now included.

**What was investigated**

- **Size rejects in 2026.** Almost all are exactly 20 m² on ads from developers, while the ad text gives a real size. 20 is a placeholder, so rejecting them is right.
- **Rents lose 39%, above the 30% limit.** Nearly all are copies: the same compound, size, bedrooms and rent. Some may be different but identical homes. Keeping the copies changes the median rent per m² by 0% to 6%, so the effect on rent income is small.
- **Hyde Park.** The portal changed its address between files. The quick test above lost it by mistake. It now matches: 65 clean listings in Nov 2023 and 205 in Feb 2026.

**Open risk for the growth result: very low 2023 prices, probably down payments.** In Nov 2023, 7% of in-scope ads have a price below one fifth of the city median, against 0.4% in Feb 2026. They are far too low to be full prices, such as EGP 455,150 for 136 m² in Palm Hills New Cairo. The likely cause is a down payment typed in as the price, but the files do not confirm it. The rule removes them, but some just above the limit remain, and they make 2023 look too cheap. A rough same-compound check shows how much this matters:

| Prices kept, compared with the city median | New Cairo growth | Mostakbal | Sheikh Zayed | Shorouk |
|---|---|---|---|---|
| 1/5 to 5 times (current rule) | +49.7% | +34.0% | +28.4% | +16.0% |
| 1/4 to 4 times | +46.7% | +28.0% | +28.5% | +11.8% |
| 1/3 to 3 times | +44.0% | +27.0% | +24.1% | +11.8% |

This check does not adjust for size or bedrooms and has no error range. Its point is that New Cairo sits so close to inflation (+46.9%) that this choice decides which side it falls on. The growth step must report all three.
