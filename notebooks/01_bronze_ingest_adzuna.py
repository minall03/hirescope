# Databricks notebook source
# MAGIC %md
# MAGIC # HireScope | 01 Bronze ingestion (Adzuna India)
# MAGIC
# MAGIC Pulls India job postings from the Adzuna API and stores the **raw** responses
# MAGIC in a Delta table (`bronze_adzuna_raw`). Nothing is cleaned here. That happens in the silver layer.
# MAGIC
# MAGIC **Budget:** the free Adzuna plan allows 25 test calls, so the defaults below use 21.
# MAGIC **Keys:** type them into the widgets at the top of the notebook. Never paste keys into code.

# COMMAND ----------

dbutils.widgets.text("adzuna_app_id", "", "Adzuna App ID")
dbutils.widgets.text("adzuna_app_key", "", "Adzuna App Key")
dbutils.widgets.text("max_days_old", "30", "Max posting age (days)")
dbutils.widgets.text("pages_per_query", "3", "Pages per query")

# COMMAND ----------

import json
import time
from datetime import datetime, timezone

import requests

APP_ID = dbutils.widgets.get("adzuna_app_id").strip()
APP_KEY = dbutils.widgets.get("adzuna_app_key").strip()
MAX_DAYS_OLD = int(dbutils.widgets.get("max_days_old"))
PAGES_PER_QUERY = int(dbutils.widgets.get("pages_per_query"))

assert APP_ID and APP_KEY, "Fill in the Adzuna App ID and App Key widgets at the top, then re-run."

COUNTRY = "in"          # Adzuna country code for India
RESULTS_PER_PAGE = 50   # API maximum
QUERIES = [
    "data analyst",
    "business analyst",
    "data scientist",
    "data engineer",
    "machine learning engineer",
    "AI engineer",
    "analytics engineer",
]
print(f"{len(QUERIES)} queries x {PAGES_PER_QUERY} pages = {len(QUERIES) * PAGES_PER_QUERY} API calls")

# COMMAND ----------

def fetch_page(query: str, page: int) -> dict:
    url = f"https://api.adzuna.com/v1/api/jobs/{COUNTRY}/search/{page}"
    params = {
        "app_id": APP_ID,
        "app_key": APP_KEY,
        "results_per_page": RESULTS_PER_PAGE,
        "what": query,
        "max_days_old": MAX_DAYS_OLD,
        "sort_by": "date",
        "content-type": "application/json",
    }
    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()


ingest_ts = datetime.now(timezone.utc).isoformat()
rows = []
calls = 0
for q in QUERIES:
    for page in range(1, PAGES_PER_QUERY + 1):
        data = fetch_page(q, page)
        calls += 1
        results = data.get("results", [])
        for job in results:
            rows.append(
                {
                    "ingest_ts": ingest_ts,
                    "search_query": q,
                    "page": page,
                    "adzuna_id": str(job.get("id")),
                    "raw_json": json.dumps(job),
                }
            )
        print(f"{q!r} page {page}: {len(results)} postings")
        if len(results) < RESULTS_PER_PAGE:
            break  # no more pages for this query
        time.sleep(1)  # be polite to the API

print(f"Made {calls} API calls, collected {len(rows)} raw postings.")

# COMMAND ----------

spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.hirescope")

df = spark.createDataFrame(rows)
(
    df.write.format("delta")
    .mode("append")
    .saveAsTable("workspace.hirescope.bronze_adzuna_raw")
)
print("Saved to workspace.hirescope.bronze_adzuna_raw")

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT search_query, COUNT(*) AS postings, COUNT(DISTINCT adzuna_id) AS distinct_postings
# MAGIC FROM workspace.hirescope.bronze_adzuna_raw
# MAGIC GROUP BY search_query
# MAGIC ORDER BY postings DESC
