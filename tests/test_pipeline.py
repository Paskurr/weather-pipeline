import pandas as pd

from run_once import clean
from train import FEATURES, build_features


def make_payload(times, temps, humidity, precip):
    return {
        "hourly": {
            "time": times,
            "temperature_2m": temps,
            "relative_humidity_2m": humidity,
            "wind_speed_10m": [5] * len(times),
            "precipitation": precip,
        }
    }


def test_clean_removes_duplicates_and_impossible_temperatures():
    payload = make_payload(
        times=["2025-01-01T00:00", "2025-01-01T00:00", "2025-01-01T01:00"],
        temps=[10.0, 10.0, 999.0],   # the last one is impossible
        humidity=[50, 50, 50],
        precip=[0, 0, 0],
    )
    df = clean("TestCity", payload)
    assert len(df) == 99              # duplicate and impossible rows are gone


def test_clean_fixes_out_of_range_values():
    payload = make_payload(
        times=["2025-01-01T00:00", "2025-01-01T01:00"],
        temps=[10.0, 11.0],
        humidity=[120, 50],          # humidity cannot be above 100
        precip=[-1, 0],              # rain cannot be negative
    )
    df = clean("TestCity", payload)
    assert list(df["humidity_pct"]) == [100, 50]
    assert list(df["precip_mm"]) == [0, 0]


def test_clean_removes_future_rows():
    payload = make_payload(
        times=["2025-01-01T00:00", "2099-01-01T00:00"],   # 2099 is the future
        temps=[10.0, 12.0],
        humidity=[50, 50],
        precip=[0, 0],
    )
    df = clean("TestCity", payload)
    assert len(df) == 1


def test_build_features_creates_target_and_columns():
    df = pd.DataFrame({
        "city": "TestCity",
        "ts": pd.date_range("2025-01-01", periods=10, freq="h", tz="UTC"),
        "temperature_c": [float(i) for i in range(10)],
        "humidity_pct": [50.0] * 10,
        "wind_kmh": [5.0] * 10,
    })
    result = build_features(df)
    assert "target" in result.columns
    for column in FEATURES:
        assert column in result.columns
    assert len(result) == 6   # 10 rows, minus 3 without a past value, minus 1 without a next value