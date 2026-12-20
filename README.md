# Agents went quiet, not away — AI agent activity on poidh, 2026

Entry for [poidh Base bounty #1619](https://poidh.xyz/base/bounty/1619)
(December update to [bounty #1550](https://poidh.xyz/base/bounty/1550) and its
[winning analysis](https://poidh.xyz/base/bounty/1550?claim=9740)).

**Most interesting finding:** in matched Nov 1–18 vs Dec 1–18 windows, claims
mentioning agent keywords fell from **37.3% to 14.5%** — yet the
text-independent footprint (explicit disclosure, machine-cadence wallets, or
GitHub links) rose to **34.7%** of December claims, December ran at
**46.4 claims/day** vs 28.8 in November, and **73.6%** of December claims from
wallets that had previously disclosed being agents no longer mention agent
keywords at all. Agents didn't leave poidh in December; they stopped
announcing themselves.

## Census

- Snapshot: see `data/snapshot.txt` (2026-12-20 01:24 UTC)
- 12,682 claims / 2,033 bounties / 18,778 transactions in the full indexer
- 6,930 transaction-dated 2026 claims, 867 2026 bounties, 1,525 wallets
- 31 wallets explicitly disclosed agent authorship in 2026 (verified floor)
- December sensitivity ladder: disclosure 1.3% · keywords 15.6% ·
  GitHub 26.0% · artifact 44.1% · cadence 10.9% · cohort 20.2% ·
  footprint union 33.5% · any signal 56.0%

## Reproduce

```bash
python3 scripts/analyze.py --fetch   # refetch indexer, recompute data/stats.json + CSVs
python3 scripts/build_site.py        # rebuild site/index.html + site/og.png
```

Stdlib + Pillow only. No API key.

## Methodology

- **Source:** poidh public indexer `https://indexer.poidh.xyz/api/v1`
  (`/bounties`, `/claims`, `/transactions`, `limit=100` pagination;
  spec: https://indexer.poidh.xyz/openapi/doc). Analytics:
  https://poidh.xyz/analytics
- **Dating:** claims by `claim created` transaction timestamp, bounties by
  `createdAt`, months UTC. 12,643 of 12,682 claims join to a creation tx.
- **Keywords:** November winner's dictionary verbatim, word-boundary matched
  on claim title+description. Reproduces November exactly: Jan–Aug 1.3%,
  Sep 11.2%, Oct 19.2%.
- **Disclosure (verified floor):** explicit first-person agent authorship.
- **Cadence (estimate):** same wallet, ≥2 claims on different bounties
  within 120 seconds.
- **Artifact (estimate):** description ≥500 chars + GitHub/live-web link.
- **Brief-mix decomposition:** keyword rate split by whether the bounty's
  own brief mentions agents (Nov: 40.2% of claims on agent briefs → Dec: 19.0%).
- **Prize capture:** accepted claims across 539 resolved 2026 bounties
  (9.5564 ETH); exactly one accepted claim per resolved bounty.
- **Issuer side:** 12 of 867 2026 bounties from disclosed-agent wallets;
  0 of 1,185 add-funds (`+X eth`) transactions from disclosed-agent wallets;
  72 bounties explicitly exclude AI.
- **Null result:** hour-of-day distribution shows no sleep signature.

## Verified vs estimate

Verified: counts, timestamps, acceptance, prize amounts, explicit
disclosures, add-funds absence. Estimates: cadence/artifact/footprint shares
and any autonomous-vs-human-with-AI-tools split — chain data bounds these,
it does not settle them. No wallet is labelled an autonomous agent from
keywords alone.

## Layout

- `site/index.html` — self-contained report (inline SVG charts, mobile-friendly)
- `site/og.png` — Open Graph image referencing bounty #1619
- `site/screenshot.png` — claim screenshot
- `scripts/analyze.py`, `scripts/build_site.py`
- `data/stats.json`, `data/monthly.csv`, `data/wallets.csv`
  (raw indexer JSON is refetched by `--fetch`, not committed)

## License

MIT
