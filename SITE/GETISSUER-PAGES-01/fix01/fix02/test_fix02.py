r"""test_fix02.py — ALLOOLOO-FIX-02, local proof before release (reads only; writes only under the scratch dir given).
Runs the build-context loader and fold (fix02\ctx-<cc>, the exact files the images will carry) on the workbook each rail loads (read\fix01\<cc>-issuers.xlsx,
the newest assembled drop in each store), the pond modules from the source tree, the LEI rule off (no network). Prints records, index keys, lines folded,
duplicate rows, the CA06849F1080 lookup and a region sample; writes test-fix02.json beside."""
import os, sys, json, tempfile, importlib
H = os.path.dirname(os.path.abspath(__file__)); SRC = r'C:\ALLOOLOO\CM-KG\RAILS\door'; WB = r'C:\ALLOOLOO\SITE\GETISSUER-PAGES-01\read\fix01'
out = {}
for cc in ('ch', 'kr'):
    for m in ('load_nodes', 'fold_listings', 'pond', 'roster'): sys.modules.pop(m, None)
    sys.path[:0] = [os.path.join(H, f'ctx-{cc}', 'CM-KG', 'RAILS', 'door'), SRC]
    import pond; pond.latest_assembled = lambda node, fn, _cc=cc: os.path.join(WB, f'{_cc}-issuers.xlsx') if fn.endswith('-issuers.xlsx') else None
    import load_nodes as LN, fold_listings as FL
    assert os.path.dirname(LN.__file__).startswith(H) and os.path.dirname(FL.__file__).startswith(H)
    tmp = tempfile.mkdtemp(prefix=f'fix02-{cc}-'); LN.OUT = tmp
    index = {'ticker': {}, 'isin': {}, 'lei': {}, 'alias': {}, 'name': {}, 'keys': []}; fn = {}
    LN.load_node(cc, index, fn); facts = {'nodes': fn}; node = f'{cc}-cm-kg'; loaded = fn[node]['records']
    FL.LEI_KEYS = False; FL.WORKERS = 1; FL.PARENTS, FL.CORR, FL.OWN = (os.path.join(SRC, f) for f in ('isin_parents.json', 'isin_corrections.json', 'listing_isins.json'))   # the door's rule files, as the image carries them beside the code
    path = lambda k: os.path.join(tmp, 'records', node, FL.exch(k), FL.slug(FL.code(k)) + '.json')
    def get(k):
        try: return json.load(open(path(k), encoding='utf-8'))
        except Exception: return None
    def put(k, rec): json.dump(rec, open(path(k), 'w', encoding='utf-8'), ensure_ascii=False)
    plan = FL.fold(cc, index, get, put, 'test', facts); FL.fix_facts(facts, node, plan)
    n = fn[node]; keys = [k for k in index['keys'] if k.startswith(node + '/')]
    r = {'loaded_rows': loaded, 'records': n['records'], 'index_keys': len(keys), 'folded_listing_lines': n.get('folded_listing_lines'), 'keyed_folded': len(plan.get('keyed') or {}),
         'duplicate_rows': n.get('duplicate_rows'), 'hand_rows': len(n.get('hand_rows') or []), 'line_rows': len(n.get('line_rows') or []), 'fold_hand': plan['hand'][:3]}
    if cc == 'ch':
        r['CA06849F1080 on the ch index'] = index['isin'].get('CA06849F1080'); b = get('ch-cm-kg/SIX/B'); bu = get('ch-cm-kg/SIX/B.USD')
        r['SIX/B parent'] = (b or {}).get('parent', {}).get('cmr'); r['SIX/B listings'] = [x['cmr'] for x in (b or {}).get('listings') or []]; r['SIX/B.USD serves'] = (bu or {}).get('cmr')
        r['dotted ISINs answering'] = sum(1 for i, ks in index['isin'].items() for k in ks if '.' in k.split('/')[-1])
        r['ISIN answers on ch'] = len(index['isin'])
    else:
        rec = get('kr-cm-kg/KOSPI/439260'); f = (rec or {}).get('identity', {}).get('region_native') or {}
        r['KOSPI/439260 region'] = f.get('value'); r['prior_values'] = [x['value'] for x in f.get('prior_values') or []]
        r['merged region records'] = sum(1 for k in keys if ((get(k) or {}).get('identity', {}).get('region_native') or {}).get('value') == '전남광주통합특별시')
        r['dotted keys'] = sum(1 for k in keys if '.' in k.split('/')[-1])
        r['KOSPI/439260.2 file serves'] = (get('kr-cm-kg/KOSPI/439260.2') or {}).get('cmr'); r['.2 files'] = sum(1 for k in keys if os.path.exists(path(k + '.2')))
        r['.2 file region'] = (((get('kr-cm-kg/KOSPI/439260.2') or {}).get('identity') or {}).get('region_native') or {}).get('value')
    out[cc] = r; print(cc, json.dumps(r, ensure_ascii=False, indent=1))
    sys.path[:2] = []
json.dump(out, open(os.path.join(H, 'test-fix02.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
