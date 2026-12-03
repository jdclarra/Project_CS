# Data sources: Exchange Cost Planner

This file documents every data source: what it is, when it was collected, and whether it is real,
a placeholder or simulated. **Keep it up to date whenever data is replaced.**

## Overview

| Data | File / table | Status today | To do |
|------|--------------|--------------|-------|
| Partner universities | `data/universities.csv` → `universities` | **Real**: 222 entries in 134 cities (HSG Mobility-Online portal, 2026-11-16, later extended by the team) | Check once a year |
| Study level of the partner universities | column `study_level` in `data/universities.csv` | **Real**: taken from the HSG list of partner universities (Bachelor / Master columns), 2026-11-17 | Check once a year |
| Cities (country, currency, coordinates) | `data/cities.csv` → `cities` | **Real** for 134 cities; coordinates are approximate city centres | – |
| City prices | `data/cities.csv` → `cities` | **23 cities** have prices from **226 HSG experience reports** 2023 to 2026 (`source` starts with `HSG experience reports`, `price_base_year = 2026`); 14 of them are complete, gaps were filled from Kaggle. **106 cities** have prices from the Kaggle "Global Cost of Living" dataset (Numbeo, Dec 2022, `price_base_year = 2022`); 104 of them are complete, 3 have gaps filled from the reports. **16 cities** had missing prices; they were researched on websites in December 2026 (5 cities completely, 11 cities single gaps; see below). **All 134 cities** now have complete prices | Check a sample of the researched prices |

**Prices from HSG experience reports (2026-11-17):** for each price the team took the **median** of the
values stated in the reports. The `source` text says how many reports were used in total (`n=… reports`)
and per price (e.g. `rent_dorm n=18`), which prices were filled from Kaggle
(`Gaps filled from Kaggle (…, NOT inflation-adjusted): …`) and whether there are fewer than 3 reports
(`LOW DATA (n<3)`). The app reads the total number of reports, the number of reports per price and the
list of Kaggle gaps from this text, so please keep this format when you add cities. In all 14 complete
report cities at least one price is based on only one or two reports; the app warns about these prices.
| Reported monthly costs | `data/experiences.csv` → `experiences` (raw data: `data/experience_reports_raw.csv`) | **123 real rows** from HSG experience reports 2024/2025 and 2025/2026 (`source = "experience report"`), no simulated rows | Add reports of new academic years |
| Exchange rates | Frankfurter API | Real, live (today and 30 December 2022) | – |
| Climate | Open-Meteo archive API | Real, live | – |
| Inflation since 2022 | IMF DataMapper API | Real, live; inflation of each country, used to bring the Kaggle prices to today | – |

**Study level (`study_level`):** `Both`, `Bachelor` or `Master`, taken from the Bachelor and Master columns
of the HSG list of partner universities. The column is empty for 24 entries: 18 of them only offer
CEMS, double degree, THEMIS or PhD places there, and 6 are not on the list (Salzburg, USP Instituto de
Relações Internacionais, Duke Fuqua, HSG Latam Term, HSG Asia Term). For Universidad Adolfo Ibañez the
list only names the campus Viña del Mar; the same value is used for the campus Santiago.

## 1. Partner universities and cities

### `data/universities.csv` (222 rows)

| Column | Meaning |
|--------|---------|
| `university` | official name of the partner institution as written in the portal |
| `city` | the city we use in the app; links to `data/cities.csv` |
| `country` | country as written in the portal (Hong Kong: `China (Hong Kong SAR)`) |
| `portal_location` | the place name exactly as in the portal (e.g. `Frederiksberg`, `Cergy-Pontoise Cedex`) |
| `reports_in_portal`, `last_report_year` | how many experience reports the portal lists and the newest academic year |
| `study_level` | `Bachelor`, `Master` or `Both`; empty if unknown (see the overview above) |

**Source and status: real.** One search in the public HSG Mobility-Online portal on 2026-11-16
(experience reports, outgoing students, programme "Exchange partner university";
`registration.exchange.unisg.ch/mobility/MobilitySearchServlet`). It returned 4,973 reports of 184
institutions in 48 countries. Only institution, place, country, year and number of reports were kept.

Things to know:

- The list contains every institution that has **at least one experience report since 2016/2017**.
  Some partnerships may have ended (for example the Russian universities: last report 2021/2022). The
  column `last_report_year` shows this. A brand-new partner without any report is missing.
- Other programmes in the portal (CEMS, double degrees, Freemover, Swiss Mobility, Themis) are not
  included. The portal has 395 institutions over all programmes.
- Some entries are faculties of the same university, and two are HSG's own terms abroad (Asia Term in
  Singapore, Latam Term in Brazil).
- **Our own mapping to a city:** suburbs and campus towns are assigned to the nearby big city, because
  prices and weather are collected per city (e.g. Frederiksberg → Copenhagen, Cergy-Pontoise and
  Jouy-en-Josas → Paris, Sant Cugat → Barcelona, Espoo → Helsinki, Evanston → Chicago, Malibu → Los
  Angeles, Babson Park and Waltham → Boston). The original place stays in `portal_location`.
- For five entries the portal shows no place. We set it ourselves: FGV-EESP → São Paulo, Maastricht
  University (Arts and Social Sciences) → Maastricht, HSG Asia Term → Singapore, International
  University of Japan → Minamiuonuma, HSG Latam Term → São Paulo (**please check this one**).
- Universidad Adolfo Ibañez has two campuses in the portal (Santiago and Viña del Mar), so it has two
  rows.

### `data/cities.csv` (134 rows)

One row per city. **All amounts in CHF.** Columns:

| Column | Meaning |
|--------|---------|
| `city`, `country` | city and country |
| `currency` | local currency (ISO code), only used for display |
| `iso3` | three-letter country code, used to ask the IMF API for the inflation of the country |
| `latitude`, `longitude` | position of the city (for the map and the weather) |
| `rent_shared_room`, `rent_dorm`, `rent_apartment` | rent per month |
| `groceries_month` | groceries for one person per month |
| `restaurant_meal` | one meal in an inexpensive restaurant |
| `evening_out` | one evening out (drinks, cinema …) |
| `transport_pass` | monthly public transport pass |
| `price_base_year` | `2022` for Kaggle prices (the app brings them to today, see above), `2026` for prices from HSG experience reports and web research |
| `source` | where the prices come from (Kaggle, HSG experience reports with the number of reports, web research 2026-12) |
| `as_of_date` | date of the data |
| `leisure_month`, `utilities_month`, `kaggle_data_quality` | extra Kaggle values. They stay in the CSV, but the app does not use them, so they are not copied into the database |

**Current status (2026-11-26):**

- **City, country, currency – real.** The currency follows from the country. Not every currency is
  offered by the Frankfurter API; for those the app shows CHF only.
- **Coordinates – approximate city-centre coordinates**, entered by hand (the portal has no
  coordinates). They are only used for the map and the climate.
- **106 cities have prices from the Kaggle dataset** (Numbeo, Dec 2022, converted from USD to CHF).
  `price_base_year = 2022`. The app brings them to today in four steps (function
  `price_factor_since_2022` in `app.py`, since 2026-12-03):
  1. CHF value / 0.8224 = the original price in US dollars of December 2022.
  2. x the value of 1 USD in the local currency on 30 December 2022 (Frankfurter API) = local price 2022.
  3. x the inflation of the country from 2023 to 2026 (IMF API, `iso3`) = local price today.
  4. / the value of 1 CHF in the local currency today (Frankfurter API) = price today in CHF.

  Like this, inflation and the change of the exchange rate are both taken into account. In countries with
  very high inflation (e.g. Argentina) the local currency loses value at the same time, and both effects
  cancel out. For 16 cities the Frankfurter API has no rate for the currency (AED, ARS, CLP, COP, CRC, EGP,
  KWD, LBP, PEN, RUB, TWD, TZS, UYU, VES). There the app only uses the **US inflation** since 2022 as a
  fallback and says so. Before 2026-12-03 the app used the US inflation for all Kaggle cities.
- **23 cities have prices from HSG experience reports** (see the overview above).
- **5 cities have prices from web research** and **11 cities have single prices from web research**
  (see the next section). All 134 cities now have complete prices. If a city without complete prices is
  added later, the app still works: the calculator says that no estimate is possible and shows the known
  prices, and the comparison only offers cities with prices.
- There are **no placeholder prices** any more.

### Web research for the missing prices (2026-12-03)

16 cities had no complete prices (5 of them no data at all). The missing prices were researched on
websites by Claude (see `AI_USAGE.md`) and are marked in the column `source`:

- 5 cities without any other source: `source` starts with `Web research 2026-12`, `price_base_year = 2026`.
- 11 cities with single gaps: `source` ends with `Gaps filled from web research 2026-12 (...): <columns>.`
  The app does not adjust these prices for inflation, also in the two Kaggle cities (Louvain-la-Neuve,
  Pullman), because they are current prices.

Rules that were used:

- Student housing first: official dormitory or residence prices of the partner university, or the housing
  budget in its cost of attendance. Amounts per semester or per year are divided by the months of the stay.
- Where a university only offers residences with a compulsory meal plan, or no dormitory at all, `rent_dorm`
  and `rent_shared_room` are set to the same value (this is written in the table).
- Otherwise the city page of **Wise cost of living** (based on Numbeo data, looked up by hand, one city at a
  time): 1-bedroom apartment, groceries per person, inexpensive restaurant meal, monthly transport pass.
  `evening_out` is half of a three-course meal for two in a mid-range restaurant. For small towns without a
  Wise page the nearest city or the country average is used (written in the table).
- `transport_pass` is 0 where students ride for free (Bloomington, Hanover, Kingston).
- Conversion to CHF with the same approximate rates as for the reports: 1 USD = 0.8224, 1 EUR = 0.913,
  1 GBP = 1.094, 1 CAD = 0.583, 1 SEK = 0.0834, 1 JPY = 0.00524 CHF, and (mid-November 2026, Wise / XE)
  1 MYR = 0.20, 1 ZAR = 0.05, 1 RUB = 0.0102 CHF. Rounded to whole francs.

| City | Column | CHF | Source and calculation |
|------|--------|-----|------------------------|
| Berekuso | `rent_dorm` | 159 | Ashesi housing USD 772 per semester (4 months) |
| Berekuso | `rent_shared_room` | 159 | only campus housing near Berekuso, same as rent_dorm |
| Berekuso | `rent_apartment` | 242 | Wise Accra, 1-bedroom outside centre |
| Berekuso | `groceries_month` | 203 | Wise Accra, groceries per person |
| Berekuso | `restaurant_meal` | 5 | Wise Accra, inexpensive restaurant |
| Berekuso | `evening_out` | 19 | Wise Accra, half of a mid-range meal for two |
| Berekuso | `transport_pass` | 29 | Wise Accra, monthly pass |
| Bloomington (Indiana) | `rent_dorm` | 768 | IU residence halls only with meal plan, same as rent_shared_room |
| Bloomington (Indiana) | `rent_apartment` | 1219 | Wise Bloomington IN, 1-bedroom centre |
| Bloomington (Indiana) | `groceries_month` | 279 | Wise Bloomington IN |
| Bloomington (Indiana) | `evening_out` | 29 | Wise Bloomington IN, half of a mid-range meal for two |
| Bloomington (Indiana) | `transport_pass` | 0 | Bloomington Transit is fare-free for IU students |
| Claremont (California) | `rent_dorm` | 1337 | no separate dorm price, same as rent_shared_room |
| Claremont (California) | `rent_apartment` | 1604 | Wise Pomona CA (next to Claremont), 1-bedroom centre |
| Claremont (California) | `groceries_month` | 258 | Wise Pomona CA |
| Claremont (California) | `restaurant_meal` | 21 | Wise Pomona CA |
| Claremont (California) | `evening_out` | 24 | Wise Pomona CA, half of a mid-range meal for two |
| Claremont (California) | `transport_pass` | 16 | Wise Pomona CA, monthly pass |
| Columbia (South Carolina) | `rent_shared_room` | 553 | apartments.com Columbia SC, half of a 2-bedroom apartment |
| Columbia (South Carolina) | `groceries_month` | 300 | Wise Columbia SC |
| Columbia (South Carolina) | `restaurant_meal` | 16 | Wise Columbia SC |
| Columbia (South Carolina) | `evening_out` | 25 | Wise Columbia SC, half of a mid-range meal for two |
| Columbia (South Carolina) | `transport_pass` | 33 | Wise Columbia SC (USC campus shuttle is free, city buses are not) |
| George Town (Penang) | `rent_dorm` | 108 | USM hostel single room RM 540 per month |
| George Town (Penang) | `rent_apartment` | 429 | Wise George Town, 1-bedroom centre |
| George Town (Penang) | `groceries_month` | 185 | Wise Penang, groceries per person |
| George Town (Penang) | `evening_out` | 6 | Wise George Town, half of a mid-range meal for two |
| Hanover (New Hampshire) | `rent_dorm` | 1373 | Tuck on-campus housing USD 16,700 per year (10 months) |
| Hanover (New Hampshire) | `rent_apartment` | 1659 | Tuck off-campus housing budget USD 20,178 per year (10 months) |
| Hanover (New Hampshire) | `evening_out` | 33 | Wise USA average, half of a mid-range meal for two |
| Hanover (New Hampshire) | `transport_pass` | 0 | Advance Transit is fare-free |
| Kingston (Ontario) | `rent_dorm` | 542 | Queen's residences only with meal plan, same as rent_shared_room |
| Kingston (Ontario) | `rent_apartment` | 1236 | Wise Kingston, 1-bedroom centre |
| Kingston (Ontario) | `groceries_month` | 293 | Wise Canada average, groceries per person |
| Kingston (Ontario) | `restaurant_meal` | 12 | Wise Kingston |
| Kingston (Ontario) | `evening_out` | 26 | Wise Kingston, half of a mid-range meal for two |
| Kingston (Ontario) | `transport_pass` | 0 | Queen's exchange students: transit pass included at no cost |
| Las Palmas de Gran Canaria | `rent_shared_room` | 383 | idealista 2026: average room EUR 420 |
| Las Palmas de Gran Canaria | `rent_dorm` | 570 | ULPGC residence single room EUR 624 per month |
| Las Palmas de Gran Canaria | `rent_apartment` | 857 | Wise Las Palmas, 1-bedroom centre |
| Las Palmas de Gran Canaria | `groceries_month` | 259 | Wise Las Palmas |
| Las Palmas de Gran Canaria | `restaurant_meal` | 12 | Wise Las Palmas |
| Las Palmas de Gran Canaria | `evening_out` | 31 | Wise Las Palmas, half of a mid-range meal for two |
| Las Palmas de Gran Canaria | `transport_pass` | 13 | Wise Las Palmas, monthly pass |
| Louvain-la-Neuve | `groceries_month` | 198 | UCLouvain: at least EUR 50 per week for food |
| Louvain-la-Neuve | `transport_pass` | 11 | TEC student pass about EUR 12 per month |
| Lund | `rent_shared_room` | 670 | LU Accommodation Ideon, shared 2-bedroom apartment SEK 8,038 per person |
| Lund | `rent_apartment` | 833 | Wise Lund, 1-bedroom centre |
| Lund | `transport_pass` | 56 | Wise Lund, monthly pass |
| Medford | `rent_shared_room` | 1523 | Tufts graduate cost of attendance: housing USD 16,668 for 9 months |
| Medford | `rent_dorm` | 1424 | Tufts graduate on-campus housing USD 15,580 for 9 months |
| Medford | `rent_apartment` | 2366 | Wise Cambridge MA, 1-bedroom outside centre |
| Medford | `groceries_month` | 387 | Wise Cambridge MA |
| Medford | `restaurant_meal` | 16 | Wise Cambridge MA |
| Medford | `evening_out` | 41 | Wise Cambridge MA, half of a mid-range meal for two |
| Medford | `transport_pass` | 74 | MBTA monthly pass (Wise Cambridge MA, Tufts budget USD 810 for 9 months) |
| Minamiuonuma | `rent_dorm` | 204 | IUJ single dormitory room JPY 39,000 per month |
| Minamiuonuma | `rent_shared_room` | 204 | rural campus, same as rent_dorm |
| Minamiuonuma | `rent_apartment` | 303 | Wise Japan average, 1-bedroom outside centre |
| Minamiuonuma | `groceries_month` | 157 | IUJ estimate: meals JPY 30,000 per month |
| Minamiuonuma | `evening_out` | 16 | Wise Japan average, half of a mid-range meal for two |
| Minamiuonuma | `transport_pass` | 44 | Wise Japan average, monthly pass |
| Pullman | `rent_shared_room` | 481 | WSU off-campus listing: room in a shared condo USD 585 |
| Santa Clara (California) | `rent_dorm` | 1441 | SCU graduate housing USD 17,526 per year (10 months) |
| Santa Clara (California) | `rent_apartment` | 2426 | Wise Santa Clara CA, 1-bedroom centre |
| Santa Clara (California) | `groceries_month` | 361 | Wise Santa Clara CA |
| Santa Clara (California) | `restaurant_meal` | 21 | Wise Santa Clara CA |
| Santa Clara (California) | `evening_out` | 41 | Wise Santa Clara CA, half of a mid-range meal for two |
| Santa Clara (California) | `transport_pass` | 58 | Wise Santa Clara CA, monthly pass |
| St. Petersburg | `rent_dorm` | 56 | average university dormitory RUB 5,500 per month (SPMI) |
| St. Petersburg | `rent_shared_room` | 219 | half of Wise 1-bedroom outside centre |
| St. Petersburg | `rent_apartment` | 746 | Wise Saint Petersburg, 1-bedroom centre |
| St. Petersburg | `groceries_month` | 188 | Wise Saint Petersburg |
| St. Petersburg | `restaurant_meal` | 10 | Wise Saint Petersburg |
| St. Petersburg | `evening_out` | 17 | Wise Saint Petersburg, half of a mid-range meal for two |
| St. Petersburg | `transport_pass` | 46 | Wise Saint Petersburg, monthly pass |
| Stellenbosch | `rent_shared_room` | 350 | Univ. of Kent exchange cost sheet: private accommodation ZAR 7,000 |
| Stellenbosch | `rent_dorm` | 360 | Univ. of Kent exchange cost sheet: residence ZAR 5,700 to 8,700 (midpoint) |
| Stellenbosch | `rent_apartment` | 550 | Wise Stellenbosch, 1-bedroom centre |
| Stellenbosch | `groceries_month` | 166 | citycost.org Stellenbosch, groceries per person |
| Stellenbosch | `restaurant_meal` | 6 | Wise Stellenbosch |
| Stellenbosch | `evening_out` | 13 | Wise Stellenbosch, half of a mid-range meal for two |
| Stellenbosch | `transport_pass` | 7 | Wise Stellenbosch, monthly pass |

**Limits:** these are rough estimates from different kinds of sources. Wise / Numbeo values for small towns
are based on few entries. Please check a few values before the submission.

**Older version, kept for reference: prices taken from HSG experience reports** (4 most recent reports per university were read, 60 in
total, of which 54 are different documents; `n` = number of reports that state the value; with several
values we use the median; ranges are replaced by their midpoint):

| City | Column | Stated in the reports | CHF |
|------|--------|-----------------------|-----|
| Milan | `rent_shared_room` | EUR 1,000 and 1,050 (n=2) | 950 |
| Milan | `rent_dorm` | EUR 5,600 for a 5-month term (n=1) | 1040 |
| Milan | `transport_pass` | EUR 22 student pass (n=3) | 20 |
| Paris | `rent_dorm` | EUR 600, HEC campus residence (n=3) | 560 |
| Copenhagen | `rent_dorm` | CHF 950, CBS housing (n=1) | 950 |
| Copenhagen | `transport_pass` | CHF 70 for 30 days (n=1) | 70 |
| Stockholm | `transport_pass` | SEK 650 and 680, student pass (n=2) | 55 |
| Rotterdam | `rent_shared_room` | EUR 780 (n=1) | 720 |
| Rotterdam | `rent_apartment` | EUR 1,300, studio (n=1) | 1200 |
| Barcelona | `rent_shared_room` | EUR 800–850 (n=1) | 760 |
| Barcelona | `transport_pass` | T-jove EUR 40–44 for 3 months (n=2) | 13 |
| Lisbon | `rent_shared_room` | EUR 950 and 1,000 (1 report, 2 rooms) | 900 |
| Lisbon | `transport_pass` | EUR 40 (n=1) | 37 |
| Vienna | `rent_shared_room` | EUR 650 (n=1) | 600 |
| Vienna | `rent_dorm` | EUR 745, studio in a student residence (n=1) | 690 |
| Vienna | `transport_pass` | EUR 60 and 65.20 (n=2) | 58 |
| London | `rent_shared_room` | GBP 1,400 / 1,400 / 1,500 (n=3) | 1550 |
| Singapore | `rent_shared_room` | SGD 1,650, co-living (n=1) | 1070 |
| Hong Kong | `rent_shared_room` | CHF 1,500 (n=1) | 1500 |
| Tokyo | `rent_dorm` | JPY 75,000, Keio dormitory (n=1) | 390 |
| Tokyo | `transport_pass` | about CHF 150 train fares per month, no pass (n=1) | 150 |
| Sydney | `rent_shared_room` | AUD 1,900 and CHF 1,000 (n=2) | 1040 |
| Austin | `rent_shared_room` | USD 1,000 and 1,250 (n=2) | 940 |

Vancouver: no usable price found in the 4 reports.

**Conversion to CHF:** Frankfurter API (ECB reference rates) of 2026-11-13, 1 CHF = 1.0792 EUR,
8.0678 DKK, 11.9874 SEK, 0.90178 GBP, 1.5364 SGD, 190.84 JPY, 1.7578 AUD, 1.1927 USD. Rents are rounded
to CHF 10. The reports are from 2024–2026, so the rate at the time of the stay was slightly different.

**Limits of these numbers:** one to three reports per value is a very small sample, the reports are an
unofficial source ("subject to change", as the portal says), and what one student paid is not the
average price in the city.

**How to replace them:**
1. For each city, look up the values (suggested sources below) and convert them to CHF.
2. Write the source and date into `source` and `as_of_date` (e.g. `"CBS housing page + Numbeo, CHF rate 0.12"`).
3. Leave a cell empty if a value cannot be found. The app then warns that the estimate is too low.
4. Run `python create_database.py`.

**Suggested sources (to be checked by the team):**
- cost-of-living pages of the partner universities (many publish a monthly budget for exchange students)
- student housing offices and dormitory price lists
- public transport operators (monthly student pass)
- the public HSG experience reports

**Not allowed / to be careful with:** Numbeo's API is paid, and its website terms do not allow copying
the data in bulk or scraping it. Looking up single values by hand and citing the source is the safe way.
A Kaggle dataset that was scraped from Numbeo has the same problem; ask the tutor before using one.

## 2. Reported monthly costs (`data/experiences.csv`)

Columns: `university, city, housing_type, lifestyle, trips_per_month, monthly_cost_chf, source`.

- `housing_type` must be one of: `Shared flat room`, `Student dormitory`, `Own apartment`
- `lifestyle` must be one of: `frugal`, `moderate`, `comfortable`
- `city` must exist in `data/cities.csv`
- `university` is the name as in `data/universities.csv`

**Current status (2026-11-26): 123 real rows, no simulated rows.**

*Source.* All 1,304 experience reports of the academic years 2024/2025 and 2025/2026 in the HSG
Mobility-Online portal were opened (with the help of Claude in Chrome, see `AI_USAGE.md`). 123 reports
from **67 partner universities** state usable monthly costs; about 1,181 were skipped, mostly because they give no monthly costs, only the
rent, or are duplicates. About 15 PDFs had no readable text. The extracted numbers are kept in
`data/experience_reports_raw.csv` (university, place, year, housing type, amount in the original currency,
what the amount includes, and a remark). No names and no text from the reports are stored.

*Conversion to `experiences.csv`:*

- The university is assigned to its city with `data/universities.csv` and its name is kept in the column
  `university` (Universidad Adolfo Ibañez → Universidad Adolfo Ibañez (Santiago), Santiago).
- Amounts are converted to CHF with approximate rates of mid-November 2026 and rounded to CHF 10:
  1 EUR = 0.913, 1 USD = 0.8224, 1 GBP = 1.094, 1 CAD = 0.583, 1 SGD = 0.641, 1 CNY = 0.122 CHF.
- `lifestyle` is always `moderate`, because the reports do not say it.
- `trips_per_month` is `0` if the amount clearly excludes travel, otherwise `1`.
- `source` is `experience report`. The 300 simulated rows and the 13 older real rows (from the same
  reports) were removed.

*Things to know:*

- Many amounts are **budgets the authors recommend** or **ranges** (the midpoint is used), not exact
  spending. Some are sums of single items. The column `remark` in the raw file says this for every row.
- Since all cities have complete prices (2026-12-03), all **123 rows from 67 universities in 52 cities**
  are used for training.
- Model (2026-12-03): a linear regression with one input, the estimate of our calculator. Claude tested
  other models once with 5-fold cross-validation (not in the app): all city prices as inputs ≈ CHF 369,
  KNN ≈ CHF 373 to 409, guessing the average ≈ CHF 421, calculator estimate as the only input ≈ CHF 364.
- Result in the app (average of 10 random 80/20 splits, both models with the same input): linear
  regression MAE ≈ CHF 334 per month, random forest ≈ CHF 368 (comparison model, not chosen), guessing the
  average ≈ CHF 428. Learned formula: predicted cost ≈ CHF 820 + 0.56 x calculator estimate, so the model
  predicts more than the calculator for cheap cities and less for expensive ones.

`create_database.py` needs `data/experiences.csv`. Do not delete it.

## 3. Live APIs

| API | Used for | URL | Key | Notes |
|-----|----------|-----|-----|-------|
| Frankfurter | exchange rates CHF → local currency today, and USD → local currency on 30 December 2022 | `https://api.frankfurter.dev/v1/latest`, `https://api.frankfurter.dev/v1/2022-12-30` | none | reference rates of the European Central Bank; the last rates are saved in `data/last_rates.json` as a fallback |
| Open-Meteo archive | daily temperature and precipitation of the last 3 complete years | `https://archive-api.open-meteo.com/v1/archive` | none | free for non-commercial use; attribution: Open-Meteo.com |
| IMF DataMapper | yearly consumer price inflation of a country (2023 to 2026; 2026 partly forecast) | `https://www.imf.org/external/datamapper/api/v1/PCPIPCH/<ISO3>` | none | inflation of the country of a Kaggle city; the US inflation (`USA`) is the fallback |

**Live test on 2026-11-16** (from a cloud development environment):

| API | Result |
|-----|--------|
| Frankfurter | works – live rates of 2026-11-13 for all 10 currencies of our cities |
| Open-Meteo archive | works – 12 monthly averages returned for Copenhagen |

## 4. How the HSG portal was used

- Public pages only, no login. 15 search requests (one per university) and about 60 reports (page + PDF),
  with a pause of 4–5 seconds between requests, plus one search for the full list of partner universities.
- The result lists and reports contain the names of the authors. Nothing of that was saved in this
  repository: only the numbers in the tables above.
