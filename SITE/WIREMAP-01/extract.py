r"""extract.py — ORDER ALLOOLOO-WIREMAP-01 (CEO, 2026-11-28), read only: every disclosure on the record, every market, all years, reduced to one compact line.
Sources per market store (pond container, read only):
  backfill   backfill/<year>/rows-<run>.jsonl of the manifest whose hash_tree_root is the year's root in backfill/facts.json (the year of record)
  live       door/events/<EX>/<code>.json (the record's events as served; the issuer is the file's address)
One line per disclosure: {m, y, d, h (url host), u, t (title), w (wire label), s (source label), e (event type), k (issuer key EX/CODE), n (issuer name), x ('bf'|'live')}.
Same issuer ticker + date + url seen in both is kept once (the backfill line). Writes data\<cc>.jsonl.gz and data\<cc>.meta.json. Nothing is written to any store.
  python extract.py [cc ...]     default: every roster market; a market already extracted is skipped unless FORCE=1"""
import os, sys, json, gzip, re, urllib.parse, collections, concurrent.futures as cf, time
sys.path.insert(0, r'C:\ALLOOLOO\SITE\GETISSUER-PAGES-01'); import az, survey
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, 'data'); os.makedirs(D, exist_ok=True)
S = az.pond_stores()
def host(u):
    try: h = urllib.parse.urlsplit(str(u or '')).hostname or ''
    except Exception: h = ''
    return h.lower().removeprefix('www.')
def norm(s): return re.sub(r'[^0-9a-z가-힣ぁ-んァ-ン一-龥]+', ' ', str(s or '').lower()).strip()
def lines_of(blob):
    buf = b''
    for ch in blob.download_blob(max_concurrency=4).chunks():
        buf += ch; *ls, buf = buf.split(b'\n')
        for l in ls:
            if l.strip(): yield l
    if buf.strip(): yield buf
def one(cc, node):
    t0 = time.time(); c = az.container(S[cc]['account'], S[cc]['rg'], 'pond'); meta = {'market': cc, 'node': node, 'backfill_years': {}, 'live_files': 0}
    ix = json.loads(c.get_blob_client('door/index.json').download_blob().readall()); nm = {}
    for n0, ks in (ix.get('name') or {}).items():
        for k in ks if isinstance(ks, list) else []: nm.setdefault(k, n0)
    out = gzip.open(os.path.join(D, f'{cc}.jsonl.gz.part'), 'wt', encoding='utf-8'); seen = set(); cnt = collections.Counter()
    # backfill: the year of record
    try: bfx = json.loads(c.get_blob_client('backfill/facts.json').download_blob().readall())
    except Exception: bfx = None
    if bfx:
        names = [b.name for b in c.list_blobs(name_starts_with='backfill/')]
        for y, yv in sorted((bfx.get('years') or {}).items()):
            run = None
            for mn in [n for n in names if n.startswith(f'backfill/{y}/manifest')]:
                m = json.loads(c.get_blob_client(mn).download_blob().readall())
                if m.get('hash_tree_root') == yv.get('root'): run = m.get('run')
            f = f'backfill/{y}/rows-{run}.jsonl' if run else None
            if not f or f not in names: meta['backfill_years'][y] = {'state': 'no rows file matches the year root', 'run': run}; continue
            n = 0
            for l in lines_of(c.get_blob_client(f)):
                r = json.loads(l); u = r.get('url') or (r.get('provenance') or {}).get('source_url'); tk = str(r.get('ticker') or '').upper(); d = str(r.get('date') or '')[:10]
                seen.add((tk, d, u)); n += 1
                out.write(json.dumps({'m': cc, 'y': d[:4], 'd': d, 'h': host(u), 'u': u, 't': r.get('title'), 'w': r.get('wire'), 's': r.get('source'), 'e': r.get('event_type'),
                                      'k': f"{r.get('exchange')}/{tk}", 'i': r.get('isin') or '', 'n': norm(r.get('issuer')), 'x': 'bf'}, ensure_ascii=False) + '\n')
            meta['backfill_years'][y] = {'file': f, 'rows': n, 'rows_of_record': yv.get('rows')}; cnt['bf'] += n
            print(f'{cc} backfill {y}: {n} rows ({f})', flush=True)
    # live record
    blobs = [b.name for b in c.list_blobs(name_starts_with='door/events/') if b.name.endswith('.json')]; meta['live_files'] = len(blobs)
    def rd(name):
        try: return name, json.loads(c.get_blob_client(name).download_blob().readall())
        except Exception as e: return name, e
    with cf.ThreadPoolExecutor(32) as ex:
        for name, evs in ex.map(rd, blobs):
            if isinstance(evs, Exception) or not isinstance(evs, list): cnt['live_unreadable'] += 1; continue
            _, _, exs, code = name.split('/', 3); code = code[:-5]; key = f'{node}/{exs}/{code}'
            for e in evs:
                u = e.get('url'); d = str(e.get('date') or '')[:10]
                if (code.upper(), d, u) in seen: cnt['live_also_backfill'] += 1; continue
                seen.add((code.upper(), d, u)); cnt['live'] += 1
                out.write(json.dumps({'m': cc, 'y': d[:4], 'd': d, 'h': host(u), 'u': u, 't': e.get('title'), 'w': e.get('wire'), 's': e.get('source'), 'e': e.get('event_type'),
                                      'k': f'{exs}/{code}', 'i': '', 'n': nm.get(key, ''), 'x': 'live'}, ensure_ascii=False) + '\n')
    out.close(); os.replace(os.path.join(D, f'{cc}.jsonl.gz.part'), os.path.join(D, f'{cc}.jsonl.gz'))
    meta.update(dict(cnt)); meta['seconds'] = round(time.time() - t0); json.dump(meta, open(os.path.join(D, f'{cc}.meta.json'), 'w'), indent=1)
    print(cc, 'done', dict(cnt), meta['seconds'], 's', flush=True)
want = sys.argv[1:] or [n['node'].split('-')[0] for n in survey.roster()]
nodes = {n['node'].split('-')[0]: n['node'] for n in survey.roster()}
for cc in want:
    if os.path.exists(os.path.join(D, f'{cc}.jsonl.gz')) and not os.environ.get('FORCE'): print(cc, 'already extracted'); continue
    try: one(cc, nodes[cc])
    except Exception as e: print(cc, 'FAILED', repr(e)[:300], flush=True)
