r"""ledger_check.py — ALLOOLOO-FIX-02 (read only): in every market's page ledger, the listed pages whose every record is a .<suffix> line or row, and where the
FIX-02 merge rule would send each once those records are gone (the live page now holding the base record)."""
import os, sys, json, re
L = r'C:\ALLOOLOO\SITE\GETISSUER-PAGES-01'; sys.path.insert(0, L); import az, gzip
c = az.container('alloolooissuerpages', az.RG, 'pages'); out = {}
for b in c.list_blobs(name_starts_with=''):
    if not b.name.endswith('/ledger.json'): continue
    cc = b.name.split('/')[0]; raw = c.get_blob_client(b.name).download_blob().readall()
    if raw[:2] == b'\x1f\x8b': raw = gzip.decompress(raw)
    led = json.loads(raw); K, CM = led['keys'], led['cmr']
    hits = []
    for key, e in K.items():
        if e.get('status') == 'listed' and e.get('cmrs') and all(re.search(r'\.(\d+|[A-Z]{3})$', x.split('/')[-1]) for x in e['cmrs']):
            t = {CM.get(x.rsplit('.', 1)[0]) for x in e['cmrs']}; hits.append({'key': key, 'cmrs': e['cmrs'], 'to': sorted(map(str, t)), 'first': e.get('first')})
    if hits: out[cc] = hits
    print(cc, 'listed', sum(1 for e in K.values() if e.get('status') == 'listed'), '| pages of dotted records only', len(hits), hits[:2])
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ledger-check.json'), 'w'), indent=1)
