"""
app.py - Exchange Cost Planner (Streamlit web application)

Role: "App & Design" - this file builds everything the user sees and
connects the modules of the other roles:

    database.py       SQL queries (cities, universities, experiences)
    calculation.py    rule-based cost estimate
    currency.py       exchange rates (Frankfurter API)
    ml_model.py       our own machine-learning model
    external_data.py  climate (Open-Meteo API) and inflation (IMF API)

Start with:   streamlit run app.py

Declaration of AI Assistance for the whole file:
- The Streamlit page elements like st.title, st.columns or st.metric follow the examples of the
  Streamlit documentation.
- The charts are made with Matplotlib like in the course and shown with st.pyplot. Only the world map
  on the home page uses Plotly, because Matplotlib cannot draw an interactive map. Plotly is not part
  of our course, so the map code was written with Claude.
- Number formats in f-strings like {:,} for the thousands separator and {:.0%} for percent were
  suggested by Claude.
- datetime.date for the start and end of the stay is not part of our course, its use was suggested
  by Claude.
- Other places that go beyond our course are marked with "Declaration of AI Assistance" below.

Pages (chosen in the sidebar):
1. Home
2. Cost calculator
3. City comparison
4. Weather
5. About
"""
# Import necessary libraries
import math
from datetime import date

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import streamlit as st

# Import our own modules
import database as db
from calculation import (COST_PER_TRIP, HOUSING_COLUMNS, LIFESTYLES, PRICE_COLUMNS, UNCERTAINTY,
                         estimate_exchange_costs, months_between)
from currency import convert_from_chf, get_exchange_rates, get_usd_rate_2022
from external_data import get_inflation_factor, get_monthly_climate
from ml_model import predict_monthly_cost, train_models


# Chart colors:
# One fixed color per cost category, so a category looks the same on every chart
CATEGORY_COLORS = {
    "Rent": "#075E45",
    "Groceries": "#57A580",
    "Restaurants / going out": "#A2B874",
    "Public transport": "#217F91",
    "Leisure / travel": "#557B9D",
}
CITY_COLORS = ["#81D8D0", "#187187", "#3A7CA5", "#075E45", "#57A580", "#A2B874"]

# Streamlit runs this file again after every click,
# so we close all old Matplotlib figures at the start to keep memory from filling up
plt.close("all")

# Display names for the price columns (shown to the user in the app)
PRICE_LABELS = {
    "rent_shared_room": "Rent shared flat room (per month)",
    "rent_dorm": "Rent student dormitory (per month)",
    "rent_apartment": "Rent own apartment (per month)",
    "groceries_month": "Groceries (per month)",
    "restaurant_meal": "One restaurant meal",
    "evening_out": "One evening out",
    "transport_pass": "Public transport pass (per month)",
}

# Options for the dropdown menus, taken from calculation.py
HOUSING_TYPES = list(HOUSING_COLUMNS.keys())
LIFESTYLE_NAMES = list(LIFESTYLES.keys())

# Default stay for a typical spring semester abroad, formatted as usual in Europe
DEFAULT_START = date(2027, 2, 15)
DEFAULT_END = date(2027, 6, 30)
DATE_FORMAT = "DD/MM/YYYY"

# Declaration of AI Assistance: the caching pattern with st.session_state was generated with Claude.
# Helper functions: caching of API answers
#
# Streamlit runs this whole script again after every click.
# To avoid asking an API every time, successful answers are remembered in st.session_state.
# Failed requests are NOT remembered, so the app tries again next time. 
# All four functions below follow the same pattern.
def get_rate_cached(currency_code):
    key = "rates_" + currency_code
    if key in st.session_state:
        return st.session_state[key]

    rates, source = get_exchange_rates([currency_code])
    if rates is not None:
        st.session_state[key] = (rates, source)
    return rates, source


def get_climate_cached(city):
    key = "climate_" + city["city"]
    if key in st.session_state:
        return st.session_state[key]

    climate = get_monthly_climate(city["latitude"], city["longitude"])
    if climate is not None:
        st.session_state[key] = climate
    return climate


def get_usd_rate_2022_cached(currency_code):
    key = "usd_2022_" + currency_code
    if key in st.session_state:
        return st.session_state[key]

    rate = get_usd_rate_2022(currency_code)
    if rate is not None:
        st.session_state[key] = rate
    return rate


def get_inflation_cached(iso3):
    key = "inflation_" + iso3
    if key in st.session_state:
        return st.session_state[key]

    factor = get_inflation_factor(iso3)
    if factor is not None:
        st.session_state[key] = factor
    return factor


# Declaration of AI Assistance: number_of_reports, reports_for_price, researched_columns and
# kaggle_gap_columns were generated with Claude. They read information out of the source text in
# cities.csv with the string methods split, isdigit and rstrip.
def number_of_reports(city):
    """Number of HSG experience reports behind the prices of a city, 0 if none.

    The number is part of the source text, e.g.
    "HSG experience reports 2023-2026 (n=13 reports, median, CHF; ...)" -> 13
    """
    source = str(city["source"])
    if "(n=" not in source:
        return 0
    text_after = source.split("(n=")[1]     # "13 reports, median, CHF; ..."
    return int(text_after.split(" ")[0])    # "13" -> 13


def reports_for_price(city, column):
    """Number of reports behind ONE price of a report city, or None if the text does not say it.

    The source text contains e.g. "rent_shared_room n=1; rent_dorm n=18" -> 1 for rent_shared_room.
    """
    source = str(city["source"])
    key = column + " n="
    if key not in source:
        return None
    text_after = source.split(key)[1]   # e.g. "1; rent_dorm n=18; ..."
    number = ""
    for character in text_after:        # take the digits at the start of the text
        if character.isdigit():
            number = number + character
        else:
            break
    return int(number)


def researched_columns(city):
    """Price columns that the team looked up on websites in December 2026 (current prices).

    The source text contains e.g. "Gaps filled from web research 2026-12 (...): rent_shared_room."
    or, for cities without any other source, "Web research 2026-12 (...): rent_shared_room, ...".
    """
    source = str(city["source"])
    if "web research 2026-12" not in source.lower():
        return []
    names = source.split("): ")[-1].rstrip(".").split(", ")
    columns = []
    for name in names:
        if name in PRICE_COLUMNS:
            columns.append(name)
    return columns


def kaggle_gap_columns(city):
    """Price columns of a report city that were filled with Kaggle prices from 2022.

    The source text ends with e.g.
    "Gaps filled from Kaggle (..., NOT inflation-adjusted): rent_apartment, groceries_month."
    Only the columns that the calculation uses are returned.
    """
    source = str(city["source"])
    if "NOT inflation-adjusted): " not in source:
        return []
    names = source.split("NOT inflation-adjusted): ")[1].rstrip(".").split(", ")
    columns = []
    for name in names:
        if name in PRICE_COLUMNS:
            columns.append(name)
    return columns


# The Kaggle prices in US dollars were converted to CHF with this rate, see DATA_SOURCES.md
KAGGLE_USD_TO_CHF = 0.8224


# Declaration of AI Assistance: the price adjustment for the Kaggle prices was designed and written
# with Claude. The prices go back into the local currency with the exchange rate of December 2022,
# get the local inflation and are converted into CHF with today's rate. If data is missing, the US
# inflation is used instead.
def price_factor_since_2022(city):
    """Factor that brings a Kaggle price from 2022 to today.

    We first divide by KAGGLE_USD_TO_CHF to get the US dollars of December 2022 again.
    Then we multiply with the value of 1 USD in the local currency in December 2022 and
    with the inflation of the country since 2022, and divide by today's value of 1 CHF
    in the local currency. Like this, inflation and changes of the exchange rate are
    both taken into account.

    Returns the factor and the method. The method is "local", "us" if a rate or the
    inflation of the country is missing and only the US inflation is used, or "none"
    if there is no data at all.
    """
    currency = city["currency"]
    usd_rate_2022 = get_usd_rate_2022_cached(currency)
    local_inflation = get_inflation_cached(city["iso3"])
    rates_today, rate_source = get_rate_cached(currency)
    if usd_rate_2022 is not None and local_inflation is not None and rates_today is not None:
        factor = usd_rate_2022 * local_inflation / rates_today[currency] / KAGGLE_USD_TO_CHF
        return factor, "local"

    us_inflation = get_inflation_cached("USA")
    if us_inflation is not None:
        return us_inflation, "us"
    return 1.0, "none"


def load_city_current(city_name):
    """Load a city and bring the Kaggle prices from 2022 to today (see price_factor_since_2022).

    Kaggle city: all prices are from 2022, except gaps that the team researched in 2026.
    Report city: the prices from the reports are recent, only the gaps filled from Kaggle are from 2022.
    """
    city = dict(db.load_city(city_name))
    city["price_factor"] = 1.0
    city["adjustment"] = "none"
    if city["price_base_year"] == 2022:
        # All Kaggle prices are from 2022, except the gaps the team researched in 2026
        old_columns = []
        for column in PRICE_COLUMNS:
            if column not in researched_columns(city):
                old_columns.append(column)
    else:
        old_columns = kaggle_gap_columns(city)

    if len(old_columns) > 0:
        factor, method = price_factor_since_2022(city)
        city["price_factor"] = factor
        city["adjustment"] = method
        for column in old_columns:
            if pd.notna(city[column]):
                city[column] = round(city[column] * factor)
    return city


def adjustment_text(city):
    """Short text for the app that says how the Kaggle prices of this city were brought to today."""
    change = f"{city['price_factor'] - 1:+.0%}"
    if city["adjustment"] == "local":
        return (f"converted back into {city['currency']} with the exchange rate of December 2022, increased "
                f"by the inflation in {city['country']} since 2022 (IMF) and converted into CHF with today's "
                f"rate; overall change {change}")
    if city["adjustment"] == "us":
        return (f"only adjusted by the US inflation since 2022 ({change}), because there is no exchange rate of "
                f"2022 or no inflation data for {city['currency']}")
    return "not adjusted, because the IMF and exchange-rate APIs could not be reached"


# Declaration of AI Assistance: generated with Claude. The loop compares (year, month) pairs,
# so that a stay over New Year (e.g. September to February) keeps the right order.
def months_of_stay(start_date, end_date):
    """List of the month numbers of the stay in the right order, e.g. [2, 3, 4, 5, 6]."""
    months = []
    year = start_date.year
    month = start_date.month
    while (year, month) <= (end_date.year, end_date.month) and len(months) < 12:
        months.append(month)
        month = month + 1
        if month == 13:  # after December comes January of the next year
            month = 1
            year = year + 1
    return months


def show_price_source(city):
    """Show where the prices of this city come from and how reliable they are."""
    reports = number_of_reports(city)
    if reports > 0:
        st.success(
            f"Prices for **{city['city']}** come from **{reports} HSG experience reports** (2023 to 2026). "
            "For every price we use the median of the values that former exchange students stated."
        )
        if reports < 3:
            st.warning(f"There are only {reports} report(s) for this city, so the prices are not very reliable.")

        # Single prices that only one or two reports mention are uncertain
        weak_prices = []
        for column in PRICE_COLUMNS:
            price_reports = reports_for_price(city, column)
            if price_reports is not None and price_reports < 3:
                weak_prices.append(f"{PRICE_LABELS[column]}: CHF {city[column]:,.0f} from {price_reports} report(s)")
        if len(weak_prices) > 0:
            st.warning(
                "These prices are based on only one or two reports and may be far off: "
                + "; ".join(weak_prices) + "."
            )

        # Prices that no report mentions were filled with Kaggle prices from 2022
        gap_names = []
        for column in kaggle_gap_columns(city):
            gap_names.append(PRICE_LABELS[column])
        if len(gap_names) > 0:
            st.info(
                "No report mentions these prices, so they come from the Kaggle dataset (2022, "
                + adjustment_text(city) + "): " + ", ".join(gap_names) + "."
            )

    elif city["price_base_year"] == 2022:
        if city["adjustment"] == "none":
            st.warning(
                f"Prices for **{city['city']}** are from 2022 (Kaggle). They could not be brought to today "
                "because the IMF and exchange-rate APIs could not be reached, so the costs are probably too low."
            )
        else:
            st.info(
                f"Prices for **{city['city']}** come from the Kaggle 'Global Cost of Living' dataset "
                "(December 2022, in US dollars). They were " + adjustment_text(city) + "."
            )
        if "Gaps filled from HSG experience reports" in str(city["source"]):
            st.caption("Prices that were missing in the Kaggle dataset were filled with values from HSG experience reports.")

    # Prices that the team looked up on websites in December 2026
    researched_names = []
    for column in researched_columns(city):
        researched_names.append(PRICE_LABELS[column])
    if str(city["source"]).startswith("Web research"):
        st.info(
            f"Prices for **{city['city']}** were researched by our team in December 2026 on websites "
            "(university housing and cost pages, transport operators, rental portals, Wise cost of living). "
            "They come from different sources and are rough estimates."
        )
    elif len(researched_names) > 0:
        st.caption("These prices were missing and were researched by our team on websites in December 2026: "
                   + ", ".join(researched_names) + ".")


# App setup: check database, load data, train the model:

st.set_page_config(page_title="Exchange Cost Planner", layout="wide")

if not db.database_exists():
    st.error(
        "The database file `database/exchange_costs.db` was not found. "
        "Please run `python create_database.py` in the project folder first."
    )
    st.stop()

city_names = db.load_city_names()
city_names_with_prices = db.load_city_names_with_prices()
all_cities = db.load_all_cities()
all_universities = db.load_universities()

# Text for the university dropdown, for example "Keio University (Tokyo, Japan)".
# For every label we also remember the city and the study level
# ("Bachelor", "Master", "Both" or empty if unknown).
university_labels = []
city_of_label = {}
university_of_label = {}
level_of_label = {}
for index, row in all_universities.iterrows():
    label = f"{row['university']} ({row['city']}, {row['country']})"
    university_labels.append(label)
    city_of_label[label] = row["city"]
    university_of_label[label] = row["university"]
    level_of_label[label] = row["study_level"]
university_labels.sort()

# Train our own ML model on the reported costs every time the app runs.
# This takes well under a second.
training_data = db.load_training_data()
trained = train_models(training_data)  # None if there is not enough data

number_of_cities_without_prices = len(all_cities) - len(city_names_with_prices)

# Number of HSG experience reports (2024/2025 and 2025/2026) we read to find the monthly costs
NUMBER_OF_REPORTS_READ = 1304
# All reported monthly costs, the model can only use those from cities with complete prices
reported_costs_total = db.count_reported_costs()
# Universities and cities behind the training data of the model
training_universities = training_data["university"].nunique()
training_cities = training_data["city"].nunique()

# Where the prices of the cities come from, for the About page
number_of_report_cities = 0        # prices from HSG experience reports
number_of_kaggle_cities = 0        # prices from the Kaggle dataset (2022)
number_of_researched_cities = 0    # all prices researched by the team on websites
number_of_cities_with_researched_gaps = 0
for index, row in all_cities.iterrows():
    if number_of_reports(row) > 0:
        number_of_report_cities = number_of_report_cities + 1
    elif row["price_base_year"] == 2022:
        number_of_kaggle_cities = number_of_kaggle_cities + 1
    elif str(row["source"]).startswith("Web research"):
        number_of_researched_cities = number_of_researched_cities + 1
    if len(researched_columns(row)) > 0 and not str(row["source"]).startswith("Web research"):
        number_of_cities_with_researched_gaps = number_of_cities_with_researched_gaps + 1

# Sidebar navigation:

st.sidebar.title("Exchange Cost Planner")
page = st.sidebar.radio(
    "Go to",
    ["Home", "Cost calculator", "City comparison", "Weather", "About"],
)

if number_of_cities_without_prices > 0:
    st.sidebar.warning(f"**Data status:** {number_of_cities_without_prices} of {len(all_cities)} cities "
                       "have no complete prices.")


# PAGE 1: Home:

if page == "Home":
    st.title("How much money do I really need for my exchange semester?")

    st.subheader("Where you can go")
    # Declaration of AI Assistance: pd.merge and groupby are part of our course. The named
    # aggregation with universities=("university", "count") and the Plotly map with custom_data and
    # the HTML hover template were generated with Claude, see the note at the top.
    # Add the coordinates of the city to every university
    uni_map = all_universities.merge(all_cities[["city", "latitude", "longitude"]], on="city")

    # One row per city with the number of partner universities
    per_city = uni_map.groupby(["city", "country", "latitude", "longitude"], as_index=False).agg(
        universities=("university", "count")
    )

    # Text for the hover box: all partner universities of the city, one per line
    university_lists = []
    for city_name in per_city["city"]:
        names = sorted(uni_map[uni_map["city"] == city_name]["university"])
        text = ""
        for name in names:
            text = text + "<br>• " + name
        university_lists.append(text)
    per_city["university_list"] = university_lists

    fig_world = px.scatter_map(
        per_city,
        lat="latitude",
        lon="longitude",
        size="universities",
        size_max=25,
        hover_name="city",
        custom_data=["country", "universities", "university_list"],
        color_discrete_sequence=["#176B53"],
        zoom=0.6,
        height=450,
        map_style="carto-positron",
    )
    fig_world.update_traces(
        hovertemplate=(
            "<b>%{hovertext}</b><br>"
            "%{customdata[0]}<br><br>"
            "<b>Partner universities (%{customdata[1]}):</b>"
            "%{customdata[2]}"
            "<extra></extra>"
        )
    )
    fig_world.update_layout(
        hoverlabel={"bgcolor": "white", "font_size": 12, "font_color": "#20362B", "align": "left"},
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
    )
    st.plotly_chart(fig_world, width="stretch")

    st.subheader("Partner universities in the database")
    st.caption("Source: public HSG exchange portal (programme 'Exchange partner university'). "
               "The last columns show how many experience reports the portal lists and from which year the newest is.")
    st.dataframe(all_universities, hide_index=True)


# PAGE 2: Cost calculator:

elif page == "Cost calculator":
    st.title("Cost calculator")

    # Layout agreed in the team: inputs left, results right, breakdown below
    left, right = st.columns([1, 2])

    with left:
        st.subheader("Your plan")
        # The filter is only needed while some cities have no complete prices
        only_with_prices = False
        if number_of_cities_without_prices > 0:
            only_with_prices = st.checkbox("Only universities in cities with prices", value=True)
        study_level = st.radio("Study level", ["All", "Bachelor", "Master"], horizontal=True)
        if only_with_prices:
            shown_labels = [label for label in university_labels if city_of_label[label] in city_names_with_prices]
        else:
            shown_labels = university_labels
        if study_level != "All":
            filtered_labels = []
            for label in shown_labels:
                if level_of_label[label] == study_level or level_of_label[label] == "Both":
                    filtered_labels.append(label)
            shown_labels = filtered_labels

        if len(shown_labels) == 0:
            st.warning("No partner university matches these filters.")
            st.stop()
        university_label = st.selectbox(f"Partner university ({len(shown_labels)})", shown_labels)
        city_name = city_of_label[university_label]
        start_date = st.date_input("Start of stay", value=DEFAULT_START, format=DATE_FORMAT)
        end_date = st.date_input("End of stay", value=DEFAULT_END, format=DATE_FORMAT)
        housing_type = st.selectbox("Housing", HOUSING_TYPES)
        lifestyle = st.radio("Lifestyle", LIFESTYLE_NAMES, index=1, horizontal=True)
        trips_per_month = st.slider("Weekend trips per month", 0, 4, 1)
        budget_type = st.radio("My budget is ...", ["for the whole stay", "per month"], horizontal=True)
        budget = st.number_input(f"My budget in CHF ({budget_type}, optional)",
                                 min_value=0, max_value=100000, value=0, step=100)

    city = load_city_current(city_name)
    months = months_between(start_date, end_date)
    # A monthly budget is converted to a budget for the whole stay,
    # because the calculation compares the budget with the total costs.
    if budget_type == "per month":
        total_budget = budget * months
    else:
        total_budget = budget

    with right:
        if months == 0:
            st.error("The end date must be after the start date.")
            st.stop()

        if city_name not in city_names_with_prices:
            st.error(
                f"We do not have **all prices for {city_name}** yet, so a cost estimate is not possible. "
                "You can still look at the weather for this city."
            )
            # Show at least the prices we already know from experience reports
            reports = number_of_reports(city)
            if reports > 0:
                st.subheader(f"What {reports} HSG experience report(s) say about {city_name}")
                known_prices = []
                for column in PRICE_COLUMNS:
                    if pd.notna(city[column]):
                        known_prices.append({"price": PRICE_LABELS[column], "chf": round(city[column])})
                st.dataframe(pd.DataFrame(known_prices), hide_index=True)
            st.stop()

        show_price_source(city)

        # Rule-based estimate (calculation.py)
        result = estimate_exchange_costs(
            city, housing_type, lifestyle, months,
            trips_per_month=trips_per_month, budget=total_budget,
        )

        if len(result["missing_values"]) > 0:
            st.warning("Missing data for this city: " + ", ".join(result["missing_values"])
                       + ". The estimate is too low.")

        st.subheader(f"Estimate for {months} months in {city_name}")
        st.caption("Partner universities in this city: " + "; ".join(db.load_universities_in_city(city_name)))

        col1, col2 = st.columns(2, gap="medium")
        with col1:
            with st.container(border=True):
                st.metric("Monthly estimate", f"CHF {result['monthly_total']:,}")
        with col2:
            with st.container(border=True):
                st.metric("Total for your stay", f"CHF {result['total']:,}")

        st.write(
            f"Realistic range: **CHF {result['total_min']:,} to {result['total_max']:,}** "
            f"(monthly costs plus or minus {UNCERTAINTY:.0%}, because this is an estimate)."
        )

        # Local currency (currency.py, Frankfurter API)
        rates, rate_source = get_rate_cached(city["currency"])
        if rates is None:
            st.info("The exchange rate is not available right now, so amounts are shown in CHF only.")
        elif city["currency"] != "CHF":
            rate = rates[city["currency"]]
            st.write(
                f"In local currency: about **{convert_from_chf(result['total'], rate):,} {city['currency']}** "
                f"in total, **{convert_from_chf(result['monthly_total'], rate):,} {city['currency']}** per month "
                f"(1 CHF = {rate} {city['currency']}, {rate_source})."
            )

        # Budget check (compared with the total for the whole stay)
        check = result["budget_check"]
        if check is not None:
            st.caption(f"Your budget: CHF {total_budget / months:,.0f} per month = "
                       f"CHF {total_budget:,.0f} for the whole stay ({months} months).")
            if check["status"] == "enough":
                st.success(f"Your budget is enough: about CHF {check['difference']:,} are left over for the whole stay.")
            elif check["status"] == "tight":
                st.warning("Your budget is tight: it lies inside the uncertainty range of the estimate.")
            else:
                st.error(f"Your budget is about CHF {-check['difference']:,} too low for the whole stay. "
                         f"It covers roughly {check['months_covered']} months.")

        # What former HSG students of this university reported as their monthly costs
        university_name = university_of_label[university_label]
        reported_costs = db.load_reported_costs_of_university(university_name)
        if len(reported_costs) > 0:
            st.subheader("What HSG students at this university reported")
            col1, col2 = st.columns(2)
            col1.metric("Reports with monthly costs", len(reported_costs))
            col2.metric("Average reported cost", f"CHF {reported_costs['monthly_cost_chf'].mean():,.0f} / month")
            st.caption(
                f"From the HSG experience reports 2024/2025 and 2025/2026. Reported costs range from "
                f"CHF {reported_costs['monthly_cost_chf'].min():,.0f} to CHF {reported_costs['monthly_cost_chf'].max():,.0f} "
                "per month. Many are budgets the students recommend, not exact records of spending."
            )

        # Machine-learning estimate (ml_model.py)
        st.subheader("Second opinion: our machine-learning model")
        if trained is None:
            st.info("There is not enough training data yet to train the model.")
        else:
            # The model learned from the prices as they are stored in the database without the inflation
            # adjustment, so it also gets these prices for the prediction.
            ml_monthly = predict_monthly_cost(trained, db.load_city(city_name), housing_type, lifestyle,
                                              trips_per_month)
            col1, col2 = st.columns(2)
            col1.metric("Calculator (prices x quantities)", f"CHF {result['monthly_total']:,} / month")
            col2.metric("Model (learned from reported costs)", f"CHF {ml_monthly:,} / month")
            st.caption(
                f"The model ({trained['model_name']}) was trained on {trained['number_of_rows']} monthly costs from "
                f"HSG experience reports of {training_universities} partner universities and is off by about "
                f"CHF {trained['mae']:,.0f} per month on average. See 'About'."
            )

    # Cost breakdown below the two columns: pie chart, bar chart, budget timeline and table
    st.subheader("Cost breakdown")

    table = result["table"]
    chart_table = table[table["chf_total"] > 0]

    chart_left, chart_right = st.columns(2, gap="medium")

    # Pie chart
    with chart_left:
        with st.container(border=True):
            st.markdown("#### Cost distribution")
            st.caption("See which categories make up most of your budget.")
            pie_colors = []
            for category in chart_table["category"]:
                pie_colors.append(CATEGORY_COLORS[category])
            fig, ax = plt.subplots(figsize=(5, 5))
            ax.pie(chart_table["chf_total"], labels=chart_table["category"], colors=pie_colors,
                   autopct="%1.0f%%")
            ax.set_title(f"Total: CHF {result['total']:,}")
            st.pyplot(fig)

    # Bar chart
    with chart_right:
        with st.container(border=True):
            st.markdown("#### Costs by category")
            st.caption("See how much each category costs over your stay.")
            sorted_table = chart_table.sort_values("chf_total")
            bar_colors = []
            for category in sorted_table["category"]:
                bar_colors.append(CATEGORY_COLORS[category])
            fig, ax = plt.subplots(figsize=(5, 5))
            ax.barh(sorted_table["category"], sorted_table["chf_total"], color=bar_colors)
            ax.set_xlabel("CHF for the whole stay")
            st.pyplot(fig)

    st.subheader("How your money develops over the stay")
    st.caption("Purpose: see when you would run out of budget.")
    # Declaration of AI Assistance: the month steps of the budget timeline with math.ceil were
    # generated with Claude.
    # Months 0, 1, 2, ... and the exact end of the stay (e.g. 4.4)
    month_steps = list(range(0, math.ceil(months))) + [months]
    spent = []
    for month in month_steps:
        spent.append(result["monthly_total"] * month)
    fig, ax = plt.subplots(figsize=(10, 3.5))
    ax.plot(month_steps, spent, color="#00802F", marker="o", label="Spent so far")
    if total_budget > 0:
        ax.plot([0, months], [total_budget, total_budget], color="#D62828", linestyle="--",
                label=f"Your budget: CHF {total_budget:,.0f}")
    ax.set_xlabel("Month of stay")
    ax.set_ylabel("Spent so far (CHF)")
    ax.legend()
    st.pyplot(fig)

    st.dataframe(table, hide_index=True)

    with st.expander("How is this calculated?"):
        habits = LIFESTYLES[lifestyle]
        st.markdown(
            f"""
            - **Rent:** price for "{housing_type}" in {city_name}.
            - **Groceries:** normal monthly shopping x {habits['groceries_factor']} (lifestyle "{lifestyle}").
            - **Restaurants / going out:** {habits['restaurant_meals_per_week']} restaurant meals per week and
              {habits['evenings_out_per_month']} evenings out per month x the local price.
            - **Public transport:** monthly pass.
            - **Leisure / travel:** {trips_per_month} weekend trips per month x CHF {COST_PER_TRIP}.
            - **Range:** monthly costs plus or minus {UNCERTAINTY:.0%}.
            - Price source for this city: {city['source']} (as of {city['as_of_date']}).
            """
        )


# PAGE 3: City comparison:

elif page == "City comparison":
    st.title("City comparison")
    st.write("Compare two or three cities with the same personal plan.")

    st.caption(f"Only the {len(city_names_with_prices)} cities with prices can be compared.")
    chosen_cities = st.multiselect("Cities (maximum 3)", city_names_with_prices,
                                   default=city_names_with_prices[:2], max_selections=3)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        housing_type = st.selectbox("Housing", HOUSING_TYPES)
    with col2:
        lifestyle = st.selectbox("Lifestyle", LIFESTYLE_NAMES, index=1)
    with col3:
        months = st.slider("Length of stay (months)", 1, 12, 5)
    with col4:
        trips_per_month = st.slider("Weekend trips per month", 0, 4, 1)

    if len(chosen_cities) < 2:
        st.info("Please choose at least two cities.")
        st.stop()

    # Average monthly cost per city that HSG students reported in their experience reports
    reported_per_city = db.average_reported_cost_per_city()

    # Calculate the estimate for every chosen city
    summary_rows = []
    category_tables = []
    for name in chosen_cities:
        city = load_city_current(name)
        result = estimate_exchange_costs(city, housing_type, lifestyle, months, trips_per_month=trips_per_month)

        summary = {
            "city": name,
            "per_month_chf": result["monthly_total"],
            "total_chf": result["total"],
            "hsg_reports": number_of_reports(city),
        }
        reported_row = reported_per_city[reported_per_city["city"] == name]
        if len(reported_row) > 0:
            summary["reported_per_month_chf"] = reported_row["average_monthly_cost_chf"].iloc[0]
            summary["universities_with_reported_costs"] = reported_row["number_of_universities"].iloc[0]
        else:
            summary["reported_per_month_chf"] = None
            summary["universities_with_reported_costs"] = 0
        # Same as in the cost calculator: the model learned from the prices without the inflation
        # adjustment, so it also gets these prices for the prediction
        if trained is not None:
            summary["ml_model_per_month_chf"] = predict_monthly_cost(trained, db.load_city(name), housing_type,
                                                                     lifestyle, trips_per_month)
        summary_rows.append(summary)

        # Copy the cost table of this city and add the city name, so that the tables
        # of all cities can be stacked into one table later
        city_table = result["table"].copy()
        city_table["city"] = name
        category_tables.append(city_table)

    summary_table = pd.DataFrame(summary_rows).sort_values("total_chf")
    all_categories = pd.concat(category_tables)  # stack the tables of all cities

    # The table is sorted by total_chf, so the first row is the cheapest city
    # and the last row (iloc[-1]) is the most expensive one
    cheapest = summary_table.iloc[0]
    most_expensive = summary_table.iloc[-1]
    st.success(
        f"**{cheapest['city']}** is the cheapest of your cities: CHF {cheapest['total_chf']:,} in total, "
        f"CHF {most_expensive['total_chf'] - cheapest['total_chf']:,} less than {most_expensive['city']}."
    )

    st.subheader("Total cost of the stay")
    with st.container(border=True):
        st.markdown("#### Total cost comparison")
        st.caption("Compare your estimated total costs across cities.")
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.bar(summary_table["city"], summary_table["total_chf"], color=CITY_COLORS[:len(summary_table)])
        ax.set_ylabel("Total (CHF)")
        ax.set_ylim(0, summary_table["total_chf"].max() * 1.15)  # room for the text above the bars
        # Write the total above every bar
        for i in range(len(summary_table)):
            total = summary_table["total_chf"].iloc[i]
            ax.text(i, total, f"CHF {total:,}", ha="center", va="bottom")
        st.pyplot(fig)

    st.subheader("Costs per category")
    with st.container(border=True):
        st.markdown("#### Cost structure by city")
        st.caption("See where the differences between cities come from.")
        # Stacked bars, every category starts where the previous one ended
        # Declaration of AI Assistance: stacking the bars with the parameter left was suggested by Claude.
        compared_cities = list(summary_table["city"])
        already_drawn = [0] * len(compared_cities)
        fig, ax = plt.subplots(figsize=(10, 1.5 + 0.8 * len(compared_cities)))
        for category in CATEGORY_COLORS:
            values = []
            for name in compared_cities:
                rows = all_categories[(all_categories["city"] == name) & (all_categories["category"] == category)]
                values.append(rows["chf_total"].sum())
            ax.barh(compared_cities, values, left=already_drawn, color=CATEGORY_COLORS[category], label=category)
            for i in range(len(compared_cities)):
                already_drawn[i] = already_drawn[i] + values[i]
        ax.set_xlabel("CHF for the whole stay")
        ax.legend(loc="lower right")
        st.pyplot(fig)

    st.dataframe(summary_table, hide_index=True)
    st.caption("reported_per_month_chf: average monthly cost that HSG students reported in their experience "
               "reports for this city; universities_with_reported_costs: from how many partner universities "
               "these reports are.")


# PAGE 4: Weather:

elif page == "Weather":
    st.title("Weather")

    col1, col2, col3 = st.columns(3)
    with col1:
        city_name = st.selectbox("City", city_names)
    with col2:
        start_date = st.date_input("Start of stay", value=DEFAULT_START, format=DATE_FORMAT)
    with col3:
        end_date = st.date_input("End of stay", value=DEFAULT_END, format=DATE_FORMAT)
    # Stop the page if the dates make no sense
    if end_date <= start_date:
        st.error("The end date must be after the start date.")
        st.stop()

    # For the weather we only need the coordinates of the city, so the prices
    # do not have to be brought to today
    city = db.load_city(city_name)
    st.caption("Partner universities in this city: " + "; ".join(db.load_universities_in_city(city_name)))

    # Climate (Open-Meteo API)
    st.header("Typical weather during your stay")
    with st.spinner("Loading weather data from Open-Meteo ..."):
        climate = get_climate_cached(city)

    if climate is None:
        st.warning("The weather service could not be reached. Please try again later.")
    else:
        # Keep only the months of the stay, in the order of the stay (e.g. Sep, Oct, Nov, Dec, Jan)
        # Declaration of AI Assistance: filtering and sorting the climate data in the order of the stay
        # was generated with Claude.
        stay_months = months_of_stay(start_date, end_date)
        stay_climate = climate[climate["month"].isin(stay_months)].copy()
        stay_climate["order"] = [stay_months.index(month) for month in stay_climate["month"]]
        stay_climate = stay_climate.sort_values("order")

        st.caption(
            "These are climate averages of the last three years, not a forecast, because "
            "nobody can forecast the weather several months ahead."
        )
        col1, col2 = st.columns(2)
        col1.metric("Average temperature", f"{stay_climate['temperature_c'].mean():.1f} °C")
        col2.metric("Rain per month", f"{stay_climate['rain_mm'].mean():.0f} mm")

        with st.container(border=True):
            st.markdown("#### Temperature & rainfall")
            st.caption("Explore the typical weather during your stay.")

            # Two charts next to each other, rain as bars and temperature as a line
            fig, (ax_rain, ax_temperature) = plt.subplots(1, 2, figsize=(10, 3.5))
            ax_rain.bar(stay_climate["month_name"], stay_climate["rain_mm"], color="#83B7C3")
            ax_rain.set_title("Rain (mm per month)")
            ax_temperature.plot(stay_climate["month_name"], stay_climate["temperature_c"], color="#176B53",
                                marker="o")
            ax_temperature.set_title("Mean temperature (°C)")
            st.pyplot(fig)


# PAGE 5: About:

elif page == "About":
    st.title("About")

    st.subheader("About the app")
    st.markdown(
        """
        **Who is it for?** Students (first of all at HSG) who choose between several partner universities
        or plan the budget for a destination that is already fixed.

        **What the app does**
        1. **Cost calculator:** choose a partner university, your dates, housing and lifestyle and get the
           costs per month and for the whole stay, by category, in CHF and in the local currency.
        2. **City comparison:** put two or three cities side by side.
        3. **Weather:** the typical weather during your months abroad.
        4. **About:** what the app does, where the data comes from and how our machine-learning model works.
        """
    )

    st.subheader("About the data")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(
            f"""
            **SQLite database** (`database/exchange_costs.db`)
            - **Universities**: {len(all_universities)} HSG partner universities and their city
            - **Cities**: {len(all_cities)} cities; {len(city_names_with_prices)} of them have prices
              (rent, groceries, restaurants, transport)
            - **Experiences**: {len(training_data)} reported monthly costs from {training_universities}
              partner universities in {training_cities} cities, taken from
              {NUMBER_OF_REPORTS_READ:,} HSG experience reports: the training data of our model
            """
        )
    with col2:
        st.markdown(
            """
            **Online APIs** (free, no API key)
            - **Frankfurter:** current exchange rates and the rates of December 2022 (European Central Bank)
            - **Open-Meteo:** weather of the last three years for the climate chart
            - **IMF DataMapper:** inflation of each country since 2022, used to bring the Kaggle prices to today
            """
        )

    if number_of_cities_without_prices > 0:
        missing_text = f"{number_of_cities_without_prices} of {len(all_cities)} cities have **no complete prices yet**. "
    else:
        missing_text = f"All {len(all_cities)} cities have complete prices. "
    st.warning(
        "**Data honesty.** The list of partner universities is real (HSG exchange portal). " + missing_text
        + f"The single prices (rent, groceries, restaurants, transport) of {number_of_report_cities} cities come from "
        f"HSG experience reports, {number_of_kaggle_cities} cities use the Kaggle dataset (2022, brought to "
        f"today with inflation and exchange rates) and {number_of_researched_cities} cities were researched by our team on websites in "
        f"December 2026. In {number_of_cities_with_researched_gaps} more cities, single missing prices were researched "
        "in the same way. Some report prices are based on only one or two reports. "
        f"For the machine-learning model we read all {NUMBER_OF_REPORTS_READ:,} HSG experience reports of 2024/2025 "
        f"and 2025/2026; {reported_costs_total['number_of_reports']} of them, from "
        f"{reported_costs_total['number_of_universities']} partner universities, state a total monthly cost. "
        f"The model uses the {len(training_data)} of them from {training_universities} universities that are in "
        f"one of the {training_cities} cities with complete prices. Many of these are budgets the authors "
        "recommend, not exact records of spending. All results are estimates, not guarantees."
    )
    # Without a trained model, the rest of the page (model, MAE, charts) cannot be shown
    if trained is None:
        st.info("There is not enough training data yet to train the model.")
        st.stop()
    st.subheader("About the model")
    st.markdown(
        f"""
        - **What it predicts:** the total living cost of one exchange student per month, in CHF.
        - **Input:** the monthly estimate of our calculator for the same city and plan. The model learns
          how far the real reports are away from it: predicted cost = intercept + slope x calculator estimate.
          We also tested models with more inputs (all city prices, housing type, lifestyle); with only about
          120 reports, one input was more accurate.
        - **Two models compared:** a linear regression and a random forest (100 decision trees), both with the
          same input. The random forest is only used if its error is at least 10 % smaller, because the linear
          regression is easier to explain. **Chosen: {trained['model_name']}.**
        - **Training data:** {trained['number_of_rows']} monthly costs reported by former exchange students
          at {training_universities} partner universities (taken from {NUMBER_OF_REPORTS_READ:,}
          HSG experience reports), loaded from our database.
        - **Testing:** {trained['number_of_splits']} times, 80 % of the reports are used for training and 20 % are
          kept aside for testing, each time with a different random split. The errors are averaged. After the
          test, the final model is trained on all reports.
        """
    )

    st.subheader("How good is it?")
    col1, col2, col3 = st.columns(3)
    col1.metric("MAE linear regression", f"CHF {trained['mae_linear']:,.0f}")
    col2.metric("MAE random forest", f"CHF {trained['mae_forest']:,.0f}")
    col3.metric("MAE guessing the average", f"CHF {trained['mae_average_guess']:,.0f}")
    st.write(
        "**MAE** means *mean absolute error*: for every test student we take the difference between the "
        "predicted and the real monthly cost, ignore the sign, and average these differences. "
        f"An MAE of CHF {trained['mae']:,.0f} means the chosen model is off by about that much per month on average "
        f"(average of {trained['number_of_splits']} test sets). For comparison: if we simply guessed the average "
        f"reported cost (CHF {trained['average_cost']:,.0f} per month) for every test student, we would be off "
        f"by about CHF {trained['mae_average_guess']:,.0f}."
    )
    if trained["mae"] >= trained["mae_average_guess"]:
        st.warning("The model is not better than simply guessing the average. With so few and so rough "
                   "reports, the model is only a second opinion; the calculator with real prices is the main "
                   "estimate.")

    chart_left, chart_right = st.columns(2, gap="medium")

    with chart_left:
        with st.container(border=True):
            st.markdown("#### Predicted vs. actual costs")
            st.caption("One of the test sets. Points closer to the diagonal indicate better predictions.")
            test_results = trained["test_results"]
            fig, ax = plt.subplots(figsize=(5, 5))
            ax.scatter(test_results["actual_cost"], test_results["predicted_cost"], color="#176B53")
            # Diagonal line: on this line the prediction is exactly right
            highest = test_results["actual_cost"].max()
            ax.plot([0, highest], [0, highest], color="#8FA99B", linestyle="--")
            ax.set_xlabel("Reported cost (CHF)")
            ax.set_ylabel("Predicted cost (CHF)")
            st.pyplot(fig)

    with chart_right:
        with st.container(border=True):
            st.markdown("#### Reported costs by city")
            st.caption("Average monthly costs based on training data.")
            reported = db.average_reported_cost_per_city().sort_values("average_monthly_cost_chf")
            fig, ax = plt.subplots(figsize=(5, 0.25 * len(reported) + 1))
            ax.barh(reported["city"], reported["average_monthly_cost_chf"], color="#4F9679")
            ax.set_xlabel("Average reported cost (CHF per month)")
            st.pyplot(fig)

    # The learned formula only exists for the linear regression
    if trained["model_name"] == "Linear regression":
        st.subheader("What the model learned")
        # Declaration of AI Assistance: reading the learned intercept and slope of the linear regression
        # with model.intercept_ and model.coef_ was generated with Claude.
        intercept = trained["model"].intercept_
        slope = trained["model"].coef_[0]
        st.write(
            f"Predicted cost = CHF {intercept:,.0f} + {slope:.2f} x calculator estimate. "
            f"For a calculator estimate of CHF 1,000 the model predicts CHF {intercept + slope * 1000:,.0f}, "
            f"for CHF 2,000 it predicts CHF {intercept + slope * 2000:,.0f}."
        )

    st.subheader("Limitations")
    st.markdown(
        """
        - The model can only be as good as its data. About 120 reports are still few, and many of them state a
          budget or a range, not exact spending.
        - The reports do not say how frugal or comfortable the authors lived, so all of them count as
          "moderate". The lifestyle changes the calculator estimate, but the model could not check
          with real data whether this effect is right.
        - Prices that our team researched on websites come from different sources (university pages,
          transport operators, rental portals, Wise cost of living) and are rough estimates.
        - It knows nothing about things that are not in the data, e.g. the exact neighbourhood,
          exchange-rate changes or personal habits.
        - Kaggle prices from 2022 are updated with the inflation of the country and the change of the exchange
          rate. For currencies that the Frankfurter API does not offer (e.g. ARS, CLP, COP, TWD), only the US
          inflation is used, so changes of these currencies against the dollar are missing.
        - The IMF values for 2026 are partly forecasts.
        - Some prices from experience reports are based on only one or two reports.
        """
    )
