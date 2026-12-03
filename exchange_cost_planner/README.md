# Exchange Cost Planner

A Streamlit web app to estimate the costs of an exchange.

## Data sources

### Data in the repository

- **Partner universities** (`data/universities.csv` → table `universities`)
  Source: HSG Mobility-Online portal and the HSG list of partner universities.

- **Cities and prices** (`data/cities.csv` → table `cities`)
  Source: Kaggle "Global Cost of Living" dataset (Numbeo, Dec 2022) and HSG experience reports.

- **Reported monthly costs** (`data/experiences.csv` → table `experiences`)
  Source: 123 monthly costs from 67 partner universities, taken from all 1,304 HSG experience reports
  2024/2025 and 2025/2026 (raw data in `data/experience_reports_raw.csv`). They are the training data of our machine-learning model.

### Live APIs

We use three free APIs. None of them needs an API key.

- **Frankfurter** (exchange rates CHF → local currency)
  Link: https://api.frankfurter.dev/v1/latest
  The rates are the reference rates of the European Central Bank. The last rates are saved in `data/last_rates.json` as a fallback if the API is not reachable.

- **Open-Meteo Archive** (daily temperature and precipitation of the last 3 complete years)
  Link: https://archive-api.open-meteo.com/v1/archive
  Free for non-commercial use. Attribution: Open-Meteo.com

- **IMF DataMapper** (yearly consumer price inflation of the USA, 2023 to 2026)
  Link: https://www.imf.org/external/datamapper/api/v1/PCPIPCH/USA
  The Kaggle prices are in US dollars, so we use the US inflation to bring them from 2022 to today.


## Installation

Python 3.10 or newer.

```bash
cd exchange_cost_planner
pip install -r requirements.txt
```

On a Mac use `python3 -m pip install -r requirements.txt`.

## How to run

```bash
python create_database.py     # only needed after changing the CSV files
streamlit run app.py
```

On a Mac: `python3 create_database.py` and `python3 -m streamlit run app.py`.
The browser opens at <http://localhost:8501>. Stop the app with Ctrl + C.

Check the calculations: `python check_calculation.py` (must end with "All 26 checks passed.").

## Files

```
exchange_cost_planner/
├── app.py                 # App & Design: pages, inputs, results, charts, integration
├── database.py            # Daten & Datenbank: all SQL queries
├── create_database.py     # Daten & Datenbank: builds the SQLite database from the CSV files
├── calculation.py         # Berechnung & Wechselkurse: rule-based cost estimate
├── currency.py            # Berechnung & Wechselkurse: exchange rates (Frankfurter API)
├── check_calculation.py   # Berechnung & Wechselkurse: hand-calculated checks
├── ml_model.py            # Machine Learning: features, training, evaluation, prediction
├── external_data.py       # Externe Daten: climate (Open-Meteo) and inflation (IMF)
├── data/universities.csv  # 222 HSG partner universities, their city and study level
├── data/cities.csv        # 134 cities; complete prices in CHF for 118 of them
├── data/experiences.csv   # reported monthly costs in CHF (training data of the ML model)
├── data/experience_reports_raw.csv  # the same reports in the original currency, with remarks
├── data/last_rates.json   # last exchange rates, used when the Frankfurter API cannot be reached
├── database/exchange_costs.db
├── requirements.txt
├── AI_USAGE.md            # how we used generative AI and how it is cited in the code
├── DATA_SOURCES.md        # all data sources in detail
├── SCHNITTSTELLEN.md      # interfaces between the modules
└── README.md
 
 
```

## Team members

- Marco Maciocia
- Timo Benz
- Lavinia Oberer
- Clara Rogenmoser
- Anne-Sophie Rösner
