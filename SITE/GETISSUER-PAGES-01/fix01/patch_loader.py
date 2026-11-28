r"""patch_loader.py — ORDER ALLOOLOO-FIX-01 item 2 (2026-11-28): every row the loader counts is served.
Cause: load_nodes.py names each record file by exchange + symbol. Two workbook rows with the same symbol on the same exchange were both counted (facts records) but
the second overwrote the first's file and index key:
  ch  203 rows: SIX lists foreign shares in two trading currencies (CHF and USD), one row each, one symbol -> the USD line was lost
  kr   43 rows: the same company twice, row for row (verbatim duplicates in the KOSPI/KOSDAQ tabs)
Fix (load_nodes.py):
  - a row whose exchange + symbol was already loaded, and which differs from that row only in the market's line column (ch: Trading currency), is loaded as its
    own listing line under <symbol>.<currency> (e.g. SIX/DDD.USD); the nightly fold (fold_listings.py, DOORS-03) then makes it a listing line of its issuer's
    one record, served at its own address; facts records counts the record once and folded_listing_lines counts the line
  - a row identical to one already loaded is not loaded twice; the count of such rows is written in facts (duplicate_rows) with the keys
  - any other second row with the same key is loaded under <symbol>.<n> and named as a hand item (never silently dropped)
Gate (door_gate.py): the drop this makes on the first night is released only by a note naming it (door-release/<market date>.json, reason 'listing lines folded'
or 'duplicate rows', records_min = the exact served count); the release code already existed for 'window roll'. Before-copies beside each file."""
import os, shutil
D = r'C:\ALLOOLOO\CM-KG\RAILS\door\\'[:-1]
def edit(f, pairs):
    p = D + f; pre = D + f[:-3] + '.pre-fix01-2026-11-28.py'
    if not os.path.exists(pre): shutil.copy2(p, pre)
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (f, s.count(a), a[:90]); s = s.replace(a, b, 1)
    open(p, 'w', encoding='utf-8', newline='').write(s); print(f, 'ok', len(pairs))
edit('load_nodes.py', [
 ("    wb = openpyxl.load_workbook(xlsx, read_only=True); n = 0; counts = {}",
  "    wb = openpyxl.load_workbook(xlsx, read_only=True); n = 0; counts = {}\n    seen = {}; dup_rows = []; line_rows = []; hand_rows = []   # ALLOOLOO-FIX-01: a second row with the same exchange + symbol is never written over the first"),
 ("            t = str(d[M['ticker']]).strip(); key = f'{node}/{exs}/{t}'; gaps = gaps_of(d.get('Gaps'))",
  """            t = str(d[M['ticker']]).strip(); key = f'{node}/{exs}/{t}'
            if key in seen:   # ALLOOLOO-FIX-01
                first = seen[key]; lc = M.get('line_column')
                if all(str(first.get(h)) == str(d.get(h)) for h in hdr): dup_rows.append(key); continue
                if lc and d.get(lc) and str(d.get(lc)) != str(first.get(lc)) and all(str(first.get(h)) == str(d.get(h)) for h in hdr if h not in (lc, 'Gaps') and not str(h).startswith(lc)):
                    t = f"{t}.{str(d[lc]).strip()}"; key = f'{node}/{exs}/{t}'; line_rows.append(key)
                else:
                    j = 2
                    while f'{node}/{exs}/{t}.{j}' in seen: j += 1
                    t = f'{t}.{j}'; key = f'{node}/{exs}/{t}'; hand_rows.append(key)
            seen[key] = d; gaps = gaps_of(d.get('Gaps'))"""),
 ("    facts_nodes[node] = {'as_of': as_of, 'version': version, 'records': n, 'records_by_exchange': counts,",
  "    if dup_rows or line_rows or hand_rows: print(node, 'FIX-01 rows sharing an exchange + symbol: identical (not loaded twice)', len(dup_rows), '| trading lines loaded apart', len(line_rows), '| other, loaded under .<n> (hand item)', len(hand_rows))\n"
  "    facts_nodes[node] = {'as_of': as_of, 'version': version, 'records': n, 'records_by_exchange': counts, **({'duplicate_rows': len(dup_rows), 'duplicate_row_keys': sorted(set(dup_rows))} if dup_rows else {}), **({'hand_rows': hand_rows} if hand_rows else {}),"),
 ("CH = {'tabs': {'SIX': 'SIX', 'BX Swiss': 'BX'}, 'ticker': 'Symbol',", "CH = {'tabs': {'SIX': 'SIX', 'BX Swiss': 'BX'}, 'ticker': 'Symbol', 'line_column': 'Trading currency',"),
])
edit('door_gate.py', [
 ("    if rel and rel.get('node') == node and rel.get('reason') == 'window roll' and new[0] >= int(rel.get('records_min', 10 ** 9)) and new[1] >= int(rel.get('events_min', 10 ** 9)):",
  "    if rel and rel.get('node') == node and rel.get('reason') in ('window roll', 'listing lines folded', 'duplicate rows') and new[0] >= int(rel.get('records_min', 10 ** 9)) and new[1] >= int(rel.get('events_min', 10 ** 9)):   # ALLOOLOO-FIX-01: the gate's own listed reasons (line 4) release too, each only for its exact served count"),
])
