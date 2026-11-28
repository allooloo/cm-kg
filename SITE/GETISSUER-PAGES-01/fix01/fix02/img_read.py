r"""img_read.py — ALLOOLOO-FIX-02 (read only): the door files inside the image each market rail runs now, with md5, for the build's md5 check."""
import os, sys, subprocess, hashlib, json
H = os.path.dirname(os.path.abspath(__file__)); F = os.path.dirname(H); sys.path.insert(0, r'C:\ALLOOLOO\SITE\COUNTERPARTY-01')
from fill_job import az
RG = {'ch': 'allooloo-cmkg-switzerlandnorth', 'kr': 'allooloo-cmkg-koreacentral'}; out = {}
for cc, rg in RG.items():
    img = az('containerapp', 'job', 'show', '-n', f'cmkg-{cc}-rail', '-g', rg)['properties']['template']['containers'][0]['image']; out[cc] = {'image': img}
    for f in ('load_nodes', 'fold_listings', 'door_gate'):
        p = os.path.join(H, f'img-{cc}-{f}.py')
        r = subprocess.run([sys.executable, '-X', 'utf8', '-I', os.path.join(F, 'image_file.py'), img.split('/', 1)[1], f'job/ALLOOLOO/CM-KG/RAILS/door/{f}.py', p], capture_output=True, text=True)
        out[cc][f] = hashlib.md5(open(p, 'rb').read()).hexdigest() if not r.returncode else 'not read: ' + (r.stdout + r.stderr)[-200:]
    print(cc, json.dumps(out[cc]))
json.dump(out, open(os.path.join(H, 'img-read.json'), 'w'), indent=1)
