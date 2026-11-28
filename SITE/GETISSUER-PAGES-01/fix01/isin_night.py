r"""isin_night.py — read only: of ch's dotted records (.USD lines and .2 rows), how many carry an ISIN, and does the first row's record share it."""
import sys, os, json, collections
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); import az
S = az.pond_stores(); c = az.container(S['ch']['account'], S['ch']['rg'], 'pond'); g = lambda p: json.loads(c.get_blob_client(p).download_blob().readall())
ix = g('door/index.json'); keys = [k for k in ix['keys'] if '.' in k.split('/')[-1]]; tally = collections.Counter(); ex = []
iv = lambda r: ((r.get('identity') or {}).get('isin') or {}).get('value')
for k in keys:
    rel = k.split('/', 1)[1]; base = rel.rsplit('.', 1)[0]; kind = 'USD' if rel.endswith('.USD') else 'n'
    r = g(f'door/records/{rel}.json'); b = g(f'door/records/{base}.json'); a, bb = iv(r), iv(b)
    st = 'line has no ISIN' if not a else ('first row has no ISIN' if not bb else ('same ISIN' if a == bb else 'different ISIN'))
    tally[(kind, st)] += 1
    if len(ex) < 6 and st != 'line has no ISIN': ex.append((k, a, bb, (r.get('identity') or {}).get('isin', {}).get('state')))
print(dict(tally)); print(ex)
json.dump({'tally': {f'{a}|{b}': n for (a, b), n in tally.items()}, 'examples': ex}, open(os.path.join(H, 'read-isin.json'), 'w'), indent=1)
