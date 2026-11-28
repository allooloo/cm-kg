r"""pages.py — GETISSUER-PAGES-01 (CEO, 2026-11-27; Build Guide getissuer v1): the issuer page set of getissuer.ai, generated from the signed issuer record each
market's node already publishes. Its own job (issuer-pages, allooloo-issuerpages) and its own store (alloolooissuerpages/pages).

Reads (read-only SAS, container 'pond' of each market store): door/index.json, door/records/<EX>/<code>.json, door/events/<EX>/<code>.json,
research/state/pages.jsonl (which research pages exist), sweeps/<night>/<cc>/{done,failed,skipped}.json (has the market landed?).
Writes NOTHING in any node store: its SAS there is read + list only. Writes only its own container (create + write + list; no delete permission).

A market is regenerated only after it has landed in the overnight run: sweeps/<NIGHT>/<cc>/done.json present. A market whose night folder exists with no
marker is landing: skipped, its last page set stays. A failed or skipped market keeps its last page set.

One issuer = the records of one market that share a Legal Entity Identifier, else an ISIN (union of both). One page per issuer, on its home market only:
where the same identifier is held by more than one market, home is the market whose country the record names (headquarters, jurisdiction or state of
incorporation), else the market of the ISIN's country prefix, else the market holding more listings, else roster order. The others leave it out, with why.
Key (the address after the market host): LEI, else ISIN, else EXCHANGE-TICKER, fixed once chosen (ledger). A key never moves and is never reused: an
issuer that leaves the record keeps its address, which then says it is no longer listed and since when.
lastmod of an issuer page = the date its data last changed: a hash over every identity value, the aliases, the halt flag, its listings and its five latest
dated disclosures. The record's read date (as_of) and read times are not data and do not move it.

Env: NIGHT (default: the latest night with a marker per market), MARKETS (comma list; default every live roster market), FORCE=1 (regenerate even if
the market's night was already generated; unchanged blobs still come from the read cache), FORCE_READ=1 (read every blob again), THREADS (default 24), DRY=1 (read and count, write nothing).
Secret IP_STORES = {"own": {"base": url, "sas": token}, "ponds": {"<cc>": {"base": url, "sas": token}}}."""
import os, sys, json, re, time, hashlib, datetime, gzip, urllib.parse, urllib.request, concurrent.futures as cf
from azure.storage.blob import ContainerClient, ContentSettings
T0 = time.time(); TODAY = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
S = json.loads(os.environ['IP_STORES']); NIGHT_ENV = os.environ.get('NIGHT') or ''; FORCE = os.environ.get('FORCE') == '1'; FORCE_READ = os.environ.get('FORCE_READ') == '1'; DRY = os.environ.get('DRY') == '1'
THREADS = int(os.environ.get('THREADS') or '24'); ONLY = [x for x in (os.environ.get('MARKETS') or '').split(',') if x]
PAGE = 200; SM_MAX = 50000; LATEST = 5; YEAR_PAGE = 500; LATEST_H = 10   # GETISSUER-HISTORY-01: ten latest company releases and statutory filings; year pages split at 500
OWN = ContainerClient.from_container_url(S['own']['base'] + '?' + S['own']['sas'])
def log(*a): print(f"{datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S')} " + ' '.join(str(x) for x in a), flush=True)
def pond(cc): p = S['ponds'][cc]; return ContainerClient.from_container_url(p['base'] + '?' + p['sas'])
def gj(c, name):
    try: b = c.get_blob_client(name).download_blob().readall()
    except Exception as e:
        if getattr(e, 'status_code', None) == 404 or 'BlobNotFound' in str(e): return None
        raise
    if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)   # a .gz blob read raw; one stored with content-encoding gzip comes back decoded
    return json.loads(b.decode('utf-8'))
WROTE = {'files': 0, 'bytes': 0}
def put(name, obj, gz=False):
    if DRY: return
    b = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    if gz: b = gzip.compress(b)
    OWN.upload_blob(name, b, overwrite=True, content_settings=ContentSettings(content_type='application/gzip' if gz else 'application/json', cache_control='public, max-age=300'))
    WROTE['files'] += 1; WROTE['bytes'] += len(b)
def bkey(k): return urllib.parse.quote(k, safe='-_.~')   # the blob name of a key == JS encodeURIComponent with !'()* also encoded
def slug(t): return re.sub(r'[^A-Za-z0-9.\-]', '_', t)

# ---------- the roster (list_nodes at the router; never an address built from a code)
def roster():
    req = urllib.request.Request('https://mcp.getissuer.ai/mcp', data=json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': {'name': 'list_nodes', 'arguments': {}}}).encode(),
                                 headers={'content-type': 'application/json', 'accept': 'application/json', 'user-agent': 'Allooloo estate (getissuer pages job)'})
    return [n for n in json.load(urllib.request.urlopen(req, timeout=60))['result']['structuredContent']['nodes'] if n.get('live')]

# ---------- has the market landed?
def landing_state(c, cc):
    """('landed', night) for the night asked (or the latest night with a marker); ('landing', night) when that night's folder has no marker yet"""
    nights = [NIGHT_ENV] if NIGHT_ENV else [(datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=d)).isoformat() for d in range(0, 8)]
    for n in nights:
        names = [b.name.rsplit('/', 1)[-1] for b in c.list_blobs(name_starts_with=f'sweeps/{n}/{cc}/')]
        if not names: continue
        if 'done.json' in names: return 'landed', n
        if 'failed.json' in names or 'skipped.json' in names:
            if NIGHT_ENV: return ('failed' if 'failed.json' in names else 'skipped'), n
            continue
        return 'landing', n
    return 'no marker', None

# ---------- one market's summary of every record (cached by blob etag: an unchanged blob is not read again)
V = lambda r, f: (r.get('identity', {}).get(f) or {}).get('value') if isinstance(r.get('identity', {}).get(f), dict) else None
LEI_RE = re.compile(r'^[A-Z0-9]{18}[0-9]{2}$'); ISIN_RE = re.compile(r'^[A-Z]{2}[A-Z0-9]{9}[0-9]$')
def norm_ident(x, rx):
    x = str(x or '').strip().upper(); return x if rx.match(x) else None
def hist_compact(h):
    """GETISSUER-HISTORY-01: what a company page needs from its history file (the year pages read the file itself)"""
    if not h: return None
    main = [x for x in h.get('items') or [] if x.get('class') in ('release', 'statutory')]
    first = lambda x: (x.get('links') or [{}])[0]
    return {'years': h.get('years') or {}, 'sources': [[s.get('class'), s.get('source'), s.get('first'), s.get('last')] for s in h.get('sources') or []],
            'latest': [{'date': x['date'], 'title': x.get('title'), 'type': x.get('type'), 'url': first(x).get('u'), 'source': first(x).get('f')} for x in main[:LATEST_H]],
            'listed': h.get('listed'), 'run': h.get('run'), 'items': len(h.get('items') or [])}
def summarise(cmr, rec, events, hist=None):
    idn = rec.get('identity') or {}
    data = {f: (v.get('value') if isinstance(v, dict) else v) for f, v in sorted(idn.items())}
    data['_aliases'] = [a.get('value') for a in (rec.get('aliases') or []) if isinstance(a, dict)]; data['_halt'] = (rec.get('halt') or {}).get('value')
    ev = [{'date': e.get('date'), 'title': e.get('title'), 'url': e.get('url'), 'source': e.get('source')} for e in (events or [])[:LATEST]]
    derivative = bool(V(rec, 'product_line') or V(rec, 'underlying') or V(rec, 'contract_size'))
    hc = hist_compact(hist)
    h = hashlib.sha256(json.dumps([data, ev, hc], sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:20]
    _, ex, code = cmr.split('/', 2)
    return {'cmr': cmr, 'ex': ex, 'code': code, 'exname': V(rec, 'exchange'), 'ticker': (V(rec, 'trading_symbol') if ISIN_RE.match(str(V(rec, 'ticker') or '').upper()) and V(rec, 'trading_symbol') else V(rec, 'ticker')) or code,   # §6.6: the exchange's ticker, never an ISIN where the record holds the symbol 'name': V(rec, 'name'), 'native': V(rec, 'name_native') or V(rec, 'stock_name'),
            'lei': norm_ident(V(rec, 'lei'), LEI_RE), 'isin': norm_ident(V(rec, 'isin'), ISIN_RE), 'as_of': rec.get('as_of'), 'country': ' | '.join(str(V(rec, f) or '') for f in ('hq_country', 'jurisdiction', 'state_of_incorporation', 'register_authority')),
            'derivative': derivative, 'hash': h, 'events': ev, 'hist': hc, 'event_count': rec.get('event_count'), 'kid': (rec.get('signature') or {}).get('kid')}
def market_summary(cc):
    c = pond(cc); ix = gj(c, 'door/index.json')
    if not ix: raise RuntimeError(f'{cc}: door/index.json not in the store')
    keys = [k for k in ix.get('keys') or [] if k.startswith(f'{cc}-cm-kg/')]
    tags = {}
    for pre in ('door/records/', 'door/events/', 'history/'):
        for b in c.list_blobs(name_starts_with=pre): tags[b.name] = b.etag
    cache = gj(OWN, f'{cc}/cache.json.gz') or {}; out = {}; read = [0]
    def one(k):
        _, ex, code = k.split('/', 2); rn = f'door/records/{ex}/{slug(code)}.json'; en = f'door/events/{ex}/{slug(code)}.json'; hn = f'history/{ex}/{slug(code)}.json'; et = (tags.get(rn), tags.get(en), tags.get(hn))
        old = cache.get(k)
        if old and old.get('et') == list(et) and not FORCE_READ: return k, old
        rec = gj(c, rn)
        if not rec: return k, None
        evs = gj(c, en) if tags.get(en) else []
        hist = gj(c, hn) if tags.get(hn) else None
        read[0] += 1; s = summarise(k, rec, evs, hist); s['et'] = list(et); return k, s
    with cf.ThreadPoolExecutor(THREADS) as pool:
        for k, s in pool.map(one, keys):
            if s: out[k] = s
    research = {}   # research page -> its own date (as_of of the page as last written: the research chain rewrites a page only when it changes)
    try:
        b = c.get_blob_client('research/state/pages.jsonl').download_blob().readall().decode('utf-8')
        for line in b.splitlines():
            m = re.search(r'"cmr"\s*:\s*"([^"]+)"', line[:400]); d = re.search(r'"as_of"\s*:\s*"(\d{4}-\d{2}-\d{2})"', line[:400])
            if m: research[m.group(1)] = d.group(1) if d else None
    except Exception: pass
    return out, read[0], len(keys), research

# ---------- issuers: union of records on LEI and ISIN within a market
def group(summ):
    par = {}
    def f(x):
        while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
        return x
    def u(a, b): par[f(a)] = f(b)
    for k, s in summ.items():
        f('c:' + k)
        if s['lei']: u('c:' + k, 'l:' + s['lei'])
        if s['isin']: u('c:' + k, 'i:' + s['isin'])
    g = {}
    for k in summ: g.setdefault(f('c:' + k), []).append(k)
    return [sorted(v, key=lambda k: (summ[k]['ex'], summ[k]['ticker'])) for v in g.values()]
ISIN_CC = {'GB': 'uk'}   # the ISIN prefix that is not the roster node's own label; every other prefix is compared in lower case
def home_of(holders, country_of):
    """holders: {cc: [summaries]} for one identifier. Returns (home cc, rule)."""
    named = [cc for cc, ss in holders.items() if any(country_of[cc].lower() in (s['country'] or '').lower() for s in ss)]
    if len(named) == 1: return named[0], 'the market whose country the record names'
    pre = [cc for cc, ss in holders.items() if any(s['isin'] and (ISIN_CC.get(s['isin'][:2]) or s['isin'][:2].lower()) == cc for s in ss)]
    if len(pre) == 1: return pre[0], "the market of the ISIN's country"
    most = sorted(holders, key=lambda cc: -len(holders[cc])); return most[0], 'the market holding the most listings'

def cp_dates(run):
    """getcounterparty.ai's market sitemaps: the date each firm record last changed. The fill writes a firm's cur/ copy only when the firm gets a new version,
    so that blob's last-modified date is the record's change date. Read-only SAS on each counterparty store; one public file per market (cp/<cc>.json)."""
    if not S.get('cp') or not S.get('pub') or DRY: return
    pubc = ContainerClient.from_container_url(S['pub']['base'] + '?' + S['pub']['sas']); out = {}
    for cc, p in S['cp'].items():
        try:
            c = ContainerClient.from_container_url(p['base'] + '?' + p['sas'])
            m = {urllib.parse.unquote(b.name[4:-5]): b.last_modified.date().isoformat() for b in c.list_blobs(name_starts_with='cur/') if b.name.endswith('.json')}
            pubc.upload_blob(f'cp/{cc}.json', json.dumps(m, ensure_ascii=False, separators=(',', ':')).encode('utf-8'), overwrite=True, content_settings=ContentSettings(content_type='application/json', cache_control='public, max-age=3600'))
            out[cc] = len(m)
        except Exception as e: out[cc] = 'not read: ' + repr(e)[:120]
    run['counterparty_dates'] = out; log('counterparty record dates:', sum(v for v in out.values() if isinstance(v, int)), 'firms in', sum(1 for v in out.values() if isinstance(v, int)), 'markets')
def main():
    nodes = roster(); country = {n['node'].split('-')[0]: n['country'] for n in nodes}; order = [n['node'].split('-')[0] for n in nodes]
    mcp = {n['node'].split('-')[0]: n['regional_door'] for n in nodes}
    run = {'order': 'GETISSUER-PAGES-01', 'started': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'night_env': NIGHT_ENV or None, 'markets': {}, 'dry': DRY}
    todo = [cc for cc in order if (not ONLY or cc in ONLY) and cc in S['ponds']]
    state = {}
    for cc in order:
        if cc not in S['ponds']: run['markets'][cc] = {'state': 'no store'}; continue
        st, night = landing_state(pond(cc), cc); state[cc] = (st, night)
    prev = gj(OWN, 'index.json') or {'markets': {}}
    # 1. summaries: fresh for the markets this run regenerates (landed, not yet generated for that night); last run's cache for the others
    summ = {}; fresh = []
    for cc in order:
        if cc not in S['ponds']: continue
        st, night = state[cc]; done_before = (prev['markets'].get(cc) or {}).get('night')
        go = cc in todo and st == 'landed' and (FORCE or done_before != night)
        if go:
            t = time.time(); s, nread, nkeys, research = market_summary(cc); summ[cc] = (s, research); fresh.append(cc)
            log(cc, 'summarised', len(s), 'of', nkeys, 'records; read', nread, 'changed blobs', f'{time.time() - t:.0f}s')
        else:
            cache = gj(OWN, f'{cc}/cache.json.gz') or {}; summ[cc] = ({k: v for k, v in cache.items()}, set((gj(OWN, f'{cc}/research.json') or [])))   # (a set of cmr here; only membership is read for a kept market)
            run['markets'][cc] = {'state': 'kept: ' + (st if st != 'landed' else f'night {night} already generated'), 'night': night}
            if cc in todo: log(cc, 'not regenerated:', run['markets'][cc]['state'])
    # 2. issuers in each market, and the home of every identifier held by more than one market
    groups = {cc: group({k: v for k, v in summ[cc][0].items() if not v.get('derivative')}) for cc in order if cc in summ}
    holders = {}
    for cc, gs in groups.items():
        for i, g in enumerate(gs):
            ids = {('l:' + summ[cc][0][k]['lei']) for k in g if summ[cc][0][k]['lei']} | {('i:' + summ[cc][0][k]['isin']) for k in g if summ[cc][0][k]['isin']}
            for x in ids: holders.setdefault(x, {}).setdefault(cc, []).append(i)
    away = {cc: {} for cc in groups}   # group index -> (home cc, rule)
    for x, h in holders.items():
        if len(h) < 2: continue
        hs = {cc: [summ[cc][0][k] for i in idx for k in groups[cc][i]] for cc, idx in h.items()}; home, rule = home_of(hs, country)
        for cc, idx in h.items():
            if cc != home:
                for i in idx: away[cc].setdefault(i, (home, rule))
    # 3. write each fresh market's page set
    for cc in fresh:
        t = time.time(); s, research = summ[cc]; night = state[cc][1]
        ledger = gj(OWN, f'{cc}/ledger.json') or {'keys': {}, 'cmr': {}}; K = ledger['keys']; CM = ledger['cmr']
        exch = {}; issuers = []; left_out = {'a derivative contract, not an issuer': sum(1 for v in s.values() if v.get('derivative'))}; held_elsewhere = {}
        rules = {'LEI': 0, 'ISIN': 0, 'EXCHANGE-TICKER': 0}; collide = []
        exset = set(v['ex'] for v in s.values())
        for i, g in enumerate(groups[cc]):
            if i in away[cc]:
                home, rule = away[cc][i]; held_elsewhere[home] = held_elsewhere.get(home, 0) + 1
                for k in g:
                    was = CM.get(k)
                    if was and (K.get(was) or {}).get('status') == 'listed':   # it had a page here: the address stays and says where the issuer's page now is
                        K[was].update({'status': 'moved', 'home': home, 'since': TODAY, 'lastmod': TODAY})
                        put(f'{cc}/i/{bkey(was)}.json', {'key': was, 'market': cc, 'status': 'moved', 'home': home, 'home_country': country[home], 'home_host': f'{home}.getissuer.ai', 'since': TODAY, 'lastmod': TODAY, 'name': K[was].get('name')})
                    CM.setdefault(k, None)
                continue
            rs = [s[k] for k in g]
            prior = sorted({CM[k] for k in g if CM.get(k)}, key=lambda x: (K.get(x, {}).get('first') or '9', x))
            if prior: key = prior[0]; rule = K[key].get('rule')
            else:
                lei = next((r['lei'] for r in rs if r['lei']), None); isin = next((r['isin'] for r in rs if r['isin']), None)
                if lei: key, rule = lei, 'LEI'
                elif isin: key, rule = isin, 'ISIN'
                else: key, rule = f"{rs[0]['ex']}-{rs[0]['ticker']}", 'EXCHANGE-TICKER'
                if key in exset or (key in K and set(K[key].get('cmrs') or []) - set(g) and K[key].get('status') == 'listed'):
                    collide.append(key); key = f"{rs[0]['ex']}-{rs[0]['code']}"; rule = 'EXCHANGE-TICKER'
            for p in prior[1:]: K[p].update({'status': 'merged', 'alias_of': key, 'since': K[p].get('since') or TODAY})
            rules[rule] = rules.get(rule, 0) + 1
            h = hashlib.sha256('|'.join(r['hash'] for r in rs).encode()).hexdigest()[:20]
            e = K.get(key) or {'first': TODAY, 'rule': rule}
            changed = e.get('hash') != h or e.get('status') != 'listed'
            e.update({'rule': rule, 'cmrs': g, 'status': 'listed', 'hash': h, 'lastmod': TODAY if changed or not e.get('lastmod') else e['lastmod']}); e.pop('left_on', None); e.pop('alias_of', None)
            K[key] = e
            for k in g: CM[k] = key
            name = next((r['name'] for r in rs if r['name']), None) or key
            latest = sorted([dict(ev, cmr=r['cmr']) for r in rs for ev in r['events'] if ev.get('date')], key=lambda x: x['date'], reverse=True)[:LATEST]
            doc = {'key': key, 'rule': rule, 'market': cc, 'country': country[cc], 'name': name, 'native': next((r['native'] for r in rs if r['native'] and r['native'] != name), None),
                   'listings': [{'cmr': r['cmr'], 'ex': r['ex'], 'exname': r['exname'], 'ticker': r['ticker'], 'code': r['code'], 'isin': r['isin'], 'lei': r['lei'], 'as_of': r['as_of'], 'research': r['cmr'] in research} for r in rs],
                   'lei': next((r['lei'] for r in rs if r['lei']), None), 'isins': sorted({r['isin'] for r in rs if r['isin']}), 'latest': latest, 'read': max((r['as_of'] or '' for r in rs), default=''),
                   'lastmod': e['lastmod'], 'first': e['first'], 'status': 'listed', 'kid': next((r['kid'] for r in rs if r['kid']), None), 'mcp': mcp[cc]}
            H = [r.get('hist') for r in rs if r.get('hist')]
            if H:   # GETISSUER-HISTORY-01 §6.2: one history line for the company (its listings together), the sources with their years, the ten latest
                yrs = {}
                for x in H:
                    for y, v in x['years'].items():
                        t_ = yrs.setdefault(y, {'company_releases': 0, 'statutory_filings': 0, 'insider_and_holder_filings': 0})
                        for kk in t_: t_[kk] += int(v.get(kk) or 0)
                src = {}
                for x in H:
                    for cl, so, f0, l0 in x['sources']:
                        z = src.setdefault((cl, so), [cl, so, f0, l0]); z[2] = min(z[2], f0); z[3] = max(z[3], l0)
                doc['history'] = {'years': dict(sorted(yrs.items(), reverse=True)), 'sources': sorted(src.values(), key=lambda z: ({'exchange': 0, 'regulator': 0, 'wire': 1}.get(z[0], 2), z[2])),
                                  'latest': sorted([l for x in H for l in x['latest']], key=lambda l: l['date'] or '', reverse=True)[:LATEST_H], 'listed': min((x.get('listed') for x in H if x.get('listed')), default=None)}
            if changed or e.get('written') != h: put(f'{cc}/i/{bkey(key)}.json', doc); e['written'] = h
            if H and (changed or e.get('years_written') != h):   # §6.3 year pages: read the history files themselves (only when the company's data changed)
                items = []
                for r in rs:
                    if r.get('hist'):
                        _, ex_, code_ = r['cmr'].split('/', 2); hf = gj(pond(cc), f'history/{ex_}/{slug(code_)}.json') or {}
                        items += [dict(x, cmr=r['cmr']) for x in hf.get('items') or []]
                yd = e.setdefault('years', {})
                for y in doc['history']['years']:
                    yi = sorted([x for x in items if x['date'][:4] == y and x['class'] in ('release', 'statutory')], key=lambda x: x['date'], reverse=True) + \
                         sorted([x for x in items if x['date'][:4] == y and x['class'] == 'insider'], key=lambda x: x['date'], reverse=True)
                    yh = hashlib.sha256(json.dumps(yi, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:20]
                    if (yd.get(y) or [None])[0] == yh: continue
                    n_ = max(1, -(-len(yi) // YEAR_PAGE))
                    for p_ in range(n_):
                        put(f'{cc}/y/{bkey(key)}/{y}/{p_ + 1}.json', {'key': key, 'market': cc, 'name': name, 'year': y, 'page': p_ + 1, 'pages': n_, 'total': len(yi),
                            'counts': doc['history']['years'][y], 'items': [{'date': x['date'], 'title': x.get('title'), 'titles': x.get('titles'), 'type': x.get('type'), 'class': x['class'],
                            'links': [{'u': l.get('u'), 'f': l.get('f')} for l in (x.get('links') or [])][:4]} for x in yi[p_ * YEAR_PAGE:(p_ + 1) * YEAR_PAGE]]})
                    yd[y] = [yh, TODAY]
                e['years_written'] = h
            issuers.append(doc)
            for r in rs: exch.setdefault(r['ex'], {'code': r['ex'], 'names': {}, 'keys': set()}); exch[r['ex']]['names'][r['exname']] = exch[r['ex']]['names'].get(r['exname'], 0) + 1; exch[r['ex']]['keys'].add(key)
        live = {d['key'] for d in issuers}
        gone = 0
        for key, e in K.items():
            if e.get('status') == 'listed' and key not in live and e.get('cmrs'):   # ALLOOLOO-FIX-02: a page whose every record was a FIX-01 extra row (<sym>.<n> or <sym>.<CUR>; never a share class such as BT.A or ZBBZ.U) now held by one live page is merged into it (301, out of the sitemap)
                _t = {CM.get(c.rsplit('.', 1)[0]) for c in e['cmrs']}
                if all(re.search(r'\.(\d+|[A-Z]{3})$', c.split('/')[-1]) for c in e['cmrs']) and len(_t) == 1 and next(iter(_t)) in live and next(iter(_t)) != key:
                    e.update({'status': 'merged', 'alias_of': next(iter(_t)), 'since': TODAY, 'lastmod': TODAY}); e.pop('written_merged', None)
            if e.get('status') == 'listed' and key not in live:
                e.update({'status': 'left', 'left_on': TODAY, 'lastmod': TODAY}); gone += 1
                put(f'{cc}/i/{bkey(key)}.json', {'key': key, 'market': cc, 'country': country[cc], 'name': e.get('name'), 'status': 'left', 'left_on': TODAY, 'first': e.get('first'), 'lastmod': TODAY, 'cmrs': e.get('cmrs'), 'mcp': mcp[cc]})
            elif e.get('status') == 'merged' and not e.get('written_merged'):
                put(f'{cc}/i/{bkey(key)}.json', {'key': key, 'market': cc, 'status': 'merged', 'alias_of': e['alias_of'], 'since': e.get('since'), 'lastmod': e.get('since')}); e['written_merged'] = True
        for d in issuers: K[d['key']]['name'] = d['name']
        issuers.sort(key=lambda d: (str(d['name']).casefold(), d['key']))
        rows = lambda ds: [[d['key'], d['name'], ' · '.join(f"{l['ex']}: {l['ticker']}" for l in d['listings'])] for d in ds]
        def paged(slug_, ds):
            n = max(1, -(-len(ds) // PAGE))
            for p in range(n): put(f'{cc}/list/{slug_}/{p + 1}.json', {'page': p + 1, 'pages': n, 'total': len(ds), 'rows': rows(ds[p * PAGE:(p + 1) * PAGE])})
        paged('all', issuers)
        exs = []
        for code, x in sorted(exch.items()):
            ds = [d for d in issuers if d['key'] in x['keys']]; paged('x-' + code, ds)
            name = max(x['names'].items(), key=lambda kv: kv[1])[0] if x['names'] else code
            exs.append({'code': code, 'name': name, 'issuers': len(ds), 'lastmod': max((d['lastmod'] for d in ds), default=TODAY)})
        put(f'{cc}/search.json.gz', [[d['key'], d['name'], d.get('native') or '', ' '.join(f"{l['ex']}:{l['ticker']}" for l in d['listings']), ' '.join(d['isins']), d['lei'] or ''] for d in issuers], gz=True)
        # sitemaps: file 0 = the market page and its exchange pages; then the issuer pages (and the addresses of issuers no longer listed), 50,000 a file
        latest_mod = max([d['lastmod'] for d in issuers] + [x['lastmod'] for x in exs] + [TODAY if gone else ''])
        sm0 = [['/', latest_mod]] + [['/' + x['code'], x['lastmod']] for x in exs]
        allp = sorted([['/' + bkey(k), e['lastmod']] for k, e in K.items() if e.get('status') in ('listed', 'left', 'moved')] +
                      [['/' + bkey(k) + '/' + y, v[1]] for k, e in K.items() if e.get('status') == 'listed' for y, v in (e.get('years') or {}).items()])   # GETISSUER-HISTORY-01 §8
        files = [allp[i:i + SM_MAX] for i in range(0, len(allp), SM_MAX)]
        put(f'{cc}/sitemap/0.json', sm0)
        for i, f in enumerate(files): put(f'{cc}/sitemap/{i + 1}.json', f)
        facts = {'market': cc, 'country': country[cc], 'mcp': mcp[cc], 'night': night, 'generated': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'issuers': len(issuers),
                 'exchanges': exs, 'latest_read': max((d['read'] for d in issuers), default=''), 'lastmod': latest_mod, 'sitemaps': len(files), 'sitemap_lastmods': [max(x[1] for x in f) for f in files],
                 'left_listed_before': sum(1 for e in K.values() if e.get('status') == 'left'), 'left_tonight': gone, 'rules': rules, 'collisions': collide,
                 'left_out': {**left_out, **{f'held on another market (home: {country[h]})': n for h, n in held_elsewhere.items()}}, 'records': len(s),
                 'example': (issuers[0]['listings'][0]['cmr'] if issuers else None),
                 'history_depth': ((gj(pond(cc), 'history/facts.json') or {}).get('depth') or {}), 'history_pages': sum(1 for d in issuers if d.get('history')), 'year_pages': sum(len((K.get(d['key']) or {}).get('years') or {}) for d in issuers)}
        put(f'{cc}/facts.json', facts); put(f'{cc}/research.json', sorted(research))
        if S.get('pub') and not DRY and isinstance(research, dict):   # getresearch.ai's market sitemap reads each page's own date from here (public: the dates of public pages)
            pubc = ContainerClient.from_container_url(S['pub']['base'] + '?' + S['pub']['sas'])
            # the page key of each record (record key -> its issuer page's key, fixed once chosen): a page that links an issuer's page reads the key here, never builds it
            pubc.upload_blob(f'keys/{cc}.json', json.dumps({k: v for k, v in CM.items() if v and (K.get(v) or {}).get('status') == 'listed'}, separators=(',', ':')).encode(), overwrite=True, content_settings=ContentSettings(content_type='application/json', cache_control='public, max-age=3600'))
            pubc.upload_blob(f'rs/{cc}.json', json.dumps({k.split('/', 1)[1]: v for k, v in research.items() if v}, separators=(',', ':')).encode(), overwrite=True, content_settings=ContentSettings(content_type='application/json', cache_control='public, max-age=3600'))
        put(f'{cc}/ledger.json', ledger); put(f'{cc}/cache.json.gz', {k: v for k, v in s.items()}, gz=True)
        run['markets'][cc] = {'state': 'generated', 'night': night, 'issuers': len(issuers), 'exchanges': len(exs), 'rules': rules, 'left_out': facts['left_out'], 'left_tonight': gone,
                              'changed_pages': sum(1 for d in issuers if d['lastmod'] == TODAY), 'seconds': int(time.time() - t), 'collisions': collide}
        prev['markets'][cc] = {'night': night, 'generated': facts['generated'], 'issuers': len(issuers), 'exchanges': len(exs), 'latest_read': facts['latest_read'], 'lastmod': latest_mod, 'host': None}
        log(cc, 'generated', len(issuers), 'issuers,', len(exs), 'exchanges, rules', rules, 'left out', facts['left_out'], 'changed', run['markets'][cc]['changed_pages'], f'{time.time() - t:.0f}s')
    cp_dates(run)
    prev['updated'] = datetime.datetime.now(datetime.timezone.utc).isoformat(); prev['lastmod'] = max([m.get('lastmod') or '' for m in prev['markets'].values()] or [TODAY])
    put('index.json', prev)
    # the one public file: issuers held, exchanges and dates per market — what getissuer.ai's Markets tiles and its sitemap index read (public data; nothing else is public)
    if not DRY and S.get('pub'):
        pub = ContainerClient.from_container_url(S['pub']['base'] + '?' + S['pub']['sas'])
        mk = {cc: {'country': country.get(cc), 'host': f'{cc}.getissuer.ai', 'issuers': m.get('issuers'), 'exchanges': m.get('exchanges'), 'latest_read': m.get('latest_read'), 'lastmod': m.get('lastmod'), 'night': m.get('night')} for cc, m in prev['markets'].items() if cc in country}
        pub.upload_blob('markets.json', json.dumps({'updated': prev['updated'], 'lastmod': prev['lastmod'], 'markets': mk}, ensure_ascii=False, separators=(',', ':')).encode('utf-8'), overwrite=True,
                        content_settings=ContentSettings(content_type='application/json; charset=utf-8', cache_control='public, max-age=300'))
    run.update({'finished': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'seconds': int(time.time() - T0), 'wrote': WROTE, 'regenerated': fresh})
    put(f"runs/{TODAY}-{int(T0)}.json", run)
    log('done:', len(fresh), 'markets regenerated', WROTE, f'{time.time() - T0:.0f}s')
    return 0
if __name__ == '__main__':
    try: sys.exit(main())
    except Exception as e:
        import traceback; log('FAILED', repr(e)[:300]); log(traceback.format_exc()[-2000:]); sys.exit(1)
