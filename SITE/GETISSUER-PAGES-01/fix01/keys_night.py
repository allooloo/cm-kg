r"""keys_night.py — read only: which index keys are new in ch and kr since FIX-01 (key shapes), and two sample records of each kind."""
import sys, os, json, re, collections
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); import az
S = az.pond_stores()
for cc in ('ch', 'kr'):
    c = az.container(S[cc]['account'], S[cc]['rg'], 'pond'); g = lambda p: json.loads(c.get_blob_client(p).download_blob().readall())
    ix = g('door/index.json'); keys = ix.get('keys', [])
    shapes = collections.Counter(re.sub(r'[A-Z0-9]', 'x', k.split('/')[-1])[-6:] if '.' in k.split('/')[-1] else 'plain' for k in keys)
    dotted = [k for k in keys if '.' in k.split('/')[-1]]
    print(cc, 'keys', len(keys), 'dotted', len(dotted), dotted[:8])
    fx = g('door/facts.json'); nf = next(iter(fx['nodes'].values()))
    for kk in ('folded', 'folded_listing_lines', 'duplicate_rows', 'hand_items'):
        v = nf.get(kk); print(' ', kk, (v if not isinstance(v, (list, dict)) else (len(v), list(v)[:5])))
    print(' facts node keys:', list(nf.keys()))
    for k in dotted[:2]:
        p = 'door/records/' + k.split('/', 1)[1] + '.json'
        try: r = g(p); print('  ', p, {x: r.get(x) for x in ('name', 'isin', 'lei', 'symbol', 'currency', 'lines', 'listing_lines', 'hand')})
        except Exception as e: print('  ', p, 'not read', str(e)[:80])
