r"""repeats_survey.py — ALLOOLOO-FIX-01 add-on 2 (CEO, 2026-11-28): read only, every market's issuer workbook (the one the loader reads: the newest assembled
<cc>-issuers.xlsx in the market store's pond), the two cases fixed in Switzerland and South Korea:
  (a) rows repeated verbatim (same exchange tab, same symbol, every column the same)
  (b) rows sharing an exchange + symbol that differ only in the trading-currency column (one listing, two currency lines)
  (c) any other rows sharing an exchange + symbol (named, not classed)
Per market: counted (the door's facts records), served (the door's index keys), and the repeats by type. Ships nothing. Writes read-repeats.json and prints the table.
The loader's own map (load_nodes.MAPS: tabs and symbol column) is used where it has the market; a market it does not map (us, which has its own pipeline) is read
on every sheet that has a Symbol/Ticker column, and says so."""
import io, json, os, re, sys, collections
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); sys.path.insert(0, r'C:\ALLOOLOO\CM-KG\RAILS\door')
import az, survey, openpyxl
import load_nodes as LN
CUR = ('Trading currency', 'Currency', 'Trading Currency')
def k(x):
    m = re.match(r'^(\d{4}-\d{2}-\d{2})(?:-(\d+))?$', x); return (m.group(1), int(m.group(2) or 1)) if m else (x, 0)
S = az.pond_stores(); out = {}
for n in survey.roster():
    cc = n['node'].split('-')[0]; s = S.get(cc)
    if not s: out[cc] = {'state': 'no store'}; continue
    c = az.container(s['account'], s['rg'], 'pond')
    fx = json.loads(c.get_blob_client('door/facts.json').download_blob().readall()); nf = (fx.get('nodes') or {}).get(n['node'], {})
    ix = json.loads(c.get_blob_client('door/index.json').download_blob().readall()); served = len(set(k_ for k_ in ix.get('keys', []) if k_.startswith(n['node'] + '/')))
    xs = [b.name for b in c.list_blobs(name_starts_with='pond/assembled/') if b.name.endswith(f'/{cc}-issuers.xlsx')]
    r = {'country': n['country'], 'counted': nf.get('records'), 'served': served, 'folded_listing_lines': nf.get('folded_listing_lines'), 'duplicate_rows_in_facts': nf.get('duplicate_rows')}
    if not xs: r['workbook'] = 'none in the store (the market loads from its own pipeline)'; out[cc] = r; print(cc, r); continue
    x = max(xs, key=lambda p: k(p.split('/')[2])); r['workbook'] = x
    wb = openpyxl.load_workbook(io.BytesIO(c.get_blob_client(x).download_blob().readall()), read_only=True)
    M = LN.MAPS.get(cc); groups = collections.defaultdict(list); rows = 0
    if M: tabs = [(t, ex, M['ticker']) for t, ex in M['tabs'].items()]; alt = M.get('alt_tabs') or {}
    else:
        tabs = []; alt = {}; r['map'] = 'not in the loader map: every sheet with a Symbol/Ticker column'
        for ws in wb.worksheets:
            hdr = next(ws.iter_rows(values_only=True), ())
            col = next((h for h in ('Symbol', 'Ticker') if h in hdr), None)
            if col: tabs.append((ws.title, ws.title, col))
    for tab, ex, col in tabs:
        name = next((t for t in (tab, tab[:31], alt.get(tab, tab), alt.get(tab, tab)[:31]) if t in wb.sheetnames), None)
        if not name: r.setdefault('missing_tabs', []).append(tab); continue
        it = wb[name].iter_rows(values_only=True); hdr = list(next(it))
        for row in it:
            d = dict(zip(hdr, row))
            if not d.get(col): continue
            rows += 1; groups[(ex, str(d[col]).strip())].append(d)
    a = b = o = 0; samples = {'verbatim': [], 'currency': [], 'other': []}
    for key, ds in groups.items():
        if len(ds) < 2: continue
        first = ds[0]
        for d in ds[1:]:
            diff = [h for h in set(first) | set(d) if str(first.get(h)) != str(d.get(h))]
            if not diff: a += 1; kind = 'verbatim'
            elif all(h in CUR or any(str(h).startswith(cu) for cu in CUR) or h == 'Gaps' for h in diff): b += 1; kind = 'currency'
            else: o += 1; kind = 'other'
            if len(samples[kind]) < 3: samples[kind].append({'exchange': key[0], 'symbol': key[1], 'differs_in': sorted(map(str, diff))[:6]})
    r.update({'rows_with_symbol': rows, 'distinct_exchange_symbol': len(groups), 'repeats_verbatim': a, 'repeats_currency_lines': b, 'repeats_other': o, 'samples': samples,
              'gap_counted_minus_served': (r['counted'] or 0) - served})
    out[cc] = r
    print(f"{cc:3} counted {r['counted']!s:>6} served {served:>6} gap {r['gap_counted_minus_served']:>5} | rows {rows:>6} distinct {len(groups):>6} | verbatim {a:>4} currency {b:>4} other {o:>4}", flush=True)
json.dump(out, open(os.path.join(H, 'read-repeats.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=str)
