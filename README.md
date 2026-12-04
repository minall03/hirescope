# HireScope

What skills do India's data, analytics and AI employers actually ask for? HireScope pulls live job postings, cleans them in a lakehouse, and shows skill demand, salary and hiring companies by role.

**Live dashboard:** https://hirescope-aedtvhvbnpvu6hbppuknch.streamlit.app

## Pipeline

```
Adzuna API  ->  Bronze (raw JSON, Delta)  ->  Silver (cleaned, role-tagged)  ->  Gold (skill demand, salary, companies)  ->  Streamlit dashboard
                         Databricks + PySpark                                                      |
                                                                                   Snowflake + dbt marts, orchestrated by Airflow
```

| Layer | What it does | Code |
|---|---|---|
| Bronze | Calls the Adzuna India API (7 searches x 3 pages) and stores the raw responses unchanged | `notebooks/01_bronze_ingest_adzuna.py` |
| Silver | Parses JSON, dedupes by posting id, tags a role family (Data Engineering, AI/ML, Data Science, Analyst) | `notebooks/02_silver_gold_skills.py` |
| Gold | Skill demand per role (38 skills), median/p90 salary, top hiring companies | `notebooks/02_silver_gold_skills.py` |
| Dashboard | Streamlit app reading the gold tables | `dashboard/` |
| Warehouse layer | dbt models on Snowflake that rebuild the gold marts with tests | `dbt/` |
| Orchestration | Airflow DAG: export gold, load to Snowflake, `dbt run`, `dbt test` | `airflow/dags/hirescope_dag.py` |
| CI | GitHub Actions checks that every Python file compiles and the dbt project parses | `.github/workflows/ci.yml` |

## What the data says (1,050 postings, Dec 2026)

- **Data Engineering (75 postings):** Python and AWS appear in 26.7%, Spark 25.3%, SQL 24%, Airflow and Snowflake 22.7%, Kafka 21.3%.
- **AI/ML (73):** GenAI 27.4%, Machine Learning 23.3%, LLM 17.8%, Deep Learning 12.3%.
- **Data Science (36):** Machine Learning and Statistics both 22.2%.
- **Analyst (170):** Statistics 4.7% and Forecasting 2.9% lead; most analyst postings are short on listed tools.

## Limits worth knowing

- Adzuna returns only a short description snippet per posting, so skill percentages are **minimum counts**.
- Only 2 to 20 postings per role list a real salary, so salary figures are **directional only**.
- The Snowflake, dbt and Airflow code is written and parse-checked in CI, but it has not been run against a live Snowflake account or Airflow server yet.

## Run it

1. Create a free Adzuna developer account and a Databricks Free Edition workspace.
2. Import the two notebooks. Type your Adzuna App ID and Key into the notebook's Parameters panel (never into code). Run notebook 01, then 02.
3. Dashboard locally: `pip install -r dashboard/requirements.txt && streamlit run dashboard/app.py`

## Stack

Python, PySpark, Databricks, Delta Lake, SQL, Snowflake, dbt, Airflow, GitHub Actions, Streamlit.
