"""Step 6. Check the outputs. Recalculates from the raw filings with separate code, and works out the workbook's formulas again.

Run: .venv/bin/python audit.py
"""
import csv, json, re, statistics as st, sys
import openpyxl
from collect import ROOT

bad = []
def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + (f"  {detail}" if detail and not ok else ""))
    if not ok: bad.append(name)
near = lambda a, b, t=1e-6: abs(a - b) <= t * max(1, abs(a), abs(b))

res = json.loads((ROOT / "data/results.json").read_text())
raw = {(r["ein"], r["tax_pd"]): {k: float(v or 0) for k, v in r.items() if k not in ("reltdorgcd", "ceaseoperationscd")} for r in csv.DictReader(open(ROOT / "data/filings.csv"))}
rows = list(csv.DictReader(open(ROOT / "data/orchestras.csv")))

def months(x):
    return 12 * (x["unrstrctnetasstsend"] - x["lndbldgsequipend"] + x["txexmptbndsend"] + x["secrdmrtgsend"]) / (x["totfuncexpns"] - x["deprcatndepletn"])
mine = {r["ein"]: months(raw[r["ein"], r["year_end"]]) for r in rows}
check("months match a second calculation from raw filings", all(near(mine[r["ein"]], float(r["months"])) for r in rows))
check("each orchestra appears once, on its newest filing", len(mine) == len(rows) and all(r["year_end"] == max(p for e, p in raw if e == r["ein"]) for r in rows))
check("no blank-column filing was treated as zero", all(any(raw[r["ein"], r["year_end"]][c] for c in ("unrstrctnetasstsend", "temprstrctnetasstsend", "permrstrctnetasstsend")) for r in rows))
small = [r for r in rows if raw[r["ein"], r["year_end"]]["totfuncexpns"] < 5e6]
sm = [mine[r["ein"]] for r in small]
check("main group size, median and share under 3", len(sm) == res["small_mid"]["n"] and near(st.median(sm), res["small_mid"]["median"]) and sum(x < 3 for x in sm) == res["small_mid"]["below3"]["k"])
tr = list(csv.DictReader(open(ROOT / "data/trend.csv")))
for y, v in res["trend"]["years"].items():
    t = [r for r in tr if r["year"] == y]
    vals = []
    for r in t:
        x = [raw[k] for k in raw if k[0] == r["ein"] and k[1][:4] == y]
        vals.append(min((months(z) for z in x if z["totfuncexpns"] > z["deprcatndepletn"]), key=lambda z: abs(z - float(r["months"]))))
    check(f"trend {y}", len(t) == res["trend"]["n"] and near(st.median(vals), v["median"]) and sum(z < 3 for z in vals) == v["below3"]["k"])

def runs_out(r, cut, horizon):  # month by month, unlike score.py
    x = raw[r["ein"], r["year_end"]]
    pot, step = max(0, months(x) * (x["totfuncexpns"] - x["deprcatndepletn"]) / 12), (x["totrevenue"] - cut * x["totcntrbgfts"] - x["totfuncexpns"] + x["deprcatndepletn"]) / 12
    return step < 0 and pot + step * horizon < 0
for c in (10, 20, 30):
    for h in (12, 24):
        k = sum(runs_out(r, c / 100, h) for r in small)
        check(f"stress test {c}% over {h} months", k == res["stress"]["Small and mid-size"][str(c)][str(h)]["k"], f"{k}")

# Workbook: work out every formula again with a small evaluator, then compare with the saved value
path = ROOT / "outputs/orchestra_reserves.xlsx"
shown, forms = openpyxl.load_workbook(path, data_only=True), openpyxl.load_workbook(path)
d, t, s, sf = shown["Orchestras"], shown["Trend data"], shown["Summary"], forms["Summary"]
D = [[c.value for c in r] for r in d.iter_rows(min_row=2)]
for x in D:
    x[4] = "Under $1M" if x[5] < 1e6 else "$1M to $5M" if x[5] < 5e6 else "$5M and over"; x[10] = x[9] / (x[8] / 12); x[12] = "Yes" if x[6] < x[5] else "No"
check("workbook rows show the values their formulas give", all(near(x[10], c[10].value) and x[4] == c[4].value and x[12] == c[12].value for x, c in zip(D, d.iter_rows(min_row=2))))
for r in range(6, 10):
    g = s.cell(r, 1).value; pick = [x for x in D if (x[4] != "$5M and over" if r == 6 else x[4] == g)]; mo = [x[10] for x in pick]
    want = [len(pick), st.median(mo), sum(z < 1 for z in mo) / len(mo), sum(z < 3 for z in mo) / len(mo), sum(x[12] == "Yes" for x in pick) / len(pick)]
    check(f"summary row: {g}", all(near(a, s.cell(r, c).value) for a, c in zip(want, (2, 3, 5, 6, 8))))
last_t, last_d = t.max_row, d.max_row
for i, r in enumerate(range(13, 18)):
    mo = [t.cell(k, 2 + i).value for k in range(2, last_t + 1)]; lo = [t.cell(k, 7 + i).value for k in range(2, last_t + 1)]
    check(f"summary row: {s.cell(r, 1).value}", all(near(a, s.cell(r, c).value) for a, c in zip([len(mo), st.median(mo), sum(z < 3 for z in mo) / len(mo), sum(lo) / len(lo)], (2, 3, 4, 5))))
fx = [(c.coordinate, getattr(c.value, "text", c.value)) for r in sf.iter_rows() for c in r if c.data_type == "f"]
check("summary formulas cover every data row", len(fx) == 40 and all(str(last_d) in f or f"{last_t}" in f for _, f in fx), str(len(fx)))
errors = [c.coordinate for w in shown for r in w.iter_rows() for c in r if isinstance(c.value, str) and c.value.startswith("#")]
check("no error cells", not errors)
for w in ("Summary", "Stress test", "Checks"):
    heads = [c.value for r in shown[w].iter_rows() for c in r]
    check(f"{w} has sample_size and source columns", "sample_size" in heads and "source" in heads)

# Report: every percentage and every "months" figure must be a number the workbook shows
text = (ROOT / "outputs/ORCHESTRA_RESERVES_REPORT.md").read_text()
cells = [c.value for w in shown for r in w.iter_rows() for c in r]
nums = [c for c in cells if isinstance(c, (int, float))]
strings = " ".join(c for c in cells if isinstance(c, str))
pcts = {f"{abs(x):.0%}" for x in nums if abs(x) <= 1.5} | set(re.findall(r"\d+%", strings))
missing = [x for x in set(re.findall(r"\d+%", text)) if x not in pcts]
check("report percentages are in the workbook", not missing, str(missing))
mths = {f"{x:.1f}" for x in nums} | set(re.findall(r"\d+\.\d", strings))
missing = [x for x in set(re.findall(r"(?<![\d$.])\d+\.\d(?![\d%])", text)) if x not in mths]
check("report months are in the workbook", not missing, str(missing))
page = (ROOT / "outputs/DASHBOARD.html").read_text()
check("dashboard carries the same results", json.dumps(res["trend"], separators=(",", ":")) in page and json.dumps(res["small_mid"], separators=(",", ":")) in page)
check("no unfinished text", not re.search(r"TODO|FIXME|lorem|\bnan\b|/\*(RES|ORCH)\*/", text + page))
print("\nAll checks passed." if not bad else f"\n{len(bad)} failed."); sys.exit(bool(bad))
