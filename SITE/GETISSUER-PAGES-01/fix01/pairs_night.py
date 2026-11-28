r"""pairs_night.py — read only: for the kr .2 rows and the ch .2/.USD rows, which workbook columns differ from the first row; and why the fold left ch lines apart."""
import io, sys, os, json, collections
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); sys.path.insert(0, r'C:\ALLOOLOO\CM-KG\RAILS\door')
import az, openpyxl, load_nodes as LN
S = az.pond_stores(); out = {}
for cc, wbp in (('ch', 'pond/assembled/2026-09-11-6/ch-issuers.xlsx'), ('kr', 'pond/assembled/2026-09-12-14/kr-issuers.xlsx')):
    c = az.container(S[cc]['account'], S[cc]['rg'], 'pond'); M = LN.MAPS[cc]
    wb = openpyxl.load_workbook(io.BytesIO(c.get_blob_client(wbp).download_blob().readall()), read_only=True)
    diffs = collections.Counter(); kinds = collections.Counter(); ex = []
    for tab in M['tabs']:
        name = next(t for t in (tab, tab[:31]) if t in wb.sheetnames); it = wb[name].iter_rows(values_only=True); hdr = list(next(it)); seen = {}
        for row in it:
            d = dict(zip(hdr, row)); t = d.get(M['ticker'])
            if not t: continue
            k = (tab, str(t).strip())
            if k in seen:
                f = seen[k]; df = tuple(sorted(str(h) for h in hdr if str(f.get(h)) != str(d.get(h))))
                for h in df: diffs[h] += 1
                kinds[df] += 1
                if len(ex) < 4: ex.append({'key': k, 'differs': {h: [str(f.get(h))[:60], str(d.get(h))[:60]] for h in df}})
            else: seen[k] = d
    out[cc] = {'columns_differing': diffs.most_common(), 'patterns': [[list(p), n] for p, n in kinds.most_common(8)], 'examples': ex}
    print(cc, json.dumps(out[cc], indent=1, ensure_ascii=False)[:3000])
json.dump(out, open(os.path.join(H, 'read-pairs.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
