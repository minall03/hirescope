from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

st.set_page_config(page_title="HireScope | India data & AI job market", layout="wide")

DATA = Path(__file__).parent / "data"
skills = pd.read_csv(DATA / "skill_demand.csv")
salary = pd.read_csv(DATA / "salary_by_role.csv")
cos = pd.read_csv(DATA / "top_companies.csv")

FAMILIES = ["Data Engineering", "AI/ML", "Data Science", "Analyst"]
COLOR = "#2f6f8f"

st.title("HireScope")
st.caption("What India's data, analytics and AI employers ask for, from 1,050 live postings (Adzuna API, Dec 2026).")

postings = (skills.drop_duplicates("role_family").set_index("role_family")["total_postings"])
c = st.columns(4)
for col, fam in zip(c, FAMILIES):
    col.metric(fam, int(postings.get(fam, 0)), "postings")

st.header("Top skills by role")
fam = st.radio("Role family", FAMILIES, horizontal=True)
d = skills[skills.role_family == fam].sort_values("pct_of_postings", ascending=False).head(10)
fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(d.skill[::-1], d.pct_of_postings[::-1], color=COLOR)
ax.set_xlabel("% of postings mentioning the skill")
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
st.pyplot(fig)
st.caption("Adzuna returns only a short description snippet per posting, so these are minimum counts.")

left, right = st.columns(2)
with left:
    st.header("Median salary by role")
    s = salary[salary.role_family.isin(FAMILIES)].copy()
    s["median_lpa"] = s.median_salary_inr / 100000
    fig, ax = plt.subplots(figsize=(5, 3.2))
    ax.bar(s.role_family, s.median_lpa, color=COLOR)
    ax.set_ylabel("Median salary (LPA)")
    plt.xticks(rotation=20, ha="right")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    st.pyplot(fig)
    st.caption("Only postings with a listed salary are used, so samples are small: "
               + ", ".join(f"{r.role_family} n={r.postings_with_salary}" for r in s.itertuples()) + ".")
with right:
    st.header("Companies hiring the most")
    top = cos.head(10)
    fig, ax = plt.subplots(figsize=(5, 3.2))
    ax.barh(top.company[::-1], top.postings[::-1], color=COLOR)
    ax.set_xlabel("Postings")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    st.pyplot(fig)

st.divider()
st.markdown("Pipeline: Adzuna API → Databricks bronze (raw JSON) → silver (cleaned, role-tagged) → gold (skill demand, salary, companies). "
            "Code: github.com/minall03/hirescope")
