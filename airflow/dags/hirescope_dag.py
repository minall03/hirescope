"""HireScope daily refresh: export gold tables -> load to Snowflake -> dbt run -> dbt test.

Credentials come from Airflow Connections / environment variables, never from this file.
"""
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

GOLD_TABLES = ["gold_skill_demand", "gold_salary_by_role", "gold_top_companies"]


def export_gold_tables(**_):
    """Read the gold tables from Databricks and write CSVs to a stage folder."""
    import os

    import pandas as pd
    from databricks import sql

    out = "/tmp/hirescope_stage"
    os.makedirs(out, exist_ok=True)
    with sql.connect(
        server_hostname=os.environ["DATABRICKS_HOST"],
        http_path=os.environ["DATABRICKS_HTTP_PATH"],
        access_token=os.environ["DATABRICKS_TOKEN"],
    ) as conn:
        for table in GOLD_TABLES:
            df = pd.read_sql(f"SELECT * FROM workspace.hirescope.{table}", conn)
            df.to_csv(f"{out}/{table}.csv", index=False)


def load_to_snowflake(**_):
    """PUT the CSVs to a Snowflake stage and COPY INTO the RAW schema."""
    import os

    import snowflake.connector

    conn = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        warehouse="COMPUTE_WH",
        database="HIRESCOPE",
        schema="RAW",
    )
    cur = conn.cursor()
    cur.execute("CREATE STAGE IF NOT EXISTS hirescope_stage")
    cur.execute("CREATE FILE FORMAT IF NOT EXISTS hirescope_csv TYPE=CSV PARSE_HEADER=TRUE")
    for table in GOLD_TABLES:
        cur.execute(f"PUT file:///tmp/hirescope_stage/{table}.csv @hirescope_stage OVERWRITE=TRUE")
        cur.execute(f"CREATE OR REPLACE TABLE {table} USING TEMPLATE (SELECT ARRAY_AGG(OBJECT_CONSTRUCT(*)) FROM TABLE(INFER_SCHEMA(LOCATION=>'@hirescope_stage/{table}.csv', FILE_FORMAT=>'hirescope_csv')))")
        cur.execute(f"COPY INTO {table} FROM @hirescope_stage/{table}.csv FILE_FORMAT=(FORMAT_NAME='hirescope_csv') MATCH_BY_COLUMN_NAME=CASE_INSENSITIVE")
    conn.close()


with DAG(
    dag_id="hirescope_refresh",
    start_date=datetime(2026, 12, 1),
    schedule="@daily",
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["hirescope"],
) as dag:
    export = PythonOperator(task_id="export_gold_from_databricks", python_callable=export_gold_tables)
    load = PythonOperator(task_id="load_to_snowflake", python_callable=load_to_snowflake)
    dbt_run = BashOperator(task_id="dbt_run", bash_command="cd /opt/airflow/dbt && dbt run")
    dbt_test = BashOperator(task_id="dbt_test", bash_command="cd /opt/airflow/dbt && dbt test")

    export >> load >> dbt_run >> dbt_test
