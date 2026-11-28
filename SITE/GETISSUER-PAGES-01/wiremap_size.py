import sys, json; sys.path.insert(0, r'C:\ALLOOLOO\SITE\GETISSUER-PAGES-01'); import az, survey
S = az.pond_stores(); tot = 0
for n in survey.roster():
    cc = n['node'].split('-')[0]; s = S.get(cc)
    if not s: print(cc, 'no store'); continue
    c = az.container(s['account'], s['rg'], 'pond'); bf = ev = nev = 0; files = 0
    for b in c.list_blobs(name_starts_with='backfill/'):
        if b.name.endswith('.jsonl'): bf += b.size; files += 1
    for b in c.list_blobs(name_starts_with='door/events/'): ev += b.size; nev += 1
    tot += bf + ev; print(f"{cc:3} {s['account']:28} backfill {bf/1e6:9.1f} MB in {files:3} files | door/events {ev/1e6:8.1f} MB in {nev:6} files", flush=True)
print('total', round(tot / 1e9, 2), 'GB')
