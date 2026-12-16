import os

import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sqlalchemy import create_engine

DB_URL = os.environ.get(
    "WAREHOUSE_URL",
    "postgresql+psycopg2://warehouse:warehouse@localhost:5433/weather",
)
MLFLOW_URL = os.environ.get("MLFLOW_TRACKING_URI", "http://localhost:5001")

# The columns the model uses to make its guess
FEATURES = ["temperature_c", "humidity_pct", "wind_kmh", "temp_3h_ago", "hour"]


def build_features(df):
    df = df.sort_values(["city", "ts"]).copy()
    by_city = df.groupby("city")["temperature_c"]
    df["temp_3h_ago"] = by_city.shift(3)       # temperature 3 hours earlier
    df["hour"] = df["ts"].dt.hour              # hour of the day
    df["target"] = by_city.shift(-1)           # what we want to predict: next hour
    return df.dropna(subset=FEATURES + ["target"])


def main(n_estimators=200, max_depth=8):
    # 1. Read the clean data from PostgreSQL
    engine = create_engine(DB_URL)
    df = pd.read_sql("SELECT * FROM weather_hourly", engine)
    df = build_features(df).sort_values("ts")
    print(f"Using {len(df)} rows of data")

    # 2. Split by time: train on the older 80%, test on the newest 20%
    split = int(len(df) * 0.8)
    train, test = df.iloc[:split], df.iloc[split:]

    # 3. Connect to MLflow
    mlflow.set_tracking_uri(MLFLOW_URL)
    mlflow.set_experiment("weather-temp-forecast")

    # 4. Train, measure, and record everything
    with mlflow.start_run():
        model = RandomForestRegressor(
            n_estimators=n_estimators, max_depth=max_depth, random_state=42
        )
        model.fit(train[FEATURES], train["target"])
        predictions = model.predict(test[FEATURES])

        mae = mean_absolute_error(test["target"], predictions)
        # Baseline: "next hour will be the same as this hour"
        baseline_mae = mean_absolute_error(test["target"], test["temperature_c"])

        mlflow.log_params({
            "n_estimators": n_estimators,
            "max_depth": max_depth,
            "train_rows": len(train),
            "test_rows": len(test),
        })
        mlflow.log_metric("mae", mae)
        mlflow.log_metric("baseline_mae", baseline_mae)
        mlflow.sklearn.log_model(
            model,
            name="model",
            skops_trusted_types=["sklearn.tree._tree.Tree"],
        )

        print(f"Model error (MAE):    {mae:.3f} degrees C")
        print(f"Baseline error (MAE): {baseline_mae:.3f} degrees C")
        if mae < baseline_mae:
            print("The model beats the baseline.")
        else:
            print("The model does not beat the baseline yet. This is normal with little data.")


if __name__ == "__main__":
    main()