# Weather Data Pipeline

An automated data pipeline that:
- pulls hourly weather data from the Open-Meteo API
- cleans it with pandas and stores it in PostgreSQL
- runs on a schedule with Apache Airflow
- visualizes it in Metabase
- trains a forecasting model tracked in MLflow
- is tested automatically with GitHub Actions

## Run it

```bash
docker compose up -d --build
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/run_once.py
```

Then open:
- Airflow: http://localhost:8080
- Metabase: http://localhost:3000
- MLflow: http://localhost:5001
