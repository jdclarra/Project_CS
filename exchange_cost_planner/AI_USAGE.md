# Use of generative AI: Exchange Cost Planner

The HSG rules on AI use, citation and the declaration of authorship apply to this project. This file
documents how we used GenAI and what we did ourselves. **Every team member has checked this file.**

## Tool

- **Claude** (Anthropic), used through Claude Code and Claude in Chrome.

## What we did as a team

- Had the project idea (an honest cost planner for the HSG exchange) and defined the concept, the pages and the roles
  (App & Design, Data & Database, Calculation & Exchange Rates, Machine Learning, External Data).
- Decided which data to use: the HSG partner list, the HSG experience reports, the Kaggle dataset, and web research for
  the cities that were still missing.
- Defined the cost logic of the calculator: the categories, the lifestyle assumptions and the uncertainty range.
- Designed the app: layout, colours, theme (`.streamlit/config.toml`) and the texts on every page.
- Made the important decisions about the model: the calculator estimate as the input, testing on 10 splits, and keeping the
  random forest as a comparison model next to the linear regression.
- Had the idea to bring the Kaggle prices to today with the local inflation and the exchange rate instead of the US
  inflation only.
- Compared every file with the content of our course and decided which parts have to be marked as AI-assisted.
- Rewrote the comments and docstrings in our own words and removed code we did not need.
- Reviewed the whole code in four parts (one person per group of files) and tested every page in the app.
- _add further points of your own_

## What Claude did

| Area | Use |
|------|-----|
| Source code | Generated the first version of the Python files from our concept. We then reviewed, changed and commented them. Parts that go beyond our course are marked in the code (see below) |
| Data collection | With Claude in Chrome, it opened the 1,304 HSG experience reports 2024/2025 and 2025/2026 and extracted the monthly costs of 123 reports into `data/experience_reports_raw.csv` (numbers only, no names, no text). We checked a sample of rows against the reports |
| Web research | Looked up the missing prices of 16 cities on websites. Every value and its source is listed in `DATA_SOURCES.md` |
| Help with problems | Explained error messages (e.g. the database error on Streamlit Cloud) and suggested fixes |
| Documentation | Helped to draft `DATA_SOURCES.md` and this file, which we then checked and completed |

## Citation in the source code

We compared the code with the content of our course (Computational Basics, Python incl. classes, Databases and SQL,
Computer Networks, Data Science with NumPy, pandas, Matplotlib and Seaborn, Machine Learning with regression,
classification and KNN; see the ecoreps course summary). Everything that goes beyond this content, except standard
Streamlit page elements from the Streamlit documentation, is marked in the code with a comment that starts with:

```python
# Declaration of AI Assistance: ...
```

| File | Marked as AI-assisted |
|------|------------------------|
| `app.py` | the world map (Plotly), the named aggregation and hover text of the map, stacking bars with `left=`, text on a chart with `ax.text`, `plt.close("all")`, caching with `st.session_state`, reading information out of the `source` text with string methods, the adjustment of the Kaggle prices, the months of the stay and their order, the month steps of the budget timeline (`math.ceil`), reading the coefficients (`coef_`), number formats in f-strings such as `{:,}` and `{:.0%}`, `datetime` |
| `database.py` | `sqlite3.connect` and query parameters (`?`), file paths with `os` |
| `create_database.py` | file handling with `os`, counting with `.str.startswith`, converting NumPy numbers for SQLite, building the `INSERT` statement, `if __name__ == "__main__"` |
| `calculation.py` | `datetime` calculations |
| `currency.py` | JSON file handling, asking the API for the rates of a historical date, `timeout` and `raise_for_status`, `try` / `except` |
| `external_data.py` | `datetime`, `.dt.month`, `try` / `except`, `raise_for_status`, the IMF inflation factor |
| `ml_model.py` | random forest, `LinearRegression` from scikit-learn |
| `check_calculation.py` | the whole check script (only for testing) |

Part of our course and therefore not marked: SQL `JOIN` (3.4.5), `SELECT DISTINCT` and `COUNT` (3.4.2, 3.4.4),
`raise ValueError` (2.4.1), `requests.get` with `params` and `.json()` (4.5), `pd.merge`, `groupby` / `agg`,
`pd.concat`, `pd.to_datetime`, `isinstance`, `train_test_split`, mean absolute error, testing on several splits
(cross validation, 6.4.3), Matplotlib bar, line, scatter and pie charts with subplots (5.6.2), list comprehensions,
`lambda`, `break` and classes.

## Reflection (fill in, also for the video)

- What worked well with AI? _…_
- Where was the AI wrong or unhelpful? _e.g. it first applied the inflation of the country to prices in US dollars, which we noticed and changed_
- What did we have to check or fix ourselves? _…_
- What did we learn about programming by reviewing generated code? _…_

## Other aids

- Streamlit, pandas, Matplotlib, scikit-learn and Plotly documentation
- API documentation of Frankfurter, Open-Meteo and the IMF DataMapper
- Lecture slides and exercises of the course
