"""Builds docs/index.html (blueprint-style skills matrix report) from dashboard/data. Run: python site/build_site.py"""
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).parent.parent; D = ROOT/"dashboard"/"data"
sk = pd.read_csv(D/"skill_demand.csv"); sal = pd.read_csv(D/"salary_by_role.csv"); ci = pd.read_csv(D/"cities.csv")
pr = pd.read_csv(D/"skill_pairs.csv"); co = pd.read_csv(D/"top_companies.csv")
tot = sk.groupby("role_family").total_postings.first(); roles = ["Analyst", "Data Science", "AI/ML", "Data Engineering"]; N = int(tot.sum())
top = sk.groupby("skill").postings_mentioning.sum().sort_values(ascending=False).head(12).index.tolist()
piv = sk.pivot_table(index="skill", columns="role_family", values="pct_of_postings", fill_value=0)
def cell(v):
    if v == 0: return '<td class="z">.</td>'
    a = min(1, v/32); return f'<td style="background:rgba(11,61,145,{0.08+0.85*a:.2f});color:{"#fff" if a>.45 else "#0B3D91"}">{v:.0f}</td>'
rows = "".join(f'<tr><th>{s}</th>' + "".join(cell(piv.loc[s, r]) if r in piv.columns else '<td class="z">.</td>' for r in roles) + "</tr>" for s in top)
head = "".join(f'<th class="c">{r}<small>{int(tot[r])} postings</small></th>' for r in roles)
def money(x): return f"Rs {x/1e5:.1f} lakh"
sr = "".join(f'<tr><th>{r.role_family}</th><td>{money(r.median_salary_inr)}</td><td>{money(r.p90_salary_inr)}</td><td>{r.postings_with_salary}</td></tr>' for r in sal.itertuples())
city = ci.groupby("city").postings.sum().sort_values(ascending=False).head(8); mx = city.max()
cb = "".join(f'<div class="bar"><span>{c}</span><i style="width:{100*v/mx:.0f}%"></i><b>{v}</b></div>' for c, v in city.items())
pairs = "".join(f"<li><b>{r.skill_a}</b> with <b>{r.skill_b}</b> <em>{r.postings}</em></li>" for r in pr.head(6).itertuples())
comp = ", ".join(f"{r.company} ({r.postings})" for r in co.head(6).itertuples())
html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>HireScope: skills matrix</title><meta name="description" content="Which skills data and AI job postings in India ask for, by role.">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{{--bp:#0B3D91;--paper:#F4F7FB;--grid:#D5DFEE;--ink:#0A1A33}}
*{{box-sizing:border-box}} body{{margin:0;color:var(--ink);background-color:var(--paper);background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);background-size:32px 32px;font:17px/1.6 'Space Grotesk',sans-serif}}
main{{max-width:980px;margin:0 auto;padding:40px 20px 80px}}
.sheet{{background:var(--paper);border:2px solid var(--bp);padding:28px 30px;margin-bottom:28px;position:relative}}
.tb{{position:absolute;right:-2px;top:-2px;border:2px solid var(--bp);background:var(--bp);color:#fff;font:12px 'JetBrains Mono',monospace;padding:4px 10px}}
h1{{font:700 46px/1.05 'Space Grotesk';margin:0 0 12px;color:var(--bp);max-width:18ch}} h2{{font:600 22px 'Space Grotesk';color:var(--bp);margin:0 0 6px}}
p{{max-width:64ch;margin:0 0 12px}} .m{{font:13px 'JetBrains Mono',monospace;color:#4A5F82}}
table{{border-collapse:collapse;width:100%;font:15px 'JetBrains Mono',monospace}} th,td{{border:1px solid var(--bp);padding:7px 9px;text-align:center}} th{{text-align:left;font-weight:600;background:#fff}} th.c{{text-align:center}} th small{{display:block;font-weight:400;color:#4A5F82;font-size:11px}} .z{{color:#9AB0D0}}
.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:28px}} .bar{{display:grid;grid-template-columns:90px 1fr 36px;align-items:center;gap:8px;margin:6px 0;font:14px 'JetBrains Mono',monospace}} .bar i{{display:block;height:14px;background:var(--bp)}} .bar b{{text-align:right}}
ul{{padding-left:18px;margin:0}} li{{margin:6px 0}} li em{{font:13px 'JetBrains Mono',monospace;color:var(--bp);font-style:normal;margin-left:6px}}
.note{{border-left:4px solid var(--bp);padding:6px 14px;background:#fff;margin:14px 0;font-size:15px}} a{{color:var(--bp)}}
@media(max-width:760px){{.grid2{{grid-template-columns:1fr}} h1{{font-size:32px}} .sheet{{padding:20px 14px}} table{{font-size:12px}} th,td{{padding:5px 4px}} .tb{{position:static;display:inline-block;margin-bottom:10px}}}}
</style></head><body><main>
<section class="sheet"><div class="tb">sheet 1 of 3</div>
<h1>What data and AI jobs in India actually ask for</h1>
<p>I collected {N} postings for analyst, data science, AI/ML and data engineering roles in India and counted which skills each one names. The grid shows the share of postings mentioning each skill.</p>
<p class="m">Read across a row to see how one skill is wanted by role. Darker means more postings.</p>
<table><tr><th>skill</th>{head}</tr>{rows}</table>
<div class="note">AI/ML postings lean on GenAI (31%) and Machine Learning (26%). SQL barely appears in data-engineering text, which shows how postings are written rather than how the job works.</div></section>

<section class="sheet"><div class="tb">sheet 2 of 3</div>
<div class="grid2"><div><h2>Where the postings are</h2><p>Many postings list only "India", so cities understate the picture.</p>{cb}</div>
<div><h2>Skills that travel together</h2><p>Pairs mentioned in the same posting.</p><ul>{pairs}</ul></div></div></section>

<section class="sheet"><div class="tb">sheet 3 of 3</div>
<h2>Pay, with a warning</h2>
<p>Only a small share of postings state a salary, so these figures rest on very few rows. Treat them as direction, not fact.</p>
<table><tr><th>role</th><th>median</th><th>90th percentile</th><th>postings with pay</th></tr>{sr}</table>
<p class="m" style="margin-top:14px">Most active hirers: {comp}.</p>
<div class="note"><b>Limits:</b> postings are a snapshot from public listings, skills are matched by keyword, and one posting can be a repost. This shows what employers write, not what they hire for.</div></section>
<p class="m">Code, pipeline and tests: <a href="https://github.com/minall03/hirescope">github.com/minall03/hirescope</a>. Interactive version: <a href="https://hirescope-aedtvhvbnpvu6hbppuknch.streamlit.app">Streamlit app</a>.</p>
</main></body></html>"""
(ROOT/"docs").mkdir(exist_ok=True); (ROOT/"docs"/"index.html").write_text(html, encoding="utf-8"); print("built", N)
