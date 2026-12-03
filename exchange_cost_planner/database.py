"""
database.py: all SQL queries of the app.

The other modules never use SQLite directly. They call these functions and get pandas objects back.

Tables (created by create_database.py):
- cities         one row per city, cost data in CHF
- universities   HSG partner universities and their city
- experiences    monthly costs of former exchange students (ML training data)
"""

import os
import sqlite3

import pandas as pd

from calculation import PRICE_COLUMNS

# Declaration of AI Assistance: building file paths with the os module is not part of our course
# and was written with Claude.
# Build the path relative to THIS file, so it works from any folder
PROJECT_FOLDER = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(PROJECT_FOLDER, "database", "exchange_costs.db")


# Basic helpers
def database_exists():
    return os.path.exists(DATABASE_PATH)


# Declaration of AI Assistance: in our course SQL is run with pd.read_sql on an existing connection.
# Opening the connection with sqlite3.connect and passing values as parameters ("?") instead of
# writing them into the SQL text was written with Claude.
def run_query(sql, parameters=()):
    """Run a SELECT statement and return the result as a DataFrame."""
    connection = sqlite3.connect(DATABASE_PATH)
    result = pd.read_sql_query(sql, connection, params=parameters)
    connection.close()
    return result


# Cities
def load_city_names():
    """Alphabetical list of all city names (for the dropdowns)."""
    cities = run_query("SELECT city FROM cities ORDER BY city")
    return list(cities["city"])


def load_city_names_with_prices():
    """Only the cities for which we already have a complete set of monthly prices.

    Many partner-university cities are in the database without prices.
    They can be used for the weather page, but not for a cost comparison.
    """
    cities = run_query("""
        SELECT city FROM cities
        WHERE rent_shared_room IS NOT NULL AND rent_dorm IS NOT NULL AND rent_apartment IS NOT NULL
          AND groceries_month IS NOT NULL AND restaurant_meal IS NOT NULL
          AND evening_out IS NOT NULL AND transport_pass IS NOT NULL
        ORDER BY city
    """)
    return list(cities["city"])


def load_city(city_name):
    """All data of ONE city as a pandas Series, or None if the city is unknown.

    The city name comes from the user, so we pass it as a parameter (?)
    instead of pasting it into the SQL text. This prevents SQL injection.
    """
    result = run_query("SELECT * FROM cities WHERE city = ?", (city_name,))
    if result.empty:
        return None
    return result.iloc[0]


def load_all_cities():
    return run_query("SELECT * FROM cities ORDER BY city")


# Partner universities
def load_universities():
    """All HSG partner universities with their city, sorted by country and city.

    JOIN: the currency is stored in the table cities, so we combine the
    two tables on the city name.
    """
    return run_query("""
        SELECT universities.university, universities.city, universities.country,
               cities.currency, universities.reports_in_portal, universities.last_report_year,
               universities.study_level
        FROM universities
        JOIN cities ON universities.city = cities.city
        ORDER BY universities.country, universities.city, universities.university
    """)


def load_universities_in_city(city_name):
    """Names of the partner universities in ONE city (WHERE with a parameter)."""
    result = run_query(
        "SELECT university FROM universities WHERE city = ? ORDER BY university", (city_name,)
    )
    return list(result["university"])


def count_universities_per_country():
    """GROUP BY: how many partner universities each country has."""
    return run_query("""
        SELECT country, COUNT(*) AS number_of_universities
        FROM universities
        GROUP BY country
        ORDER BY number_of_universities DESC, country
    """)


# Training data for the ML model
def load_training_data():
    """All reported monthly costs together with the price data of their city.

    JOIN: each experience row only stores the city name. The prices of that
    city (rent, groceries, ...) are in the table cities, so we combine the
    two tables on the city name.
    """
    training_data = run_query("""
        SELECT experiences.university, experiences.city, experiences.housing_type, experiences.lifestyle,
               experiences.trips_per_month, experiences.monthly_cost_chf,
               cities.rent_shared_room, cities.rent_dorm, cities.rent_apartment,
               cities.groceries_month, cities.restaurant_meal, cities.evening_out,
               cities.transport_pass
        FROM experiences
        JOIN cities ON experiences.city = cities.city
    """)

    # Data cleaning: a report from a city without prices cannot be used for
    # training, because the model needs the prices as inputs
    training_data = training_data.dropna(subset=PRICE_COLUMNS).reset_index(drop=True)
    return training_data


# Declaration of AI Assistance: COUNT(DISTINCT university) (counts every university only once)
# was suggested by Claude.
def count_reported_costs():
    """How many reported monthly costs there are and from how many universities (all cities)."""
    result = run_query("""
        SELECT COUNT(*) AS number_of_reports,
               COUNT(DISTINCT university) AS number_of_universities
        FROM experiences
    """)
    return result.iloc[0]


def average_reported_cost_per_city():
    """GROUP BY: average monthly cost that students reported, per city."""
    return run_query("""
        SELECT city,
               COUNT(*) AS number_of_reports,
               COUNT(DISTINCT university) AS number_of_universities,
               ROUND(AVG(monthly_cost_chf), 0) AS average_monthly_cost_chf
        FROM experiences
        GROUP BY city
        ORDER BY average_monthly_cost_chf DESC
    """)


def load_reported_costs_of_university(university):
    """All monthly costs that HSG students of one partner university reported."""
    return run_query(
        """
        SELECT housing_type, trips_per_month, monthly_cost_chf
        FROM experiences
        WHERE university = ?
        ORDER BY monthly_cost_chf
        """,
        (university,),
    )
