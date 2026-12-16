import os

import pandas as pd
import requests
from sqlalchemy import create_engine, text

# Where the database lives (port 5433 is the one we opened on your Mac)DB_URL = "postgresql+psycopg2://warehouse:warehouse@localhost:5433/weather"
DB_URL = os.environ.get(
    "WAREHOUSE_URL",
    "postgresql+psycopg2://warehouse:warehouse@localhost:5433/weather",
)
# City name -> (latitude, longitude)
CITIES = {
    "London": (51.51, -0.13),
    "Nairobi": (-1.29, 36.82),
    "Tokyo": (35.68, 139.69),
}


# ---------- STEP 1: EXTRACT (download from the API) ----------
def extract(city, lat, lon):
    response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation",
            "past_days": 7,
            "forecast_days": 1,
            "timezone": "UTC",
        },
        timeout=30,
    )
    response.raise_for_status()  # stop with an error if the download failed
    print(f"Downloaded data for {city}")
    return response.json()


# ---------- STEP 2: CLEAN ----------
def clean(city, payload):
    hourly = payload["hourly"]
    df = pd.DataFrame({
        "city": city,
        "ts": pd.to_datetime(hourly["time"], utc=True),
        "temperature_c": hourly["temperature_2m"],
        "humidity_pct": hourly["relative_humidity_2m"],
        "wind_kmh": hourly["wind_speed_10m"],
        "precip_mm": hourly["precipitation"],
    })
    df = df.dropna(subset=["ts"])                       # remove rows with no time
    df = df.drop_duplicates(["city", "ts"])             # remove duplicate hours
    df = df[df["ts"] <= pd.Timestamp.now(tz="UTC")]     # remove future (forecast) rows
    df = df[df["temperature_c"].between(-60, 60) | df["temperature_c"].isna()]  # impossible temps
    df["humidity_pct"] = df["humidity_pct"].clip(0, 100)
    df["precip_mm"] = df["precip_mm"].clip(lower=0)
    df = df.astype(object).where(df.notna(), None)      # empty values become NULL in the database
    return df


# ---------- STEP 3: LOAD (save into PostgreSQL) ----------
def load(df, engine):
    sql = text("""
        INSERT INTO weather_hourly
            (city, ts, temperature_c, humidity_pct, wind_kmh, precip_mm)
        VALUES
            (:city, :ts, :temperature_c, :humidity_pct, :wind_kmh, :precip_mm)
        ON CONFLICT (city, ts) DO UPDATE SET
            temperature_c = EXCLUDED.temperature_c,
            humidity_pct  = EXCLUDED.humidity_pct,
            wind_kmh      = EXCLUDED.wind_kmh,
            precip_mm     = EXCLUDED.precip_mm
    """)
    rows = df.to_dict("records")
    with engine.begin() as conn:
        conn.execute(sql, rows)
    return len(rows)


# ---------- RUN ALL THREE STEPS ----------
def main():
    engine = create_engine(DB_URL)
    total = 0
    for city, (lat, lon) in CITIES.items():
        payload = extract(city, lat, lon)
        df = clean(city, payload)
        total += load(df, engine)
    print(f"Done. Processed {total} rows.")


if __name__ == "__main__":
    main()