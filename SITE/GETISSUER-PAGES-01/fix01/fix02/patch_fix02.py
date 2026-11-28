r"""patch_fix02.py — ORDER ALLOOLOO-FIX-02 (CEO, 2026-11-28): finish FIX-01, option B.
  load_nodes.py   (a) Switzerland: a second row at the same venue and symbol that differs only in trading currency or listing date is named in facts as a
                      listing line (line_rows: [line key]) for the fold. Its key is unchanged from FIX-01 (<sym>.<CUR> or <sym>.<n>), so last night's addresses
                      keep answering, now with the one record.
                  (b) South Korea: two rows of one company that differ only in Region (KIND) are one record. The value the latest KIND read shows stands (KR map
                      repeat_column; KIND's corpList read of 2026-09-12, the only read in the store, lists each of the 43 twice, once under the merged
                      전남광주통합특별시). The other value rides on the field as prior_values. The dropped row counts in duplicate_rows (gate reason 'duplicate rows').
  fold_listings.py    the loader's line_rows fold into the record at that venue and symbol BY KEY, not by ISIN. A folded line answers no ISIN or LEI lookup of its
                      own (the 2026-10-27 parent rule: only the primary listing answers one), its ticker / alias / name keys resolve to the record, its file
                      serves the record. facts records drop by the lines folded (folded_listing_lines).
  job/pages.py        an issuer page whose every record was a .<suffix> line or row now held by another live page becomes 'merged' into it: a 301 to that page,
                      out of the sitemap (the Worker already serves status 'merged' as a 301; the sitemap lists listed / left / moved only).
Targets: the source files and the build contexts fix02\ctx-<cc> (made from the files each rail's image carries now, md5 checked). .pre copies beside, once."""
import os, shutil, hashlib, json
H = os.path.dirname(os.path.abspath(__file__)); D = r'C:\ALLOOLOO\CM-KG\RAILS\door'
PJ = r'C:\ALLOOLOO\SITE\GETISSUER-PAGES-01\job\pages.py'
IMG = json.load(open(os.path.join(H, 'img-read.json')))
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
def edit(p, pairs, pre=True):
    if pre:
        q = p[:-3] + '.pre-fix02-2026-11-28.py'
        if not os.path.exists(q): shutil.copy2(p, q)
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        if b in s and a not in s: continue   # already applied
        assert s.count(a) == 1, (p, s.count(a), a[:90]); s = s.replace(a, b, 1)
    open(p, 'w', encoding='utf-8', newline='').write(s); print(os.path.relpath(p, r'C:\ALLOOLOO'), 'ok', md5(p))

# ---- contexts: the image's own files, md5 checked against what the image carries now
for cc in ('ch', 'kr'):
    d = os.path.join(H, f'ctx-{cc}', 'CM-KG', 'RAILS', 'door'); os.makedirs(d, exist_ok=True)
    for f in ('load_nodes', 'fold_listings'):
        src = os.path.join(H, f'img-{cc}-{f}.py'); assert md5(src) == IMG[cc][f], (cc, f)
        dst = os.path.join(d, f + '.py')
        if not os.path.exists(dst): shutil.copy2(src, dst)

LOADER = [
    ("    seen = {}; dup_rows = []; line_rows = []; hand_rows = []   # ALLOOLOO-FIX-01",
     "    seen = {}; dup_rows = []; line_rows = []; hand_rows = []; fold_rows = []   # FIX-02: fold_rows = the listing lines the fold takes by key\n    # ALLOOLOO-FIX-01"),
    ("        for row in it:\n            d = dict(zip(hdr, row))\n            if not d.get(M['ticker']): continue\n            t = str(d[M['ticker']]).strip(); key = f'{node}/{exs}/{t}'\n            if key in seen:   # ALLOOLOO-FIX-01\n                first = seen[key]; lc = M.get('line_column')\n",
     "        _rows = [dict(zip(hdr, row)) for row in it]; _drop = set(); _prior = {}; RC = M.get('repeat_column')\n"
     "        if RC:   # ALLOOLOO-FIX-02 (CEO ruling 2026-11-28): two rows of one company that differ only in this column are one record; the value the latest read shows stands, the other rides as prior_values\n"
     "            _g = {}\n"
     "            for _i, _d in enumerate(_rows):\n"
     "                if _d.get(M['ticker']): _g.setdefault(str(_d[M['ticker']]).strip(), []).append(_i)\n"
     "            for _ix in _g.values():\n"
     "                if len(_ix) < 2 or not all(str(_rows[_ix[0]].get(h)) == str(_rows[i].get(h)) for i in _ix[1:] for h in hdr if h != RC['column']): continue\n"
     "                _w = next((i for i in _ix if str(_rows[i].get(RC['column']) or '').strip() in RC['stands']), None)\n"
     "                if _w is None: continue   # neither row carries the standing value: left to the FIX-01 rule (a hand item), named\n"
     "                for i in _ix:\n"
     "                    if i != _w: _drop.add(i); _prior.setdefault(_w, []).append(_rows[i].get(RC['column']))\n"
     "        for _i, d in enumerate(_rows):\n"
     "            if not d.get(M['ticker']): continue\n"
     "            t = str(d[M['ticker']]).strip(); key = f'{node}/{exs}/{t}'\n"
     "            if _i in _drop: dup_rows.append(key); continue   # FIX-02: the same company's other row (counted in duplicate_rows)\n"
     "            if key in seen:   # ALLOOLOO-FIX-01\n"
     "                first = seen[key]; lc = M.get('line_column'); _diff = [h for h in hdr if str(first.get(h)) != str(d.get(h))]\n"),
    ("            seen[key] = d; gaps = gaps_of(d.get('Gaps'))\n",
     "                if lc and _diff and all(h in (lc, 'Listing date', 'Gaps') or str(h).startswith(lc) for h in _diff): fold_rows.append(key)   # FIX-02: a listing line of the record at this venue and symbol\n"
     "            seen[key] = d; gaps = gaps_of(d.get('Gaps'))\n"),
    ("            identity = {f: field(d, spec, gaps) for f, spec in M['fields'].items() if spec[0] in d}\n",
     "            identity = {f: field(d, spec, gaps) for f, spec in M['fields'].items() if spec[0] in d}\n"
     "            if _i in _prior:   # FIX-02: the value that did not stand, kept on the field with the same source\n"
     "                _f = next((f for f, spec in M['fields'].items() if spec[0] == RC['column']), None)\n"
     "                if _f and _f in identity: identity[_f]['prior_values'] = [{'value': x, 'source_url': identity[_f].get('source_url'), 'read_by': identity[_f].get('read_by'), 'note': RC['note']} for x in _prior[_i] if x not in (None, '') and str(x) != str(identity[_f].get('value'))]\n"),
    ("**({'hand_rows': hand_rows} if hand_rows else {}),",
     "**({'hand_rows': hand_rows} if hand_rows else {}), **({'line_rows': fold_rows} if fold_rows else {}),"),
    ("KR = {'tabs': {'KOSPI': 'KOSPI', 'KOSDAQ': 'KOSDAQ', 'KONEX': 'KONEX'}, 'ticker': 'Symbol',",
     "KR = {'tabs': {'KOSPI': 'KOSPI', 'KOSDAQ': 'KOSDAQ', 'KONEX': 'KONEX'}, 'ticker': 'Symbol',\n"
     "      'repeat_column': {'column': 'Region (KIND)', 'stands': ['전남광주통합특별시'], 'note': 'ALLOOLOO-FIX-02 (CEO ruling 2026-11-28): KIND lists this company twice, differing only in region; the merged 전남광주통합특별시 that KIND shows stands, this is the other value KIND shows'},"),
]
FOLD = [
    ("def fold(cc, index, get, put, stamp):", "def fold(cc, index, get, put, stamp, facts=None):"),
    ("    dups = {i: [k for k in ks if k.startswith(node + '/')] for i, ks in (index.get('isin') or {}).items()}\n",
     "    keyed_fold(node, index, get, put, plan, facts)   # ALLOOLOO-FIX-02: same venue and symbol, by key, before the ISIN fold\n"
     "    dups = {i: [k for k in ks if k.startswith(node + '/')] for i, ks in (index.get('isin') or {}).items()}\n"),
    ("def fold(cc, index, get, put, stamp, facts=None):",
     "def keyed_fold(node, index, get, put, plan, facts):\n"
     "    \"\"\"ALLOOLOO-FIX-02 (CEO order 2026-11-28): a second workbook row at the same venue and symbol that differs only in trading currency or listing date (the\n"
     "    loader's line_rows, keyed <sym>.<CUR> or <sym>.<n>) is a listing line of the record at that venue and symbol: folded into it BY KEY, not by ISIN. The line\n"
     "    answers no ISIN or LEI lookup of its own (only the primary listing answers one: the 2026-10-27 parent rule), its other index keys resolve to the record,\n"
     "    and its file serves the record.\"\"\"\n"
     "    lr = (((facts or {}).get('nodes') or {}).get(node) or {}).get('line_rows') or []; live = set(index.get('keys') or []); by = {}\n"
     "    for k in lr:\n"
     "        b = k.rsplit('.', 1)[0]\n"
     "        if k in live and b in live and b != k: by.setdefault(b, []).append(k)\n"
     "    gone = set()\n"
     "    for p, ks in sorted(by.items()):\n"
     "        recs = {k: get(k) for k in [p] + ks}\n"
     "        if any(r is None for r in recs.values()): plan['hand'].append({'keys': [p] + ks, 'why': 'a record file was not readable (keyed fold)'}); continue\n"
     "        pr = dict(recs[p]); have = {x['cmr'] for x in pr.get('listings') or []}\n"
     "        L = list(pr.get('listings') or []) or [line_of(p, recs[p], 'primary', p)]\n"
     "        for k in ks:\n"
     "            if k not in have: L.append(line_of(k, recs[k], 'line', p))\n"
     "            plan['by_exchange'][exch(k)] = plan['by_exchange'].get(exch(k), 0) + 1\n"
     "        pr['listings'] = L; pr['listing_rule'] = 'one record per listed company; one listing line per exchange and segment (DOORS-03, 2026-10-26); a second line at the same venue and symbol (trading currency, listing date) folds by key (ALLOOLOO-FIX-02, 2026-11-28); every line keeps its fields with source and read date'\n"
     "        put(p, pr)\n"
     "        for k in ks: put(k, pr)\n"
     "        plan['folded'].append({'key': p, 'class': 'same venue and symbol', 'primary': p, 'lines': {k: 'line' for k in ks}}); plan['lines_folded'] += len(ks); gone.update(ks)\n"
     "        for k in ks: plan.setdefault('keyed', {})[k] = p\n"
     "    if not gone: return\n"
     "    for kind, m in index.items():\n"
     "        if kind == 'keys' or not isinstance(m, dict): continue\n"
     "        for ident, kk in list(m.items()):\n"
     "            if isinstance(kk, list) and any(k in gone for k in kk):\n"
     "                nk = []\n"
     "                for x in kk:\n"
     "                    if x in gone:\n"
     "                        if kind in ('isin', 'lei'): continue   # the parent rule: a line answers no ISIN or LEI lookup of its own\n"
     "                        x = plan['keyed'][x]\n"
     "                    if x not in nk: nk.append(x)\n"
     "                if nk: m[ident] = nk\n"
     "                else: m.pop(ident)\n"
     "    index['keys'] = [k for k in index['keys'] if k not in gone]\n"
     "def fold(cc, index, get, put, stamp, facts=None):"),
]
FOLD_MAIN = ("        plan = fold(cc, index, get, put, stamp); fix_facts(facts, node, plan)", "        plan = fold(cc, index, get, put, stamp, facts); fix_facts(facts, node, plan)")
PAGES = [
    ("        for key, e in K.items():\n            if e.get('status') == 'listed' and key not in live:\n",
     "        for key, e in K.items():\n"
     "            if e.get('status') == 'listed' and key not in live and e.get('cmrs'):   # ALLOOLOO-FIX-02: a page whose every record was a .<suffix> line or row now held by one live page is merged into it (301, out of the sitemap)\n"
     "                _t = {CM.get(c.rsplit('.', 1)[0]) for c in e['cmrs']}\n"
     "                if all(re.search(r'\\.[A-Za-z0-9]+$', c.split('/')[-1]) for c in e['cmrs']) and len(_t) == 1 and next(iter(_t)) in live and next(iter(_t)) != key:\n"
     "                    e.update({'status': 'merged', 'alias_of': next(iter(_t)), 'since': TODAY, 'lastmod': TODAY}); e.pop('written_merged', None)\n"
     "            if e.get('status') == 'listed' and key not in live:\n"),
]
for p in (os.path.join(D, 'load_nodes.py'), os.path.join(H, 'ctx-ch', 'CM-KG', 'RAILS', 'door', 'load_nodes.py'), os.path.join(H, 'ctx-kr', 'CM-KG', 'RAILS', 'door', 'load_nodes.py')):
    edit(p, LOADER, pre=p.startswith(D))
for p in (os.path.join(D, 'fold_listings.py'), os.path.join(H, 'ctx-ch', 'CM-KG', 'RAILS', 'door', 'fold_listings.py'), os.path.join(H, 'ctx-kr', 'CM-KG', 'RAILS', 'door', 'fold_listings.py')):
    s = open(p, encoding='utf-8').read()
    edit(p, FOLD, pre=p.startswith(D))
    s = open(p, encoding='utf-8').read(); assert s.count(FOLD_MAIN[0]) in (0, 2); open(p, 'w', encoding='utf-8', newline='').write(s.replace(FOLD_MAIN[0], FOLD_MAIN[1])); print(' fold main x2 ok')
edit(PJ, PAGES)
