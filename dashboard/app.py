from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="HireScope | India data & AI job market", layout="wide")

DATA = Path(__file__).parent / "data"
skills = pd.read_csv(DATA / "skill_demand.csv")
salary = pd.read_csv(DATA / "salary_by_role.csv")
cos = pd.read_csv(DATA / "top_companies.csv")
pairs = pd.read_csv(DATA / "skill_pairs.csv")
cities = pd.read_csv(DATA / "cities.csv")

FAMILIES = ["Data Engineering", "AI/ML", "Data Science", "Analyst"]
INK, MUTED, ACCENT, LIGHT = "#1f2933", "#6b7785", "#1f6f8b", "#d9e6ec"
plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
    "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
})

totals = skills.drop_duplicates("role_family").set_index("role_family")["total_postings"].to_dict()
n_roles = sum(totals.get(f, 0) for f in FAMILIES)

# ---------- header ----------
st.title("HireScope")
st.markdown("**What do India's data, analytics and AI employers ask for?** "
            "A pipeline over live Adzuna job postings, cleaned and de-duplicated in a Databricks lakehouse.")

c = st.columns(5)
c[0].metric("Unique postings", 660)
for col, f in zip(c[1:], FAMILIES):
    col.metric(f, totals.get(f, 0))

top_overall = skills[skills.role_family.isin(FAMILIES)].groupby("skill").postings_mentioning.sum().sort_values(ascending=False)
ai = skills[(skills.role_family == "AI/ML")].sort_values("pct_of_postings", ascending=False).iloc[0]
st.info(
    f"**Headline:** in AI/ML postings, **{ai.skill}** is named in {ai.pct_of_postings:.0f}% and Machine Learning in "
    f"{skills[(skills.role_family=='AI/ML')&(skills.skill=='Machine Learning')].pct_of_postings.iloc[0]:.0f}%. "
    f"Across all four role families the most-named skills are {', '.join(top_overall.index[:4])}."
)

# ---------- heatmap ----------
st.header("Which skills each role asks for")
top_skills = list(top_overall.index[:14])
M = np.zeros((len(FAMILIES), len(top_skills)))
for i, f in enumerate(FAMILIES):
    for j, s in enumerate(top_skills):
        v = skills[(skills.role_family == f) & (skills.skill == s)].pct_of_postings
        M[i, j] = v.iloc[0] if len(v) else 0
fig, ax = plt.subplots(figsize=(11, 3.4))
im = ax.imshow(M, cmap="Blues", aspect="auto", vmin=0)
ax.set_xticks(range(len(top_skills)), top_skills, rotation=35, ha="right")
ax.set_yticks(range(len(FAMILIES)), [f"{f} (n={totals.get(f,0)})" for f in FAMILIES])
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        if M[i, j] > 0:
            ax.text(j, i, f"{M[i,j]:.0f}", ha="center", va="center",
                    color="white" if M[i, j] > M.max() * 0.55 else INK, fontsize=8)
for s in ax.spines.values():
    s.set_visible(False)
ax.set_title("% of postings naming the skill", loc="left", color=MUTED, fontsize=10)
st.pyplot(fig)

# ---------- small multiples ----------
st.header("Top skills by role")
fig, axes = plt.subplots(2, 2, figsize=(11, 6))
for ax, f in zip(axes.ravel(), FAMILIES):
    d = skills[skills.role_family == f].sort_values("pct_of_postings", ascending=False).head(6)
    ax.barh(d.skill[::-1], d.pct_of_postings[::-1], color=ACCENT)
    ax.set_title(f"{f}  (n={totals.get(f,0)})", loc="left", fontsize=11, color=INK)
    ax.set_xlim(0, max(35, d.pct_of_postings.max() * 1.15))
    for y, v in enumerate(d.pct_of_postings[::-1]):
        ax.text(v + 0.5, y, f"{v:.0f}%", va="center", fontsize=8, color=MUTED)
plt.tight_layout()
st.pyplot(fig)

# ---------- pairs + cities ----------
left, right = st.columns(2)
with left:
    st.header("Skills that appear together")
    p = pairs.head(12).copy()
    p["pair"] = p.skill_a + " + " + p.skill_b
    fig, ax = plt.subplots(figsize=(5.5, 4.2))
    ax.barh(p.pair[::-1], p.postings[::-1], color=ACCENT)
    ax.set_xlabel("Postings naming both")
    st.pyplot(fig)
    st.caption("GenAI, LLM, Machine Learning and Deep Learning cluster together. Python pairs most often with Spark and SQL.")
with right:
    st.header("Where the jobs are")
    cc = cities[cities.city != "India"]
    pv = cc.pivot_table(index="city", columns="role_family", values="postings", aggfunc="sum", fill_value=0)
    pv = pv.loc[pv.sum(axis=1).sort_values(ascending=False).index].head(7)
    fig, ax = plt.subplots(figsize=(5.5, 4.2))
    bottom = np.zeros(len(pv))
    for f, col in zip(FAMILIES, ["#1f6f8b", "#5aa0b5", "#a5c9d6", "#d9e6ec"]):
        if f in pv.columns:
            ax.bar(pv.index, pv[f], bottom=bottom, label=f, color=col)
            bottom += pv[f].values
    ax.legend(frameon=False, fontsize=8)
    ax.set_ylabel("Postings")
    plt.xticks(rotation=30, ha="right")
    st.pyplot(fig)
    unspec = int(cities[cities.city == "India"].postings.sum())
    st.caption(f"{unspec} postings list only 'India' as the location and are not shown. Bangalore leads every role family.")

# ---------- companies + salary ----------
left, right = st.columns(2)
with left:
    st.header("Companies hiring the most")
    top = cos.head(10)
    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    ax.barh(top.company[::-1], top.postings[::-1], color=ACCENT)
    ax.set_xlabel("Unique postings")
    st.pyplot(fig)
with right:
    st.header("Salary (listed postings only)")
    s = salary.copy()
    s["Median (LPA)"] = (s.median_salary_inr / 1e5).round(1)
    s["90th pct (LPA)"] = (s.p90_salary_inr / 1e5).round(1)
    s = s.rename(columns={"role_family": "Role", "postings_with_salary": "Postings with salary"})
    st.dataframe(s[["Role", "Postings with salary", "Median (LPA)", "90th pct (LPA)"]], hide_index=True)
    st.caption("Very small samples (2 to 10 postings per role). Treat as direction only, not a pay benchmark.")

# ---------- skill gap ----------
st.header("Skill-gap check")
st.write("Pick the skills you have. HireScope shows which role family your skills match best, and what to learn next.")
all_skills = sorted(skills.skill.unique())
have = st.multiselect("Skills you have", all_skills, default=["Python", "SQL"])
if have:
    rows = []
    for f in FAMILIES:
        d = skills[skills.role_family == f]
        top8 = d.sort_values("pct_of_postings", ascending=False).head(8)
        score = top8[top8.skill.isin(have)].pct_of_postings.sum() / top8.pct_of_postings.sum() * 100
        rows.append((f, score))
    res = pd.DataFrame(rows, columns=["Role", "Match"]).sort_values("Match", ascending=False)
    best = res.iloc[0].Role
    fig, ax = plt.subplots(figsize=(6, 2.4))
    ax.barh(res.Role[::-1], res.Match[::-1], color=ACCENT)
    ax.set_xlim(0, 100)
    ax.set_xlabel("% of the role's top-8 skill weight you cover")
    st.pyplot(fig)
    nxt = (skills[(skills.role_family == best) & (~skills.skill.isin(have))]
           .sort_values("pct_of_postings", ascending=False).head(3).skill.tolist())
    st.write(f"Best match: **{best}**. Next skills to learn for it: **{', '.join(nxt) if nxt else 'none, you cover the top skills'}**.")

# ---------- method ----------
st.divider()
st.header("How this was built, and what to trust")
st.markdown(f"""
- **Source:** Adzuna India API, 7 searches (data analyst, business analyst, data scientist, data engineer, ML engineer, AI engineer, analytics engineer).
- **Pipeline:** raw JSON (bronze) to cleaned, role-tagged postings (silver) to skill, salary and company tables (gold), on Databricks with PySpark and Delta Lake.
- **De-duplication matters:** 1,050 raw rows reduce to 660 unique postings, because one job appears under several searches and employers repeat one template across cities. Before de-duplicating, a single employer's 16 identical postings made Snowflake, Airflow and Kafka look like they appeared in over 20% of Data Engineering roles. Now each distinct (company, description) counts once.
- **Sample sizes are small:** {n_roles} postings fall in the four role families (Data Science only {totals.get('Data Science', 0)}). Percentages move a lot with a few postings.
- **Adzuna returns only a short description snippet**, so skill percentages are minimum counts. Skills listed deep in a full description are missed.
- Code: github.com/minall03/hirescope
""")
