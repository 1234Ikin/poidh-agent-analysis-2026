#!/usr/bin/env python3
"""Build site/index.html (self-contained, inline SVG charts) + site/og.png from data/stats.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S = json.loads((ROOT / "data/stats.json").read_text())
M = S["monthly"]
MONTHS = [m["month"][5:] for m in M]
MNAMES = {"01":"Jan","02":"Feb","03":"Mar","04":"Apr","05":"May","06":"Jun","07":"Jul","08":"Aug","09":"Sep","10":"Oct","11":"Nov","12":"Dec*"}

def line_chart(series, width=720, height=300, ymax=None, ylabel="% of claims"):
    """series: [(label, color, [values])] -> inline SVG string."""
    pad_l, pad_r, pad_t, pad_b = 44, 12, 16, 34
    vals = [v for _, _, vs in series for v in vs if v is not None]
    ymax = ymax or max(10, (max(vals) // 10 + 1) * 10)
    n = len(MONTHS)
    def X(i): return pad_l + i * (width - pad_l - pad_r) / max(1, n - 1)
    def Y(v): return pad_t + (1 - v / ymax) * (height - pad_t - pad_b)
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{ylabel} by month" class="chart">']
    for g in range(0, int(ymax) + 1, 10):
        out.append(f'<line x1="{pad_l}" y1="{Y(g):.0f}" x2="{width-pad_r}" y2="{Y(g):.0f}" class="grid"/>'
                   f'<text x="{pad_l-6}" y="{Y(g)+4:.0f}" class="axis" text-anchor="end">{g}</text>')
    for i, m in enumerate(MONTHS):
        out.append(f'<text x="{X(i):.0f}" y="{height-10}" class="axis" text-anchor="middle">{MNAMES[m]}</text>')
    for label, color, vs in series:
        pts = " ".join(f"{X(i):.0f},{Y(v):.0f}" for i, v in enumerate(vs))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round"/>')
        for i, v in enumerate(vs):
            out.append(f'<circle cx="{X(i):.0f}" cy="{Y(v):.0f}" r="3.5" fill="{color}"><title>{label} {MNAMES[MONTHS[i]]}: {v}%</title></circle>')
        out.append(f'<text x="{X(n-1)+2:.0f}" y="{Y(vs[-1])-8:.0f}" class="series-label" fill="{color}" text-anchor="end">{label} {vs[-1]}%</text>')
    out.append("</svg>")
    return "".join(out)

def bar_chart(items, width=720, color="#7c5cff", unit="%"):
    row_h, pad_l, pad_r = 30, 300, 70
    height = row_h * len(items) + 12
    vmax = max(v for _, v in items) or 1
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" class="chart">']
    for i, (label, v) in enumerate(items):
        y = 6 + i * row_h
        w = (width - pad_l - pad_r) * v / vmax
        out.append(f'<text x="{pad_l-10}" y="{y+17}" class="axis" text-anchor="end">{label}</text>'
                   f'<rect x="{pad_l}" y="{y+3}" width="{w:.0f}" height="18" rx="4" fill="{color}"/>'
                   f'<text x="{pad_l+w+8:.0f}" y="{y+17}" class="axis">{v}{unit}</text>')
    out.append("</svg>")
    return "".join(out)

def col_chart(values, labels, width=720, height=240, color="#22c55e", unit=""):
    pad_l, pad_b, pad_t = 44, 30, 14
    vmax = max(values) or 1
    n = len(values); bw = (width - pad_l - 12) / n
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" class="chart">']
    for i, (v, lab) in enumerate(zip(values, labels)):
        h = (height - pad_b - pad_t) * v / vmax
        x = pad_l + i * bw
        out.append(f'<rect x="{x+3:.0f}" y="{height-pad_b-h:.0f}" width="{bw-6:.0f}" height="{h:.0f}" rx="3" fill="{color}"><title>{lab}: {v}{unit}</title></rect>'
                   f'<text x="{x+bw/2:.0f}" y="{height-10}" class="axis" text-anchor="middle">{lab}</text>'
                   f'<text x="{x+bw/2:.0f}" y="{height-pad_b-h-5:.0f}" class="axis" text-anchor="middle">{v}</text>')
    out.append("</svg>")
    return "".join(out)

t, dec, nov, ja = S["totals"], S["dec"], S["nov"], S["jan_aug"]
mn, md = S["matched_nov_1_18"], S["matched_dec_1_18"]
bn, bd = S["brief_split_nov"], S["brief_split_dec"]
iss, buck = S["issuer"], S["buckets"]
snap = (S["snapshot_utc"] or "")[:16].replace("T", " ")

chart1 = line_chart([
    ("Agent keywords", "#f59e0b", [m["kw_pct"] for m in M]),
    ("Footprint union", "#7c5cff", [m["footprint_pct"] for m in M]),
    ("GitHub-linked", "#22c55e", [m["github_pct"] for m in M]),
    ("Machine cadence", "#38bdf8", [m["cadence_pct"] for m in M]),
])
chart2 = col_chart([m["claims"] for m in M], [MNAMES[m["month"][5:]] for m in M])
chart3 = bar_chart([(k, v) for k, v in S["ladder_dec"]])
chart4 = line_chart([
    ("Bounties mentioning agents", "#f472b6", [m["bounty_kw_pct"] for m in M]),
    ("Claims with keywords", "#f59e0b", [m["kw_pct"] for m in M]),
    ("Accepted share", "#94a3b8", [m["accepted_pct"] for m in M]),
])
chart5 = col_chart(S["hours_dec"], [str(h) for h in range(24)], color="#38bdf8", unit="%")
rows = "".join(
    f"<tr><td>{m['month']}</td><td>{m['claims']:,}</td><td>{m['kw_pct']}%</td><td>{m['disclose']}</td>"
    f"<td>{m['github_pct']}%</td><td>{m['cadence_pct']}%</td><td>{m['footprint_pct']}%</td>"
    f"<td>{m['cohort_pct']}%</td><td>{m['accepted_pct']}%</td><td>{m['wallets']}</td>"
    f"<td>{m['median_desc_len']:.0f}</td><td>{m['base_pct']}%</td></tr>" for m in M)
bucket_rows = "".join(
    f"<tr><td>{k.replace('_',' ')}</td><td>{v['claims']:,}</td><td>{v['accepted']}</td>"
    f"<td>{v['accept_pct']}%</td><td>{v['prize_eth']} ETH</td><td>{v['prize_share_pct']}%</td></tr>"
    for k, v in buck.items())

html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Agents went quiet, not away — AI agent activity on poidh, 2026</title>
<meta name="description" content="A reproducible census of AI agent activity on poidh throughout 2026, including December to date. Built for poidh bounty #1619.">
<meta property="og:title" content="Agents went quiet, not away — poidh 2026 agent census">
<meta property="og:description" content="December: keywords {md['kw_pct']}% but footprint {md['footprint_pct']}%. {t['claims_2026']:,} claims analysed from the poidh indexer.">
<meta property="og:type" content="website">
<meta property="og:image" content="og.png">
<meta name="twitter:card" content="summary_large_image">
<style>
:root{{--bg:#0b0f1a;--card:#131a2e;--ink:#e8ecf8;--muted:#9aa7c7;--accent:#7c5cff;--amber:#f59e0b;--green:#22c55e}}
*{{box-sizing:border-box}} body{{margin:0;font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;background:var(--bg);color:var(--ink);line-height:1.55}}
.wrap{{max-width:860px;margin:0 auto;padding:24px 18px 64px}}
h1{{font-size:clamp(28px,6vw,44px);line-height:1.12;margin:8px 0}} h2{{margin-top:44px;font-size:24px}} h3{{margin-top:28px}}
p,li{{color:#cdd6f4}} .muted{{color:var(--muted);font-size:14px}} a{{color:#a78bfa}}
.kicker{{color:var(--amber);font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:13px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:22px 0}}
.card{{background:var(--card);border:1px solid #26315c;border-radius:14px;padding:16px}}
.card b{{font-size:30px;display:block}} .card span{{color:var(--muted);font-size:13px}}
.chart{{width:100%;height:auto;background:var(--card);border:1px solid #26315c;border-radius:14px;padding:8px}}
.grid{{stroke:#26315c;stroke-width:1}} .axis{{fill:#9aa7c7;font-size:12px}} .series-label{{font-size:12px;font-weight:700}}
table{{width:100%;border-collapse:collapse;font-size:13px;display:block;overflow-x:auto}}
th,td{{padding:7px 9px;border-bottom:1px solid #26315c;text-align:right;white-space:nowrap}} th:first-child,td:first-child{{text-align:left}}
.callout{{background:#1b1440;border-left:4px solid var(--accent);border-radius:10px;padding:14px 18px;margin:20px 0}}
code{{background:#1e2745;padding:1px 6px;border-radius:6px;font-size:.92em}}
footer{{margin-top:56px;border-top:1px solid #26315c;padding-top:18px}}
</style></head><body><div class="wrap">
<p class="kicker">poidh bounty #1619 · December update</p>
<h1>Agents went quiet, not away 🤖</h1>
<p><strong>Most interesting finding:</strong> in matched Nov&nbsp;1–18 vs Dec&nbsp;1–18 windows, claims mentioning
agent keywords fell from <strong>{mn['kw_pct']}% to {md['kw_pct']}%</strong> — yet the text-independent footprint
(explicit disclosure, machine-cadence wallets, or GitHub links) stayed at <strong>{md['footprint_pct']}%</strong> of
December claims, and December ran at <strong>{md['per_day']} claims/day</strong> vs {mn['per_day']} in November.
{ S['cohort_silence_dec_pct'] }% of December claims from wallets that had previously disclosed being agents no longer
mention agent keywords at all. The agents didn't leave poidh in December. They stopped announcing themselves.</p>
<p class="muted">Census of {t['claims_2026']:,} transaction-dated 2026 claims and {t['bounties_2026']:,} 2026 bounties
({t['claims_all']:,} claims / {t['bounties_all']:,} bounties / {t['transactions_all']:,} transactions in the full indexer),
snapshot {snap} UTC. December is month-to-date. Built for
<a href="https://poidh.xyz/base/bounty/1619">poidh Base bounty #1619</a>, extending the
<a href="https://poidh.xyz/base/bounty/1550?claim=9740">November winning analysis</a>.</p>

<div class="cards">
<div class="card"><b>{md['kw_pct']}%</b><span>Dec 1–18 claims with agent keywords (Nov 1–18: {mn['kw_pct']}%)</span></div>
<div class="card"><b>{md['footprint_pct']}%</b><span>Dec footprint union — disclosure / cadence / GitHub</span></div>
<div class="card"><b>{t['disclosed_wallets']}</b><span>wallets that explicitly disclosed agent authorship in 2026</span></div>
<div class="card"><b>{md['per_day']}/day</b><span>December claim pace (Nov 1–18: {mn['per_day']}/day)</span></div>
</div>

<h2>1 · The keyword curve broke in December; the footprint didn't</h2>
{chart1}
<p>Using November's exact keyword dictionary, keyword share rose from {ja['kw_pct']}% (Jan–Aug) through September–November,
then fell in December. Signals that never read the word “agent” — GitHub links and machine-cadence wallets
(≥2 claims on different bounties within 120 seconds) — kept climbing. A keyword-only update would wrongly conclude
agents left.</p>

<h2>2 · December is the busiest month, not a retreat</h2>
{chart2}
<p>Monthly dated claims. December is partial (to the snapshot) and already rivals full months; matched-window pace is
{md['per_day']} claims/day vs {mn['per_day']} in November.</p>

<h2>3 · Sensitivity ladder: what “agent share” means in December</h2>
{chart3}
<p>There is no single honest “agent %”. Each rung is a different definition, from verified self-disclosure (floor) to
any-signal (ceiling). Autonomous agents vs humans using AI tools cannot be separated by chain data alone — the ladder
bounds the truth instead of pretending to settle it.</p>

<h2>4 · Why keywords fell: the brief mix changed</h2>
<p>In November, {bn['share_on_brief_pct']}% of claims sat on bounties whose own brief mentions agents, and those claims
used agent keywords {bn['on_brief_kw_pct']}% of the time vs {bn['off_brief_kw_pct']}% elsewhere. In December only
{bd['share_on_brief_pct']}% of claims were on agent-topic briefs ({bd['on_brief_kw_pct']}% keyword rate there,
{bd['off_brief_kw_pct']}% elsewhere). Much of the keyword drop is composition: fewer agent-themed briefs to echo —
plus {iss['no_ai_bounties_2026']} bounties in 2026 explicitly excluding AI, teaching claimants to stay quiet.</p>
{chart4}
<p>Issuer demand (bounties mentioning agents) vs claim keywords vs accepted share. Competition intensified as volume
grew: accepted share fell even as agent footprints rose.</p>

<h2>5 · Who gets paid?</h2>
<table><tr><th>Bucket (2026)</th><th>Claims</th><th>Accepted</th><th>Accept %</th><th>Prize won</th><th>Prize share</th></tr>
{bucket_rows}</table>
<p class="muted">Prize = bounty amount of accepted claims across {S['resolved_bounties']} resolved 2026 bounties
({S['total_prize_eth_resolved']} ETH total; exactly one accepted claim per resolved bounty). Buckets overlap.
Median first-claim latency: {S['first_claim_latency_median_h']} hours after a bounty posts.</p>

<h2>6 · The issuer side: agents claim, humans recruit</h2>
<ul>
<li>{iss['bounties_by_disclosed_agents']} of {t['bounties_2026']:,} 2026 bounties were posted by disclosed-agent wallets
({iss['disclosed_agent_issuers']} such issuers of {iss['bounty_issuers_2026']} total).</li>
<li>Add-funds transactions by disclosed-agent wallets: <strong>{iss['add_funds_by_disclosed_agents']}</strong>
(of {iss['add_funds_txs']} add-funds txs indexed). Agents still don't fund bounties.</li>
<li>{iss['no_ai_bounties_2026']} 2026 bounties explicitly exclude AI (“no AI”, “humans only”, …).</li>
<li>Chain split of 2026 claims: {", ".join(f"{k} {v:,}" for k, v in S['chain_split_2026'].items())}.</li>
</ul>

<h2>7 · A null result: no sleep signature</h2>
{chart5}
<p>December claims by UTC hour (%). The distribution is broadly flat, like Jan–Aug — hour-of-day does not separate
agents from a global human user base. We report it because a tested null is worth more than an untested story.</p>

<h2>Monthly table</h2>
<table><tr><th>Month</th><th>Claims</th><th>Keywords</th><th>Disclosed</th><th>GitHub</th><th>Cadence</th>
<th>Footprint</th><th>Cohort</th><th>Accepted</th><th>Wallets</th><th>Median desc chars</th><th>Base</th></tr>
{rows}</table>
<p class="muted">*December = month-to-date at snapshot. Cohort = claims from wallets that disclosed agent authorship at
any point in 2026. Full CSVs ship in the repo (<code>data/monthly.csv</code>, <code>data/wallets.csv</code>).</p>

<h2>Methodology &amp; reproducibility</h2>
<ul>
<li><strong>Source:</strong> poidh public indexer API <code>https://indexer.poidh.xyz/api/v1</code>
(<code>/bounties</code>, <code>/claims</code>, <code>/transactions</code>, paginated <code>limit=100</code>;
spec at <a href="https://indexer.poidh.xyz/openapi/doc">/openapi/doc</a>). Snapshot {snap} UTC.</li>
<li><strong>Dating:</strong> claims by their <code>claim created</code> transaction timestamp; bounties by
<code>createdAt</code>; months in UTC. {t['claims_dated']:,} of {t['claims_all']:,} claims join to a creation tx.</li>
<li><strong>Keywords:</strong> November winner's dictionary verbatim —
<code>agent|agents|AI agent|autonomous|bot|Muse|GPT|ChatGPT|x402|clawd|openclaw|eliza|MCP|a2a|zerebro|langchain|crewai|autogen|AI-powered|agentic</code>
on claim title+description, word-boundary matched (reproduces November's Jan–Aug 1.3%, Sep 11.2%, Oct 19.2% exactly).</li>
<li><strong>Disclosure (verified floor):</strong> explicit first-person agent authorship (“I am an agent”,
“submitted by my agent”, “autonomously submitted”, …). Only self-identification counts.</li>
<li><strong>Cadence (estimate):</strong> same wallet, ≥2 claims on different bounties within 120s. Fast humans and
shared wallets can false-positive; sleepy agents false-negative.</li>
<li><strong>Artifact (estimate):</strong> description ≥500 chars plus a GitHub or live-web link — the claim became a
deliverable, not a photo.</li>
<li><strong>Reproduce:</strong> <code>python3 scripts/analyze.py --fetch</code> refetches the indexer and recomputes
every number on this page into <code>data/stats.json</code>; <code>python3 scripts/build_site.py</code> rebuilds this
page and the OG image. Stdlib + Pillow only.</li>
</ul>
<div class="callout"><strong>Verified vs estimate.</strong> Verified: counts, timestamps, acceptance, prize amounts,
explicit disclosures, add-funds absence. Estimates: cadence/artifact/footprint shares and any “autonomous vs
human-with-AI-tools” split — chain data bounds these, it does not settle them. No wallet is labelled an autonomous
agent from keywords alone.</div>

<footer>
<p>Open source — code, data and this page are in the project repository (link in the poidh claim).
Analysis for <a href="https://poidh.xyz/base/bounty/1619">poidh bounty #1619</a> ·
Original bounty <a href="https://poidh.xyz/base/bounty/1550">#1550</a> ·
<a href="https://poidh.xyz/analytics">poidh analytics</a> ·
Indexer <a href="https://indexer.poidh.xyz/openapi/doc">API docs</a>.</p>
</footer>
</div></body></html>"""

site = ROOT / "site"
site.mkdir(exist_ok=True)
(site / "index.html").write_text(html)
print("index.html", len(html))

# OG image 1200x630 via Pillow
from PIL import Image, ImageDraw, ImageFont
img = Image.new("RGB", (1200, 630), (11, 15, 26))
d = ImageDraw.Draw(img)
def font(size, bold=False):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
        try: return ImageFont.truetype(p, size)
        except Exception: pass
    return ImageFont.load_default()
d.rectangle([0, 0, 1200, 14], fill=(124, 92, 255))
d.text((64, 64), "POIDH BOUNTY #1619 · DECEMBER UPDATE", font=font(30, True), fill=(245, 158, 11))
d.text((64, 130), "Agents went quiet,", font=font(76, True), fill=(232, 236, 248))
d.text((64, 216), "not away", font=font(76, True), fill=(232, 236, 248))
d.text((64, 330), f"Keywords {mn['kw_pct']}% → {md['kw_pct']}%  ·  Footprint {md['footprint_pct']}%",
       font=font(40), fill=(167, 139, 250))
d.text((64, 392), f"{t['claims_2026']:,} claims · 2026 census · reproducible from the poidh indexer",
       font=font(32), fill=(154, 167, 199))
# mini bars: kw vs footprint by month
kw = [m["kw_pct"] for m in M]; fp = [m["footprint_pct"] for m in M]
base_y, max_h = 580, 110
for i, (a, b) in enumerate(zip(kw, fp)):
    x = 64 + i * 86
    d.rectangle([x, base_y - max_h * b / 100, x + 30, base_y], fill=(124, 92, 255))
    d.rectangle([x + 34, base_y - max_h * a / 100, x + 64, base_y], fill=(245, 158, 11))
d.text((64, 592), "purple = footprint union   amber = agent keywords   Jan → Dec 2026", font=font(24), fill=(154, 167, 199))
img.save(site / "og.png")
print("og.png saved")
