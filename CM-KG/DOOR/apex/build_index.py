r"""Apex index builder (ORDER-018): rebuilds static/index.json (identifier -> node, index-only, no record bodies)
and static/nodes.json from the eleven regional stores' door/index.json and door/nodes.json.
Run from CM-KG\DOOR\apex; then `wrangler deploy`. Tenant guard: the subscription of record only.
Usage: python build_index.py [cc ...]   (no args = all eleven nodes)"""
import json, os, subprocess, sys, tempfile

TENANT = '04a24e43-dc13-4578-950a-910db076a799'; SUB = '038b49c0-5a0c-46f7-bd34-41ee6d087b41'
# ENUM-01 (DAY ORDER 6, 2026-10-25): the stores indexed are the roster entries themselves (static/nodes.json; region.store written by apex_join and
# nodes_region.py) — no typed list, no second roster file. A roster entry with no store region stops the build and is named.
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
_o.environ.setdefault('ROSTER_FILE', _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), 'static', 'nodes.json')); import roster
NODES = {roster.cc_of(n): (n.get('region') or {}).get('store') for n in roster.load(live_only=False)}
roster.require('store region (region.store)', {c: r for c, r in NODES.items() if r})
HERE = os.path.dirname(os.path.abspath(__file__)); STATIC = os.path.join(HERE, 'static')
CONT = os.environ.get('STORAGE_CONTAINER', 'pond')   # ORDER-031 (2026-10-18): 'pond' on the wire, 'staging' for a dry run; default unchanged

def az(*a):
    r = subprocess.run(['az', *a], capture_output=True, text=True, shell=True); return r.stdout.strip()

acct = json.loads(az('account', 'show', '-o', 'json') or '{}')
if acct.get('tenantId') != TENANT or acct.get('id') != SUB: sys.exit('STOP: not the Allooloo tenant/subscription of record')

want = sys.argv[1:] or list(NODES)
idx = {'ticker': {}, 'isin': {}, 'lei': {}, 'alias': {}, 'name': {}, 'cmr': {}}
nodes = json.load(open(os.path.join(STATIC, 'nodes.json'), encoding='utf-8'))
tmp = tempfile.mkdtemp(prefix='apex-'); counts = {}
for cc in want:
    sa = f'allooloocmkg{cc}pond'; k = az('storage', 'account', 'keys', 'list', '-g', f'allooloo-cmkg-{NODES[cc]}', '-n', sa, '--query', '[0].value', '-o', 'tsv')
    if not k: k = az('storage', 'account', 'keys', 'list', '-g', f'allooloo-cmkg-{NODES[cc]}', '-n', sa, '--query', '[1].value', '-o', 'tsv')
    got = {}
    for fn in ('index.json', 'nodes.json', 'facts.json'):
        p = os.path.join(tmp, f'{cc}-{fn}')
        az('storage', 'blob', 'download', '--account-name', sa, '--account-key', k, '-c', CONT, '-n', f'door/{fn}', '-f', p, '--no-progress', '-o', 'none')
        got[fn] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
    ni = got['index.json']
    if not ni: print(cc, 'no door/index.json in the regional store (node stays as listed)'); continue
    node = f'{cc}-cm-kg'; counts[cc] = len(ni.get('keys', []))
    for kind in idx:
        for ident, keys in (ni.get(kind) or {}).items():
            cur = idx[kind].get(ident)
            if cur is None: idx[kind][ident] = node
            elif isinstance(cur, list):
                if node not in cur: cur.append(node)
            elif cur != node: idx[kind][ident] = [cur, node]
    # BACKFILL-01 B-7 (DAY ORDER 7, 2026-10-25): the store's backfill counts of record (backfill/facts.json) onto the roster entry, so apex facts and the ECO
    # page read them from one list; history depth is never a market count
    bp = os.path.join(tmp, f'{cc}-backfill-facts.json')
    az('storage', 'blob', 'download', '--account-name', sa, '--account-key', k, '-c', CONT, '-n', 'backfill/facts.json', '-f', bp, '--no-progress', '-o', 'none')
    bfx = json.load(open(bp, encoding='utf-8')) if os.path.exists(bp) else None
    for y in nodes:
        if y.get('node') == node and bfx: y['backfill'] = {kk: bfx.get(kk) for kk in ('history_from', 'rows', 'documents', 'year_in_progress', 'live_record_began')} | {'years': sorted(bfx.get('years') or {}, reverse=True), 'facts': 'store backfill/facts.json'}
    fx = ((got.get('facts.json') or {}).get('nodes') or {}).get(node) or {}
    for x in (got['nodes.json'] or []):
        if x.get('node') == node:
            for y in nodes:
                if y.get('node') == node:
                    y.update({kk: x[kk] for kk in ('live', 'as_of', 'records', 'exchanges') if kk in x})
                    if 'events' in fx: y['events'] = fx['events']; y['issuers_with_events'] = fx.get('issuers_with_events')
                    if isinstance(fx.get('records'), int): y['records'] = fx['records']   # NIGHTLY-02: the door's own record count (facts.json, after the fold), not nodes.json's cmr count
for kind in idx:
    for ident, v in idx[kind].items():
        if isinstance(v, list): idx[kind][ident] = sorted(v)
json.dump(idx, open(os.path.join(STATIC, 'index.json'), 'w', encoding='utf-8'), separators=(',', ':'))
# ALLOOLOO-FIX-01 (2026-11-19) item 1: the issuers_with_events claim is not stated for a market whose store holds no per-issuer event lines
# (the list of record is the var NO_EVENT_LINES in wrangler.toml beside this file; remove a market there when its lines land)
import re as _re
_m = _re.search(r'(?m)^NO_EVENT_LINES\s*=\s*"([^"]*)"', open(os.path.join(HERE, 'wrangler.toml'), encoding='utf-8').read())
_nol = [c.strip().lower() for c in (_m.group(1) if _m else '').split(',') if c.strip()]
for _n in nodes:
    if str(_n.get('node', ''))[:2] in _nol: _n.pop('issuers_with_events', None)
json.dump(nodes, open(os.path.join(STATIC, 'nodes.json'), 'w', encoding='utf-8'), indent=1)
print('node keys', counts); print('apex index', {kk: len(v) for kk, v in idx.items()}, 'size', os.path.getsize(os.path.join(STATIC, 'index.json')))
print('nodes live', [n['node'] for n in nodes if n.get('live')])
