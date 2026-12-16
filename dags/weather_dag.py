from datetime import datetime, timedelta

from airflow.sdk import dag, task


@dag(
    dag_id="weather_pipeline",
    schedule="@hourly",
    start_date=datetime(2025, 1, 1),
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["weather"],
)
def weather_pipeline():
    @task
    def run_pipeline():
        import run_once  # your script from src/
        run_once.main()

    run_pipeline()


weather_pipeline()