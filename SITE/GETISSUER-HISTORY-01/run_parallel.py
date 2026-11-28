r"""run_parallel.py — GETISSUER-HISTORY-01 (CEO note 2026-11-28): the five-year read runs every market in parallel, in-country, yield first, not the B-3
one-market-a-night order. Each market's own backfill job (its region, its store, its vault) is started now with BACKFILL_ORDER_FORCE=1 and a 24-hour replica
timeout (from 6 h), so a large market reads to its depth in one execution. The job's before state (env value of the flag, timeout) is kept in
parallel-before.json; `back` restores it (the nightly rail then resumes for new disclosures only after the switch).
  run_parallel.py start [cc ...]   yield order (companies on the record x free history); skips a market whose job is running or that is complete
  run_parallel.py status           every market's latest execution
  run_parallel.py back             each touched job back to its before state"""
import os, sys, json
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, r'C:\ALLOOLOO\SITE\COUNTERPARTY-01'); from fill_job import az
T = json.load(open(os.path.join(H, 'backfill-table.json'), encoding='utf-8')); W = json.load(open(r'C:\ALLOOLOO\SITE\WIREMAP-01\wiremap.json', encoding='utf-8'))['markets']
B = os.path.join(H, 'parallel-before.json'); before = json.load(open(B)) if os.path.exists(B) else {}
NODES = {n['node'].split('-')[0]: n for n in json.load(open(r'C:\ALLOOLOO\CM-KG\DOOR\apex\static\nodes.json', encoding='utf-8'))}
def companies(cc): return (NODES.get(cc) or {}).get('records') or 0
todo = [cc for cc, r in T.items() if r.get('job') and not str(r['state']).startswith('complete')]
order = sorted(todo, key=lambda cc: -companies(cc))   # yield first: the most companies first (each source reaches back to 2021 or states its depth)
cmd = sys.argv[1]
def latest(cc):
    j = T[cc]['job']; ex = az('containerapp', 'job', 'execution', 'list', '-n', j['name'], '-g', j['rg'], check=False) or []
    ex = sorted(ex, key=lambda e: e['properties'].get('startTime') or '', reverse=True); return ex[0] if ex else None
if cmd == 'start':
    want = sys.argv[2:] or order
    for cc in [c for c in order if c in want]:
        j = T[cc]['job']; e = latest(cc)
        if e and e['properties'].get('status') in ('Running', 'Processing'): print(cc, 'running already', e['name'], '- left as it is'); continue
        d = az('containerapp', 'job', 'show', '-n', j['name'], '-g', j['rg'])['properties']
        env = {x['name']: x.get('value') for x in d['template']['containers'][0].get('env', [])}
        before.setdefault(cc, {'job': j['name'], 'rg': j['rg'], 'timeout': d['configuration']['replicaTimeout'], 'BACKFILL_ORDER_FORCE': env.get('BACKFILL_ORDER_FORCE')}); json.dump(before, open(B, 'w'), indent=1)
        az('containerapp', 'job', 'update', '-n', j['name'], '-g', j['rg'], '--replica-timeout', '86400', '--set-env-vars', 'BACKFILL_ORDER_FORCE=1')
        s = az('containerapp', 'job', 'start', '-n', j['name'], '-g', j['rg'])
        print(cc, f'{companies(cc):6} companies · started', (s or {}).get('name'), flush=True)
elif cmd == 'status':
    for cc in order + [c for c, r in T.items() if r.get('job') and c not in order]:
        e = latest(cc); print(cc, (e or {}).get('name'), (e or {}).get('properties', {}).get('status'), (e or {}).get('properties', {}).get('startTime'), (e or {}).get('properties', {}).get('endTime'))
elif cmd == 'back':
    for cc, b in before.items():
        args = ['--replica-timeout', str(b['timeout'])]
        args += ['--set-env-vars', f"BACKFILL_ORDER_FORCE={b['BACKFILL_ORDER_FORCE']}"] if b['BACKFILL_ORDER_FORCE'] is not None else ['--remove-env-vars', 'BACKFILL_ORDER_FORCE']
        az('containerapp', 'job', 'update', '-n', b['job'], '-g', b['rg'], *args); print(cc, 'back')
