r"""azure01_drift.py — ALLOOLOO-FIX-01 add-on: which market rails' live images lack the AZURE-01 (2026-11-19) events-tab line in CM-KG/RAILS/door/load_nodes.py.
Read only: each cmkg-<cc>-rail job's image digest, its load_nodes.py read out of the registry (image_file.py), the line looked for, md5 recorded. Writes read-azure01.json."""
import json, os, sys, subprocess, hashlib, re
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); sys.path.insert(0, r'C:\ALLOOLOO\SITE\COUNTERPARTY-01')
from fill_job import az
import survey
LINE_OLD = "evs = sorted(ev_by.get((tab, t), []), key=lambda e: e['date'], reverse=True)"
LINE_NEW = "evs = sorted(ev_by.get((tab, t)) or ev_by.get((_alt, t), []), key=lambda e: e['date'], reverse=True)"
out = {}; os.makedirs(os.path.join(H, 'img'), exist_ok=True)
jobs = {j['name']: j for j in az('containerapp', 'job', 'list', '--query', "[?starts_with(name,'cmkg-') && ends_with(name,'-rail')]") or []}
for n in survey.roster():
    cc = n['node'].split('-')[0]; name = f'cmkg-{cc}-rail'; j = jobs.get(name)
    if not j: out[cc] = {'job': name, 'state': 'no job'}; continue
    img = j['properties']['template']['containers'][0]['image']; ref = img.split('/', 1)[1]
    f = os.path.join(H, 'img', f'{cc}-load_nodes.py')
    r = subprocess.run([sys.executable, '-X', 'utf8', '-I', os.path.join(H, 'image_file.py'), ref, 'job/ALLOOLOO/CM-KG/RAILS/door/load_nodes.py', f], capture_output=True, text=True)
    if r.returncode: out[cc] = {'job': name, 'rg': j['resourceGroup'], 'image': img, 'state': 'not read: ' + (r.stdout + r.stderr)[-160:]}; print(cc, out[cc]['state']); continue
    s = open(f, encoding='utf-8').read()
    st = 'has AZURE-01' if LINE_NEW in s else ('lacks AZURE-01' if LINE_OLD in s else 'neither line (other build)')
    out[cc] = {'job': name, 'rg': j['resourceGroup'], 'image': img, 'md5': hashlib.md5(open(f, 'rb').read()).hexdigest(), 'state': st, 'fix01': 'line_column' in s}
    print(f"{cc:3} {st:28} fix01 {out[cc]['fix01']!s:5} {img[-20:]}", flush=True)
json.dump(out, open(os.path.join(H, 'read-azure01.json'), 'w'), indent=1)
print('lacking:', ' '.join(cc for cc, v in out.items() if v.get('state') == 'lacks AZURE-01'))
