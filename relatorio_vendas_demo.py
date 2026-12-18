"""Demo: Weekly Sales & Enquiry Report + dashboard (synthetic data).

Run:  python relatorio_vendas_demo.py
Outputs: demo-relatorio-vendas.html, weekly_sales_demo.xlsx, sample-enquiries.csv
"""
from __future__ import annotations

import base64
import io
from datetime import date, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
rng = np.random.default_rng(42)
SOURCES = ["Google", "Referral", "Instagram", "Email", "Events"]
SOURCE_P = [0.42, 0.22, 0.16, 0.12, 0.08]
REGIONS = ["Southeast", "South", "Northeast", "Midwest", "North"]
REGION_P = [0.46, 0.24, 0.17, 0.09, 0.04]
PRODUCTS = ["Solar Rooftop", "Battery Storage", "Maintenance Plan", "EV Charger", "Energy Audit"]
PRODUCT_P = [0.34, 0.24, 0.20, 0.12, 0.10]
PRODUCT_VALUE = {
    "Solar Rooftop": (14000, 42000),
    "Battery Storage": (9000, 26000),
    "Maintenance Plan": (1800, 6200),
    "EV Charger": (2500, 9000),
    "Energy Audit": (900, 3500),
}
LAST_MONDAY = date(2026, 12, 7)
WEEK_STARTS = [LAST_MONDAY - timedelta(days=7 * i) for i in range(11, -1, -1)]

rows = []
eid = 1000
for wi, ws in enumerate(WEEK_STARTS):
    n = int(max(28, rng.normal(46 + wi * 2.1 + (4 if wi % 4 == 0 else 0), 5.5)))
    for _ in range(n):
        eid += 1
        d = ws + timedelta(days=int(rng.integers(0, 7)))
        src = rng.choice(SOURCES, p=SOURCE_P)
        reg = rng.choice(REGIONS, p=REGION_P)
        prod = rng.choice(PRODUCTS, p=PRODUCT_P)
        age = len(WEEK_STARTS) - 1 - wi
        p_won = 0.19 + (0.02 if src == "Referral" else 0)
        r = rng.random()
        if age == 0:
            status = rng.choice(["New", "Contacted", "Proposal", "Won"], p=[0.38, 0.34, 0.17, 0.11])
        elif r < p_won:
            status = "Won"
        elif r < p_won + 0.24:
            status = "Lost"
        elif r < p_won + 0.24 + 0.24:
            status = "Proposal"
        elif r < p_won + 0.24 + 0.24 + 0.16:
            status = "Contacted"
        else:
            status = "New"
        lo, hi = PRODUCT_VALUE[prod]
        value = float(round(rng.uniform(lo, hi), -1))
        rows.append(dict(
            enquiry_id=eid, date=d, week=ws, source=src, region=reg,
            product=prod, status=status,
            potential=value, value=value if status == "Won" else 0.0,
        ))

df = pd.DataFrame(rows)
df["date"] = pd.to_datetime(df["date"])
df["week"] = pd.to_datetime(df["week"])
df["is_won"] = (df["status"] == "Won").astype(int)
df.to_csv(HERE / "sample-enquiries.csv", index=False)

weekly = (
    df.groupby("week")
    .agg(enquiries=("enquiry_id", "count"), won=("is_won", "sum"), revenue=("value", "sum"))
    .reset_index()
)
weekly["conv"] = weekly["won"] / weekly["enquiries"]
weekly["rev_avg4"] = weekly["revenue"].rolling(4, min_periods=1).mean()
last, prev = weekly.iloc[-1], weekly.iloc[-2]

cut4 = weekly.iloc[-4:]["week"].min()
by_source = (
    df[df["week"] >= cut4]
    .groupby("source")
    .agg(enquiries=("enquiry_id", "count"), won=("is_won", "sum"), revenue=("value", "sum"))
    .reset_index()
)
by_source["conv"] = by_source["won"] / by_source["enquiries"]
by_source["avg_deal"] = by_source["revenue"] / by_source["won"].replace(0, np.nan)
by_source = by_source.sort_values("revenue", ascending=False)

by_product = (
    df[(df["week"] >= cut4) & (df["status"] == "Won")]
    .groupby("product")
    .agg(won=("enquiry_id", "count"), revenue=("value", "sum"))
    .reset_index()
    .sort_values("revenue", ascending=False)
)

status_order = ["New", "Contacted", "Proposal", "Won", "Lost"]
pipeline = df[df["week"] >= cut4].groupby("status").agg(count=("enquiry_id", "count"), value=("potential", "sum")).reindex(status_order).fillna(0).reset_index().astype({"count": int})
pipeline.loc[pipeline["status"] == "Won", "value"] = df[(df["week"] >= cut4) & (df["status"] == "Won")]["value"].sum()

def b64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()

labels = [d.strftime("%d %b") for d in weekly["week"]]
fig, ax = plt.subplots(figsize=(7.2, 3.1))
ax.bar(labels, weekly["enquiries"], color="#bfdbfe", label="Enquiries")
ax.set_ylabel("Enquiries")
ax.spines[["top"]].set_visible(False)
ax.tick_params(axis="x", labelsize=7.5)
ax2 = ax.twinx()
ax2.plot(labels, weekly["won"], color="#1d4ed8", lw=2.2, marker="o", ms=4, label="Won deals")
ax2.set_ylabel("Won deals")
ax2.spines[["top"]].set_visible(False)
ax.set_title("Weekly enquiries vs. closed deals", loc="left", fontsize=11, fontweight="bold")
fig.legend(loc="upper left", bbox_to_anchor=(0.06, 0.92), frameon=False, fontsize=8, ncol=2)
chart1 = b64(fig)

fig, ax = plt.subplots(figsize=(7.2, 3.1))
ax.bar(labels, weekly["revenue"], color="#fed7aa", label="Revenue")
ax.plot(labels, weekly["rev_avg4"], color="#c2410c", lw=2.2, label="4-week average")
ax.set_ylabel("USD")
ax.spines[["top"]].set_visible(False)
ax.tick_params(axis="x", labelsize=7.5)
ax.set_title("Weekly revenue (closed deals) and 4-week average", loc="left", fontsize=11, fontweight="bold")
ax.legend(frameon=False, fontsize=8, loc="upper left")
chart2 = b64(fig)

with pd.ExcelWriter(HERE / "weekly_sales_demo.xlsx", engine="openpyxl") as xw:
    weekly.assign(week=weekly["week"].dt.date).to_excel(xw, sheet_name="Weekly summary", index=False)
    by_source.assign(conv=by_source["conv"].round(3)).to_excel(xw, sheet_name="By source (4wk)", index=False)
    by_product.to_excel(xw, sheet_name="Won products (4wk)", index=False)
    pipeline.to_excel(xw, sheet_name="Pipeline (4wk)", index=False)

# ===PART2===
def money(v):
    return "$" + f"{v:,.0f}"

def pct(v):
    return f"{v * 100:.1f}%"

def change(a, b):
    if not b:
        return "—", ""
    d = (a / b - 1) * 100
    return f"{d:+.1f}% vs prior week", ("up" if d >= 0 else "down")

enq_chg, enq_cls = change(last.enquiries, prev.enquiries)
won_chg, won_cls = change(last.won, prev.won)
rev_chg, rev_cls = change(last.revenue, prev.revenue)
conv_delta = (last.conv - prev.conv) * 100
avg_deal = last.revenue / last.won if last.won else 0
top_src = by_source.iloc[0]
best_conv = by_source.sort_values("conv", ascending=False).iloc[0]
open_pipe = pipeline[pipeline["status"].isin(["New", "Contacted", "Proposal"])]

def src_rows():
    out = []
    for r in by_source.itertuples():
        avg = money(r.avg_deal) if r.won else "—"
        out.append(f"<tr><td>{r.source}</td><td>{int(r.enquiries)}</td><td>{int(r.won)}</td><td>{pct(r.conv)}</td><td>{avg}</td><td><b>{money(r.revenue)}</b></td></tr>")
    return "".join(out)

def prod_rows():
    return "".join(f"<tr><td>{r.product}</td><td>{int(r.won)}</td><td><b>{money(r.revenue)}</b></td></tr>" for r in by_product.itertuples())

def pipe_rows_html():
    return "".join(f"<tr><td>{r.status}</td><td>{int(r.count)}</td><td>{money(r.value)}</td></tr>" for r in pipeline.itertuples())

CSS = """
:root{--ink:#0f172a;--mut:#64748b;--bg:#f8fafc;--card:#fff;--line:#e2e8f0;--blue:#1d4ed8;--orange:#c2410c}
*{box-sizing:border-box}body{margin:0;font-family:'Segoe UI',Arial,sans-serif;color:var(--ink);background:var(--bg);line-height:1.5}
.wrap{max-width:1120px;margin:0 auto;padding:28px 22px 50px}
header{display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px;align-items:flex-end;border-bottom:3px solid var(--ink);padding-bottom:14px}
h1{font-size:26px;margin:0}.sub{color:var(--mut);font-size:13px}
.badge{background:#fef3c7;color:#92400e;border:1px solid #fcd34d;border-radius:999px;padding:4px 12px;font-size:12px;font-weight:600}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:20px 0}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.kpi b{display:block;font-size:26px;margin:2px 0}.kpi small{color:var(--mut);font-size:12px}
.up{color:#15803d;font-weight:600}.down{color:#b91c1c;font-weight:600}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:14px 0}
.card h2{font-size:15px;margin:0 0 10px}.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media(max-width:860px){.grid2{grid-template-columns:1fr}}
img.chart{width:100%;height:auto;display:block}
table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;color:var(--mut);font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.04em;border-bottom:1px solid var(--line);padding:7px 6px}
td{border-bottom:1px solid #f1f5f9;padding:7px 6px}
td:not(:first-child),th:not(:first-child){text-align:right}
.note{font-size:13px;color:#334155}.actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:10px}
.btn{display:inline-block;background:var(--ink);color:#fff;text-decoration:none;padding:9px 14px;border-radius:8px;font-size:13px;font-weight:600}
.btn.alt{background:#fff;color:var(--ink);border:1px solid var(--line)}
footer{margin-top:18px;font-size:12px;color:var(--mut)}a{color:var(--blue)}
"""

html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Weekly Sales &amp; Enquiry Report — Demo | Data Studio</title><style>{CSS}</style></head>
<body><div class="wrap">
<header><div><div class="sub">DATA STUDIO · WEEKLY REPORT DEMO</div><h1>Weekly Sales &amp; Enquiry Report</h1>
<div class="sub">Week of {last.week:%d %b %Y} (Mon–Sun) · 12-week trend · values in USD</div></div>
<span class="badge">DEMO · synthetic data</span></header>

<div class="kpis">
<div class="kpi"><small>Enquiries (last week)</small><b>{int(last.enquiries)}</b><span class="{enq_cls}">{enq_chg}</span></div>
<div class="kpi"><small>Closed deals</small><b>{int(last.won)}</b><span class="{won_cls}">{won_chg}</span></div>
<div class="kpi"><small>Revenue (closed)</small><b>{money(last.revenue)}</b><span class="{rev_cls}">{rev_chg}</span></div>
<div class="kpi"><small>Conversion rate</small><b>{pct(last.conv)}</b><span class="{'up' if conv_delta >= 0 else 'down'}">{conv_delta:+.1f} p.p. vs prior week</span></div>
</div>

<div class="card"><h2>What changed this week</h2><ul class="note">
<li><b>Volume &amp; conversion:</b> {int(last.enquiries)} new enquiries, {int(last.won)} won ({pct(last.conv)}); average deal {money(avg_deal)}.</li>
<li><b>Revenue:</b> {money(last.revenue)} closed this week; 4-week average {money(last.rev_avg4)}.</li>
<li><b>Best source (last 4 weeks):</b> {top_src.source} — {money(top_src.revenue)} closed revenue at {pct(top_src.conv)} conversion. Highest conversion: {best_conv.source} ({pct(best_conv.conv)}).</li>
<li><b>Open pipeline to work now:</b> {int(open_pipe['count'].sum())} enquiries worth {money(open_pipe['value'].sum())} in New / Contacted / Proposal.</li>
</ul></div>

<div class="grid2">
<div class="card"><h2>Enquiries &amp; closed deals by week</h2><img class="chart" alt="Weekly enquiries and won deals" src="data:image/png;base64,{chart1}"></div>
<div class="card"><h2>Revenue and 4-week average</h2><img class="chart" alt="Weekly revenue and 4-week average" src="data:image/png;base64,{chart2}"></div>
</div>

<div class="card"><h2>Performance by source — last 4 weeks</h2>
<table><thead><tr><th>Source</th><th>Enquiries</th><th>Won</th><th>Conversion</th><th>Avg deal</th><th>Revenue</th></tr></thead>
<tbody>{src_rows()}</tbody></table></div>

<div class="grid2">
<div class="card"><h2>Won revenue by product — last 4 weeks</h2>
<table><thead><tr><th>Product</th><th>Won</th><th>Revenue</th></tr></thead><tbody>{prod_rows()}</tbody></table></div>
<div class="card"><h2>Follow-up status — last 4 weeks</h2>
<table><thead><tr><th>Status</th><th>Enquiries</th><th>Value</th></tr></thead><tbody>{pipe_rows_html()}</tbody></table></div>
</div>

<div class="card"><h2>How this report is built</h2>
<p class="note">A Python script (pandas + matplotlib) loads the enquiry/sales CSV exports, cleans and combines them, computes week-over-week and 4-week trends, writes a formatted Excel workbook with the summary tables, and generates this self-contained HTML dashboard (charts embedded — no external libraries or services). The same script can run on a weekly schedule on AWS (EventBridge + Lambda/ECS or cron on EC2) and deliver the HTML and Excel by email or S3 link. Data on this page is synthetic, created only to demonstrate the deliverable.</p>
<div class="actions"><a class="btn" href="weekly_sales_demo.xlsx">Download Excel workbook</a><a class="btn alt" href="index.html">PDF → Excel demo</a><a class="btn alt" href="conciliacao.html">Bank reconciliation demo</a></div></div>

<footer>Demo built with Python 3, pandas and matplotlib · <a href="index.html">rick&#39;s data studio</a> · synthetic sample data — not a client report</footer>
</div></body></html>"""

(HERE / "demo-relatorio-vendas.html").write_text(html, encoding="utf-8")
print("OK", len(html), "chars;", "enquiries", int(last.enquiries), "revenue", money(last.revenue))
