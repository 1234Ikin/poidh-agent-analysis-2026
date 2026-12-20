#!/usr/bin/env python3
"""Reproduce the poidh #1619 agent-activity analysis from the public indexer.

Usage:
  python3 scripts/analyze.py --fetch   # download fresh indexer data, then analyse
  python3 scripts/analyze.py           # analyse cached data/*.json

Outputs: data/stats.json, data/monthly.csv, data/wallets.csv
Stdlib only. Snapshot = moment of --fetch.
"""
import argparse, csv, json, re, statistics, sys, time, urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
API = "https://indexer.poidh.xyz/api/v1"
CHAINS = {1: "Ethereum", 42161: "Arbitrum", 8453: "Base", 666666666: "Degen"}

# November winning analysis keyword dictionary (verbatim, for comparability)
KW = re.compile(r"\b(agent|agents|AI agent|autonomous|bot|Muse|GPT|ChatGPT|x402|clawd|openclaw|eliza|MCP|a2a|zerebro|langchain|crewai|autogen|AI-powered|agentic)\b", re.I)  # word boundaries reproduce Nov winner Sep 11.2% / Oct 19.2% exactly
# Explicit first-person / direct agent-authorship disclosure (floor signal)
DISCLOSE = re.compile(
    r"\bI am an? (AI |autonomous )?agent\b|\bI'?m an? (AI |autonomous )?agent\b|"
    r"\bmy agent (did|made|created|submitted|built|wrote|posted|found)\b|"
    r"\bsubmitted by (an?|my) (AI )?agent\b|\bwhat the agent did\b|"
    r"\bautonomous(ly)? (submitted|created|built|posted|researched)\b|"
    r"\bagent[- ]authored\b|\bAI agent (submitted|created|built|posted)\b|"
    r"\bI am Vireo\b|\bthis claim was (made|created|submitted) by an? (AI )?agent\b", re.I)
NO_AI = re.compile(r"\bno AI\b|\bno artificial intelligence\b|\bhuman(s)? only\b|\bnot AI[- ]generated\b|\bAI[- ]generated (content )?(is )?(not allowed|banned|prohibited)\b|\breal photo\b.{0,40}\bno AI\b", re.I)
GITHUB = re.compile(r"github\.com", re.I)
WEBAPP = re.compile(r"https?://[^\s)]+", re.I)

def fetch_all(name):
    rows, offset = [], 0
    while True:
        url = f"{API}/{name}?limit=100&offset={offset}"
        req = urllib.request.Request(url, headers={"User-Agent": "poidh-1619-analysis/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            page = json.load(r)
        if not page:
            break
        rows.extend(page)
        offset += len(page)
        if len(page) < 100:
            break
        time.sleep(0.05)
    return rows

def month(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m")

def pct(n, d):
    return round(100 * n / d, 1) if d else 0.0

def median(xs):
    return round(statistics.median(xs), 2) if xs else None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    args = ap.parse_args()
    DATA.mkdir(parents=True, exist_ok=True)
    snap = None
    if args.fetch:
        for name in ("bounties", "claims", "transactions"):
            rows = fetch_all(name)
            (DATA / f"{name}.json").write_text(json.dumps(rows))
            print(name, len(rows))
        snap = datetime.now(timezone.utc).isoformat()
        (DATA / "snapshot.txt").write_text(snap + "\n")
    bounties = json.loads((DATA / "bounties.json").read_text())
    claims = json.loads((DATA / "claims.json").read_text())
    txs = json.loads((DATA / "transactions.json").read_text())
    if snap is None and (DATA / "snapshot.txt").exists():
        snap = (DATA / "snapshot.txt").read_text().strip()

    bounty_by_id = {b["id"]: b for b in bounties}
    # Date claims by 'claim created' tx: (chainId, claimId) -> timestamp.
    # Indexer claimId in transactions is the claims-table id (verified vs Nov analysis join rate).
    claim_ts = {}
    actions = Counter()
    for t in txs:
        actions[t["action"]] += 1
        if t["action"] == "claim created" and t.get("claimId") is not None:
            claim_ts[(t["chainId"], t["claimId"])] = t["timestamp"]
    dated = []
    for c in claims:
        ts = claim_ts.get((c["chainId"], c["id"]))
        if ts:
            c = dict(c, ts=ts, month=month(ts))
            dated.append(c)
    claims2026 = [c for c in dated if c["month"].startswith("2026")]
    bounties2026 = [b for b in bounties if month(b["createdAt"]).startswith("2026")]

    def text(x):
        return f"{x.get('title','')}\n{x.get('description','')}"
    for c in claims2026:
        t = text(c)
        c["kw"] = bool(KW.search(t))
        c["disclose"] = bool(DISCLOSE.search(t))
        c["github"] = bool(GITHUB.search((c.get("url") or "") + " " + t))
        host = urlparse(c.get("url") or "").netloc.lower()
        c["host"] = host
        c["ipfs"] = "pinata" in host or "ipfs" in host
        c["web"] = bool(host) and not c["ipfs"] and "github" not in host
        c["desc_len"] = len(c.get("description") or "")
        b = bounty_by_id.get(c["bountyId"])
        c["brief_kw"] = bool(b and KW.search(text(b)))
    for b in bounties2026:
        t = text(b)
        b["kw"] = bool(KW.search(t))
        b["no_ai"] = bool(NO_AI.search(t))
        b["month"] = month(b["createdAt"])

    # Cadence: same issuer wallet, >=2 claims on different bounties within 120s (either direction)
    by_wallet = defaultdict(list)
    for c in claims2026:
        by_wallet[c["issuer"].lower()].append(c)
    cadence_ids = set()
    gaps = []
    for w, cs in by_wallet.items():
        cs.sort(key=lambda x: x["ts"])
        for i in range(1, len(cs)):
            gaps.append((cs[i]["month"], cs[i]["ts"] - cs[i-1]["ts"]))
            if cs[i]["ts"] - cs[i-1]["ts"] <= 120 and cs[i]["bountyId"] != cs[i-1]["bountyId"]:
                cadence_ids.add(cs[i]["id"]); cadence_ids.add(cs[i-1]["id"])
    for c in claims2026:
        c["cadence"] = c["id"] in cadence_ids
        c["artifact"] = c["desc_len"] >= 500 and (c["github"] or c["web"])
        c["footprint"] = c["disclose"] or c["cadence"] or c["github"]
        c["any_signal"] = c["kw"] or c["footprint"] or c["artifact"]

    # Disclosed-agent wallet cohort (ever disclosed in 2026) -> persistence into later months
    disclosed_wallets = {c["issuer"].lower() for c in claims2026 if c["disclose"]}
    for c in claims2026:
        c["cohort"] = c["issuer"].lower() in disclosed_wallets

    months = sorted({c["month"] for c in claims2026})
    monthly = []
    for m in months:
        cs = [c for c in claims2026 if c["month"] == m]
        bs = [b for b in bounties2026 if b["month"] == m]
        n = len(cs)
        mgaps = [g for mm, g in gaps if mm == m]
        wallets = Counter(c["issuer"].lower() for c in cs)
        top10 = sum(v for _, v in wallets.most_common(10))
        monthly.append({
            "month": m, "claims": n, "bounties": len(bs),
            "kw": sum(c["kw"] for c in cs), "kw_pct": pct(sum(c["kw"] for c in cs), n),
            "disclose": sum(c["disclose"] for c in cs), "disclose_pct": pct(sum(c["disclose"] for c in cs), n),
            "github": sum(c["github"] for c in cs), "github_pct": pct(sum(c["github"] for c in cs), n),
            "cadence": sum(c["cadence"] for c in cs), "cadence_pct": pct(sum(c["cadence"] for c in cs), n),
            "artifact": sum(c["artifact"] for c in cs), "artifact_pct": pct(sum(c["artifact"] for c in cs), n),
            "footprint_pct": pct(sum(c["footprint"] for c in cs), n),
            "any_pct": pct(sum(c["any_signal"] for c in cs), n),
            "cohort_pct": pct(sum(c["cohort"] for c in cs), n),
            "ipfs_pct": pct(sum(c["ipfs"] for c in cs), n),
            "web_pct": pct(sum(c["web"] for c in cs), n),
            "accepted": sum(bool(c.get("isAccepted")) for c in cs),
            "accepted_pct": pct(sum(bool(c.get("isAccepted")) for c in cs), n),
            "wallets": len(wallets), "top10_share_pct": pct(top10, n),
            "median_desc_len": median([c["desc_len"] for c in cs]),
            "median_gap_h": round(statistics.median(mgaps) / 3600, 2) if mgaps else None,
            "gap60_pct": pct(sum(1 for g in mgaps if g <= 60), len(mgaps)),
            "bounty_kw_pct": pct(sum(b["kw"] for b in bs), len(bs)),
            "bounty_no_ai": sum(b["no_ai"] for b in bs),
            "base_pct": pct(sum(1 for c in cs if c["chainId"] == 8453), n),
        })

    def period(months_sel):
        cs = [c for c in claims2026 if c["month"] in months_sel]
        n = len(cs)
        return {"claims": n, "kw_pct": pct(sum(c["kw"] for c in cs), n),
                "disclose": sum(c["disclose"] for c in cs),
                "github_pct": pct(sum(c["github"] for c in cs), n),
                "cadence_pct": pct(sum(c["cadence"] for c in cs), n),
                "footprint_pct": pct(sum(c["footprint"] for c in cs), n),
                "cohort_pct": pct(sum(c["cohort"] for c in cs), n),
                "accepted_pct": pct(sum(bool(c.get("isAccepted")) for c in cs), n)}
    jan_aug = period({f"2026-0{i}" for i in range(1, 9)})
    nov = period({"2026-11"}); dec = period({"2026-12"})
    # Matched windows Nov 1-18 vs Dec 1-18 (UTC day-of-month <=18)
    def matched(m):
        cs = [c for c in claims2026 if c["month"] == m and datetime.fromtimestamp(c["ts"], timezone.utc).day <= 18]
        n = len(cs)
        return {"claims": n, "kw_pct": pct(sum(c["kw"] for c in cs), n),
                "disclose_pct": pct(sum(c["disclose"] for c in cs), n),
                "github_pct": pct(sum(c["github"] for c in cs), n),
                "cadence_pct": pct(sum(c["cadence"] for c in cs), n),
                "footprint_pct": pct(sum(c["footprint"] for c in cs), n),
                "cohort_pct": pct(sum(c["cohort"] for c in cs), n),
                "per_day": round(n / 18, 1)}
    matched_nov, matched_dec = matched("2026-11"), matched("2026-12")

    # Brief-mix decomposition: kw rate on agent-topic briefs vs other briefs, Nov vs Dec
    def brief_split(m):
        cs = [c for c in claims2026 if c["month"] == m]
        on = [c for c in cs if c["brief_kw"]]; off = [c for c in cs if not c["brief_kw"]]
        return {"on_brief_claims": len(on), "on_brief_kw_pct": pct(sum(c["kw"] for c in on), len(on)),
                "off_brief_claims": len(off), "off_brief_kw_pct": pct(sum(c["kw"] for c in off), len(off)),
                "share_on_brief_pct": pct(len(on), len(cs))}
    # Cohort silence: Dec claims from disclosed wallets that no longer mention agent keywords
    dec_cohort = [c for c in claims2026 if c["month"] == "2026-12" and c["cohort"]]
    cohort_silence = pct(sum(1 for c in dec_cohort if not c["kw"]), len(dec_cohort))

    # Acceptance + prize capture on resolved 2026 bounties (exactly one accepted claim)
    accepted_by_bounty = defaultdict(list)
    for c in claims2026:
        if c.get("isAccepted"):
            accepted_by_bounty[c["bountyId"]].append(c)
    resolved = [bid for bid, cs in accepted_by_bounty.items() if len(cs) == 1 and bid in bounty_by_id]
    def prize_eth(bid):
        try: return int(bounty_by_id[bid]["amount"]) / 1e18
        except Exception: return 0.0
    total_prize = sum(prize_eth(b) for b in resolved)
    buckets = {}
    for name, pred in [("keyword", lambda c: c["kw"]), ("disclosed", lambda c: c["disclose"]),
                       ("cadence", lambda c: c["cadence"]), ("github", lambda c: c["github"]),
                       ("artifact", lambda c: c["artifact"]), ("no_signal", lambda c: not c["any_signal"])]:
        cs = [c for c in claims2026 if pred(c)]
        wins = [c for c in cs if c.get("isAccepted")]
        buckets[name] = {"claims": len(cs), "accepted": len(wins),
                         "accept_pct": pct(len(wins), len(cs)),
                         "prize_eth": round(sum(prize_eth(c["bountyId"]) for c in wins), 4),
                         "prize_share_pct": pct(sum(prize_eth(c["bountyId"]) for c in wins), total_prize) if total_prize else 0}
    # Issuer side
    issuer_wallets = {b["issuer"].lower() for b in bounties2026}
    agent_issuers = disclosed_wallets & issuer_wallets
    add_funds = [t for t in txs if re.match(r"^\+[0-9.]+ eth$", t["action"])]  # indexer labels contributions "+X eth"
    agent_add_funds = [t for t in add_funds if (t.get("address") or "").lower() in disclosed_wallets]
    # First-claim latency per 2026 bounty (hours)
    first_claim = {}
    for c in claims2026:
        b = bounty_by_id.get(c["bountyId"])
        if b and c["ts"] >= b["createdAt"]:
            h = (c["ts"] - b["createdAt"]) / 3600
            if c["bountyId"] not in first_claim or h < first_claim[c["bountyId"]]:
                first_claim[c["bountyId"]] = h
    # Hour-of-day distribution Dec vs Jan-Aug (sleep signature check)
    def hours(months_sel):
        cs = [c for c in claims2026 if c["month"] in months_sel]
        h = Counter(datetime.fromtimestamp(c["ts"], timezone.utc).hour for c in cs)
        return [pct(h.get(i, 0), len(cs)) for i in range(24)]
    # Top wallets Dec
    dec_wallets = Counter(c["issuer"].lower() for c in claims2026 if c["month"] == "2026-12")
    # Chain split 2026
    chain_split = {CHAINS.get(k, str(k)): v for k, v in Counter(c["chainId"] for c in claims2026).items()}
    # Sensitivity ladder December
    dec_cs = [c for c in claims2026 if c["month"] == "2026-12"]
    ladder = [
        ("Explicit disclosure", pct(sum(c["disclose"] for c in dec_cs), len(dec_cs))),
        ("Agent keywords (Nov dictionary)", pct(sum(c["kw"] for c in dec_cs), len(dec_cs))),
        ("GitHub-linked", pct(sum(c["github"] for c in dec_cs), len(dec_cs))),
        ("Artifact (500+ chars + web/GitHub link)", pct(sum(c["artifact"] for c in dec_cs), len(dec_cs))),
        ("Machine cadence wallet (≤120s, diff. bounty)", pct(sum(c["cadence"] for c in dec_cs), len(dec_cs))),
        ("Disclosed-agent cohort wallet", pct(sum(c["cohort"] for c in dec_cs), len(dec_cs))),
        ("Footprint union (disclose/cadence/GitHub)", pct(sum(c["footprint"] for c in dec_cs), len(dec_cs))),
        ("Any signal", pct(sum(c["any_signal"] for c in dec_cs), len(dec_cs))),
    ]
    stats = {
        "snapshot_utc": snap,
        "totals": {"bounties_all": len(bounties), "claims_all": len(claims), "transactions_all": len(txs),
                   "claims_dated": len(dated), "claims_2026": len(claims2026),
                   "bounties_2026": len(bounties2026), "wallets_2026": len(by_wallet),
                   "disclosed_wallets": len(disclosed_wallets), "actions": dict(actions)},
        "monthly": monthly, "jan_aug": jan_aug, "nov": nov, "dec": dec,
        "matched_nov_1_18": matched_nov, "matched_dec_1_18": matched_dec,
        "brief_split_nov": brief_split("2026-11"), "brief_split_dec": brief_split("2026-12"),
        "cohort_silence_dec_pct": cohort_silence, "dec_cohort_claims": len(dec_cohort),
        "resolved_bounties": len(resolved), "total_prize_eth_resolved": round(total_prize, 4),
        "buckets": buckets,
        "issuer": {"bounty_issuers_2026": len(issuer_wallets),
                   "disclosed_agent_issuers": len(agent_issuers),
                   "bounties_by_disclosed_agents": sum(1 for b in bounties2026 if b["issuer"].lower() in disclosed_wallets),
                   "add_funds_txs": len(add_funds), "add_funds_by_disclosed_agents": len(agent_add_funds),
                   "no_ai_bounties_2026": sum(b["no_ai"] for b in bounties2026)},
        "first_claim_latency_median_h": median(list(first_claim.values())),
        "hours_jan_aug": hours({f"2026-0{i}" for i in range(1, 9)}),
        "hours_dec": hours({"2026-12"}),
        "chain_split_2026": chain_split,
        "dec_top_wallets": dec_wallets.most_common(10),
        "ladder_dec": ladder,
    }
    (DATA / "stats.json").write_text(json.dumps(stats, indent=1))
    with open(DATA / "monthly.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(monthly[0].keys())); w.writeheader(); w.writerows(monthly)
    with open(DATA / "wallets.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["wallet", "claims_2026", "disclosed_agent", "kw_claims", "accepted"])
        for wallet, cs in sorted(by_wallet.items(), key=lambda kv: -len(kv[1])):
            w.writerow([wallet, len(cs), wallet in disclosed_wallets,
                        sum(c["kw"] for c in cs), sum(bool(c.get("isAccepted")) for c in cs)])
    print(json.dumps({k: stats[k] for k in ("snapshot_utc", "totals", "jan_aug", "nov", "dec",
          "matched_nov_1_18", "matched_dec_1_18", "brief_split_nov", "brief_split_dec",
          "cohort_silence_dec_pct", "ladder_dec", "buckets", "issuer")}, indent=1))
    for m in monthly:
        print(m["month"], m["claims"], "kw", m["kw_pct"], "disc", m["disclose"], "gh", m["github_pct"],
              "cad", m["cadence_pct"], "foot", m["footprint_pct"], "acc", m["accepted_pct"],
              "bkw", m["bounty_kw_pct"], "noai", m["bounty_no_ai"], "base", m["base_pct"])

if __name__ == "__main__":
    main()
