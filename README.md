# HireScope

What skills do India's data, analytics and AI employers actually ask for? HireScope pulls live job postings, cleans them in a lakehouse, and shows skill demand, salary and hiring companies by role.

**Live dashboard:** https://hirescope-aedtvhvbnpvu6hbppuknch.streamlit.app  
**Case study page:** https://minall03.github.io/hirescope/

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
| Dashboard | Streamlit app: skill heatmap, skill pairs, cities, companies, salary, skill-gap checker | `dashboard/` |
| Warehouse layer | dbt models on Snowflake that rebuild the gold marts with tests | `dbt/` |
| Orchestration | Airflow DAG: export gold, load to Snowflake, `dbt run`, `dbt test` | `airflow/dags/hirescope_dag.py` |
| CI | GitHub Actions checks that every Python file compiles and the dbt project parses | `.github/workflows/ci.yml` |

## What the data says (660 unique postings, Dec 2026)

1,050 raw rows reduce to **660 unique postings**: the same job shows up under several searches, and employers repeat one description across cities. 291 postings fall in the four role families.

- **AI/ML (65 postings):** GenAI 31%, Machine Learning 26%, LLM 20%, Deep Learning 14%, RAG 8%.
- **Data Science (28):** Machine Learning and Statistics both 21%, GenAI 11%.
- **Data Engineering (50):** Python and AWS 10%, Spark and ETL 8%, SQL and Data Modeling 6%.
- **Analyst (148):** skills are rarely named in the snippet; Statistics, Machine Learning, GenAI and Forecasting top out at 3%.
- **Skills cluster:** Deep Learning, GenAI, LLM and Machine Learning co-occur most; Python pairs with Spark and SQL.
- **Location:** Bangalore leads every role family, then Hyderabad and Chennai.

### A data-quality catch worth knowing

Before de-duplicating by company and description, one employer's 16 identical Data Engineering postings made Snowflake, Airflow and Kafka look like they appeared in over 20% of Data Engineering roles. After the fix they appear in 1 to 2 postings out of 50. The pipeline now counts each distinct (company, description) once.

## Limits worth knowing

- Adzuna returns only a short description snippet per posting, so skill percentages are **minimum counts**.
- Sample sizes are small, especially Data Science (28) and Data Engineering (50).
- Only 2 to 10 postings per role list a real salary, so salary figures are **directional only**.
- The Snowflake, dbt and Airflow code is written and parse-checked in CI, but it has not been run against a live Snowflake account or Airflow server yet.

## Run it

1. Create a free Adzuna developer account and a Databricks Free Edition workspace.
2. Import the two notebooks. Type your Adzuna App ID and Key into the notebook's Parameters panel (never into code). Run notebook 01, then 02.
3. Dashboard locally: `pip install -r dashboard/requirements.txt && streamlit run dashboard/app.py`

## Stack

Python, PySpark, Databricks, Delta Lake, SQL, Snowflake, dbt, Airflow, GitHub Actions, Streamlit.
