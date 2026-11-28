r"""wait_night.py — ALLOOLOO-FIX-01: waits (read only) until ch and kr each have a marker for the night (done / failed / skipped), then the page job's run for the night,
and prints what each marker says. Exits when both markets have a marker and the page job's execution started after them has ended (or 14 h pass)."""
import sys, os, json, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); import az
NIGHT = sys.argv[1] if len(sys.argv) > 1 else '2026-11-28'; S = az.pond_stores(); t_end = time.time() + 14 * 3600; seen = {}
while time.time() < t_end:
    for cc in ('ch', 'kr'):
        if cc in seen: continue
        c = az.container(S[cc]['account'], S[cc]['rg'], 'pond')
        for m in ('done', 'failed', 'skipped'):
            try: seen[cc] = (m, json.loads(c.get_blob_client(f'sweeps/{NIGHT}/{cc}/{m}.json').download_blob().readall())); print(cc, m, json.dumps(seen[cc][1].get('numbers_line') or seen[cc][1].get('error') or seen[cc][1].get('why'))[:300], flush=True); break
            except Exception: pass
    if len(seen) == 2:
        ex = [e for e in (az.az('containerapp', 'job', 'execution', 'list', '-n', az.JOB, '-g', az.RG) or []) if (e['properties'].get('startTime') or '') >= NIGHT + 'T06']
        if ex and all(e['properties'].get('status') not in ('Running', 'Processing') for e in ex): print('page job', [(e['name'], e['properties'].get('status')) for e in ex], flush=True); break
    time.sleep(300)
print('waited until', time.strftime('%H:%M UTC', time.gmtime()))
