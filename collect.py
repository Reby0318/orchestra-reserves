"""Step 1. Keep every US symphony orchestra's Form 990 rows from the IRS public files.

Run: .venv/bin/python collect.py            (downloads about 800 MB to a temporary folder, keeps under 2 MB)
     .venv/bin/python collect.py FOLDER     (reuse files already downloaded: eo1.csv..eo4.csv and z/18.zip..z/25.zip)
No key or account is needed.
"""
import csv, io, sys, tempfile, urllib.request, zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parent
IRS = "https://www.irs.gov/pub/irs-soi/"
YEARS = range(18, 26)
FIELDS = ("ein tax_pd reltdorgcd ceaseoperationscd totcntrbgfts totprgmrevnue invstmntinc netgnls totrevenue deprcatndepletn totfuncexpns "
          "nonintcashend svngstempinvend lndbldgsequipend invstmntsend invstmntsothrend totassetsend deferedrevnuend txexmptbndsend secrdmrtgsend unsecurednotesend totliabend "
          "unrstrctnetasstsend temprstrctnetasstsend permrstrctnetasstsend capitalstktrstend paidinsurplusend retainedearnend totnetassetend").split()


def fetch(job):
    url, path = job
    if not path.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "orchestra-reserves-study/1.0"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)


def orchestras(path):
    with open(path, encoding="latin1", newline="") as f:
        return [{k: x[k] for k in ("EIN", "NAME", "CITY", "STATE", "RULING", "NTEE_CD", "REVENUE_AMT")}
                for x in csv.DictReader(f) if (x.get("NTEE_CD") or "").startswith("A69")]


def filings(job):
    path, year, eins = job
    z, out = zipfile.ZipFile(path), []
    with io.TextIOWrapper(z.open(z.namelist()[0]), encoding="latin1", newline="") as f:
        head = f.readline()
        sep = "," if head.count(",") > head.count(" ") else " "
        cols = [c.strip().strip('"').lower() for c in head.split(sep)]
        cols = ["tax_pd" if c in ("tax_prd", "taxpd") else c for c in cols]
        at = {c: cols.index(c) for c in FIELDS}
        for row in csv.reader(f, delimiter=sep):
            if len(row) > at["ein"] and row[at["ein"]].zfill(9) in eins:
                out.append({**{c: row[i].strip() for c, i in at.items()}, "ein": row[at["ein"]].zfill(9), "extract": 2000 + year})
    return out


def save(name, rows):
    with open(ROOT / "data" / name, "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader(), w.writerows(rows)


def main(folder):
    (folder / "z").mkdir(exist_ok=True)
    lists = [folder / f"eo{r}.csv" for r in "1234"]
    zips = [folder / "z" / f"{y}.zip" for y in YEARS]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, [(IRS + p.name, p) for p in lists] + [(f"{IRS}{y}eoextract990.zip", p) for y, p in zip(YEARS, zips)]))
    with ProcessPoolExecutor(4) as pool:
        orgs = sorted((o for part in pool.map(orchestras, lists) for o in part), key=lambda o: o["EIN"])
        eins = {o["EIN"] for o in orgs}
        rows = [r for part in pool.map(filings, [(p, y, eins) for y, p in zip(YEARS, zips)]) for r in part]
    latest = {}  # one row per orchestra and year-end: the newest IRS file wins
    for r in sorted(rows, key=lambda r: r["extract"]):
        old = latest.get((r["ein"], r["tax_pd"]))
        split = any(float(r[c] or 0) for c in ("unrstrctnetasstsend", "temprstrctnetasstsend", "permrstrctnetasstsend"))
        if old is None or split:  # some 2020-2022 files left the restricted-money columns blank: don't overwrite good rows with them
            latest[r["ein"], r["tax_pd"]] = r
    save("orgs.csv", orgs), save("filings.csv", sorted(latest.values(), key=lambda r: (r["ein"], r["tax_pd"])))
    print(f"{len(orgs)} organizations coded as symphony orchestras, {len(latest)} filings from {len({e for e, _ in latest})} of them")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory() as t:
            main(Path(t))
