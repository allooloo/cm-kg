r"""roll_history.py — GETISSUER-HISTORY-01: the history step as an in-country job per market, built beside.
  roll_history.py ctx            build context: FROM the image the backfill jobs run (by digest); md5 check of that image's job_node.py and backfill.py against
                                 the copies read out of it (img\); one layer: CM-KG/RAILS/history/ and job_node.py with a JOB_MODE=history branch (the image's
                                 own job_node.py plus that branch only)
  roll_history.py build          az acr build -> cmkg-sweep:history-01
  roll_history.py jobs [cc ...]  one job per market, cmkg-<cc>-history (Manual trigger), cloned from the market's backfill job (same region, environment,
                                 identity, vault references), image = the history build, JOB_MODE=history, 24 h timeout. New resources; nothing existing changes.
  roll_history.py start <cc ...> start the market's history job
  roll_history.py status         latest execution and marker per market"""
import os, sys, json, hashlib, shutil, subprocess, tempfile
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, r'C:\ALLOOLOO\SITE\COUNTERPARTY-01'); from fill_job import az
BASE = 'allooloocmkg.azurecr.io/cmkg-sweep@sha256:6b62e285791e8fd17db58c632139f82883f8bc88fc62cf7f2e0d288d32d28893'; TAG = 'cmkg-sweep:history-03'
CTX = os.path.join(H, 'ctx'); md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
T = json.load(open(os.path.join(H, 'backfill-table.json'), encoding='utf-8'))
BRANCH = """    # GETISSUER-HISTORY-01 (2026-11-28): the history step — RAILS/history/history_build.py <cc> over the market's own store (five years cleaned: classes,
    # identity links, counted once; company history files; the new Data Vintage edition beside the sealed ones). Marker: sweeps-history/<night>/<cc>/.
    if os.environ.get('JOB_MODE') in ('history', 'ex99', 'wirepages'):   # ex99: EDGAR Exhibit 99 releases (edgar_ex99.py), CEO note 2026-11-28
        t1 = datetime.datetime.now(datetime.timezone.utc); _mode = os.environ['JOB_MODE']
        p = subprocess.run(['/usr/local/bin/python3', '-X', 'utf8', {'history': 'history_build.py', 'ex99': 'edgar_ex99.py', 'wirepages': 'wire_pages.py'}[_mode], CC] + os.environ.get('WIRES', '').split(), cwd=f'{RAILS}/history', capture_output=True, text=True, encoding='utf-8', errors='replace', env=dict(os.environ, STORE_KEY=_key))
        for l in (p.stdout + p.stderr).splitlines()[-200:]: log(_mode + ' |', l)
        mk = {'node': NODE, 'night': NIGHT, 'mode': _mode, 'exit': p.returncode, 'tail': (p.stdout + p.stderr)[-4000:], 'execution': EXEC, 'started_utc': t1.isoformat(), 'finished_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
        blob_put(f'sweeps-{_mode}/{NIGHT}/{CC}/{EXEC}-{"done" if p.returncode == 0 else "failed"}.json', json.dumps(mk, ensure_ascii=False, indent=1))
        return p.returncode
"""
ANCHOR = "    if os.environ.get('JOB_MODE') == 'backfill':\n"
cmd = sys.argv[1]
if cmd == 'ctx':
    shutil.rmtree(CTX, ignore_errors=True); os.makedirs(os.path.join(CTX, 'ALLOOLOO', 'CM-KG', 'RAILS', 'job'))
    s = open(os.path.join(H, 'img', 'job_node.py'), encoding='utf-8').read(); assert s.count(ANCHOR) == 1
    open(os.path.join(CTX, 'ALLOOLOO', 'CM-KG', 'RAILS', 'job', 'job_node.py'), 'w', encoding='utf-8', newline='\n').write(s.replace(ANCHOR, BRANCH + ANCHOR))
    shutil.copytree(r'C:\ALLOOLOO\CM-KG\RAILS\history', os.path.join(CTX, 'ALLOOLOO', 'CM-KG', 'RAILS', 'history'), ignore=shutil.ignore_patterns('__pycache__', '*.pre-*'))
    chk = ''.join(f'RUN echo "{md5(os.path.join(H, "img", f))}  /job/ALLOOLOO/CM-KG/RAILS/{d}/{f}" | md5sum -c -\n' for d, f in (('job', 'job_node.py'), ('backfill', 'backfill.py')))
    open(os.path.join(CTX, 'Dockerfile'), 'w', newline='\n').write(f"# {TAG} - GETISSUER-HISTORY-01 (2026-11-28): one layer on the backfill jobs' image: the history step (RAILS/history) and its JOB_MODE branch in job_node.py.\n"
        f"FROM {BASE}\n{chk}COPY ALLOOLOO /job/ALLOOLOO\nRUN cd /job/ALLOOLOO/CM-KG/RAILS && /usr/local/bin/python3 -m py_compile job/job_node.py history/history_build.py history/edgar_ex99.py history/history_store.py history/wire_pages.py\n")
    print('ctx ready', md5(os.path.join(CTX, 'ALLOOLOO', 'CM-KG', 'RAILS', 'job', 'job_node.py')), md5(os.path.join(CTX, 'ALLOOLOO', 'CM-KG', 'RAILS', 'history', 'history_build.py')))
elif cmd == 'build':
    o = az('acr', 'build', '-r', 'allooloocmkg', '-t', TAG, '--no-logs', CTX, check=False); print('build', (o or {}).get('status') if isinstance(o, dict) else str(o)[-600:])
    print('digest', az('acr', 'repository', 'show', '-n', 'allooloocmkg', '--image', TAG, '--query', 'digest'))
elif cmd == 'jobs':
    MODE = 'ex99' if '--ex99' in sys.argv else 'history'; sys.argv = [a for a in sys.argv if a != '--ex99']
    d = az('acr', 'repository', 'show', '-n', 'allooloocmkg', '--image', TAG, '--query', 'digest'); img = f'allooloocmkg.azurecr.io/cmkg-sweep@{d}'
    for cc in (sys.argv[2:] or [c for c, r in T.items() if r.get('job')]):
        b = T[cc]['job']; name = f'cmkg-{cc}-{MODE}'
        if az('containerapp', 'job', 'show', '-n', name, '-g', b['rg'], check=False): print(cc, 'exists'); continue
        import yaml as Y
        doc = az('containerapp', 'job', 'show', '-n', b['name'], '-g', b['rg']); p = doc['properties']
        for k in ('provisioningState', 'eventStreamEndpoint', 'runningStatus'): p.pop(k, None)
        for k in ('id', 'systemData', 'type'): doc.pop(k, None)
        doc['name'] = name; p['configuration']['triggerType'] = 'Manual'; p['configuration'].pop('scheduleTriggerConfig', None)
        p['configuration']['manualTriggerConfig'] = {'parallelism': 1, 'replicaCompletionCount': 1}; p['configuration']['replicaTimeout'] = 86400; p['configuration']['replicaRetryLimit'] = 0
        c0 = p['template']['containers'][0]; c0['image'] = img; c0['name'] = name
        c0['env'] = [e for e in c0.get('env', []) if e['name'] not in ('JOB_MODE', 'BACKFILL_ORDER_FORCE')] + [{'name': 'JOB_MODE', 'value': MODE}] + ([{'name': 'PACE_RPS', 'value': '6' if cc == 'us' else '2'}] if MODE == 'ex99' else [])
        c0['resources'] = {'cpu': 2.0, 'memory': '4Gi'} if cc != 'us' else {'cpu': 4.0, 'memory': '8Gi'}
        f = os.path.join(tempfile.mkdtemp(), f'{name}.yaml'); open(f, 'w', encoding='utf-8').write(Y.safe_dump(doc, sort_keys=False))
        r = az('containerapp', 'job', 'create', '-n', name, '-g', b['rg'], '--yaml', f, check=True); print(cc, 'created', bool(r))
elif cmd == 'start':
    # one execution of the market's own backfill job (its identity, region, vault references), the image and mode overridden for that execution only;
    # the job definition is not changed. Every env line of the job is carried (secret references as secretref:), JOB_MODE replaced.
    MODE = 'ex99' if '--ex99' in sys.argv else ('wirepages' if '--wirepages' in sys.argv else 'history')
    d = az('acr', 'repository', 'show', '-n', 'allooloocmkg', '--image', TAG, '--query', 'digest'); img = f'allooloocmkg.azurecr.io/cmkg-sweep@{d}'
    for cc in [a for a in sys.argv[2:] if not a.startswith('--')]:
        b = T[cc]['job']; j = az('containerapp', 'job', 'show', '-n', b['name'], '-g', b['rg'])['properties']['template']['containers'][0]
        env = [f"{e['name']}=secretref:{e['secretRef']}" if e.get('secretRef') else f"{e['name']}={e.get('value', '')}" for e in j.get('env', []) if e['name'] not in ('JOB_MODE', 'PACE_RPS', 'BACKFILL_ORDER_FORCE')]
        env += [f'JOB_MODE={MODE}'] + ([f"PACE_RPS={'6' if cc == 'us' else '2'}"] if MODE == 'ex99' else []) + ([f"WIRES={'cnw prn' if cc == 'ca' else 'prn'}", 'PACE_S=4'] if MODE == 'wirepages' else [])
        res = ['--cpu', '4', '--memory', '8Gi'] if (cc == 'us' and MODE == 'history') else ['--cpu', str(j['resources']['cpu']), '--memory', j['resources']['memory']]
        s = az('containerapp', 'job', 'start', '-n', b['name'], '-g', b['rg'], '--image', img, '--container-name', j['name'], '--env-vars', *env, *res)
        print(cc, MODE, 'started', (s or {}).get('name'), flush=True)
        L = os.path.join(H, 'executions.json'); X = json.load(open(L)) if os.path.exists(L) else []
        X.append({'cc': cc, 'mode': MODE, 'execution': (s or {}).get('name'), 'job': b['name'], 'rg': b['rg'], 'image': img}); json.dump(X, open(L, 'w'), indent=1)
elif cmd == 'status':
    L = os.path.join(H, 'executions.json')
    for x in (json.load(open(L)) if os.path.exists(L) else []):
        e = az('containerapp', 'job', 'execution', 'show', '-n', x['job'], '-g', x['rg'], '--job-execution-name', x['execution'], check=False) or {}
        print(x['cc'], x['mode'], x['execution'], (e.get('properties') or {}).get('status'), (e.get('properties') or {}).get('endTime'))
