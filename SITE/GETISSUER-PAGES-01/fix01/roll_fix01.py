r"""roll_fix01.py — ALLOOLOO-FIX-01: one layer FROM the image each market rail (cmkg-ch-rail, cmkg-kr-rail) runs now, replacing CM-KG/RAILS/door/load_nodes.py and
door_gate.py; the build first checks the image's two files are the before-copies (md5), so nothing else changes. Same shape as roll1127a.py.
  roll_fix01.py ctx|build|point|back <ch|kr>     (point/back refused while that rail or cmkg-apex-rail is running; before image kept in fix01\before-<cc>.txt)"""
import hashlib, json, os, shutil, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, r'C:\ALLOOLOO\SITE\COUNTERPARTY-01')
from fill_job import az
RG = {'ch': 'allooloo-cmkg-switzerlandnorth', 'kr': 'allooloo-cmkg-koreacentral'}; REG = 'allooloocmkg.azurecr.io'
FILES = ['CM-KG/RAILS/door/load_nodes.py', 'CM-KG/RAILS/door/door_gate.py']
PRE = {f: os.path.join(r'C:\ALLOOLOO', f.replace('/', os.sep))[:-3] + '.pre-fix01-2026-11-28.py' for f in FILES}
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
cmd, cc = sys.argv[1], sys.argv[2]; job = f'cmkg-{cc}-rail'; rg = RG[cc]; tag = f'cmkg-sweep:fix01-{cc}'; ctx = os.path.join(H, f'ctx-{cc}'); keep = os.path.join(H, f'before-{cc}.txt')
def running(): return [e['name'] for j, g in ((job, rg), ('cmkg-apex-rail', 'allooloo-cmkg-eastus')) for e in (az('containerapp', 'job', 'execution', 'list', '-n', j, '-g', g) or []) if (e.get('properties', e).get('status')) in ('Running', 'Processing')]
if cmd == 'ctx':
    img = az('containerapp', 'job', 'show', '-n', job, '-g', rg)['properties']['template']['containers'][0]['image']; assert '@sha256:' in img
    os.makedirs(ctx, exist_ok=True)
    for f in FILES: d = os.path.join(ctx, f.replace('/', os.sep)); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(os.path.join(r'C:\ALLOOLOO', f.replace('/', os.sep)), d)
    shutil.copy2(os.path.join(H, 'new-load_nodes.py'), os.path.join(ctx, 'CM-KG', 'RAILS', 'door', 'load_nodes.py')); PRE['CM-KG/RAILS/door/load_nodes.py'] = os.path.join(H, 'img-ch-load_nodes.py')   # the image's own loader + the FIX-01 change only
    chk = ''.join(f'RUN echo "{md5(PRE[f])}  /job/ALLOOLOO/{f}" | md5sum -c -\n' for f in FILES)
    open(os.path.join(ctx, 'Dockerfile'), 'w', newline='\n').write(f"# {tag} - ALLOOLOO-FIX-01 (2026-11-28): one layer on the image {job} runs; every counted row served (load_nodes), the gate's listed reasons release (door_gate).\nFROM {img}\n{chk}COPY CM-KG /job/ALLOOLOO/CM-KG\nRUN cd /job/ALLOOLOO/CM-KG/RAILS/door && python3 -m py_compile load_nodes.py door_gate.py\n")
    print(cc, 'ctx from', img[-16:])
elif cmd == 'build':
    o = az('acr', 'build', '-r', 'allooloocmkg', '-t', tag, '--no-logs', ctx, check=False); print(cc, 'build', (o or {}).get('status') if isinstance(o, dict) else str(o)[-500:])
elif cmd == 'point':
    if running(): raise SystemExit('STOP: a run is going: ' + ', '.join(running()))
    cur = az('containerapp', 'job', 'show', '-n', job, '-g', rg)['properties']['template']['containers'][0]['image']
    if not os.path.exists(keep): open(keep, 'w').write(cur)
    d = az('acr', 'repository', 'show', '-n', 'allooloocmkg', '--image', tag, '--query', 'digest'); az('containerapp', 'job', 'update', '-n', job, '-g', rg, '--image', f'{REG}/cmkg-sweep@{d}'); print(cc, 'pointed to', d, '| before', cur[-20:])
elif cmd == 'back':
    if running(): raise SystemExit('STOP: a run is going')
    b = open(keep).read().strip(); az('containerapp', 'job', 'update', '-n', job, '-g', rg, '--image', b); print(cc, 'back to', b)
