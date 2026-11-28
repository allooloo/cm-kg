r"""hosts.py — WIREMAP-01 (read only, local): every source host on the extract with its disclosure count, the markets it serves, the labels the record gives it
(wire / source fields), and how many issuers it carries (a host carrying one issuer only is a company-site candidate). Writes hosts.json; prints hosts by count."""
import os, json, gzip, collections, glob
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, 'data')
cnt = collections.Counter(); mk = collections.defaultdict(collections.Counter); lab = collections.defaultdict(collections.Counter); iss = collections.defaultdict(set)
for f in sorted(glob.glob(os.path.join(D, '*.jsonl.gz'))):
    for l in gzip.open(f, 'rt', encoding='utf-8'):
        r = json.loads(l); h = r['h'] or '(no url)'; cnt[h] += 1; mk[h][r['m']] += 1; lab[h][f"{r.get('w')} | {r.get('s')}"] += 1
        if len(iss[h]) < 50: iss[h].add(r['m'] + ':' + r['k'].split('/')[-1])
out = {h: {'n': n, 'markets': dict(mk[h].most_common(6)), 'labels': [x for x, _ in lab[h].most_common(3)], 'issuers_seen': len(iss[h])} for h, n in cnt.most_common()}
json.dump(out, open(os.path.join(H, 'hosts.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
tot = sum(cnt.values()); acc = 0
for h, n in cnt.most_common(400):
    acc += n; print(f"{n:9} {acc / tot:6.1%} {h:42} {dict(mk[h].most_common(3))} {out[h]['labels'][:2]} iss{out[h]['issuers_seen']}")
print('hosts', len(cnt), 'disclosures', tot)
