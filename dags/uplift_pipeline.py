"""Weekly pipeline: verify raw data is present, clean it, derive experiments,
run dbt, then refresh the dashboard's sample parquet.

Honestly overkill for a project this size - a single script could do all of
this locally in a few minutes. The point of wiring it into Airflow is to show
the pipeline productionized the way a real data team would actually run it on
a schedule, with per-task retries and a UI showing exactly what failed.

Imports from ingest/ are deliberately done inside each task function rather
than at module level, so DAG parsing (which Airflow does constantly, outside
of any task run) never depends on the ingest package being importable.
"""

from datetime import datetime
from pathlib import Path

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

DBT_PROJECT_DIR = "/opt/airflow/transform/uplift_dbt"


def _check_raw_data() -> None:
    from ingest.paths import EVENTS_NOV, EVENTS_OCT, MARKETING_AB

    required = [EVENTS_OCT, EVENTS_NOV, MARKETING_AB]
    missing = [p for p in required if not p.exists()]
    if missing:
        instructions_path = Path(__file__).resolve().parent.parent / "ingest" / "download_instructions.md"
        print(instructions_path.read_text())
        raise FileNotFoundError(f"missing raw files: {[str(p) for p in missing]} - see instructions printed above")


def _clean_events() -> None:
    from ingest.clean_events import main

    main()


def _derive_experiments() -> None:
    from ingest.derive_experiments import main

    main()


def _load_duckdb() -> None:
    from ingest.load_duckdb import main

    main()


def _generate_sample() -> None:
    from ingest.generate_sample import main

    main()


with DAG(
    dag_id="uplift_pipeline",
    description="raw csv -> clean parquet -> experiment assignments -> duckdb -> dbt -> dashboard sample",
    schedule="@weekly",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["uplift"],
) as dag:

    check_raw_data = PythonOperator(task_id="check_raw_data", python_callable=_check_raw_data)
    clean_events = PythonOperator(task_id="clean_events", python_callable=_clean_events)
    derive_experiments = PythonOperator(task_id="derive_experiments", python_callable=_derive_experiments)
    load_duckdb = PythonOperator(task_id="load_duckdb", python_callable=_load_duckdb)

    run_dbt = BashOperator(
        task_id="run_dbt",
        bash_command=f"cd {DBT_PROJECT_DIR} && dbt run --profiles-dir . && dbt test --profiles-dir .",
    )

    generate_sample = PythonOperator(task_id="generate_sample", python_callable=_generate_sample)

    check_raw_data >> clean_events >> derive_experiments >> load_duckdb >> run_dbt >> generate_sample
