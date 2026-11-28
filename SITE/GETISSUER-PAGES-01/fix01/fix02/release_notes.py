r"""release_notes.py — ALLOOLOO-FIX-02: the gate's release notes for tonight's drop (door-release/<market date>.json on each market store, beside FIX-01's of
2026-11-27, which stay). The gate releases only a build no smaller than records_min / events_min, with reason 'listing lines folded' (ch) / 'duplicate rows' (kr).
Written for market dates 2026-11-28 and 2026-11-29 (tonight's sweep reads 2026-11-28; the second covers a late start). Prior blob, if any, copied to .pre first."""
import sys, os, json, datetime
sys.path.insert(0, r'C:\ALLOOLOO\SITE\GETISSUER-PAGES-01'); import az
S = az.pond_stores(); now = datetime.datetime.now(datetime.timezone.utc).isoformat()
N = {'ch': {'reason': 'listing lines folded', 'records_min': 626, 'records_before': 818,
            'why': "SIX lists foreign shares in two trading currencies (CHF and USD) under one symbol, one workbook row each (203 rows; 73 also carry the second line's own listing date). FIX-01 served each as its own record (818). FIX-02: each such row is a listing line of the record at the same venue and symbol, folded by key, not by ISIN; the line answers no ISIN lookup of its own (2026-10-27 parent rule). 626 records, 203 folded_listing_lines."},
     'kr': {'reason': 'duplicate rows', 'records_min': 2759, 'records_before': 2802,
            'why': "KIND's corpList (read 2026-09-12) lists 43 companies twice, the rows differing only in region: once under the merged 전남광주통합특별시, once under the former region. FIX-01 served the second row as its own record (2,802). FIX-02 (CEO ruling): one record per company; the region KIND shows as merged stands, the other rides on the field as prior_values; duplicate_rows names the 43."}}
for cc, n in N.items():
    c = az.container(S[cc]['account'], S[cc]['rg'], 'pond'); fx = json.loads(c.get_blob_client('door/facts.json').download_blob().readall())
    ev = int(fx['nodes'][f'{cc}-cm-kg']['events'])
    for md in ('2026-11-28', '2026-11-29'):
        name = f'door-release/{md}.json'; b = c.get_blob_client(name)
        if b.exists(): c.get_blob_client(f'door-release/{md}.pre-fix02.json').upload_blob(b.download_blob().readall(), overwrite=True)
        note = {'node': f'{cc}-cm-kg', 'market_date': md, 'reason': n['reason'], 'records_min': n['records_min'], 'events_min': ev, 'records_before': n['records_before'],
                'explained_by': 'ALLOOLOO-FIX-02 (CEO order and ruling 2026-11-28: option B, the true count stands)', 'why': n['why'], 'written': now}
        b.upload_blob(json.dumps(note, ensure_ascii=False, indent=1).encode('utf-8'), overwrite=True); print(cc, name, 'records_min', n['records_min'], 'events_min', ev)
