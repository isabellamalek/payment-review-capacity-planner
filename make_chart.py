"""Build a shareable SVG summary from the default simulation's results.csv."""
import csv
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
with (ROOT / "results.csv").open() as stream:
    rows = list(csv.DictReader(stream))

base = {row["scenario"]: row for row in rows if float(row["demand_multiplier"]) == 1}
surge = next(row for row in rows if float(row["demand_multiplier"]) == 1.25
             and row["scenario"] == "Expanded flex / risk priority")
labels = [
    ("3 reviewers / FIFO", "3 reviewers", "FIFO"),
    ("3 reviewers / risk priority", "3 reviewers", "Risk priority"),
    ("4 reviewers / risk priority", "4 reviewers", "Risk priority"),
    ("Expanded flex / risk priority", "Expanded flex", "Risk priority · 3–5 reviewers"),
    ("5 reviewers / risk priority", "5 reviewers", "Risk priority"),
]
W, H = 1600, 900
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Synthetic payment review staffing scenario results">']
def rect(x, y, w, h, fill, rx=0, stroke="none", sw=1):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def line(x1, y1, x2, y2, color, w=1, dash=""):
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}"{extra}/>')
def txt(x, y, msg, size=22, color="#172638", weight=400, anchor="start"):
    svg.append(f'<text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(msg)}</text>')

rect(0, 0, W, H, "#F3F6F8")
rect(0, 0, W, 154, "#122C3A")
txt(64, 52, "FINTECH OPERATIONS  /  CAPACITY PLANNING", 21, "#B3DADD", 700)
txt(64, 104, "Staffing to meet payment-review SLAs", 47, "#FFFFFF", 700)
txt(64, 136, "Synthetic discrete-event simulation · 200 days per policy · normal demand", 23, "#E1ECF0")

rect(42, 175, 1516, 545, "#FFFFFF", 18, "#DFE6EA")
txt(75, 214, "Staffing policy", 24, "#233646", 700)
txt(430, 214, "Urgent SLA", 24, "#147D7A", 700)
txt(430, 244, "Within 30 min · target 95%", 19, "#425766")
txt(850, 214, "Standard SLA", 24, "#315CC3", 700)
txt(850, 244, "Within 90 min · target 90%", 19, "#425766")
txt(1518, 214, "Daily labor cost", 24, "#233646", 700, "end")
txt(1518, 244, "Illustrative USD", 19, "#425766", 400, "end")

left1, left2, width = 430, 850, 320
for start in (left1, left2):
    for p in (0, 50, 100):
        x = start + width * p / 100
        txt(x, 273, str(p) + "%", 15, "#677B89", 400, "middle")

for i, (key, title, sub) in enumerate(labels):
    row = base[key]
    cy = 318 + i * 80
    featured = key.startswith("Expanded flex")
    if featured:
        rect(57, cy - 37, 1486, 73, "#E8F6F0", 10, "#A4DDCA")
    elif i:
        line(75, cy - 39, 1520, cy - 39, "#E5EAEE")
    txt(75, cy - 2, title, 25, "#14352F" if featured else "#172638", 700)
    txt(75, cy + 26, sub, 18, "#405764")
    for start, key2, col, target in (
        (left1, "avg_high_risk_sla_pct", "#168B82", 95),
        (left2, "avg_standard_sla_pct", "#4B72D0", 90),
    ):
        v = float(row[key2])
        rect(start, cy - 14, width, 29, "#EDF1F4", 5)
        rect(start, cy - 14, width * v / 100, 29, col, 5)
        line(start + width * target / 100, cy - 19, start + width * target / 100, cy + 20,
             "#182C3A", 2, "4 4")
        txt(start + width + 16, cy + 7, f"{v:.1f}%", 21, "#172638", 700)
    txt(1518, cy + 7, f"${float(row['avg_daily_labor_cost_usd']):,.0f}", 29,
        "#14634E" if featured else "#172638", 700, "end")
    if featured:
        txt(1518, cy + 29, "Both targets met", 16, "#14634E", 700, "end")

rect(42, 740, 1516, 112, "#122C3A", 16)
cost = float(base["Expanded flex / risk priority"]["avg_daily_labor_cost_usd"])
fixed = float(base["5 reviewers / risk priority"]["avg_daily_labor_cost_usd"])
txt(68, 781, f"Expanded flex meets both SLA targets at {(1-cost/fixed)*100:.0f}% lower modeled cost than five fixed reviewers.", 26, "#FFFFFF", 700)
txt(68, 819, f"At +25% demand: urgent SLA {float(surge['avg_high_risk_sla_pct']):.1f}%, standard SLA {float(surge['avg_standard_sla_pct']):.1f}% — plan additional surge capacity.", 22, "#C6E0E5")
txt(64, 881, "Source: Payment Review Capacity Planner · simulated outcomes, not actual financial institution data.", 17, "#4D6272")
svg.append("</svg>")
(ROOT / "staffing-summary.svg").write_text("\n".join(svg))
