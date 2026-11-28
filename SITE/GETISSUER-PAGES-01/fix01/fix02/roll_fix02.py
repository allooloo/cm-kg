r"""roll_fix02.py — ORDER ALLOOLOO-FIX-02 (CEO, 2026-11-28): build beside, md5 check, switch once.
  roll_fix02.py ctx   <ch|kr>   Dockerfile: FROM the image the rail runs now (FIX-01, by digest); md5 check of that image's load_nodes.py and fold_listings.py
                                against the copies read out of it (img-read.json), so the layer changes those two files and nothing else; COPY; py_compile.
  roll_fix02.py build <ch|kr>   az acr build -> cmkg-sweep:fix02-<cc> (beside; nothing running changes)
  roll_fix02.py point <ch|kr>   the switch: the rail job -> the new digest (refused while that rail or the apex rail runs). Before image kept in before-<cc>.txt.
  roll_fix02.py back  <ch|kr>   the rail job -> its before image (the FIX-01 image)
  roll_fix02.py pages-check     md5 of every file in the page job's running image (issuer-pages:t9) against job\ on disk: only pages.py may differ, and the
                                image's pages.py must be job\pages.pre-fix02-2026-11-28.py
  The page job itself builds and switches with job_rail.py build t10 / create t10 (back: create t9)."""
import hashlib, json, os, shutil, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); F = os.path.dirname(H); L = os.path.dirname(F); sys.path.insert(0, r'C:\ALLOOLOO\SITE\COUNTERPARTY-01')
from fill_job import az
RG = {'ch': 'allooloo-cmkg-switzerlandnorth', 'kr': 'allooloo-cmkg-koreacentral'}; REG = 'allooloocmkg.azurecr.io'
IMG = json.load(open(os.path.join(H, 'img-read.json'))); FILES = ['load_nodes', 'fold_listings']
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
cmd = sys.argv[1]; cc = sys.argv[2] if len(sys.argv) > 2 else None
if cc:
    job = f'cmkg-{cc}-rail'; rg = RG[cc]; tag = f'cmkg-sweep:fix02-{cc}'; ctx = os.path.join(H, f'ctx-{cc}'); keep = os.path.join(H, f'before-{cc}.txt')
def running(): return [e['name'] for j, g in ((job, rg), ('cmkg-apex-rail', 'allooloo-cmkg-eastus')) for e in (az('containerapp', 'job', 'execution', 'list', '-n', j, '-g', g) or []) if (e.get('properties', e).get('status')) in ('Running', 'Processing')]
if cmd == 'ctx':
    img = az('containerapp', 'job', 'show', '-n', job, '-g', rg)['properties']['template']['containers'][0]['image']
    assert img == IMG[cc]['image'], ('the rail moved since img-read.json', img)
    chk = ''.join(f'RUN echo "{IMG[cc][f]}  /job/ALLOOLOO/CM-KG/RAILS/door/{f}.py" | md5sum -c -\n' for f in FILES)
    open(os.path.join(ctx, 'Dockerfile'), 'w', newline='\n').write(
        f"# {tag} - ALLOOLOO-FIX-02 (2026-11-28): one layer on the image {job} runs (FIX-01); extra lines fold by venue and symbol (fold_listings), one record per company where KIND repeats it (load_nodes).\n"
        f"FROM {img}\n{chk}COPY CM-KG /job/ALLOOLOO/CM-KG\nRUN cd /job/ALLOOLOO/CM-KG/RAILS/door && python3 -m py_compile load_nodes.py fold_listings.py\n")
    for f in FILES: print(cc, f, 'image', IMG[cc][f], '-> layer', md5(os.path.join(ctx, 'CM-KG', 'RAILS', 'door', f + '.py')))
    print(cc, 'ctx from', img[-20:])
elif cmd == 'build':
    o = az('acr', 'build', '-r', 'allooloocmkg', '-t', tag, '--no-logs', ctx, check=False); print(cc, 'build', (o or {}).get('status') if isinstance(o, dict) else str(o)[-600:])
    print(cc, 'digest', az('acr', 'repository', 'show', '-n', 'allooloocmkg', '--image', tag, '--query', 'digest'))
elif cmd == 'point':
    if running(): raise SystemExit('STOP: a run is going: ' + ', '.join(running()))
    cur = az('containerapp', 'job', 'show', '-n', job, '-g', rg)['properties']['template']['containers'][0]['image']
    if not os.path.exists(keep): open(keep, 'w').write(cur)
    d = az('acr', 'repository', 'show', '-n', 'allooloocmkg', '--image', tag, '--query', 'digest'); az('containerapp', 'job', 'update', '-n', job, '-g', rg, '--image', f'{REG}/cmkg-sweep@{d}')
    now = az('containerapp', 'job', 'show', '-n', job, '-g', rg)['properties']['template']['containers'][0]['image']; print(cc, 'pointed to', now[-20:], '| before', cur[-20:])
elif cmd == 'back':
    if running(): raise SystemExit('STOP: a run is going')
    b = open(keep).read().strip(); az('containerapp', 'job', 'update', '-n', job, '-g', rg, '--image', b); print(cc, 'back to', b)
elif cmd == 'pages-check':
    sys.path.insert(0, L); import az as A
    img = A.az('containerapp', 'job', 'show', '-n', A.JOB, '-g', A.RG)['properties']['template']['containers'][0]['image']; print('page job runs', img)
    if '@' not in img: d = A.az('acr', 'repository', 'show', '-n', A.ACR, '--image', img.split('/', 1)[1], '--query', 'digest'); img = img.split(':')[0] + '@' + d; print(' digest', d)
    J = os.path.join(L, 'job'); bad = 0; out = os.path.join(H, 'pages-img'); os.makedirs(out, exist_ok=True)
    for f in sorted(os.listdir(J)):
        p = os.path.join(J, f)
        if not os.path.isfile(p) or '.pre-' in f or f.endswith('.pyc'): continue
        q = os.path.join(out, f); r = subprocess.run([sys.executable, '-X', 'utf8', '-I', os.path.join(F, 'image_file.py'), img.split('/', 1)[1], f'app/{f}', q], capture_output=True, text=True)
        if r.returncode:
            r = subprocess.run([sys.executable, '-X', 'utf8', '-I', os.path.join(F, 'image_file.py'), img.split('/', 1)[1], f'job/{f}', q], capture_output=True, text=True)
        if r.returncode: print(f, 'not in the image (or not read):', (r.stdout + r.stderr)[-160:]); bad += f == 'pages.py'; continue   # the Dockerfile COPYs pages.py only; nothing else is in the image
        same = md5(q) == md5(p); pre = os.path.join(J, f[:-3] + '.pre-fix02-2026-11-28.py') if f.endswith('.py') else None
        if f == 'pages.py': ok = (not same) and pre and md5(q) == md5(pre); print(f, 'image', md5(q), '| pre-fix02', md5(pre), '| new', md5(p), 'OK' if ok else 'MISMATCH'); bad += not ok
        else: print(f, 'same' if same else 'DIFFERS'); bad += not same
    print('pages-check', 'PASS' if not bad else f'FAIL ({bad})'); sys.exit(1 if bad else 0)
