CREATE TABLE IF NOT EXISTS raw_weather_api (
    id         SERIAL PRIMARY KEY,
    city       TEXT NOT NULL,
    fetched_at TIMESTAMPTZ DEFAULT now(),
    payload    JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS weather_hourly (
    city          TEXT NOT NULL,
    ts            TIMESTAMPTZ NOT NULL,
    temperature_c DOUBLE PRECISION,
    humidity_pct  DOUBLE PRECISION,
    wind_kmh      DOUBLE PRECISION,
    precip_mm     DOUBLE PRECISION,
    PRIMARY KEY (city, ts)
);