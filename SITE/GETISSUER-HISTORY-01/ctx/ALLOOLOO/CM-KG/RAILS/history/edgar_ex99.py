r"""edgar_ex99.py — GETISSUER-HISTORY-01 (CEO note 2026-11-28): where a wire refuses machines, the company's release is read from the official filing.
For every 8-K / 6-K (and amendments) on the market's record (the backfill years of record and the live record), the filing index on EDGAR is read
(<cik>/<accession>/<accession>-index.htm, the filing's own document table) and every Exhibit 99 document's head (one ranged read) to tell a press release
(the exhibit's description, or its own first lines: "press release", "news release", "for immediate release", "communiqué") and to take its headline as
filed. Each release is a company release, source EDGAR, linked to its filing. Newest year first; SEC fair access: a declared user agent, PACE_RPS requests
a second for this reader (the two EDGAR readers of this build hold 8 together, under SEC's 10). Resumable: an accession already landed is skipped.
Lands: ex99/<year>/<run>-<n>.jsonl in the market's store (append-only chunks). Usage: python -X utf8 edgar_ex99.py <cc>"""
import os, sys, json, re, time, html, gzip, threading, datetime, urllib.request, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
CC = sys.argv[1]; RPS = float(os.environ.get('PACE_RPS', '6' if CC == 'us' else '2'))
UA = {'User-Agent': 'Allooloo Technologies Corp. developers@allooloo.ai', 'Accept-Encoding': 'gzip, deflate'}
os.environ.setdefault('HISTORY_NO_BUILD', '1')
T0 = datetime.datetime.now(datetime.timezone.utc); RUN = os.environ.get('CONTAINER_APP_JOB_EXECUTION_NAME') or f'ex99-{T0.strftime("%Y%m%dT%H%M%SZ")}'
def log(*a): print(datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S'), *a, flush=True)
import importlib.util
spec = importlib.util.spec_from_file_location('hb_store', os.path.join(HERE, 'history_store.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
C = S.container(CC)
_lock = threading.Lock(); _last = [0.0]
def get(url, rng=None):
    with _lock:
        w = _last[0] + 1.0 / RPS - time.time()
        if w > 0: time.sleep(w)
        _last[0] = time.time()
    h = dict(UA, **({'Range': f'bytes=0-{rng}'} if rng else {}))
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=40) as r:
                b = r.read(); b = gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b
                return r.status, b.decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 503): time.sleep(10 * (i + 1)); continue   # SEC asks for a pause: wait, never push
            return e.code, ''
        except Exception: time.sleep(3 * (i + 1))
    return None, ''
FORM = re.compile(r'^\s*(8-K|6-K)(/A)?\b')
def filings():
    """every 8-K / 6-K on the record: (year, accession, cik, form, date, exchange, ticker, filing url)"""
    seen = set(); fx = S.gj(C, 'backfill/facts.json') or {}
    names = [b.name for b in C.list_blobs(name_starts_with='backfill/')]
    for y in sorted((fx.get('years') or {}), reverse=True):
        root = fx['years'][y].get('root'); m = None
        for mn in [n for n in names if n.startswith(f'backfill/{y}/manifest') and n.endswith('.json')]:
            x = S.gj(C, mn)
            if x and x.get('hash_tree_root') == root and 'rows-hist-' not in str(x.get('rows_file')): m = x
        if not m: continue
        for r in S.stream(C, m['rows_file']):
            f = FORM.match(str(r.get('title') or '')) or FORM.match(str(r.get('category') or ''))
            u = str(r.get('url') or ''); mm = re.search(r'/edgar/data/(\d+)/(\d{18})/', u)
            if not (f and mm) or mm.group(2) in seen: continue
            seen.add(mm.group(2)); yield y, mm.group(2), mm.group(1), f.group(0).strip(), str(r.get('date'))[:10], r.get('exchange'), str(r.get('ticker') or '').upper(), u
    for b in C.list_blobs(name_starts_with='door/events/'):
        if not b.name.endswith('.json'): continue
        _, _, ex, code = b.name.split('/', 3)
        try: evs = json.loads(C.get_blob_client(b.name).download_blob().readall())
        except Exception: continue
        for e in evs if isinstance(evs, list) else []:
            f = FORM.match(str(e.get('title') or '')) or FORM.match(str(e.get('category') or ''))
            u = str(e.get('url') or ''); mm = re.search(r'/edgar/data/(\d+)/(\d{18})/', u)
            if not (f and mm) or mm.group(2) in seen: continue
            seen.add(mm.group(2)); yield str(e.get('date'))[:4], mm.group(2), mm.group(1), f.group(0).strip(), str(e.get('date'))[:10], ex, code[:-5].upper(), u
REL = re.compile(r'press release|news release|for immediate release|communiqu[eé]|media release|earnings release|announces?\b', re.I)
BOILER = re.compile(r'^(exhibit\s*99(\.\d+)?|ex-99(\.\d+)?|for immediate release|press release|news release|media release|contacts?:?|investor relations|page \d+|\W*)$', re.I)
def text_lines(h):
    h = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', ' ', h); h = re.sub(r'(?i)<br\s*/?>|</(p|div|tr|h\d|li|font|b|strong)>', '\n', h)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', h)); return [re.sub(r'\s+', ' ', l).strip() for l in t.split('\n') if l.strip()]
def headline(lines):
    for l in lines[:60]:
        if BOILER.match(l) or len(l) < 20 or len(l) > 300: continue
        if re.match(r'^\(?(nasdaq|nyse|tsx|otc)', l, re.I) or re.search(r'\b\d{5}(-\d{4})?\b.*\b(street|avenue|suite)\b', l, re.I): continue
        if sum(ch.isalpha() for ch in l) < 0.6 * len(l): continue
        return l
    return None
done = set()
for b in C.list_blobs(name_starts_with='ex99/'):
    if b.name.endswith('.jsonl'):
        for r in S.stream(C, b.name): done.add(r['acc'])
log(CC, 'already landed', len(done), '· pace', RPS, 'rps')
buf = {}; n = 0; chunk = 0; t0 = time.time(); stats = {'filings': 0, 'with_ex99': 0, 'releases': 0, 'index_unread': 0}
def flush(final=False):
    global chunk
    for y, rows in list(buf.items()):
        if rows and (final or len(rows) >= 400):
            chunk += 1; S.put(C, f'ex99/{y}/{RUN}-{chunk:05d}.jsonl', ('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n').encode('utf-8'), 'application/x-ndjson'); buf[y] = []
for y, acc, cik, form, date, ex, tk, furl in filings():
    if acc in done: continue
    dashed = f'{acc[:10]}-{acc[10:12]}-{acc[12:]}'; iurl = f'https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{dashed}-index.htm'
    st, h = get(iurl); stats['filings'] += 1
    rec = {'acc': dashed, 'cik': cik, 'form': form, 'date': date, 'exchange': ex, 'ticker': tk, 'filing_url': furl, 'index_url': iurl, 'docs': []}
    if st != 200: rec['index_status'] = st; stats['index_unread'] += 1
    else:
        for row in re.findall(r'(?is)<tr[^>]*>(.*?)</tr>', h):
            cells = re.findall(r'(?is)<td[^>]*>(.*?)</td>', row)
            if len(cells) < 4: continue
            typ = html.unescape(re.sub(r'<[^>]+>', '', cells[3])).strip().upper()
            if not typ.startswith('EX-99'): continue
            a = re.search(r'href="([^"]+)"', cells[2]); desc = html.unescape(re.sub(r'<[^>]+>', '', cells[1])).strip()
            if not a: continue
            durl = 'https://www.sec.gov' + a.group(1) if a.group(1).startswith('/') else a.group(1)
            if durl.lower().endswith(('.pdf', '.jpg', '.png', '.gif', '.xls', '.xlsx', '.zip')): rec['docs'].append({'type': typ, 'desc': desc, 'url': durl, 'release': bool(REL.search(desc)), 'headline': None}); continue
            s2, body = get(durl, 24000); ls = text_lines(body) if s2 in (200, 206) else []
            head = ' '.join(ls[:25])
            is_rel = bool(REL.search(desc) or re.search(r'press release|news release|for immediate release|communiqu[eé] de presse|media release', head, re.I))
            rec['docs'].append({'type': typ, 'desc': desc, 'url': durl, 'release': is_rel, 'headline': headline(ls) if is_rel else None})
        if rec['docs']: stats['with_ex99'] += 1
        stats['releases'] += sum(1 for d in rec['docs'] if d['release'])
    buf.setdefault(y, []).append(rec); n += 1
    if n % 400 == 0: flush(); log(CC, n, 'filings', stats, f'{n / (time.time() - t0):.2f}/s · year {y}')
flush(final=True); log(CC, 'done', stats)
