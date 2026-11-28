r"""wire_pages.py — GETISSUER-HISTORY-01 §3.2: each company's own page on the wires that allow machines (robots.txt read 2026-11-28), five years deep.
Wires read: Canada Newswire (newswire.ca) and PR Newswire (prnewswire.com) — one platform, the company page /news/<slug>/?page=N&pagesize=100.
Refusing machines (a gap named in the report, never worked around): GlobeNewswire, Business Wire (403 to robots.txt), Newsfile (empty 202), Actusnews (Disallow: /).
Discovery never uses a name alone:
  1. a release of that wire the record already holds for the company (its own "News provided by" link names the company page), or
  2. the wire's own search for the company's exchange-and-ticker tag as the record holds it, e.g. "NYSE: ABC".
Link: the page is the company's only when a release read from it carries the company's exchange-and-ticker tag, its ISIN or its LEI (verified_by). A page that
cannot be verified goes on the review list (wirepages/review-<wire>.json), never on a record. Pace: one request every PACE_S seconds per wire (default 2).
Lands wirepages/<wire>/<EX>/<code>.jsonl (the company's releases from 2021, from its verified page; rewritten each read) and wirepages/state-<wire>.json.
Usage: python -X utf8 wire_pages.py <cc> [wire ...]"""
import os, sys, re, json, time, html, gzip, datetime, urllib.request, urllib.error, urllib.parse, importlib.util, collections
HERE = os.path.dirname(os.path.abspath(__file__)); CC = sys.argv[1]; NODE = f'{CC}-cm-kg'
spec = importlib.util.spec_from_file_location('hb_store', os.path.join(HERE, 'history_store.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S); C = S.container(CC)
WIRES = {'cnw': ('Canada Newswire (CNW)', 'https://www.newswire.ca'), 'prn': ('PR Newswire', 'https://www.prnewswire.com')}
WANT = sys.argv[2:] or list(WIRES); PACE = float(os.environ.get('PACE_S', '2')); EPOCH = '2021-01-01'
UA = {'User-Agent': 'Allooloo estate reader (developers@allooloo.ai)', 'Accept-Encoding': 'gzip'}
def log(*a): print(datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S'), *a, flush=True)
_last = collections.defaultdict(float)
def get(url):
    h = urllib.parse.urlsplit(url).hostname; w = _last[h] + PACE - time.time()
    if w > 0: time.sleep(w)
    _last[h] = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
            b = r.read(); return r.status, (gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e: return e.code, ''
    except Exception: return None, ''
EXN = {'TSX': 'TSX', 'TSXV': 'TSXV|TSX-V|TSX VENTURE', 'CSE': 'CSE', 'CBOE-CANADA': 'CBOE CANADA|NEO|CBOE CA', 'NYSE': 'NYSE', 'NASDAQ': 'NASDAQ|NASDAQGS|NASDAQGM|NASDAQCM', 'NYSE-AMERICAN': 'NYSE AMERICAN|NYSE MKT',
       'CBOE': 'CBOE', 'LSE': 'LSE|LON', 'AIM': 'AIM|LSE', 'ASX': 'ASX', 'SGX': 'SGX', 'HKEX': 'HKEX|HKSE|SEHK'}
def tag_re(ex, tk):
    xs = EXN.get(ex.upper(), re.escape(ex)); return re.compile(r'\b(?:' + xs + r')\s*:\s*' + re.escape(tk) + r'\b', re.I)
ix = S.gj(C, 'door/index.json') or {}; keys = [k for k in ix.get('keys', []) if k.startswith(NODE + '/')]
CO = {}
for k in keys:
    _, ex, code = k.split('/', 2); r = S.gj(C, f'door/records/{ex}/{re.sub(r"[^A-Za-z0-9.\-]", "_", code)}.json') or {}
    v = lambda f: ((r.get('identity') or {}).get(f) or {}).get('value')
    CO[k] = {'ex': ex, 'code': code, 'tk': str(v('ticker') or code).upper(), 'isin': (v('isin') or '').upper(), 'lei': (v('lei') or '').upper()}
log(NODE, 'companies', len(CO))
def seeds(host):
    """the wire's releases the record already holds, by company (live record and the backfill years of record)"""
    out = collections.defaultdict(list)
    for b in C.list_blobs(name_starts_with='door/events/'):
        if not b.name.endswith('.json'): continue
        _, _, ex, code = b.name.split('/', 3); k = f'{NODE}/{ex}/{code[:-5]}'
        try: evs = json.loads(C.get_blob_client(b.name).download_blob().readall())
        except Exception: continue
        for e in evs if isinstance(evs, list) else []:
            if host in str(e.get('url') or '') and len(out[k]) < 3: out[k].append(e['url'])
    return out
MON = {m: i + 1 for i, m in enumerate(['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'])}
def pdate(s):
    m = re.search(r'([A-Z][a-z]{2})\w*\.? (\d{1,2}), (20\d\d)', s or ''); return f'{m.group(3)}-{MON[m.group(1)]:02d}-{int(m.group(2)):02d}' if m and m.group(1) in MON else None
def provider(page):
    m = re.search(r'News provided by\s*(?:<[^>]+>\s*)*<a[^>]+href="(/news/[^"/]+/)"', page, re.S) or re.search(r'href="(/news/[a-z0-9.\-]+/)"', page); return m.group(1) if m else None
def verify(c, text):
    t = html.unescape(re.sub(r'<[^>]+>', ' ', text))
    if tag_re(c['ex'], c['tk']).search(t): return 'exchange-and-ticker tag'
    if c['isin'] and c['isin'] in t.upper(): return 'ISIN'
    if c['lei'] and c['lei'] in t.upper(): return 'LEI'
    return None
def cards(page, base):
    for c in re.findall(r'(?s)<div class="card col-view".*?</a>', page):
        a = re.search(r'href="([^"]+)"', c); h = re.search(r'(?s)<h3>\s*<small>([^<]+)</small>(.*?)</h3>', c); p = re.search(r'(?s)<p[^>]*>(.*?)</p>', c)
        if a and h: yield {'url': urllib.parse.urljoin(base, a.group(1)), 'date': pdate(h.group(1)), 'title': html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', h.group(2)))).strip(), 'summary': html.unescape(re.sub(r'<[^>]+>', ' ', p.group(1))).strip() if p else ''}
for w in WANT:
    fam, base = WIRES[w]; host = urllib.parse.urlsplit(base).hostname.replace('www.', ''); sd = seeds(host); review = []; st = collections.Counter(); t0 = time.time()
    for k, c in CO.items():
        page = None; how = None
        for u in sd.get(k, []):   # route 1: a held release names the company page
            s, b = get(u)
            if s == 200:
                pv = provider(b); vb = verify(c, b)
                if pv and vb: page, how = pv, f'{vb} in a release the record held ({u})'; break
                if pv: review.append({'company': k, 'page': base + pv, 'why': 'no tag or identifier of this company in the release', 'release': u})
        if not page and c['tk'] and re.match(r'^[A-Z0-9.\-]{1,10}$', c['tk']):   # route 2: the wire's own search, by the company's tag as the record holds it
            q = f"{c['ex'].replace('-', ' ')}: {c['tk']}"; s, b = get(f"{base}/search/news/?keyword={urllib.parse.quote(q)}&pagesize=25")
            for r in list(cards(b, base))[:2] if s == 200 else []:
                if not verify(c, r['title'] + ' ' + r['summary']): continue
                s2, b2 = get(r['url']); pv = provider(b2) if s2 == 200 else None; vb = verify(c, b2) if s2 == 200 else None
                if pv and vb: page, how = pv, f'{vb} in the release found by the wire\'s search for "{q}"'; break
        if not page: st['no page'] += 1; continue
        items = []; n = 1
        while n <= 60:
            s, b = get(f'{base}{page}?page={n}&pagesize=100')
            cs = list(cards(b, base)) if s == 200 else []
            if not cs: break
            items += [x for x in cs if x['date'] and x['date'] >= EPOCH]
            if min((x['date'] or '9') for x in cs) < EPOCH or len(cs) < 100: break
            n += 1
        rows = [{'date': x['date'], 'title': x['title'], 'url': x['url'], 'wire': fam, 'source': fam, 'event_type': 'newswire_release', 'detail': x['summary'][:400], 'company_page': base + page, 'verified_by': how} for x in items]
        S.put_mutable(C, f"wirepages/{fam}/{c['ex']}/{re.sub(r'[^A-Za-z0-9.\-]', '_', c['code'])}.jsonl", ('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n').encode('utf-8'))
        st['pages linked'] += 1; st['releases'] += len(rows)
        if st['pages linked'] % 50 == 0: log(w, dict(st), f'{time.time() - t0:.0f}s')
    S.put_mutable(C, f'wirepages/review-{w}.json', json.dumps(review, ensure_ascii=False, indent=1).encode('utf-8'))
    S.put_mutable(C, f'wirepages/state-{w}.json', json.dumps({'wire': fam, 'market': CC, 'read_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), **st, 'review': len(review), 'seeded_companies': len(sd)}, indent=1).encode('utf-8'))
    log(CC, w, 'done', dict(st), 'review', len(review))
