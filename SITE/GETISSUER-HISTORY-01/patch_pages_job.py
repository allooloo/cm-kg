r"""patch_pages_job.py — GETISSUER-HISTORY-01 §6/§8: the page job reads each company's history file (history/<EX>/<code>.json in the market store, written by
the history step) beside its record: the page doc gains `history` (the history line by year, the dated source lines, the ten latest company releases and
statutory filings, depth) and every year gets its own page file <cc>/y/<key>/<year>/<n>.json (500 a page: company releases and statutory filings by date,
then insider and holder filings); year pages join the market sitemaps, each dated by the day its own year last changed. .pre copy beside, once."""
import os, shutil
P = r'C:\ALLOOLOO\SITE\GETISSUER-PAGES-01\job\pages.py'; pre = P[:-3] + '.pre-history01-2026-11-28.py'
if not os.path.exists(pre): shutil.copy2(P, pre)
s = open(P, encoding='utf-8').read()
def rep(a, b):
    global s
    if b in s: return
    assert s.count(a) == 1, (s.count(a), a[:90]); s = s.replace(a, b, 1)
rep("PAGE = 200; SM_MAX = 50000; LATEST = 5", "PAGE = 200; SM_MAX = 50000; LATEST = 5; YEAR_PAGE = 500; LATEST_H = 10   # GETISSUER-HISTORY-01: ten latest company releases and statutory filings; year pages split at 500")
rep("def summarise(cmr, rec, events):", """def hist_compact(h):
    \"\"\"GETISSUER-HISTORY-01: what a company page needs from its history file (the year pages read the file itself)\"\"\"
    if not h: return None
    main = [x for x in h.get('items') or [] if x.get('class') in ('release', 'statutory')]
    first = lambda x: (x.get('links') or [{}])[0]
    return {'years': h.get('years') or {}, 'sources': [[s.get('class'), s.get('source'), s.get('first'), s.get('last')] for s in h.get('sources') or []],
            'latest': [{'date': x['date'], 'title': x.get('title'), 'type': x.get('type'), 'url': first(x).get('u'), 'source': first(x).get('f')} for x in main[:LATEST_H]],
            'listed': h.get('listed'), 'run': h.get('run'), 'items': len(h.get('items') or [])}
def summarise(cmr, rec, events, hist=None):""")
rep("    h = hashlib.sha256(json.dumps([data, ev], sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:20]",
    "    hc = hist_compact(hist)\n    h = hashlib.sha256(json.dumps([data, ev, hc], sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:20]")
rep("'derivative': derivative, 'hash': h, 'events': ev,", "'derivative': derivative, 'hash': h, 'events': ev, 'hist': hc,")
rep("    for pre in ('door/records/', 'door/events/'):", "    for pre in ('door/records/', 'door/events/', 'history/'):")
rep("""        _, ex, code = k.split('/', 2); rn = f'door/records/{ex}/{slug(code)}.json'; en = f'door/events/{ex}/{slug(code)}.json'; et = (tags.get(rn), tags.get(en))""",
    """        _, ex, code = k.split('/', 2); rn = f'door/records/{ex}/{slug(code)}.json'; en = f'door/events/{ex}/{slug(code)}.json'; hn = f'history/{ex}/{slug(code)}.json'; et = (tags.get(rn), tags.get(en), tags.get(hn))""")
rep("""        evs = gj(c, en) if tags.get(en) else []
        read[0] += 1; s = summarise(k, rec, evs); s['et'] = list(et); return k, s""",
    """        evs = gj(c, en) if tags.get(en) else []
        hist = gj(c, hn) if tags.get(hn) else None
        read[0] += 1; s = summarise(k, rec, evs, hist); s['et'] = list(et); return k, s""")
# the page doc: the history line, merged over the issuer's listings
rep("""            if changed or e.get('written') != h: put(f'{cc}/i/{bkey(key)}.json', doc); e['written'] = h""",
    """            H = [r.get('hist') for r in rs if r.get('hist')]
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
                    yi = sorted([x for x in items if x['date'][:4] == y and x['class'] in ('release', 'statutory')], key=lambda x: x['date'], reverse=True) + \\
                         sorted([x for x in items if x['date'][:4] == y and x['class'] == 'insider'], key=lambda x: x['date'], reverse=True)
                    yh = hashlib.sha256(json.dumps(yi, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:20]
                    if (yd.get(y) or [None])[0] == yh: continue
                    n_ = max(1, -(-len(yi) // YEAR_PAGE))
                    for p_ in range(n_):
                        put(f'{cc}/y/{bkey(key)}/{y}/{p_ + 1}.json', {'key': key, 'market': cc, 'name': name, 'year': y, 'page': p_ + 1, 'pages': n_, 'total': len(yi),
                            'counts': doc['history']['years'][y], 'items': [{'date': x['date'], 'title': x.get('title'), 'titles': x.get('titles'), 'type': x.get('type'), 'class': x['class'],
                            'links': [{'u': l.get('u'), 'f': l.get('f')} for l in (x.get('links') or [])][:4]} for x in yi[p_ * YEAR_PAGE:(p_ + 1) * YEAR_PAGE]]})
                    yd[y] = [yh, TODAY]
                e['years_written'] = h""")
# sitemaps: the year pages, each dated by its own year
rep("""        allp = sorted([['/' + bkey(k), e['lastmod']] for k, e in K.items() if e.get('status') in ('listed', 'left', 'moved')])""",
    """        allp = sorted([['/' + bkey(k), e['lastmod']] for k, e in K.items() if e.get('status') in ('listed', 'left', 'moved')] +
                      [['/' + bkey(k) + '/' + y, v[1]] for k, e in K.items() if e.get('status') == 'listed' for y, v in (e.get('years') or {}).items()])   # GETISSUER-HISTORY-01 §8""")
rep("""                 'example': (issuers[0]['listings'][0]['cmr'] if issuers else None)}""",
    """                 'example': (issuers[0]['listings'][0]['cmr'] if issuers else None),
                 'history_pages': sum(1 for d in issuers if d.get('history')), 'year_pages': sum(len((K.get(d['key']) or {}).get('years') or {}) for d in issuers)}""")
open(P, 'w', encoding='utf-8', newline='').write(s); print('pages.py patched')
