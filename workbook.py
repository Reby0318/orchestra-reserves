"""Step 3. Build outputs/orchestra_reserves.xlsx. Summary numbers are live Excel formulas over the data tabs.

Run: .venv/bin/python workbook.py
"""
import csv, json
import xlsxwriter
from collect import ROOT
from score import BANDS, CUTS

OUT = ROOT / "outputs/orchestra_reserves.xlsx"
INK, LINE = "#1F2A44", "#D5DAE3"
SRC = "IRS Form 990 yearly extracts, 2018-2025"
SOURCES = [
    ("Observed", "Yearly Form 990 data for every US nonprofit", "IRS, annual extract of tax-exempt organization financial data", "https://www.irs.gov/statistics/soi-tax-stats-annual-extract-of-tax-exempt-organization-financial-data"),
    ("Observed", "List of nonprofits and their type codes (A69 = symphony orchestra)", "IRS, exempt organizations business master file", "https://www.irs.gov/charities-non-profits/exempt-organizations-business-master-file-extract-eo-bmf"),
    ("Earlier study", "Average orchestra held 0.7 to 1.5 months of working capital, 2016-2019. Different formula, so not directly comparable", "SMU DataArts, Working Capital Report", "https://culturaldata.org/reports/working-capital/trend-tables/"),
    ("Yardstick", "Three to six months of operating expenses as the first layer of savings", "ArtsJournal, December 8, 2026", "https://www.artsjournal.com/2026/12/a-162-million-endowment-and-15-days-of-cash.html"),
]
METHOD = [
    "Spendable money = net assets without donor restrictions, minus buildings and equipment, plus mortgages and tax-exempt bonds.",
    "Months = spendable money / (yearly expenses without depreciation / 12). It assumes no new money at all arrives.",
    "Below zero means buildings and debts are larger than the unrestricted money. It does not mean the orchestra is closing.",
    "Group: organizations coded A69 whose latest full Form 990 ends June 2023 or later. Youth orchestras, foundations, guilds and presenters were taken out by name (a judgment).",
    "Small and mid-size = yearly expenses under $5 million.",
    "Not measured: filings that don't separate restricted money. They are counted, never treated as zero.",
    "Trend: the same orchestras in every year shown. The IRS files left the needed columns blank for most 2020 and 2021 year-ends.",
    "Ranges: 95% (Wilson method for shares, 2,000 resamples for medians).",
    "Stress test is simulated: gifts fall by the stated share, everything else repeats the latest year.",
]


def build():
    res = json.loads((ROOT / "data/results.json").read_text())
    rows = list(csv.DictReader(open(ROOT / "data/orchestras.csv")))
    trend = list(csv.DictReader(open(ROOT / "data/trend.csv")))
    book = xlsxwriter.Workbook(OUT)
    F = lambda **k: book.add_format({"font_name": "Arial", "font_size": 10, "valign": "vcenter", **k})
    B = dict(border=1, border_color=LINE)
    title, note, h2 = F(bold=True, font_size=18, font_color=INK), F(font_color="#5A6478", text_wrap=True, valign="top"), F(bold=True, font_size=13, font_color=INK)
    head = F(bold=True, bg_color=INK, font_color="white", text_wrap=True, align="center", **B)
    text, wrap, link = F(**B), F(text_wrap=True, **B), F(font_color="#1757AC", underline=1, **B)
    one, pct, whole, usd = [F(num_format=n, align="center", **B) for n in ("0.0", "0%", "0", "$#,##0")]
    red, amber, green = F(bg_color="#F9D9D6", font_color="#8A1C13"), F(bg_color="#FDF0CC", font_color="#7A4B00"), F(bg_color="#D9F0E1", font_color="#14532D")
    S, D, T, X, C, M = [book.add_worksheet(n) for n in ("Summary", "Orchestras", "Trend data", "Stress test", "Checks", "Sources & Method")]
    for w in (S, D, T, X, C, M):
        w.hide_gridlines(2); w.set_landscape(); w.fit_to_pages(1, 0)

    def colors(w, area):
        w.conditional_format(area, {"type": "cell", "criteria": "<", "value": 1, "format": red})
        w.conditional_format(area, {"type": "cell", "criteria": "between", "minimum": 1, "maximum": 2.99999, "format": amber})
        w.conditional_format(area, {"type": "cell", "criteria": ">=", "value": 3, "format": green})

    def heads(w, r, names):
        for c, n in enumerate(names): w.write(r, c, n, head)
        w.set_row(r, 44)

    # Orchestras
    n = len(rows); end = n + 1
    heads(D, 0, ["Orchestra", "City", "State", "Year end", "Size", "Yearly expenses", "Yearly revenue", "Gifts and grants", "Depreciation-free expenses", "Spendable money", "Months of spendable money", "Months of cash", "Lost money that year?", "Has a related organization?", "Tax ID"])
    for i, r in enumerate(rows, 1):
        D.write(i, 0, r["name"].title(), text); D.write(i, 1, r["city"].title(), text); D.write(i, 2, r["state"], text)
        D.write(i, 3, f"{r['year_end'][:4]}-{r['year_end'][4:]}", text)
        e = float(r["expenses"])
        D.write_formula(i, 4, f'=IF(F{i+1}<1000000,"Under $1M",IF(F{i+1}<5000000,"$1M to $5M","$5M and over"))', text, r["band"])
        for c, k in enumerate(("expenses", "revenue", "gifts", "cash_expenses", "spendable"), 5): D.write_number(i, c, float(r[k]), usd)
        D.write_formula(i, 10, f"=J{i+1}/(I{i+1}/12)", one, float(r["months"]))
        D.write_number(i, 11, float(r["cash_months"]), one)
        D.write_formula(i, 12, f'=IF(G{i+1}<F{i+1},"Yes","No")', text, "Yes" if float(r["revenue"]) < e else "No")
        D.write(i, 13, "Yes" if r["related"] == "True" else "No", text)
        D.write_url(i, 14, f"https://projects.propublica.org/nonprofits/organizations/{int(r['ein'])}", link, r["ein"])
    colors(D, f"K2:K{end}"); D.autofilter(0, 0, n, 14); D.freeze_panes(1, 1)
    for c, wd in enumerate((46, 20, 7, 10, 14, 15, 15, 15, 15, 15, 13, 10, 11, 13, 12)): D.set_column(c, c, wd)

    # Trend data, one row per orchestra
    years = list(res["trend"]["years"])
    heads(T, 0, ["Orchestra"] + [f"Months, {y}" for y in years] + [f"Lost money, {y}" for y in years])
    by = {}
    for t in trend: by.setdefault((t["name"], t["ein"]), {})[t["year"]] = t
    for i, ((name, _), ys) in enumerate(by.items(), 1):
        T.write(i, 0, name.title(), text)
        for c, y in enumerate(years):
            T.write_number(i, 1 + c, float(ys[y]["months"]), one)
            T.write_number(i, 6 + c, int(float(ys[y]["revenue"]) < float(ys[y]["expenses"])), whole)
    tn = len(by); colors(T, f"B2:F{tn+1}"); T.set_column(0, 0, 46); T.set_column(1, 10, 11); T.freeze_panes(1, 1)

    # Summary
    S.write(0, 0, "How long could a small US orchestra last?", title)
    S.merge_range(1, 0, 1, 7, "Months an orchestra could pay its bills from money it is free to spend, if no new money came in.", note)
    S.write(3, 0, "1. Where orchestras stand now", h2)
    heads(S, 4, ["Yearly expenses", "sample_size", "Median months", "95% range, median", "Under 1 month", "Under 3 months", "95% range, under 3", "Lost money last year", "Label", "source"])
    rng = lambda p, f: "{} to {}".format(*(f.format(x) for x in p))
    size, mon, lost = f"Orchestras!$E$2:$E${end}", f"Orchestras!$K$2:$K${end}", f"Orchestras!$M$2:$M${end}"
    groups = [("Small and mid-size (under $5M)", res["small_mid"])] + [(b, res["bands"][b]) for b, _ in BANDS]
    for i, (g, v) in enumerate(groups):
        r = 5 + i; S.write(r, 0, g, text)
        cnt = (lambda extra="": f'COUNTIFS({size},"<>$5M and over"{extra})') if i == 0 else (lambda extra="", g=g: f'COUNTIFS({size},"{g}"{extra})')
        where = f'{size}<>"$5M and over"' if i == 0 else f'{size}="{g}"'
        S.write_formula(r, 1, "=" + cnt(), whole, v["n"])
        S.write_array_formula(r, 2, r, 2, f"{{=MEDIAN(IF({where},{mon}))}}", one, v["median"])
        S.write(r, 3, rng(v["median_range"], "{:.1f}"), text)
        S.write_formula(r, 4, "=" + cnt(f',{mon},"<1"') + f"/B{r+1}", pct, v["below1"]["share"])
        S.write_formula(r, 5, "=" + cnt(f',{mon},"<3"') + f"/B{r+1}", pct, v["below3"]["share"])
        S.write(r, 6, rng(v["below3"]["range"], "{:.0%}"), text)
        S.write_formula(r, 7, "=" + cnt(f',{lost},"Yes"') + f"/B{r+1}", pct, v["deficit"]["share"])
        S.write(r, 8, "Observed", text); S.write(r, 9, SRC, text)
    colors(S, "C6:C9")
    S.write(10, 0, "2. The same small and mid-size orchestras over time", h2)
    heads(S, 11, ["Year-end", "sample_size", "Median months", "Under 3 months", "Lost money that year", "Label", "source"])
    for i, y in enumerate(years):
        r, v, a, b = 12 + i, res["trend"]["years"][y], "BCDEF"[i], "GHIJK"[i]
        S.write_number(r, 0, int(y), whole); S.write_formula(r, 1, f"=COUNT('Trend data'!{a}2:{a}{tn+1})", whole, tn)
        S.write_formula(r, 2, f"=MEDIAN('Trend data'!{a}2:{a}{tn+1})", one, v["median"])
        S.write_formula(r, 3, f"=COUNTIF('Trend data'!{a}2:{a}{tn+1},\"<3\")/B{r+1}", pct, v["below3"]["share"])
        S.write_formula(r, 4, f"=SUM('Trend data'!{b}2:{b}{tn+1})/B{r+1}", pct, v["deficit"]["share"])
        S.write(r, 5, "Observed", text); S.write(r, 6, SRC, text)
    S.merge_range(17, 0, 17, 7, "2020 and 2021 are not measured: the IRS files left the needed columns blank for most filings.", note)
    ch = book.add_chart({"type": "column"})
    ch.add_series({"name": "Median months", "categories": "=Summary!$A$13:$A$17", "values": "=Summary!$C$13:$C$17", "fill": {"color": "#2A78D6"}, "gap": 80, "data_labels": {"value": True, "num_format": "0.0"}})
    ch.set_title({"name": "Median months of spendable money, same orchestras", "name_font": {"size": 12}}); ch.set_legend({"none": True}); ch.set_y_axis({"min": 0, "major_gridlines": {"visible": True, "line": {"color": "#E5E8EE"}}}); ch.set_size({"width": 640, "height": 300})
    S.insert_chart(29, 0, ch)
    S.write(19, 0, "3. What changed between 2022 and 2024", h2)
    heads(S, 20, ["Measure", "sample_size", "Value", "Label", "source"])
    q = res["since_2022"]
    for i, (k, v) in enumerate([("Orchestras whose months fell", q["months_fell"]["share"]), ("Orchestras whose spendable dollars fell", q["spendable_fell"]["share"]), ("Median change in spending", q["spending_change"]), ("Median change in gifts and grants", q["gifts_change"]), ("Median change in ticket and program income", q["ticket_change"])]):
        S.write(21 + i, 0, k, text); S.write_number(21 + i, 1, res["trend"]["n"], whole); S.write_number(21 + i, 2, v, pct); S.write(21 + i, 3, "Observed", text); S.write(21 + i, 4, SRC, text)
    S.set_column(0, 0, 44); S.set_column(1, 8, 16); S.set_column(9, 9, 42)

    # Stress
    X.write(0, 0, "If gifts fell and nothing else changed", title)
    X.merge_range(1, 0, 1, 6, "Simulated. Share of orchestras whose spendable money would run out. No cost cuts, no emergency gifts, no loans.", note)
    heads(X, 3, ["Yearly expenses", "Fall in gifts", "sample_size", "Run out within 12 months", "95% range", "Run out within 24 months", "95% range", "Label", "source"])
    r = 4
    for g, cuts in res["stress"].items():
        for c, v in cuts.items():
            X.write(r, 0, g, text); X.write_number(r, 1, int(c) / 100, pct); X.write_number(r, 2, v["12"]["n"], whole)
            X.write_number(r, 3, v["12"]["share"], pct); X.write(r, 4, rng(v["12"]["range"], "{:.0%}"), text)
            X.write_number(r, 5, v["24"]["share"], pct); X.write(r, 6, rng(v["24"]["range"], "{:.0%}"), text); X.write(r, 7, "Simulated", text); X.write(r, 8, "Calculated from " + SRC, text); r += 1
    X.conditional_format(4, 3, r - 1, 3, {"type": "data_bar", "bar_color": "#9EC5F4"}); X.conditional_format(4, 5, r - 1, 5, {"type": "data_bar", "bar_color": "#9EC5F4"})
    X.set_column(0, 0, 22); X.set_column(1, 7, 16); X.set_column(8, 8, 52)

    # Checks
    C.write(0, 0, "Does the answer hold up?", title)
    C.write(2, 0, "Other ways to measure the same orchestras", h2)
    heads(C, 3, ["Method", "sample_size", "Median months", "Under 3 months", "Label", "source"])
    for i, (k, v) in enumerate(res["methods"].items(), 4):
        C.write(i, 0, k, text); C.write_number(i, 1, v["below3"]["n"], whole); C.write_number(i, 2, v["median"], one); C.write_number(i, 3, v["below3"]["share"], pct); C.write(i, 4, "Observed", text); C.write(i, 5, SRC, text)
    for i, (k, v) in enumerate([("Without a related organization", res["no_related"]), ("With a related organization, such as a foundation", res["has_related"])], 8):
        C.write(i, 0, k, text); C.write_number(i, 1, v["n"], whole); C.write_number(i, 2, v["median"], one); C.write_number(i, 3, v["below3"]["share"], pct); C.write(i, 4, "Observed", text); C.write(i, 5, SRC, text)
    C.write(11, 0, "Did low months in 2022 predict spending cuts by 2024? No clear link.", h2)
    heads(C, 12, ["Months in 2022", "sample_size", "Cut spending 10% or more", "95% range", "Label", "source"])
    for i, (k, v) in enumerate(res["check"].items(), 13):
        C.write(i, 0, k, text); C.write_number(i, 1, v["n"], whole); C.write_number(i, 2, v["share"], pct); C.write(i, 3, rng(v["range"], "{:.0%}"), text); C.write(i, 4, "Observed", text); C.write(i, 5, SRC, text)
    C.write(17, 0, "Who was counted", h2)
    heads(C, 18, ["Group", "Organizations", "Label", "source"])
    k = res["kinds"]
    for i, (a, b) in enumerate([("Orchestras measured", res["measured"]), ("Orchestras not measured (restricted money not separated)", res["unmeasured"]), ("Youth orchestras, left out", k["Youth orchestra"]), ("Foundations, guilds and friends, left out", k["Support group"]), ("Other music groups, left out", k["Other"])], 19):
        C.write(i, 0, a, text); C.write_number(i, 1, b, whole); C.write(i, 2, "Judged by name" if i > 20 else "Observed", text); C.write(i, 3, SRC, text)
    C.write(25, 0, "Look healthy, but aren't liquid", h2)
    C.merge_range(26, 0, 26, 5, f"Of {res['hidden']['n']} small and mid-size orchestras with total net assets worth 6 months or more, {res['hidden']['k']} ({res['hidden']['share']:.0%}) had under 3 months they could spend.", note)
    C.set_column(0, 0, 54); C.set_column(1, 4, 18); C.set_column(5, 5, 42)

    M.write(0, 0, "Sources and method", title)
    heads(M, 2, ["Label", "What it gave", "Source", "Link"])
    for i, (a, b, c, u) in enumerate(SOURCES, 3):
        M.write(i, 0, a, wrap); M.write(i, 1, b, wrap); M.write(i, 2, c, wrap); M.write_url(i, 3, u, link)
    for i, t in enumerate(METHOD, 9): M.merge_range(i, 0, i, 3, t, note); M.set_row(i, 30)
    M.set_column(0, 0, 14); M.set_column(1, 2, 52); M.set_column(3, 3, 70)
    book.close()


if __name__ == "__main__":
    build(); print("Saved", OUT)
