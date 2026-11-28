r"""patch_fix02b.py — ALLOOLOO-FIX-02, second edit before release: the regional door reads door/records/<EX>/<code>.json directly, so the FIX-01 address of a
Korean company's other row (<sym>.2, served the night of 2026-11-28) would keep answering with that row's old record. The company's one record is written there
too (file only: not counted, not indexed), as the fold does for a folded line's address."""
import os, hashlib
H = os.path.dirname(os.path.abspath(__file__)); md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
A = "            json.dump(rec, open(os.path.join(OUT, 'records', node, exs, slug_ticker(t) + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))\n"
G = "'gaps': [{'field': f, 'reason': w} for f, w in gaps.items()]}" + chr(10); A = G + A
B = A + ("            for _j in range(2, len(_prior.get(_i) or []) + 2):   # FIX-02: the FIX-01 address of the other row (<sym>.2 …) serves the one record (file only; not counted, not indexed)\n"
         "                json.dump(rec, open(os.path.join(OUT, 'records', node, exs, slug_ticker(f'{t}.{_j}') + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))\n")
for p in (r'C:\ALLOOLOO\CM-KG\RAILS\door\load_nodes.py', os.path.join(H, 'ctx-ch', 'CM-KG', 'RAILS', 'door', 'load_nodes.py'), os.path.join(H, 'ctx-kr', 'CM-KG', 'RAILS', 'door', 'load_nodes.py')):
    s = open(p, encoding='utf-8').read()
    if B not in s: assert s.count(A) == 1, (p, s.count(A)); s = s.replace(A, B, 1); open(p, 'w', encoding='utf-8', newline='').write(s)
    print(p, md5(p))
