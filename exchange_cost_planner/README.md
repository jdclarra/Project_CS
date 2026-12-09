# Exchange Cost Planner

A Streamlit web app to estimate the costs of an exchange.

## Data sources

### Data in the repository

- **Partner universities** (`data/universities.csv` → table `universities`)
  Source: HSG Mobility-Online portal and the HSG list of partner universities.

- **Cities and prices** (`data/cities.csv` → table `cities`)
  Source: Kaggle "Global Cost of Living" dataset (Numbeo, Dec 2022), HSG experience reports and our own
  web research (December 2026) for the prices that were still missing.

- **Reported monthly costs** (`data/experiences.csv` → table `experiences`)
  Source: 123 monthly costs from 67 partner universities, taken from all 1,304 HSG experience reports
  2024/2025 and 2025/2026 (raw data in `data/experience_reports_raw.csv`). They are the training data of our machine-learning model.

### Live APIs

We use three free APIs. None of them needs an API key.

- **Frankfurter** (exchange rates CHF → local currency)
  Link: https://api.frankfurter.dev/v1/latest (today) and https://api.frankfurter.dev/v1/2022-12-30 (December 2022)
  The rates are the reference rates of the European Central Bank. The last rates are saved in `data/last_rates.json` as a fallback if the API is not reachable.

- **Open-Meteo Archive** (daily temperature and precipitation of the last 3 complete years)
  Link: https://archive-api.open-meteo.com/v1/archive
  Free for non-commercial use. Attribution: Open-Meteo.com

- **IMF DataMapper** (yearly consumer price inflation of each country, 2023 to 2026)
  Link: https://www.imf.org/external/datamapper/api/v1/PCPIPCH/<ISO3>
  Together with the exchange rates of December 2022 and today, we use it to bring the Kaggle prices
  from 2022 to today. For currencies without a rate in the Frankfurter API we use the US inflation.


## How to run the app (step by step)

### 1. Install Python

You need Python 3.10 or newer. Check it in a terminal (Mac: Terminal, Windows: PowerShell):

- Mac: `python3 --version`
- Windows: `py --version`

If no version is shown, download Python from <https://www.python.org/downloads/>.
On Windows, tick **"Add python.exe to PATH"** in the installer. Then close and reopen the terminal.

### 2. Open the project folder in the terminal

The terminal must be in the folder `exchange_cost_planner` (the folder with `app.py`).

- Windows: open the folder in the Explorer, click into the address bar, type `powershell` and press Enter.
  Or type `cd ` in PowerShell and drag the folder into the window, then press Enter.
- Mac: type `cd ` in the Terminal, drag the folder into the window and press Enter.

Check with `dir` (Windows) or `ls` (Mac) that `app.py` and `requirements.txt` are listed.

### 3. Install the packages (only the first time)

| Mac | Windows |
|-----|---------|
| `python3 -m pip install -r requirements.txt` | `py -m pip install -r requirements.txt` |

We use `-m pip` instead of `pip`, so the packages are installed for exactly the Python that later runs
the app. This also works if `pip` itself is not found.

### 4. Create the database (only if the folder `database` is missing or after changing a CSV file)

| Mac | Windows |
|-----|---------|
| `python3 create_database.py` | `py create_database.py` |

### 5. Start the app

| Mac | Windows |
|-----|---------|
| `python3 -m streamlit run app.py` | `py -m streamlit run app.py` |

The browser opens at <http://localhost:8501>. Stop the app with Ctrl + C in the terminal.

### Optional: check the calculations

| Mac | Windows |
|-----|---------|
| `python3 check_calculation.py` | `py check_calculation.py` |

It must end with "All 26 checks passed.".

### Common problems

- **"pip" or "python" is not recognised:** use `py -m pip` and `py` (Windows) or `python3 -m pip` and `python3` (Mac).
- **"cannot find path" or "File does not exist: app.py":** the terminal is in the wrong folder, see step 2.
- **"No module named ...":** step 3 was skipped or done with another Python. Run it again with the commands above.
- **Error about `width` in `st.plotly_chart`:** Streamlit is too old. Run
  `py -m pip install --upgrade -r requirements.txt` (Mac: `python3 -m pip install --upgrade -r requirements.txt`).
- **"The database file was not found":** run step 4.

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
├── data/cities.csv        # 134 cities with complete prices in CHF
├── data/experiences.csv   # reported monthly costs in CHF (training data of the ML model)
├── data/experience_reports_raw.csv  # the same reports in the original currency, with remarks
├── data/last_rates.json   # last exchange rates, used when the Frankfurter API cannot be reached
├── database/exchange_costs.db
├── requirements.txt
├── AI_USAGE.md            # how we used generative AI and how it is cited in the code
├── DATA_SOURCES.md        # all data sources in detail
└── README.md
```

## Team members

- Marco Maciocia
- Timo Benz
- Lavinia Oberer
- Clara Rogenmoser
- Anne-Sophie Rösner
