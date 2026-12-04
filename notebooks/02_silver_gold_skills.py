# Databricks notebook source
# MAGIC %md
# MAGIC # HireScope | 02 Silver + Gold (clean postings, extract skills)
# MAGIC
# MAGIC **Silver:** parse the raw JSON, dedupe (by posting id, then by company + description so repeated templates count once), normalise fields, tag a role family.
# MAGIC **Gold:** skill demand per role family and salary stats, ready for a dashboard.
# MAGIC No API calls here, so you can re-run it as often as you like.

# COMMAND ----------

from pyspark.sql import functions as F, Window

raw = spark.table("workspace.hirescope.bronze_adzuna_raw")
print("raw rows:", raw.count())

# COMMAND ----------

# SILVER: parse JSON fields
p = lambda path: F.get_json_object("raw_json", path)

parsed = raw.select(
    "adzuna_id",
    "search_query",
    "ingest_ts",
    p("$.title").alias("title"),
    p("$.company.display_name").alias("company"),
    p("$.location.display_name").alias("location"),
    p("$.category.label").alias("category"),
    p("$.contract_type").alias("contract_type"),
    p("$.salary_min").cast("double").alias("salary_min"),
    p("$.salary_max").cast("double").alias("salary_max"),
    p("$.salary_is_predicted").alias("salary_is_predicted"),
    F.to_timestamp(p("$.created")).alias("posted_at"),
    p("$.description").alias("description"),
    p("$.redirect_url").alias("url"),
)

# one row per posting; keep the most recent ingest if a posting appears twice
w = Window.partitionBy("adzuna_id").orderBy(F.col("ingest_ts").desc())
dedup = parsed.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn")

# Employers often post the same role in many cities with one identical description.
# Count each distinct (company, description) once, so one template cannot inflate skill demand.
w2 = Window.partitionBy("company", "description").orderBy(F.col("posted_at").desc())
dedup = dedup.withColumn("rn2", F.row_number().over(w2)).filter("rn2 = 1").drop("rn2")

t = F.lower(F.col("title"))
silver = (
    dedup
    .withColumn(
        "role_family",
        F.when(t.rlike("machine learning|ml engineer|ai engineer|genai|generative|llm|nlp|deep learning|computer vision"), "AI/ML")
         .when(t.rlike("data scientist|data science"), "Data Science")
         .when(t.rlike("data engineer|etl|big data|pipeline|analytics engineer"), "Data Engineering")
         .when(t.rlike("analyst|analytics|bi developer|business intelligence"), "Analyst")
         .otherwise("Other"),
    )
    .withColumn("salary_mid", (F.col("salary_min") + F.col("salary_max")) / 2)
    .withColumn("has_real_salary", F.col("salary_is_predicted") == "0")
    .withColumn("desc_lower", F.lower(F.col("description")))
)

silver.drop("desc_lower").write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("workspace.hirescope.silver_jobs")
print("silver rows:", silver.count())
display(silver.groupBy("role_family").count().orderBy(F.desc("count")))

# COMMAND ----------

# GOLD: skill extraction (keyword dictionary, word-boundary match)
SKILLS = {
    "Python": r"\bpython\b", "SQL": r"\bsql\b", "R": r"\br programming\b|\br language\b|\brstudio\b",
    "Excel": r"\bexcel\b", "Power BI": r"power ?bi", "Tableau": r"\btableau\b",
    "Spark": r"\bspark\b|pyspark", "Databricks": r"databricks", "Snowflake": r"snowflake",
    "dbt": r"\bdbt\b", "Airflow": r"airflow", "Kafka": r"\bkafka\b",
    "AWS": r"\baws\b|amazon web services", "Azure": r"\bazure\b", "GCP": r"\bgcp\b|google cloud",
    "Docker": r"\bdocker\b", "Kubernetes": r"kubernetes|\bk8s\b", "Git": r"\bgit\b",
    "CI/CD": r"ci/cd|\bci cd\b", "Machine Learning": r"machine learning",
    "Deep Learning": r"deep learning", "NLP": r"\bnlp\b|natural language",
    "LLM": r"\bllms?\b|large language model", "GenAI": r"gen ?ai|generative ai",
    "RAG": r"\brag\b|retrieval.augmented", "TensorFlow": r"tensorflow", "PyTorch": r"pytorch",
    "scikit-learn": r"scikit|sklearn", "Statistics": r"statistic", "A/B Testing": r"a/b test|ab test",
    "Forecasting": r"forecast|time series", "ETL": r"\betl\b|\belt\b", "Data Modeling": r"data model",
    "Data Warehouse": r"data warehouse|data warehousing", "Looker": r"looker", "Hadoop": r"hadoop",
    "MongoDB": r"mongo", "NoSQL": r"nosql", "REST APIs": r"rest api|restful",
}

d = silver.filter(F.col("description").isNotNull())
skill_cols = [F.col("desc_lower").rlike(rx).alias(name) for name, rx in SKILLS.items()]
flags = d.select("adzuna_id", "role_family", *skill_cols)

rows = []
for name in SKILLS:
    rows.append(
        flags.groupBy("role_family")
        .agg(F.sum(F.col(f"`{name}`").cast("int")).alias("postings_mentioning"), F.count("*").alias("total_postings"))
        .withColumn("skill", F.lit(name))
    )
gold_skills = rows[0]
for r in rows[1:]:
    gold_skills = gold_skills.unionByName(r)
gold_skills = gold_skills.withColumn("pct_of_postings", F.round(100 * F.col("postings_mentioning") / F.col("total_postings"), 1))

gold_skills.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("workspace.hirescope.gold_skill_demand")

display(
    gold_skills.filter("role_family != 'Other'")
    .orderBy("role_family", F.desc("postings_mentioning"))
)

# COMMAND ----------

# GOLD: salary + hiring companies (real salaries only; Adzuna predicts many)
gold_salary = (
    silver.filter("has_real_salary AND salary_mid IS NOT NULL")
    .groupBy("role_family")
    .agg(F.count("*").alias("postings_with_salary"),
         F.round(F.percentile_approx("salary_mid", 0.5), 0).alias("median_salary_inr"),
         F.round(F.percentile_approx("salary_mid", 0.9), 0).alias("p90_salary_inr"))
)
gold_salary.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("workspace.hirescope.gold_salary_by_role")
display(gold_salary)

gold_cos = silver.groupBy("company", "role_family").count()
gold_cos.write.format("delta").mode("overwrite").option("overwriteSchema", "true") \
    .saveAsTable("workspace.hirescope.gold_top_companies")

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Top 10 skills for Data Engineering roles
# MAGIC SELECT skill, postings_mentioning, pct_of_postings
# MAGIC FROM workspace.hirescope.gold_skill_demand
# MAGIC WHERE role_family = 'Data Engineering'
# MAGIC ORDER BY postings_mentioning DESC
# MAGIC LIMIT 10
