r"""window_roll.py — HOLD-WINDOW-01 (CEO order 2026-11-08): events that leave because a node's rolling window moved forward are not a drop.
door_gate.py calls check() only when a build would serve fewer events and no fewer records, on a node listed in ROLLING. The events are compared by date:
  rolled   served events dated before the new window start (counted apart, never a drop)
  inside   served events from the window start through the newest date the door serves, against the new build over the same dates
  new days new-build events dated after that (they cannot hide a loss inside the window)
Pass only when inside did not fall. Anything that cannot be proved (no pond drop whose row count equals the count served, a window that does not match) holds as before.
ROLLING is the market's window in days back from the market date, the same figure the node's own rail trims by (hk-width1\assemble_disclosure.py, us-job\us_pipeline.py).
Read 2026-11-08 across the roster: the other 32 nodes keep every event, their oldest date never moves."""
import json, datetime
from collections import Counter
ROLLING = {'hk': 366, 'us': 366}
MAX_DROPS = 14   # newest first; a node held for a fortnight is past what this check should release on its own
def _key(d): return (d[:10], int(d[11:] or 0))
def _day(v): return str(v or '')[:10]
def dates_lines(lines):
    c = Counter()
    for l in lines:
        if l.strip(): c[_day(json.loads(l).get('date'))] += 1
    return c
def _stream(client, name):
    buf = b''
    for chunk in client.get_blob_client(name).download_blob().chunks():
        buf += chunk; *ls, buf = buf.split(b'\n')
        yield from ls
    if buf.strip(): yield buf
def _drops(client, source, file_tail):
    ds = {b.name.split('/')[2] for b in client.list_blobs(name_starts_with=f'pond/{source}/') if b.name.count('/') == 3 and b.name.endswith('/' + file_tail)}
    return sorted(ds, key=_key, reverse=True)
def served_assembled(client, cc, served):
    """the pond's assembled events file whose rows are what the door serves: (drop, dates) or (None, None)"""
    fn = f'{cc}-events.jsonl'
    for d in _drops(client, 'assembled', fn)[:MAX_DROPS]:
        c = dates_lines(_stream(client, f'pond/assembled/{d}/{fn}'))
        if sum(c.values()) == served: return d, c
    return None, None
def us_dates(client, drop):
    """the US build counts a CIK's filing list once per roster line (us_pipeline.py); the dates of what that drop would serve, and its window"""
    get = lambda f: json.loads(client.get_blob_client(f'pond/width0/{drop}/{f}').download_blob().readall())
    roster = get('roster.json'); subs = get('submissions.json'); c = Counter()
    for r in roster:
        for f in (subs.get(str(int(r['cik']))) or {}).get('recent') or []: c[_day(f.get('date'))] += 1
    since = get('window.json').get('since')
    return c, since
# ALLOOLOO-DIGEST-1127A (CEO 2026-11-27): EDGAR keeps a CIK's "recent" block at one year or 1,000 filings, whichever is more. For the heaviest filers that is
# exactly a year, so each night their oldest day leaves EDGAR's list while it is still inside our 366-day window. us_trace() follows every filing, line by line:
#   edgar_edge  the filing left, it is older than the oldest filing EDGAR still lists for that CIK, and that oldest date is after the window start
#               (so EDGAR's list, not our window, is what ends there)
#   rolled      the filing left and is dated before the window start (the window roll, as before)
#   untraced    anything else that left: a filing gone from inside the CIK's new list, a roster line gone, a CIK with no list
# A night publishes only when untraced is 0. The count and the trace go into the gate note, which job_node copies into the run marker (done.json window_roll).
def us_trace(client, old_drop, new_drop, start):
    get = lambda d, f: json.loads(client.get_blob_client(f'pond/width0/{d}/{f}').download_blob().readall())
    ro, so, rn, sn = get(old_drop, 'roster.json'), get(old_drop, 'submissions.json'), get(new_drop, 'roster.json'), get(new_drop, 'submissions.json')
    rec = lambda subs, cik: (subs.get(str(int(cik))) or {}).get('recent') or []
    new_lines = {(r.get('exchange'), r.get('ticker')): r for r in rn}
    t = Counter(); by_cik = Counter(); by_form = Counter(); edge_days = Counter(); untraced = []; filings = set()
    for r in ro:
        old = rec(so, r['cik']); nl = new_lines.get((r.get('exchange'), r.get('ticker')))
        if nl is None:
            t['gone'] += len(old); t['untraced'] += len(old)
            if old and len(untraced) < 20: untraced.append({'line': f"{r.get('exchange')}:{r.get('ticker')}", 'why': 'roster line gone', 'events': len(old)})
            continue
        new = rec(sn, nl['cik']); have = Counter((f.get('accession'), _day(f.get('date'))) for f in new)
        oldest = min((_day(f.get('date')) for f in new if f.get('date')), default='')
        for f in old:
            k = (f.get('accession'), _day(f.get('date')))
            if have[k] > 0: have[k] -= 1; continue
            d = k[1]; t['gone'] += 1
            if d and d < start: t['rolled'] += 1
            elif d and oldest and d < oldest and oldest > start:
                t['edgar_edge'] += 1; by_cik[f"{int(r['cik'])} {r.get('name') or r.get('ticker')}"] += 1; by_form[f.get('form')] += 1; edge_days[d] += 1; filings.add(f.get('accession'))
            else:
                t['untraced'] += 1
                if len(untraced) < 20: untraced.append({'line': f"{r.get('exchange')}:{r.get('ticker')}", 'accession': f.get('accession'), 'date': d, 'form': f.get('form'), 'cik_oldest_now': oldest})
    return {'events_gone': t['gone'], 'edgar_edge': t['edgar_edge'], 'edgar_edge_filings': len(filings), 'rolled': t['rolled'], 'untraced': t['untraced'],
            'edgar_edge_days': dict(sorted(edge_days.items())), 'edgar_edge_by_form': dict(by_form.most_common(10)), 'edgar_edge_top_issuers': dict(by_cik.most_common(20)), 'untraced_sample': untraced}
def judge(old, new, start):
    is_rolled = lambda d: bool(d) and d < start
    rolled = sum(n for d, n in old.items() if is_rolled(d))
    before_start = sum(n for d, n in new.items() if is_rolled(d))
    top = max((d for d in old if d), default='')
    inside_old = sum(n for d, n in old.items() if not is_rolled(d))
    inside_new = sum(n for d, n in new.items() if not is_rolled(d) and d <= top)
    new_days = sum(n for d, n in new.items() if d > top)
    v = {'window_start': start, 'rolled_out': rolled, 'inside_before': inside_old, 'inside_after': inside_new, 'inside_change': inside_new - inside_old, 'new_days': new_days, 'newest_served_date': top}
    if before_start: return {**v, 'verdict': 'hold', 'why': f'{before_start} new-build events dated before the window start'}
    if rolled and inside_new >= inside_old: return {**v, 'verdict': 'pass', 'why': 'every event that left was dated before the new window start'}
    return {**v, 'verdict': 'hold', 'why': 'events fell inside the window' if inside_new < inside_old else 'nothing rolled out of the window'}
def check(cc, mdate, client, served, built, new_events_path=None):
    start = (datetime.date.fromisoformat(mdate) - datetime.timedelta(days=ROLLING[cc])).isoformat()
    if cc == 'us':
        ds = _drops(client, 'width0', 'submissions.json')[:MAX_DROPS]; new = old = None; nd = od = None
        for d in ds:
            c, since = us_dates(client, d)
            if new is None:
                if sum(c.values()) == built:
                    if since != start: return {'verdict': 'hold', 'why': f'drop {d} window {since} is not {start}', 'window_start': start}
                    new, nd = c, d
                continue
            if sum(c.values()) == served: old, od = c, d; break
    else:
        path = new_events_path
        if not path:
            import pond
            path = pond.latest_assembled(f'{cc}-cm-kg', f'{cc}-events.jsonl')
        with open(path, 'rb') as f: new = dates_lines(f)
        nd = path
        if sum(new.values()) != built: return {'verdict': 'hold', 'why': f'new events file has {sum(new.values())} rows, build counts {built}', 'window_start': start}
        od, old = served_assembled(client, cc, served)
    if new is None: return {'verdict': 'hold', 'why': f'no drop with {built} events', 'window_start': start}
    if old is None: return {'verdict': 'hold', 'why': f'no drop in the newest {MAX_DROPS} has the {served} events the door serves', 'window_start': start}
    v = {**judge(old, new, start), 'old_drop': od, 'new_drop': str(nd).replace('\\', '/').split('/assembled/')[-1]}
    if cc == 'us' and v['verdict'] == 'hold' and 'before the window start' not in v['why']:   # ALLOOLOO-DIGEST-1127A: the EDGAR one-year edge, traced filing by filing
        tr = us_trace(client, od, nd, start); v['edgar_trace'] = tr
        if tr['events_gone'] > 0 and tr['untraced'] == 0:
            v.update(verdict='pass', why=f"every event that left is traced: {tr['edgar_edge']} left EDGAR's one-year recent list ({tr['edgar_edge_filings']} filings), {tr['rolled']} rolled out of the window")
        else: v['why'] += f" · EDGAR trace: {tr['untraced']} of {tr['events_gone']} events gone not traced to EDGAR's one-year list"
    return v
