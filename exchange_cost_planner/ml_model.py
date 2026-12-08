"""
We train our model that predicts the monthly cost (CHF) of an exchange
student. The training data are the reported monthly costs of former
exchange students (table experiences), combined with the price data of
their city.

Our calculator (calculation.py) already turns the prices of a city into a
monthly estimate. The model uses this estimate as its only input and learns
how far the real reports are away from it. With only about 120 reports one
input worked better than many, and the result is easy to explain.
As a comparison we also train a random forest with the same input.

Functions:
- create_features():        the calculator estimate for every row
- train_models():           test both models on 10 different splits, then train the chosen one on all rows
- predict_monthly_cost():   use the chosen model for the user's plan
"""

import pandas as pd
# Declaration of AI Assistance: the random forest (RandomForestRegressor) and the mean absolute
# error (mean_absolute_error) are not part of our course. In the course, regression is done with
# statsmodels; LinearRegression from scikit-learn is used here with fit / predict like the KNN
# classifier from the course. These parts were written with Claude.
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

from calculation import calculate_monthly_costs

# With fewer rows than this we do not train a model (the result would be meaningless)
MINIMUM_TRAINING_ROWS = 30

# The model is tested on 10 different random splits (80 % training, 20 % test), like in a
# cross validation. One split alone depends too much on which students end up in the test set.
NUMBER_OF_SPLITS = 10


def create_features(data):
    """Return a table with one column, the estimate of our calculator for every row.

    `data` needs the columns housing_type, lifestyle, trips_per_month and the
    price columns of the city. Works for the whole training table and for a
    single row (the user's plan).
    """
    estimates = []
    for index, row in data.iterrows():
        monthly_costs = calculate_monthly_costs(row, row["housing_type"], row["lifestyle"],
                                                row["trips_per_month"])
        estimates.append(sum(monthly_costs.values()))
    return pd.DataFrame({"calculator_estimate": estimates}, index=data.index)


def train_models(training_data):
    """Compare two models on several splits, then train the chosen one on all rows.

    Returns a dictionary, or None if there is not enough training data.
    Keys of the result: model, model_name, feature_columns, mae (of the chosen model),
    mae_linear, mae_forest, mae_average_guess, average_cost, test_results,
    number_of_rows, number_of_splits
    """
    if len(training_data) < MINIMUM_TRAINING_ROWS:
        return None

    X = create_features(training_data)
    y = training_data["monthly_cost_chf"]

    # Test both models on 10 different splits. The models never see the test rows of a split,
    # so the error shows how well they work for new students.
    linear_errors = []
    forest_errors = []
    average_guess_errors = []
    for split in range(NUMBER_OF_SPLITS):
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=split)

        # Model 1 is a linear regression, one straight line through the data
        linear_model = LinearRegression()
        linear_model.fit(X_train, y_train)
        linear_predictions = linear_model.predict(X_test)
        linear_errors.append(mean_absolute_error(y_test, linear_predictions))
        
        # Declaration of AI Assistance: random forest (RandomForestRegressor) was written with Claude.
        # Model 2 is the random forest as a comparison, 100 decision trees and their answers are averaged
        forest_model = RandomForestRegressor(n_estimators=100, random_state=42)
        forest_model.fit(X_train, y_train)
        forest_predictions = forest_model.predict(X_test)
        forest_errors.append(mean_absolute_error(y_test, forest_predictions))

        # As a comparison we also simply guess the average cost of the training rows for every test student
        average_guess_errors.append((y_test - y_train.mean()).abs().mean())

        # Keep the test results of the first split for the chart in the app
        if split == 0:
            first_split = {"y_test": y_test, "linear": linear_predictions, "forest": forest_predictions}

    mae_linear = sum(linear_errors) / NUMBER_OF_SPLITS
    mae_forest = sum(forest_errors) / NUMBER_OF_SPLITS

   # Model choice: we prefer the linear regression, because with only one input and
   # about 120 rows a straight line is stable and easy to explain, while a random forest
   # can easily overfit. The random forest is only chosen if its average error (MAE over
   # the 10 splits) is at least 10 % smaller. The 10 % threshold was suggested by Claude.
    if mae_forest < 0.9 * mae_linear:
        final_model = RandomForestRegressor(n_estimators=100, random_state=42)
        model_name = "Random forest"
        chosen_mae = mae_forest
        chosen_predictions = first_split["forest"]
    else:
        final_model = LinearRegression()
        model_name = "Linear regression"
        chosen_mae = mae_linear
        chosen_predictions = first_split["linear"]

    # The final model is trained on all rows, because more data gives a better model
    final_model.fit(X, y)
    test_results = pd.DataFrame({"actual_cost": first_split["y_test"], "predicted_cost": chosen_predictions})

    return {
        "model": final_model,
        "model_name": model_name,
        "feature_columns": list(X.columns),
        "mae": chosen_mae,
        "mae_linear": mae_linear,
        "mae_forest": mae_forest,
        "mae_average_guess": sum(average_guess_errors) / NUMBER_OF_SPLITS,
        "average_cost": y.mean(),
        "test_results": test_results,
        "number_of_rows": len(training_data),
        "number_of_splits": NUMBER_OF_SPLITS,
    }


def predict_monthly_cost(trained, city, housing_type, lifestyle, trips_per_month):
    """Predict the monthly cost in CHF for ONE plan.

    trained - the dictionary returned by train_models()
    city    - one row of the cities table (pandas Series or dict)
    """
    # Build a table with one row that looks like the training data
    plan = dict(city)
    plan["housing_type"] = housing_type
    plan["lifestyle"] = lifestyle
    plan["trips_per_month"] = trips_per_month
    plan_table = pd.DataFrame([plan])

    features = create_features(plan_table)
    prediction = trained["model"].predict(features)[0]
    return max(0, round(prediction))
