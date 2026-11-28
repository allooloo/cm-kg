r"""verify_fix02.py — ALLOOLOO-FIX-02 close check (read only): night 2026-11-29.
  doors     ch / kr: done marker, facts (records, folded lines, duplicate rows), index keys, the gate's release (held or not), CA06849F1080 on the ch index,
            SIX/B and SIX/B.USD and KOSPI/439260(.2) served by the regional door
  pages     kr page ledger: the 39 merged (alias_of); markets.json issuers per market (ch, kr); the kr sitemap walked (entries, any of the 39 in it);
            each of the 39 asked on kr.getissuer.ai with no redirect follow (status, location)
Writes verify-fix02.json beside."""
import os, sys, json, re, gzip, urllib.request, http.client
sys.path.insert(0, r'C:\ALLOOLOO\SITE\GETISSUER-PAGES-01'); import az
H = os.path.dirname(os.path.abspath(__file__)); S = az.pond_stores(); out = {}; UA = {'user-agent': 'Allooloo estate (FIX-02 check)'}
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r: return r.status, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e: return e.code, ''
def head(host, path):
    c = http.client.HTTPSConnection(host, timeout=30); c.request('GET', path, headers=UA); r = c.getresponse(); return r.status, r.getheader('location')
for cc in ('ch', 'kr'):
    c = az.container(S[cc]['account'], S[cc]['rg'], 'pond'); g = lambda p: json.loads(c.get_blob_client(p).download_blob().readall()); node = f'{cc}-cm-kg'
    r = {}
    for m in ('done', 'failed', 'skipped'):
        try: r['marker'] = m; r['numbers_line'] = (g(f'sweeps/2026-11-29/{cc}/{m}.json')).get('numbers_line'); break
        except Exception: r['marker'] = None
    fx = g('door/facts.json')['nodes'][node]; ix = g('door/index.json'); keys = [k for k in ix['keys'] if k.startswith(node + '/')]
    r.update({'as_of': fx.get('as_of'), 'records': fx.get('records'), 'index_keys': len(keys), 'folded_listing_lines': fx.get('folded_listing_lines'), 'duplicate_rows': fx.get('duplicate_rows'),
              'line_rows': len(fx.get('line_rows') or []), 'hand_rows': len(fx.get('hand_rows') or []), 'dotted_keys_served': sum(1 for k in keys if re.search(r'\.(\d+|[A-Z]{3})$', k.split('/')[-1])),
              'held_dir': [b.name for b in c.list_blobs(name_starts_with='door-held/2026-11-2')][:4]})
    host = f'mcp.{node}.ai'
    if cc == 'ch':
        r['CA06849F1080 on the ch index'] = ix['isin'].get('CA06849F1080'); r['dotted ISINs answering'] = sum(1 for ks in ix['isin'].values() for k in ks if '.' in k.split('/')[-1])
        for p in ('/record/SIX/B', '/record/SIX/B.USD'):
            st, b = get(f'https://{host}{p}'); j = json.loads(b) if b.startswith('{') else {}; rec = j.get('record', j)
            r[p] = {'status': st, 'cmr': rec.get('cmr'), 'parent': (rec.get('parent') or {}).get('cmr'), 'lines': [x.get('cmr') for x in rec.get('listings') or []]}
    else:
        for p in ('/record/KOSPI/439260', '/record/KOSPI/439260.2'):
            st, b = get(f'https://{host}{p}'); j = json.loads(b) if b.startswith('{') else {}; rec = j.get('record', j); f = (rec.get('identity') or {}).get('region_native') or {}
            r[p] = {'status': st, 'cmr': rec.get('cmr'), 'region': f.get('value'), 'prior': [x.get('value') for x in f.get('prior_values') or []]}
    out[cc] = r; print(cc, json.dumps(r, ensure_ascii=False, indent=1))
# pages
P = az.container('alloolooissuerpages', az.RG, 'pages'); raw = P.get_blob_client('kr/ledger.json').download_blob().readall()
led = json.loads(gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw); K = led['keys']
want = [x['key'] for x in json.load(open(os.path.join(H, 'ledger-check.json')))['kr']]
pg = {'kr_39': {k: {'status': K[k].get('status'), 'alias_of': K[k].get('alias_of')} for k in want}}
pg['kr_39_merged'] = sum(1 for k in want if K[k].get('status') == 'merged')
mk = json.loads(az.container('alloolooissuerpages', az.RG, 'public').get_blob_client('markets.json').download_blob().readall())
pg['markets'] = {cc: {x: mk['markets'][cc].get(x) for x in ('issuers', 'night', 'lastmod', 'sitemaps')} for cc in ('ch', 'kr')}
locs = []
def walk(u, d=0):
    st, b = get(u)
    for l in re.findall(r'<loc>([^<]+)</loc>', b):
        l = l.replace('&amp;', '&')
        if '<sitemapindex' in b and d < 2: walk(l, d + 1)
        else: locs.append(l)
walk('https://kr.getissuer.ai/sitemap.xml?v=fix02')
paths = {re.sub(r'^https://kr\.getissuer\.ai/', '', l) for l in locs}
pg['kr_sitemap'] = {'entries': len(locs), 'of_the_39_in_it': sum(1 for k in want if k in paths), 'merged_targets_in_it': sum(1 for k in want if (K[k].get('alias_of') or '') in paths)}
red = {}
for k in want: red[k] = head('kr.getissuer.ai', '/' + k + '?v=fix02')
pg['redirects_301'] = sum(1 for s, l in red.values() if s == 301 and l and l.endswith('/' + K[[x for x in want if red[x] == (s, l)][0]].get('alias_of', '')))
pg['redirect_sample'] = dict(list(red.items())[:3]); pg['redirect_status'] = sorted({s for s, _ in red.values()})
pg['redirect_targets_ok'] = sum(1 for k, (s, l) in red.items() if s == 301 and l == f"https://kr.getissuer.ai/{K[k].get('alias_of')}")
out['pages'] = pg; print(json.dumps(pg, ensure_ascii=False, indent=1))
json.dump(out, open(os.path.join(H, 'verify-fix02.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
