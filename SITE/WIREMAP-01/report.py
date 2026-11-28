r"""report.py — WIREMAP-01: writes C:\OPSAGENTS\WIREMAP-01-REPORT-2026-11-28.md from wiremap.json (and copies wiremap.json beside it). Local only."""
import os, json, shutil
H = os.path.dirname(os.path.abspath(__file__)); W = json.load(open(os.path.join(H, 'wiremap.json'), encoding='utf-8'))
NAMES = {'ca': 'Canada', 'uk': 'United Kingdom', 'au': 'Australia', 'sg': 'Singapore', 'ch': 'Switzerland', 'de': 'Germany', 'fr': 'France', 'nl': 'Netherlands', 'hk': 'Hong Kong',
         'jp': 'Japan', 'kr': 'South Korea', 'us': 'United States', 'it': 'Italy', 'es': 'Spain', 'se': 'Sweden', 'dk': 'Denmark', 'no': 'Norway', 'fi': 'Finland', 'be': 'Belgium',
         'ie': 'Ireland', 'at': 'Austria', 'pl': 'Poland', 'pt': 'Portugal', 'lu': 'Luxembourg', 'gr': 'Greece', 'cz': 'Czech Republic', 'ky': 'Cayman Islands', 'bm': 'Bermuda',
         'je': 'Jersey', 'tw': 'Taiwan', 'ae': 'United Arab Emirates', 'br': 'Brazil', 'mx': 'Mexico', 'in': 'India'}
CL = ['wire', 'exchange', 'regulator', 'company', 'news', 'other']; CLN = {'wire': 'Wire', 'exchange': 'Exchange feed', 'regulator': 'Regulator feed', 'company': 'Company site', 'news': 'News & other', 'other': 'No address'}
f = lambda n: f'{n:,}'; p = lambda x: f'{x * 100:.1f}%'
M = W['markets']; order = sorted(M, key=lambda c: -M[c]['disclosures']); T = W['totals']['disclosures']
def kind(m):
    return 'Wire market' if m['kind'] == 'wire market' else ('Exchange-feed market (the regulator\'s feed leads)' if 'regulator' in m['kind'] else 'Exchange-feed market')
L = ['# ALLOOLOO-WIREMAP-01 — where every market\'s disclosures come from (2026-11-28)', '',
     '**Read only. Nothing changed on the record, the pages or the sitemaps.** No CEO hand was needed: no bucket, no key, no click.', '',
     '## Summary (one page)', '',
     f"- **What was counted.** Every disclosure on the record in all 34 markets: **{f(T)}** in total. Each is counted under the host of the source address it already carries.",
     "  - **Backfill:** the five-year file each year of record names, in the five markets that have one (ca, uk, sg, kr, us), 2021 to 2026.",
     "  - **Live record:** `door/events` in every market. An item in both is counted once.",
     "  - **Hosts:** 107 distinct, each classed by hand as wire, exchange feed, regulator feed, company site, or news and other.",
     "  - **investegate.co.uk:** split by the service the record names on each item, either LSE RNS or a wire's RNS service.",
     "- **The record is an official-feed record.** Exchange and regulator feeds carry almost everything.",
     "  - Exchange feeds carry " + p(sum(m['by_class'].get('exchange', 0) for m in M.values()) / T) + ", regulator feeds " + p(sum(m['by_class'].get('regulator', 0) for m in M.values()) / T) + " and wires " + p(sum(m['by_class'].get('wire', 0) for m in M.values()) / T) + " of all disclosures.",
     "  - The United States alone is " + f(M['us']['disclosures']) + " (SEC EDGAR, " + p(M['us']['disclosures'] / T) + " of the record).",
     "  - **Wire markets by count:** " + ', '.join(f"{NAMES[c]} ({p(M[c]['wire_share'])} wire)" for c in order if M[c]['kind'] == 'wire market') + ".",
     "  - Markets where wires carry a real share but not most: " + ', '.join(f"{NAMES[c]} {p(M[c]['wire_share'])}" for c in sorted(M, key=lambda c: -M[c]['wire_share']) if M[c]['kind'] != 'wire market' and M[c]['wire_share'] > 0) + ".",
     f"  - The other {sum(1 for m in M.values() if m['wire_share'] == 0)} markets carry no wire item at all.",
     f"- **Not counted as disclosures:** {f(sum(sum((m.get('not_disclosures') or {}).values()) for m in M.values()))} Eurex reference-data expiries on Germany's record (derivative contract expiry dates, some as late as 2035). They are listed apart and left out of every count above.",
     "- **This measures the record, not the market.** In most markets the record reads one official feed, so these counts show what the record reads. They do not show how each market's companies choose to publish.",
     "  - The United States record reads SEC EDGAR only; no US wire is read. Whether US issuers use a wire cannot be told from the record.",
     "  - Markets without a backfill show 2025 to 2026 only: the live record's window.",
     "- **Wires per issuer (item 3).** Counted on the company's own releases only, after third-party items are set aside. A day carrying two wires is not a switch.",
     f"  - {f(sum(m['issuers_more_than_one_wire'] for m in M.values()))} issuers used more than one wire, switching {f(sum(m['wire_switches'] for m in M.values()))} times.",
     f"  - Canada is most of it: {f(M['ca']['issuers_more_than_one_wire'])} issuers, {f(M['ca']['wire_switches'])} switches.",
     f"- **The same release on two or more sources (item 4).** Matched on the same issuer, the same title and the same date: {f(sum(m['same_release_on_2plus_sources'] for m in M.values()))} releases.",
     "  - United Kingdom: " + f(M['uk']['same_release_on_2plus_sources']) + ", mostly one announcement carried by LSE RNS and by a wire's RNS service.",
     "  - Canada: " + f(M['ca']['same_release_on_2plus_sources']) + ", mostly CNW plus PR Newswire.",
     "  - Netherlands: " + f(M['nl']['same_release_on_2plus_sources']) + ", the AFM register plus a wire.",
     "  - The match needs the same title, so a release worded differently on two sources is not counted.",
     f"- **Items the company did not issue (item 5).**",
     f"  - **Certain:** {f(sum(m['third_party_certain'] for m in M.values()))}. These are law-firm and investor-alert notices, news or aggregator sites, and releases tagged with another company's ticker.",
     f"  - **Possible, not proven:** a further {f(sum(m['third_party_possible'] for m in M.values()))}, where the title names neither the company nor its ticker.",
     "  - Third-party items were looked for on wire, news and company-site items only. An exchange or regulator feed lists only the issuer's own filings.",
     "  - Most third-party items reached the record through wire searches: a law-firm alert or another company's release matched on a shared or generic name word (examples below). That is a finding for the record's own wire read, not for the markets.",
     "  - The rule finds only what a title shows, so the certain tier is a floor.",
     '', '| Market | Disclosures | Wire | Exchange feed | Regulator feed | Company / news | Years on record | Kind |', '|---|---:|---:|---:|---:|---:|---|---|']
for c in order:
    m = M[c]; s = m['by_class_share']
    L.append(f"| {NAMES.get(c, c)} | {f(m['disclosures'])} | {p(s.get('wire', 0))} | {p(s.get('exchange', 0))} | {p(s.get('regulator', 0))} | {f(m['by_class'].get('company', 0) + m['by_class'].get('news', 0))} | {m['years_on_record'][0]}–{m['years_on_record'][-1]} | {kind(m)} |")
L += ['', '### Ten items on a company\'s record that the company did not issue', '', '| Market | Record of | Date | Source | Why | Title |', '|---|---|---|---|---|---|']
for e in W['third_party_examples']:
    L.append(f"| {e['market']} | {e['issuer']} ({e['company']}) | {e['date']} | {e['source']} | {e['why']} | {str(e['title'])[:110].replace('|', '/')} |")
L += ['', '## One table per market', '']
for c in order:
    m = M[c]; yrs = [y for y in m['by_year'] if y and y != '?']
    L += [f"### {NAMES.get(c, c)} ({c}) — {kind(m)}", '',
          f"{f(m['disclosures'])} disclosures. Five-year backfill: {', '.join(m['backfill_years']) if m['backfill_years'] else 'none on the record (live record only)'}.", '',
          '| Year | ' + ' | '.join(CLN[k] for k in CL if any(m['by_year'][y].get(k) for y in m['by_year'])) + ' | Total |', '|---|' + '---:|' * (sum(1 for k in CL if any(m['by_year'][y].get(k) for y in m['by_year'])) + 1)]
    ks = [k for k in CL if any(m['by_year'][y].get(k) for y in m['by_year'])]
    for y in sorted(m['by_year']):
        L.append(f"| {y} | " + ' | '.join(f(m['by_year'][y].get(k, 0)) for k in ks) + f" | {f(sum(m['by_year'][y].values()))} |")
    L += ['', 'Sources covering 90%: ' + '; '.join(f"{t['source']} ({CLN.get(t['class'], t['class']).lower()}, {p(t['share'])})" for t in m['top_90']) + '.', '',
          f"Wire issuers {f(m['wire_issuers'])} · more than one wire {f(m['issuers_more_than_one_wire'])} · switches {f(m['wire_switches'])} · same release on 2+ sources {f(m['same_release_on_2plus_sources'])}"
          + (f" ({'; '.join(f'{a}: {n}' for a, n in m['duplicate_source_pairs'][:3])})" if m.get('duplicate_source_pairs') else '')
          + f" · third party certain {f(m['third_party_certain'])}" + (f" ({', '.join(f'{k} {v}' for k, v in m['third_party'].items() if not k.startswith('possible'))})" if m['third_party_certain'] else '')
          + f", possible {f(m['third_party_possible'])}.", '']
L += ['## Method and limits', '',
      '- **Lane and code:** C:\\ALLOOLOO\\SITE\\WIREMAP-01.',
      '  - `extract.py` reads every market store, read only.',
      '  - `hosts.py` lists the hosts.',
      '  - `analyze.py` does the classing and counting.',
      '  - `report.py` writes this report.',
      '  - The extract is kept locally (`data\\<cc>.jsonl.gz`).',
      '- **Backfill:** per year, the rows file of the manifest whose hash-tree root is the year\'s root in `backfill/facts.json`. Every year matched its recorded row count.',
      '- **Company site:** an unlisted host whose items all sit on one issuer\'s record. Other unlisted hosts count as news and other.',
      '- **Wire switches:** counted on each issuer\'s own wire releases in date order. Third-party items are set aside, and a day carrying two wires is not a switch.',
      '- **Third party, certain:**',
      '  - a law-firm or investor-alert notice, found by title pattern;',
      '  - any item from a news or aggregator site;',
      '  - a wire or company item whose title tags another company\'s ticker and does not name this company.',
      '- **Third party, possible:** a wire or company item whose title names neither the company (any name word of three or more letters, or its first two words) nor its ticker.',
      '  - Wires\' RNS-service items are excluded, because RNS headlines omit the company name by design.',
      '  - So are EQS ad-hoc items.',
      '  - Some of these are still the company\'s own, so they are not counted as fact.',
      '- **Kind:** a wire market when wires carry at least half the market\'s disclosures. Otherwise an exchange-feed market, noted where the regulator\'s feed carries more than the exchange\'s.',
      '- **Files:** wiremap.json (beside this report and in the lane) holds every count above.',
      '', 'Spend: nothing bought. Reads only, about 16.4 GB from the market stores to this console, almost all of it the United States backfill. No cloud job was started.']
out = r'C:\OPSAGENTS\WIREMAP-01-REPORT-2026-11-28.md'; open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
shutil.copy2(os.path.join(H, 'wiremap.json'), r'C:\OPSAGENTS\wiremap.json'); print(out, len(L), 'lines')
