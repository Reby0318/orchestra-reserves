"""Step 5. Build outputs/DASHBOARD.html, one file that opens without internet.

Run: .venv/bin/python dashboard.py
"""
import csv, json
from collect import ROOT

PAGE = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>How long could an orchestra last?</title>
<style>
:root{color-scheme:light;--page:#f6f6f4;--card:#fff;--ink:#191919;--soft:#5f5f5f;--line:#e3e3df;--blue:#257de0;--pale:#e8f1fc}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--page:#111;--card:#191919;--ink:#efefef;--soft:#a6a6a6;--line:#333;--blue:#338ced;--pale:#1b2a3b}}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--ink);font:16px/1.5 system-ui,sans-serif}
main{max-width:1040px;margin:auto;padding:40px 16px}h1{font-size:clamp(28px,5vw,42px);line-height:1.12;margin:0 0 12px;max-width:20ch}h2{font-size:20px;margin:0 0 4px}
p{margin:0 0 12px;max-width:68ch}.soft{color:var(--soft);font-size:14px}section{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px;margin-top:16px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:16px;margin-top:24px}.tiles section{margin:0}.big{font-size:40px;font-weight:650;line-height:1.1}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}.two section{min-width:0}svg{width:100%;height:auto;display:block}svg text{fill:var(--ink);font-size:14px}svg .s{fill:var(--soft)}
.bar{fill:var(--blue)}.hit{fill:transparent}.hit:hover+.bar,.bar:hover{opacity:.8}
label{display:block;font-size:14px;margin:8px 0 4px}input,select{font:inherit;color:inherit;background:var(--card);border:1px solid var(--soft);border-radius:8px;padding:8px 10px;width:100%;min-height:44px}
:focus-visible{outline:3px solid var(--blue);outline-offset:2px}.fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:4px 16px}
output{display:block;background:var(--pale);border-radius:8px;padding:14px;margin-top:16px}.row{display:grid;grid-template-columns:120px 1fr 48px;gap:10px;align-items:center;margin:8px 0}.track{height:18px}.fill{height:18px;background:var(--blue);border-radius:0 4px 4px 0}
.scroll{overflow-x:auto;max-height:420px}table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:8px 10px;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap}th:first-child,td:first-child{text-align:left;white-space:normal;min-width:180px}th{position:sticky;top:0;background:var(--card)}a{color:var(--blue)}
#tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--card);padding:6px 10px;border-radius:6px;font-size:13px;display:none;z-index:5}
.fill{transition:width .7s cubic-bezier(.2,.7,.2,1)}#trend .bar{transform-box:fill-box;transform-origin:bottom;transition:transform .7s cubic-bezier(.2,.7,.2,1);transition-delay:calc(var(--i)*.12s)}#trend .v{transition:opacity .4s;transition-delay:calc(var(--i)*.12s + .5s)}
.wait .fill{width:0!important}.wait .bar{transform:scaleY(0)}.wait .v{opacity:0}
.months{display:grid;grid-template-columns:repeat(12,1fr);gap:4px;margin:16px 0 4px}.months div{height:36px;border-radius:5px;background:var(--line);overflow:hidden}.months i{display:block;height:100%;background:var(--blue);transform:scaleX(0);transform-origin:left;transition:transform .16s linear}
.scale{display:flex;justify-content:space-between;margin:0;max-width:none}
@media(prefers-reduced-motion:reduce){.fill,.bar,.v,.months i{transition:none!important}}
</style></head><body><main>
<h1>The pandemic cushion is shrinking</h1>
<p>If no new money came in, how many months could a US orchestra pay its bills from money it is free to spend? Based on public tax filings from <b id="n"></b> orchestras spending under $5 million a year.</p>
<div class="tiles" id="tiles"></div>
<div class="two"><section><h2>Same orchestras, year by year</h2><p class="soft" id="tn"></p><div id="trend"></div></section>
<section><h2>Bigger orchestras have less room</h2><p class="soft">Share with under 3 months. Observed, latest filing.</p><div id="size"></div>
<h2 style="margin-top:24px">If gifts fell</h2><p class="soft">Simulated. Share of orchestras under $5 million that would run out if nothing else changed.</p>
<label for="cut">Gifts and grants fall by</label><select id="cut"><option value="10">10%</option><option value="20" selected>20%</option><option value="30">30%</option></select><div id="stress" aria-live="polite"></div></section></div>
<section><h2>Check your own orchestra</h2><p class="soft">Take these from your latest balance sheet and budget. Nothing you type leaves this page.</p>
<div class="fields" id="calc"></div><div class="months" id="months" aria-hidden="true"></div><p class="soft scale" aria-hidden="true"><span>Month 1</span><span>Month 12</span></p><output id="ans" aria-live="polite"></output></section>
<section><h2>Look up an orchestra</h2><p class="soft">Taken straight from tax filings. A low or negative number means money is tied up or owed. It doesn't mean the orchestra is closing. Names link to the filing.</p>
<label for="find">Name, city or state</label><input id="find" type="search" placeholder="For example, Santa Rosa"><p class="soft" id="count" aria-live="polite" style="margin-top:8px"></p>
<div class="scroll" tabindex="0" aria-label="Orchestra table"><table><thead><tr><th>Orchestra</th><th>State</th><th>Year end</th><th>Yearly expenses</th><th>Months, spendable</th><th>Months, cash</th></tr></thead><tbody id="rows"></tbody></table></div></section>
<section><h2>What this can't tell you</h2><p>It isn't a forecast: low months in 2022 did not clearly predict spending cuts by 2024. Orchestras that already closed are partly missing. Money kept in a separate foundation isn't counted. Tax filings can differ from audits.</p>
<p class="soft">Source: IRS Form 990 yearly extracts, 2018 to 2025. Months = (net assets without donor restrictions − buildings + mortgages and bonds) ÷ monthly expenses without depreciation. Three to six months is a common rule of thumb. <a href="https://github.com/Reby0318/orchestra-reserves/blob/main/outputs/ORCHESTRA_RESERVES_REPORT.md">Report</a> · <a href="orchestra_reserves.xlsx">Workbook</a></p></section>
</main><div id="tip"></div><script>
const R=/*RES*/,O=/*ORCH*/;const $=i=>document.getElementById(i),pc=x=>Math.round(x*100)+'%',mo=x=>x.toFixed(1),usd=x=>'$'+Math.round(x).toLocaleString('en-US');
const Y=R.trend.years,S=R.small_mid;$('n').textContent=S.n;
$('tiles').innerHTML=[[mo(S.median),'months: the typical orchestra'],[pc(S.below3.share),'have under 3 months'],[pc(Y[2024].deficit.share),'lost money in 2024, up from '+pc(Y[2022].deficit.share)+' in 2022']].map(t=>`<section><div class="big">${t[0]}</div><div>${t[1]}</div></section>`).join('');
$('tn').textContent=`Median months. Observed, the same ${R.trend.n} orchestras each year. The IRS files have gaps for 2020 and 2021.`;
(()=>{const ys=[2018,2019,2020,2021,2022,2023,2024],h=v=>v*24;let s='';for(const g of[0,2,4,6])s+=`<line x1="28" x2="440" y1="${220-h(g)}" y2="${220-h(g)}" stroke="var(--line)"/><text class="s" x="0" y="${225-h(g)}">${g}</text>`;
ys.forEach((y,i)=>{const x=40+i*57,v=Y[y];s+=`<text class="s" x="${x+18}" y="242" text-anchor="middle">${y}</text>`;if(v){const H=h(v.median),t=220-H;s+=`<rect class="hit" x="${x-8}" y="30" width="52" height="190" data-t="${y}: ${mo(v.median)} months. ${pc(v.below3.share)} under 3 months, ${pc(v.deficit.share)} lost money"/><path class="bar" style="--i:${i}" data-t="${y}: ${mo(v.median)} months. ${pc(v.below3.share)} under 3 months, ${pc(v.deficit.share)} lost money" d="M${x} 220V${t+4}q0-4 4-4h28q4 0 4 4V220z"/><text class="v" style="--i:${i}" x="${x+18}" y="${t-7}" text-anchor="middle">${mo(v.median)}</text>`}});
$('trend').innerHTML=`<svg viewBox="0 0 445 250" role="img" aria-label="Median months: ${Object.keys(Y).map(y=>y+' '+mo(Y[y].median)).join(', ')}">${s}</svg>`})();
const bars=a=>a.map(([l,v])=>`<div class="row" data-t="${l}: ${pc(v)}"><span>${l}</span><div class="track"><div class="fill" style="width:${v*100}%"></div></div><b>${pc(v)}</b></div>`).join('');
$('size').innerHTML=bars(Object.entries(R.bands).map(([k,v])=>[k,v.below3.share]));
const stress=()=>{const v=R.stress['Small and mid-size'][$('cut').value];$('stress').innerHTML=bars([['In 12 months',v[12].share],['In 24 months',v[24].share]])};$('cut').onchange=()=>{const old=[...document.querySelectorAll('#stress .fill')].map(f=>f.style.width);stress();const now=[...document.querySelectorAll('#stress .fill')],to=now.map(f=>f.style.width);now.forEach((f,i)=>{f.style.transition='none';f.style.width=old[i];f.offsetWidth;f.style.transition='';f.style.width=to[i]})};stress();
const F=[['u','Net assets without donor restrictions',600000],['b','Buildings and equipment, after depreciation',150000],['d','Mortgages and bonds on them',50000],['e','Yearly expenses',1500000],['p','Depreciation in those expenses',30000]];
$('calc').innerHTML=F.map(f=>`<div><label for="${f[0]}">${f[1]} ($)</label><input id="${f[0]}" type="number" step="1000" value="${f[2]}"></div>`).join('');
const sm=O.filter(o=>o[4]<5e6).map(o=>o[5]);
$('months').innerHTML='<div><i></i></div>'.repeat(12);let shown=0;
// One box per month. Boxes fill in order when months go up and empty in reverse when they go down.
const months=m=>{const now=Math.max(0,Math.min(12,m)),up=now>=shown;[...$('months').querySelectorAll('i')].forEach((b,i)=>{b.style.transitionDelay=Math.max(0,up?i-Math.floor(shown):Math.ceil(shown)-1-i)*.09+'s';b.style.transform=`scaleX(${Math.max(0,Math.min(1,now-i))})`});shown=now};
const calc=()=>{const v=k=>+$(k).value||0,c=v('e')-v('p');if(c<=0){$('ans').textContent='Enter yearly expenses larger than depreciation.';months(0);return}const s=v('u')-v('b')+v('d'),m=s/(c/12),r=sm.filter(x=>x<m).length/sm.length;if(ready)months(m);
$('ans').innerHTML=`<b style="font-size:24px">${mo(m)} months</b><br>${usd(s)} you are free to spend. That is more months than ${pc(r)} of orchestras under $5 million.${m<3?` Reaching 3 months would take ${usd(3*c/12-s)} more.`:''}`};
let ready=false;F.forEach(f=>$(f[0]).oninput=()=>{ready=true;calc()});calc();
// Charts draw themselves the first time they are seen. With reduced motion they are simply there.
const still=matchMedia('(prefers-reduced-motion:reduce)').matches||!window.IntersectionObserver,start=e=>{if(e.id==='months'){ready=true;calc()}else e.classList.remove('wait')};
['trend','size','stress','months'].forEach(k=>{const e=$(k);if(still)return start(e);if(k!=='months')e.classList.add('wait');const o=new IntersectionObserver(x=>{if(x.some(v=>v.isIntersecting)){o.disconnect();start(e)}},{threshold:.3});o.observe(e)});
const list=()=>{const q=$('find').value.trim().toLowerCase(),a=O.filter(o=>(o[0]+' '+o[1]+' '+o[2]).toLowerCase().includes(q));$('count').textContent=a.length?`${a.length} of ${O.length} orchestras`:'No match. The orchestra may file a shorter form, or its filing may not separate restricted money.';
$('rows').innerHTML=a.map(o=>`<tr><td><a href="https://projects.propublica.org/nonprofits/organizations/${o[7]}">${o[0].replace(/&/g,'&amp;')}</a></td><td>${o[2]}</td><td>${o[3]}</td><td>${usd(o[4])}</td><td>${mo(o[5])}</td><td>${mo(o[6])}</td></tr>`).join('')};$('find').oninput=list;list();
document.addEventListener('pointermove',e=>{const t=e.target.closest('[data-t]'),b=$('tip');if(!t){b.style.display='none';return}b.textContent=t.dataset.t;b.style.display='block';b.style.left=Math.min(e.clientX+12,innerWidth-b.offsetWidth-8)+'px';b.style.top=e.clientY+14+'px'});
</script></body></html>"""


def main():
    res = json.loads((ROOT / "data/results.json").read_text())
    keep = {k: res[k] for k in ("small_mid", "bands", "stress", "trend")}
    rows = [[r["name"].title(), r["city"].title(), r["state"], f"{r['year_end'][:4]}-{r['year_end'][4:]}", round(float(r["expenses"])), round(float(r["months"]), 3), round(float(r["cash_months"]), 3), int(r["ein"])]
            for r in csv.DictReader(open(ROOT / "data/orchestras.csv"))]
    safe = lambda x: json.dumps(x, separators=(",", ":")).replace("<", "\\u003c")
    (ROOT / "outputs/DASHBOARD.html").write_text(PAGE.replace("/*RES*/", safe(keep)).replace("/*ORCH*/", safe(rows)))


if __name__ == "__main__":
    main(); print("Saved dashboard")
