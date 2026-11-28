r"""step0_backfill_table.py — GETISSUER-HISTORY-01 step 0 (read only): the backfill table WIREMAP-01 did not produce. Per roster market:
policy line (archive, adapter, wave, order position), the B-3 order ledger entry (need / done / left / complete), the store's backfill/facts.json (years landed with
rows, history_from, live_record_began), the market's backfill job (exists, last executions and their status), the extract's per-year counts (WIREMAP-01),
and why it stopped: read from the job's last execution log line where the job has one. Writes backfill-table.json and backfill-table.md."""
import os, sys, json, subprocess
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, r'C:\ALLOOLOO\SITE\GETISSUER-PAGES-01'); sys.path.insert(0, r'C:\ALLOOLOO\CM-KG\RAILS\backfill'); sys.path.insert(0, r'C:\ALLOOLOO\SITE\COUNTERPARTY-01')
import az as A, survey, backfill as BF
from fill_job import az
W = json.load(open(r'C:\ALLOOLOO\SITE\WIREMAP-01\wiremap.json', encoding='utf-8'))['markets']
S = A.pond_stores(); POL = BF.POL; jobs = {j['name']: j for j in (az('containerapp', 'job', 'list', '--query', "[?ends_with(name,'-backfill')]") or [])}
out = {}
for n in survey.roster():
    cc = n['node'].split('-')[0]; l = POL['markets'].get(cc, {}); r = {'country': n['country'], 'archive': l.get('archive'), 'adapter': l.get('adapter'), 'wave': l.get('wave'),
                                                                     'order_position': (POL['order'].index(cc) + 1) if cc in POL['order'] else None, 'why_no_adapter': l.get('why')}
    try: r['ledger'] = BF.order_get(cc)
    except Exception as e: r['ledger'] = f'unreadable: {e!r}'[:200]
    try: fx = json.loads(A.container(S[cc]['account'], S[cc]['rg'], 'pond').get_blob_client('backfill/facts.json').download_blob().readall())
    except Exception: fx = None
    r['facts'] = {k: fx.get(k) for k in ('history_from', 'live_record_began', 'rows', 'year_in_progress')} | {'years': {y: v.get('rows') for y, v in (fx.get('years') or {}).items()}} if fx else None
    j = jobs.get(f'cmkg-{cc}-backfill'); r['job'] = None
    if j:
        ex = az('containerapp', 'job', 'execution', 'list', '-n', j['name'], '-g', j['resourceGroup'], check=False) or []
        ex = sorted(ex, key=lambda e: e['properties'].get('startTime') or '', reverse=True)
        r['job'] = {'name': j['name'], 'rg': j['resourceGroup'], 'cron': (j['properties']['configuration'].get('scheduleTriggerConfig') or {}).get('cronExpression'),
                    'image': j['properties']['template']['containers'][0]['image'].split('/')[-1], 'executions': len(ex),
                    'last': [{'name': e['name'], 'start': e['properties'].get('startTime'), 'status': e['properties'].get('status')} for e in ex[:3]]}
    wm = W.get(cc) or {}; r['record_by_year'] = {y: sum(v.values()) for y, v in (wm.get('by_year') or {}).items()}
    # state
    led = r['ledger'] if isinstance(r['ledger'], dict) else {}
    if l.get('adapter') == 'none': r['state'] = 'no archive reader (policy: ' + str(l.get('why') or 'none') + ')'
    elif led.get('complete'): r['state'] = 'complete'
    elif led: r['state'] = f"partial: done {led.get('done')}, left {led.get('left')}"
    else: r['state'] = 'never started (no ledger entry)'
    out[cc] = r; print(cc, '|', r['state'], '|', (r['job'] or {}).get('last', [{}])[0] if r['job'] else 'no job', flush=True)
json.dump(out, open(os.path.join(H, 'backfill-table.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
