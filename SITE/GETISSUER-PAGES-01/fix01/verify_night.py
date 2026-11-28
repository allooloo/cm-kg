r"""verify_night.py — ALLOOLOO-FIX-01 (read only): ch and kr after night 2026-11-28: done marker, door facts, index keys, record files, release note."""
import sys, os, json
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); import az
S = az.pond_stores(); out = {}
for cc in ('ch', 'kr'):
    c = az.container(S[cc]['account'], S[cc]['rg'], 'pond'); g = lambda p: json.loads(c.get_blob_client(p).download_blob().readall())
    d = g('sweeps/2026-11-28/%s/done.json' % cc); fx = g('door/facts.json'); ix = g('door/index.json')
    node = next(iter(fx.get('nodes') or {}), None); nf = (fx.get('nodes') or {}).get(node, {})
    keys = [k for k in ix.get('keys', []) if k.startswith(node + '/')]
    recs = sum(1 for b in c.list_blobs(name_starts_with='door/records/') if b.name.endswith('.json'))
    try: rel = g('door-release/2026-11-27.json')
    except Exception as e: rel = 'none: ' + str(e)[:80]
    out[cc] = {'done': {k: d.get(k) for k in d if k in ('numbers_line', 'gate', 'released', 'held', 'why', 'market_date', 'records', 'events')},
               'facts_node': {k: v for k, v in nf.items() if not isinstance(v, (dict, list))}, 'index_keys': len(keys), 'record_files': recs, 'release': rel,
               'facts_date': fx.get('as_of') or fx.get('date')}
    print(cc, json.dumps(out[cc], indent=1, default=str)[:2500])
json.dump(out, open(os.path.join(H, 'read-night.json'), 'w'), indent=1, default=str)
