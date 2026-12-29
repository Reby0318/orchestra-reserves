"""Step 4. Write outputs/ORCHESTRA_RESERVES_REPORT.md. Every number is filled in from data/results.json.

Run: .venv/bin/python report.py
"""
import json
from collect import ROOT

p = lambda x: f"{x:.0%}"
m = lambda x: f"{x:.1f}"


def main():
    r = json.loads((ROOT / "data/results.json").read_text())
    s, y, b, q = r["small_mid"], r["trend"]["years"], r["bands"], r["since_2022"]
    st, ck, me = r["stress"]["Small and mid-size"], r["check"], r["methods"]
    rows = "\n".join(f"| {k} | {v['n']} | {m(v['median'])} | {p(v['below1']['share'])} | {p(v['below3']['share'])} | {p(v['deficit']['share'])} |" for k, v in b.items())
    years = "\n".join(f"| {k} | {m(v['median'])} | {p(v['below3']['share'])} | {p(v['deficit']['share'])} |" for k, v in y.items())
    text = f"""# The pandemic cushion is shrinking
### How long could small and mid-size US orchestras last on money they are free to spend?

**The typical orchestra could pay about {m(s['median'])} months of bills if no new money came in. More than a third ({p(s['below3']['share'])}) could not pay three.**

The same {r['trend']['n']} orchestras went from {m(y['2019']['median'])} months in 2019 to {m(y['2022']['median'])} in 2022, then down to {m(y['2024']['median'])} in 2024. They are still better off than before the pandemic, but {p(y['2024']['deficit']['share'])} spent more than they took in during 2024, against {p(y['2022']['deficit']['share'])} in 2022.

## Where they stand
*Observed. Source: IRS Form 990 extracts. Latest filing for each orchestra, year-ends June 2023 to 2025.*

| Yearly expenses | sample_size | Median months | Under 1 month | Under 3 months | Lost money that year |
|---|---|---|---|---|---|
{rows}

The bigger the budget, the shorter the cushion. A likely reason is that bigger orchestras carry more permanent staff and contracts, but this data can't confirm it.

## The same {r['trend']['n']} orchestras over time
*Observed. sample_size {r['trend']['n']}. Source: IRS Form 990 extracts.*

| Year-end | Median months | Under 3 months | Lost money that year |
|---|---|---|---|
{years}

2020 and 2021 are missing because the IRS files left the needed columns blank for most filings.

**What changed after 2022:** the typical orchestra's spending rose {p(q['spending_change'])} and its gifts and grants fell {p(-q['gifts_change'])}. Ticket and program income rose {p(q['ticket_change'])}, but from a low pandemic base. Months fell at {p(q['months_fell']['share'])} of orchestras, while actual spendable dollars fell at {p(q['spendable_fell']['share'])}. So higher costs, not just lost savings, are shortening the cushion.

## If gifts fell
*Simulated. sample_size {s['n']}. Everything else stays the same, and nobody cuts costs or borrows.*

| Gifts and grants fall by | Out of spendable money in 12 months | In 24 months |
|---|---|---|
| 10% | {p(st['10']['12']['share'])} | {p(st['10']['24']['share'])} |
| 20% | {p(st['20']['12']['share'])} | {p(st['20']['24']['share'])} |
| 30% | {p(st['30']['12']['share'])} | {p(st['30']['24']['share'])} |

Real orchestras would act before then. Read this as how soon a board would have to decide something.

## Wealthy on paper
Of {r['hidden']['n']} orchestras whose total net assets were worth six months or more, {r['hidden']['k']} ({p(r['hidden']['share'])}) had under three months they could spend. The rest was tied up in buildings or in gifts with conditions.

## What I would do
| Who | Action | Why |
|---|---|---|
| **Boards** | Put "months of spendable money" on the first page of every finance report | Total net assets can hide a shortage |
| **Executive directors** | Set a floor, such as three months, and agree in advance what happens below it | The stress test shows how little time some would have |
| **Funders** | Give part of each grant without conditions, or as a reserve | Only unrestricted money pays any bill |
| **Orchestra associations** | Publish this measure yearly by size | The earlier public study I found stops at 2019 |

Three to six months is a common rule of thumb, not a proven safety line.

## How far to trust this
- **The method matters.** Counting only cash gives {m(me['Cash and savings only']['median'])} months. Leaving buildings in gives {m(me["Don't subtract buildings"]['median'])}. The share under three months runs from {p(me["Don't subtract buildings"]['below3']['share'])} to {p(me['Cash and savings only']['below3']['share'])}.
- **Low months did not clearly predict cuts.** Of orchestras under three months in 2022, {p(ck['Under 3 months']['share'])} had cut spending by 10% or more by 2024, against {p(ck['6 months or more']['share'])} of those with six months or more. The ranges overlap, so that gap could be chance. The measure describes a cushion. It does not forecast closure.
- **Closed orchestras are partly missing.** The IRS list shows current nonprofits, so the real picture may be worse.
- **{r['unmeasured']} orchestras are not measured** because their filings don't separate restricted money. Very small groups file a shorter form and are not included.
- **Some orchestras keep savings in a separate foundation.** Without any orchestra that reports a related organization, the median is {m(r['no_related']['median'])} months.
- **Audits can differ from tax filings.** For the Phoenix Symphony, [one analysis](https://wford.substack.com/p/on-the-brink) reports unrestricted net assets of -$18.2 million, while the IRS file shows about $2.0 million for the year ending June 2024. I couldn't explain the gap. Phoenix is over $5 million, so it isn't in the main result.
- **Which groups count as orchestras** was judged from their names.

## What was already known
SMU DataArts found that orchestras averaged [0.7 to 1.5 months of working capital from 2016 to 2019](https://culturaldata.org/reports/working-capital/trend-tables/). Its formula is stricter and it reports averages, so the numbers can't be compared directly. This study adds later years, the typical (median) orchestra, and a split by size. I found no newer study with that split, which doesn't prove none exists.

Every number here is in [the workbook](orchestra_reserves.xlsx).
"""
    (ROOT / "outputs/ORCHESTRA_RESERVES_REPORT.md").write_text(text)


if __name__ == "__main__":
    main(); print("Saved report")
