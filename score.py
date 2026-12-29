"""Step 2. Turn filings into months of spendable money, then test the result.

Run: .venv/bin/python score.py      writes data/results.json and data/orchestras.csv
"""
import csv, json, random, re, statistics as st
from math import sqrt
from collect import ROOT

SINCE = "202306"          # a "latest" filing must end June 2023 or later
BANDS = [("Under $1M", 1e6), ("$1M to $5M", 5e6), ("$5M and over", 1e15)]
SMALL_MID = ["Under $1M", "$1M to $5M"]
CUTS = [0.1, 0.2, 0.3]
SUPPORT = re.compile(r"FOUNDATION|ENDOWMENT|GUILD|FRIENDS|TRUST|SUPPORTERS|THE SYMPHONY FUND|SYMPHONY HALL")
YOUTH = re.compile(r"YOUTH|YOUNG (?:ARTISTS|PEOPLE|MUSICIANS)|JUNIOR SYMPHONY|\bKIDS\b|STUDENT ORCH|STRING ACADEMY")
SMALL_ENSEMBLE = re.compile(r"CHAMBER (?:MUSIC|PLAYERS|ENSEMBLE)")
NAMED = re.compile(r"SYMPH|ORCH|PHILH|SINFON|CHAMBER|POPS")
# Judged by hand from the name: performing orchestras the rules above would miss, and one friends' group that runs the orchestra itself.
ORCHESTRAS = {"THE MUSICAL ARTS ASSOCIATION", "CITYMUSIC CLEVELAND", "NEW YORK CLASSICAL PLAYERS INC", "COLUMBUS PRO MUSICA INC",
              "MUSICAL ASSOCIATES OF CENTRAL NEW YORK INC", "MUSIC CENTER OF SOUTH CENTRAL MICHIGAN", "DAYTON PERFORMING ARTS ALLIANCE",
              "SACRAMENTO REGION PERFORMING ARTS ALLIANCE", "GOLDEN STATE POPS ORCHESTRA-FRIENDS OF THE GSPO", "FRIENDS OF THE OCEAN CITY POPS INC",
              "CARROLL SYMPHONY ORCHESTRA FOUNDATION INC"}
OTHER = {"FRIENDS OF CHAMBER MUSIC", "MUSICIANS OF THE SAN FRANCISCO SYMPHONY", "PEOPLES SYMPHONY CONCERTS",
         "PHILHARMONIC SOCIETY OF ORANGE COUNTY", "DAYTONA BEACH SYMPHONY SOCIETY INC", "SEATTLE JAZZ ORCHESTRA"}  # presenters and other groups, not orchestras
HELPERS = {"SANTA ROSA SYMPHONY LEAGUE", "JACKSON SYMPHONY LEAGUE INC"}  # volunteer groups beside an orchestra that files on its own


def kind(name):
    name = name.strip()
    if name in ORCHESTRAS: return "Orchestra"
    if name in OTHER or SMALL_ENSEMBLE.search(name): return "Other"
    if name in HELPERS or SUPPORT.search(name): return "Support group"
    if YOUTH.search(name): return "Youth orchestra"
    return "Orchestra" if NAMED.search(name) else "Other"


def num(x):
    return float(x or 0)


def measure(r):
    """Months of spendable money. None means the filing doesn't separate restricted money, so it isn't measured."""
    v = {k: num(x) for k, x in r.items() if k not in ("ein", "tax_pd", "reltdorgcd", "ceaseoperationscd")}
    monthly = (v["totfuncexpns"] - v["deprcatndepletn"]) / 12
    parts = v["unrstrctnetasstsend"] + v["temprstrctnetasstsend"] + v["permrstrctnetasstsend"]
    if monthly <= 0 or parts == 0 or abs(parts - v["totnetassetend"]) > max(5, 0.01 * abs(v["totnetassetend"])):
        return None
    building = v["lndbldgsequipend"] - v["txexmptbndsend"] - v["secrdmrtgsend"]
    spendable = v["unrstrctnetasstsend"] - building
    return {"spendable": spendable, "months": spendable / monthly, "cash_months": (v["nonintcashend"] + v["svngstempinvend"]) / monthly,
            "net_months": v["totnetassetend"] / monthly, "expenses": v["totfuncexpns"], "cash_expenses": monthly * 12, "revenue": v["totrevenue"],
            "gifts": v["totcntrbgfts"], "tickets": v["totprgmrevnue"], "restricted": parts - v["unrstrctnetasstsend"], "net_assets": v["totnetassetend"]}


def band(expenses):
    return next(name for name, top in BANDS if expenses < top)


def runway(m, cut):
    """Simulated: gifts fall by `cut`, everything else repeats the latest year. Months until spendable money is gone; None = no yearly gap."""
    gap = m["cash_expenses"] - (m["revenue"] - cut * m["gifts"])
    if gap <= 0:
        return None
    return max(0.0, m["spendable"]) / (gap / 12)


def wilson(k, n, z=1.96):
    if not n: return [None, None]
    p, d = k / n, 1 + z * z / n
    c, h = p + z * z / (2 * n), z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [(c - h) / d, (c + h) / d]


def median_range(xs, reps=2000, seed=7):
    rng = random.Random(seed)
    meds = sorted(st.median(rng.choices(xs, k=len(xs))) for _ in range(reps))
    return [meds[int(reps * .025)], meds[int(reps * .975)]]


def share(xs, test):
    k = sum(map(test, xs))
    return {"k": k, "n": len(xs), "share": k / len(xs) if xs else None, "range": wilson(k, len(xs))}


def summary(rows):
    mo = [r["months"] for r in rows]
    q = st.quantiles(mo, n=4)
    return {"n": len(rows), "median": st.median(mo), "median_range": median_range(mo), "q1": q[0], "q3": q[2], "mean": st.mean(mo),
            "below0": share(mo, lambda x: x < 0), "below1": share(mo, lambda x: x < 1), "below3": share(mo, lambda x: x < 3),
            "cash_median": st.median(r["cash_months"] for r in rows), "net_median": st.median(r["net_months"] for r in rows),
            "deficit": share(rows, lambda r: r["revenue"] < r["expenses"]), "gift_share": st.median(r["gifts"] / r["revenue"] for r in rows if r["revenue"] > 0)}


def load():
    orgs = {o["EIN"]: o for o in csv.DictReader(open(ROOT / "data/orgs.csv"))}
    history = {}
    for r in csv.DictReader(open(ROOT / "data/filings.csv")):
        history.setdefault(r["ein"], {})[r["tax_pd"]] = r
    return orgs, history


def main():
    orgs, history = load()
    counts, latest, unmeasured, series = {}, [], [], {}
    for ein, h in history.items():
        k = kind(orgs[ein]["NAME"])
        if k == "Orchestra":
            series[ein] = {int(p[:4]): m for p, r in sorted(h.items()) if (m := measure(r))}
        last = max(h)
        if last < SINCE: continue
        counts[k] = counts.get(k, 0) + 1
        if k != "Orchestra": continue
        m = measure(h[last])
        base = {"ein": ein, "name": orgs[ein]["NAME"].strip(), "city": orgs[ein]["CITY"], "state": orgs[ein]["STATE"], "year_end": last, "related": h[last]["reltdorgcd"] == "Y"}
        if m is None:
            unmeasured.append({**base, "retained": num(h[last]["retainedearnend"]) != 0}); continue
        latest.append({**base, "band": band(m["expenses"]), **m, **{f"run{int(c*100)}": runway(m, c) for c in CUTS}})
    latest.sort(key=lambda r: r["name"])
    main_group = [r for r in latest if r["band"] in SMALL_MID]
    res = {"kinds": counts, "measured": len(latest), "unmeasured": len(unmeasured), "unmeasured_names": [u["name"] for u in unmeasured],
           "small_mid": summary(main_group), "bands": {b: summary([r for r in latest if r["band"] == b]) for b, _ in BANDS}}
    res["no_related"] = summary([r for r in main_group if not r["related"]])
    res["has_related"] = summary([r for r in main_group if r["related"]])
    # Stress test (simulated): how many run out inside 12 and 24 months
    res["stress"] = {b: {str(int(c * 100)): {f"{t}": share(rows, lambda r: r[f"run{int(c*100)}"] is not None and r[f"run{int(c*100)}"] < t) for t in (12, 24)}
                         for c in CUTS} for b, rows in [("Small and mid-size", main_group)] + [(b, [r for r in latest if r["band"] == b]) for b, _ in BANDS]}
    # Same orchestras every year, so the trend isn't caused by different groups filing
    years = [2018, 2019, 2022, 2023, 2024]  # the IRS files left the needed columns blank for most 2020 and 2021 year-ends
    same = [e for e, s in series.items() if all(y in s for y in years) and s[2024]["expenses"] < 5e6]
    res["trend"] = {"n": len(same), "years": {y: {"median": st.median(series[e][y]["months"] for e in same), "below3": share([series[e][y]["months"] for e in same], lambda x: x < 3),
                    "deficit": share([series[e][y] for e in same], lambda m: m["revenue"] < m["expenses"])} for y in years}}
    both = [(series[e][2022], series[e][2024]) for e in same]
    res["since_2022"] = {"months_fell": share(both, lambda p: p[1]["months"] < p[0]["months"]), "spendable_fell": share(both, lambda p: p[1]["spendable"] < p[0]["spendable"]),
                         "spending_change": st.median(b["expenses"] / a["expenses"] - 1 for a, b in both), "gifts_change": st.median(b["gifts"] / a["gifts"] - 1 for a, b in both if a["gifts"] > 0),
                         "ticket_change": st.median(b["tickets"] / a["tickets"] - 1 for a, b in both if a["tickets"] > 0)}
    # Three other ways to measure the same group, to see whether the answer depends on the method
    raw = {r["ein"]: history[r["ein"]][r["year_end"]] for r in main_group}
    other = {"Main measure": lambda r: r["months"], "Don't subtract buildings": lambda r: num(raw[r["ein"]]["unrstrctnetasstsend"]) / r["cash_expenses"] * 12,
             "Add back other loans of building owners": lambda r: (r["spendable"] + (num(raw[r["ein"]]["unsecurednotesend"]) if num(raw[r["ein"]]["lndbldgsequipend"]) > 0 else 0)) / r["cash_expenses"] * 12,
             "Cash and savings only": lambda r: r["cash_months"]}
    res["methods"] = {k: {"median": st.median(map(f, main_group)), "below3": share(list(map(f, main_group)), lambda x: x < 3)} for k, f in other.items()}
    res["hidden"] = share([r for r in main_group if r["net_months"] >= 6], lambda r: r["months"] < 3)
    # Does the measure mean anything? Low months in 2022 against spending cuts by 2024
    test = [(s[2022]["months"], s[2024]["expenses"] / s[2022]["expenses"] - 1) for s in series.values() if 2022 in s and 2024 in s and s[2022]["expenses"] < 5e6]
    groups = [("Under 3 months", lambda m: m < 3), ("3 to 6 months", lambda m: 3 <= m < 6), ("6 months or more", lambda m: m >= 6)]
    res["check"] = {g: {**share([c for m, c in test if f(m)], lambda c: c <= -.1), "median_change": st.median(c for m, c in test if f(m))} for g, f in groups}
    (ROOT / "data/results.json").write_text(json.dumps(res, indent=1))
    with open(ROOT / "data/orchestras.csv", "w", newline="") as f:
        w = csv.DictWriter(f, latest[0].keys()); w.writeheader(); w.writerows(latest)
    with open(ROOT / "data/trend.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["ein", "name", "year", "months", "revenue", "expenses"])
        w.writerows([e, orgs[e]["NAME"].strip(), y, series[e][y]["months"], series[e][y]["revenue"], series[e][y]["expenses"]] for e in sorted(same) for y in years)
    return res, latest


if __name__ == "__main__":
    res, latest = main()
    print(json.dumps({k: v for k, v in res.items() if k != "unmeasured_names"}, indent=None, default=lambda x: x))
