r"""history_build.py — GETISSUER-HISTORY-01 (CEO order and build guide v1, 2026-11-28): one market's five years of company disclosures, cleaned.
Reads (the market's own store, in-country): door/index.json, door/records/<EX>/<code>.json (identity), every year of record under backfill/ (the rows file of the
manifest whose root is the year's root in backfill/facts.json) and the live record door/events/<EX>/<code>.json. Then, per the guide:
  §4  non-disclosures off first (derivative contract expiries, exchange market notices), counted by kind
  §3.2 identity, never name: an item is on a company's record when its source is the company's own feed (exchange or regulator filing under the company's code),
       a wire page the company is linked to, or a wire release whose title carries the company's exchange-and-ticker tag AND agrees with its legal name or an
       alias; an identifier (ISIN/LEI) in the item also links. A name match alone links nothing: such an item comes off ("not linked by identity").
  §4  four classes: company release · statutory filing · insider and holder filing · third party (off the record). Set from the source's own code table
       (EDGAR form, DART report name, EDINET document type, RNS headline) or the source class, never guessed from a title where a code exists.
  §4.1 counted once: same company, dates within one day, same title once normalised (case, punctuation, the company name, edition tags): one disclosure,
       every source kept as a link, the official one first (exchange or regulator feed, then wire, then company site).
  §5  depth per market-year: read from which date, from which source.
Writes (beside, nothing overwritten):
  history/<EX>/<code>.json      per company: years {y: {release, statutory, insider}}, sources (dated source lines), depth, items (date, title, type, class, links)
  history/facts.json            counts: by class and year, removed by cause, duplicates collapsed, wires linked, review list, depth, run
  backfill/<year>/rows-hist-<run>.jsonl + manifest-<n>.json   the new Data Vintage edition per market-year (signed rows and manifest, as BACKFILL-01)
  Local proof: HISTORY_LOCAL_OUT=<dir> writes everything under that dir instead of the store (and does not sign when no key is held).
Usage: python -X utf8 history_build.py <cc>"""
import os, sys, json, re, gzip, hashlib, datetime, collections, unicodedata, urllib.parse
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'backfill'))
CC = sys.argv[1]; NODE = f'{CC}-cm-kg'; LOCAL = os.environ.get('HISTORY_LOCAL_OUT')
T0 = datetime.datetime.now(datetime.timezone.utc); RUN = os.environ.get('CONTAINER_APP_JOB_EXECUTION_NAME') or f'hist-{T0.strftime("%Y%m%dT%H%M%SZ")}'
PARSER = 'history_build.py 1.0.0 (GETISSUER-HISTORY-01, 2026-11-28)'; EPOCH = '2021-01-01'
def log(*a): print(datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S'), *a, flush=True)
# ---------- store ----------
def container():
    from azure.storage.blob import BlobServiceClient
    sa = os.environ.get('STORAGE_ACCOUNT') or f'allooloocmkg{CC}pond'
    if os.environ.get('STORE_KEY'): cred = os.environ['STORE_KEY']
    elif os.environ.get('IDENTITY_ENDPOINT') or os.environ.get('MSI_ENDPOINT'):
        from azure.identity import ManagedIdentityCredential; cred = ManagedIdentityCredential()
    else:   # the console (local proof): the estate's own store helper, key in memory only
        sys.path.insert(0, r'C:\ALLOOLOO\SITE\GETISSUER-PAGES-01'); import az as _az
        s = _az.pond_stores()[CC]; return _az.container(s['account'], s['rg'], os.environ.get('STORAGE_CONTAINER', 'pond'))
    return BlobServiceClient(f'https://{sa}.blob.core.windows.net', credential=cred).get_container_client(os.environ.get('STORAGE_CONTAINER', 'pond'))
C = container()
def gj(name):
    try: return json.loads(C.get_blob_client(name).download_blob().readall())
    except Exception: return None
def put(name, data, ct='application/json'):
    if LOCAL:
        p = os.path.join(LOCAL, name.replace('/', os.sep)); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(data if isinstance(data, bytes) else data.encode('utf-8')); return name
    from azure.storage.blob import ContentSettings
    C.upload_blob(name, data, overwrite=False, content_settings=ContentSettings(content_type=ct)); return name   # beside: never overwrite (a name clash raises)
def put_mutable(name, data):
    if LOCAL: return put(name, data)
    from azure.storage.blob import ContentSettings
    C.upload_blob(name, data, overwrite=True, content_settings=ContentSettings(content_type='application/json')); return name
# ---------- identity ----------
LEGAL = set('inc incorporated corp corporation co company ltd limited plc sa ag se nv n v s a p spa s p a asa ab publ oyj holdings holding group the and of de la le les et ltda bhd tbk kk k k gmbh kgaa ord shs reg'.split())
def nrm(s): s = unicodedata.normalize('NFKC', str(s or '')).lower(); return re.sub(r'\s+', ' ', re.sub(r'[^\w]+', ' ', s)).strip()
def name_words(n): return [w for w in nrm(n).split() if w not in LEGAL and len(w) >= 3]
def idv(r, f): return ((r.get('identity') or {}).get(f) or {}).get('value')
ix = gj('door/index.json') or {}; KEYS = [k for k in ix.get('keys', []) if k.startswith(NODE + '/')]
def rd(k):
    _, ex, code = k.split('/', 2); return k, gj(f'door/records/{ex}/{re.sub(r"[^A-Za-z0-9.\-]", "_", code)}.json')
with ThreadPoolExecutor(24) as p: REC = dict(p.map(rd, KEYS))
CO = {}   # company key -> identity
TICK = collections.defaultdict(set); ISIN = {}; LEI = {}
for k, r in REC.items():
    if not r: continue
    _, ex, code = k.split('/', 2); tk = str(idv(r, 'ticker') or code).upper()
    names = [idv(r, 'name'), idv(r, 'name_native'), idv(r, 'stock_name')] + [a.get('value') for a in r.get('aliases') or []]
    lines = [l.get('cmr') for l in r.get('listings') or [] if l.get('cmr')]
    CO[k] = {'key': k, 'ex': ex, 'code': code, 'ticker': tk, 'isin': (idv(r, 'isin') or '').upper(), 'lei': (idv(r, 'lei') or '').upper(), 'names': [n for n in names if n],
             'words': set(w for n in names if n for w in name_words(n)), 'listed': idv(r, 'listing_date') or idv(r, 'first_listing_date'), 'lines': lines}
    for t in {tk, code.upper(), tk.split('.')[0]}: TICK[t].add(k)
    if CO[k]['isin']: ISIN[CO[k]['isin']] = k
    if CO[k]['lei']: LEI[CO[k]['lei']] = k
LINE2 = {l: k for k, c in CO.items() for l in c['lines']}   # a folded listing line's key -> its company
log(NODE, 'companies', len(CO), 'records read', sum(1 for r in REC.values() if r))
# ---------- sources and classes ----------
WIRES = [('businesswire.com', 'Business Wire'), ('globenewswire.com', 'GlobeNewswire'), ('prnewswire', 'PR Newswire'), ('newswire.ca', 'Canada Newswire (CNW)'),
         ('newsfilecorp.com', 'Newsfile'), ('accessnewswire.com', 'ACCESS Newswire'), ('accesswire.com', 'ACCESS Newswire'), ('thenewswire.com', 'TheNewswire'),
         ('eqs-news.com', 'EQS News'), ('irw-press.com', 'IRW-Press'), ('pressetext.com', 'pressetext'), ('actusnews.com', 'Actusnews'), ('media-outreach.com', 'Media OutReach'),
         ('acnnewswire.com', 'ACN Newswire'), ('medianet.com.au', 'Medianet'), ('prwire.com.au', 'PRWire'), ('cision.com', 'Cision'), ('mfn.se', 'MFN'), ('newswire.iguana2.com', 'Iguana2')]
NEWS = ('tipranks.com', 'listcorp.com', 'yahoo.com', 'ft.com', 'wallstreet-online.de', 'finanznachrichten.de', 'naver.com', 'fnnews.com', 'stocktitan.net', 'marketscreener.com',
        'reuters.com', 'investing.com', 'seekingalpha.com', 'marketwatch.com', 'benzinga.com', 'streetinsider.com')
EXCH_NOTICE_HOSTS = ('apps.tmx.com', 'thecse.com')            # exchange market notices (TSX Venture and CSE bulletins): not the company's disclosure
NONDISC_HOSTS = ('deutsche-boerse.com',)                      # Eurex reference data: derivative contract expiries
REG_HOSTS = ('sec.gov', 'dart.fss.or.kr', 'edinet-fsa.go.jp', 'cvm.gov.br', 'company-information.service.gov.uk', 'emarketstorage.it', '1info.it', 'amf-france.org', 'cnmv.es',
             'afm.nl', 'fsma.be', 'cmvm.pt', 'oekb.at', 'shab.ch', 'bizfile.gov.sg', 'asic.gov.au')
def host(u):
    try: return (urllib.parse.urlsplit(str(u or '')).hostname or '').lower().removeprefix('www.')
    except Exception: return ''
def source_of(e):
    h = host(e.get('url')); w = f"{e.get('wire') or ''} {e.get('source') or ''}"
    if any(h.endswith(x) for x in NONDISC_HOSTS): return 'nondisclosure', 'Eurex reference data', 'derivative contract expiry'
    if any(h.endswith(x) for x in EXCH_NOTICE_HOSTS): return 'nondisclosure', 'exchange bulletin', 'exchange market notice'
    if h == 'investegate.co.uk':
        for tag, fam in (('PRN', 'PR Newswire'), ('PR Newswire', 'PR Newswire'), ('GNW', 'GlobeNewswire'), ('Globe', 'GlobeNewswire'), ('BUS', 'Business Wire'), ('Business Wire', 'Business Wire'), ('EQS', 'EQS News')):
            if tag in w: return 'wire', fam + ' (RNS service)', None
        return 'exchange', 'LSE RNS', None
    for suf, fam in WIRES:
        if suf in h: return 'wire', fam, None
    if any(h.endswith(x) for x in NEWS): return 'news', h, None
    if any(h.endswith(x) for x in REG_HOSTS): return 'regulator', h, None
    if not h: return ('regulator', 'CNMV', None) if 'CNMV' in w else ('other', '(no address)', None)
    return 'exchange_or_company', h, None
# insider and holder: filed about the company by someone else
INSIDER_FORMS = re.compile(r'^(3|4|5|144|3/A|4/A|5/A|144/A|SC 13[DG](/A)?|SCHEDULE 13[DG](/A)?|SC TO-T(/A)?|SC 14D1(/A)?|13F-HR(/A)?|FORM 3|FORM 4|FORM 5)$', re.I)
INSIDER_T = re.compile(r'임원ㆍ주요주주특정증권등소유상황보고서|주식등의대량보유상황보고서|공개매수신고서|大量保有報告書|変更報告書|公開買付届出書|公開買付報告書|'
                       r'form 8\.3|form 8 \(opd\)|holding\(s\) in company|holdings? in company|director/pdmr shareholding|pdmr|director.{0,20}(dealing|shareholding|interest)|'
                       r"change of director'?s interest|appendix 3y|(becoming|ceasing to be) a substantial holder|change in substantial holding|substantial (share)?holder notice|"
                       r'major shareholding|stimmrechtsmitteilung|directors.? dealings|managers.? transactions|eigengesch[aä]fte von f[uü]hrungskr[aä]ften|'
                       r'notification of major holdings|transactions? (by|of) (persons|insiders)|insider (transaction|dealing)|disclosure of interests', re.I)
STAT_T = re.compile(r'annual (financial )?report|half[- ]year(ly)? (financial )?report|interim (financial )?report|quarterly report|financial statements|appendix 4[cde]|'
                    r'notice of (annual |extraordinary )?general meeting|notice of (agm|egm)|annual general meeting|proxy|circular|prospectus|'
                    r'^10-[kq]|^20-f|^40-f|^6-k|^8-k|^def 14a|^s-1|^f-1|sustainability report|'
                    r'사업보고서|반기보고서|분기보고서|주요사항보고서|有価証券報告書|四半期報告書|半期報告書|臨時報告書|'
                    r'jahresfinanzbericht|halbjahresfinanzbericht|rapport financier annuel|rapport financier semestriel|relazione finanziaria|informe financiero', re.I)
REG_RELEASE = re.compile(r'press release|news release|communiqu[eé]|comunicato stampa|pressemitteilung|persbericht|nota de prensa|comunicado|otra informaci[oó]n relevante|'
                         r'informaci[oó]n privilegiada|inside information|ad[- ]hoc|insiderinformation|informa[cç][aã]o privilegiada|tiedote|pressmeddelande|b[oø]rsmelding', re.I)
LAW = re.compile(r'class action|investor alert|shareholder alert|investors? (who|with) (losses|lost)|securities fraud|lead plaintiff|deadline alert|law firm|\bllp\b', re.I)
FIRM = re.compile(r'rosen law|pomerantz|levi & korsinsky|bragar|faruqi|kessler topaz|bronstein|glancy|schall law|robbins geller|portnoy law|halper sadeh|gainey mckenna|'
                  r'kirby mcinerney|block & leviton|edelson|wolf haldenstein|bfa law|bernstein liebhard|hagens berman|johnson fistel', re.I)
TAG = re.compile(r'\((?:NASDAQ|NYSE(?: AMERICAN| ARCA)?|TSX(?:-?V)?|TSXV|CSE|ASX|OTC(?:QB|QX)?|LSE|AIM|CBOE|NEO|SIX|XETRA|FRA|TASE|HKEX|SGX|KRX|TSE|NSE|BSE)\s*:\s*([A-Z0-9][A-Z0-9.\-]{0,9})', re.I)
EDGAR_FORM = re.compile(r'^\s*([0-9A-Z][0-9A-Z\-/ ]{0,15}?)\s+—')
def etype(e, src_fam, cls):
    """the English type: the source's own code where it has one, else 'release' / the statutory kind"""
    t = str(e.get('title') or ''); cat = str(e.get('category') or '')
    if src_fam == 'sec.gov' or 'EDGAR' in str(e.get('source') or ''):
        m = EDGAR_FORM.match(t); return (cat or (m.group(1) if m else 'filing')).strip()
    if e.get('event_type') and e['event_type'] not in ('newswire_release', 'announcement', 'release'): return str(e['event_type']).replace('_', ' ')
    return 'release' if cls == 'release' else ('insider or holder filing' if cls == 'insider' else 'statutory filing')
def classify(e, src_cls, fam):
    t = str(e.get('title') or ''); cat = str(e.get('category') or '').strip()
    if src_cls == 'news': return 'third_party', 'news or aggregator site'
    if FIRM.search(t): return 'third_party', 'law-firm notice'
    if src_cls == 'regulator' and (fam == 'sec.gov' or 'EDGAR' in str(e.get('source') or '')):
        form = cat or ((EDGAR_FORM.match(t) or [None, ''])[1] if EDGAR_FORM.match(t) else '')
        return ('insider', None) if INSIDER_FORMS.match(form.strip()) else ('statutory', None)
    if str(e.get('category') or '').upper().startswith('EX-99'): return 'release', None   # CEO note 2026-11-28: an Exhibit 99 press release is a company release
    if INSIDER_T.search(t): return 'insider', None
    if src_cls == 'regulator' and REG_RELEASE.search(t + ' ' + str(e.get('event_type') or '') + ' ' + str(e.get('category') or '')): return 'release', None   # release text on the regulator's feed
    if src_cls == 'regulator': return 'statutory', None
    if STAT_T.search(t): return 'statutory', None
    return 'release', None
# ---------- linking (identity, never name) ----------
def names_agree(c, t):
    tn = nrm(t); return any(re.search(r'\b' + re.escape(w) + r'\b', tn) for w in c['words']) or any(nrm(n) and nrm(n) in tn for n in c['names'])
def link(e, k0, src_cls, fam):
    """(company key, matched_by) or (None, why). k0 = the company the item was filed under on the record."""
    c = CO.get(k0) or CO.get(LINE2.get(k0, ''))
    if c is None: return None, 'company not on the record'
    t = str(e.get('title') or ''); rb = str(e.get('read_by') or '')
    if src_cls in ('exchange', 'regulator', 'exchange_or_company'): return c['key'], 'filed under the company on its own feed'
    if 'company page (verified' in rb: return c['key'], "the company's wire page (verified by its ticker tag or identifier)"
    tags = {x.upper() for x in TAG.findall(t)}
    if tags and not (tags & {c['ticker'], c['code'].upper(), c['ticker'].split('.')[0]}): return None, "tagged with another company's ticker"
    if tags and names_agree(c, t): return c['key'], 'exchange-and-ticker tag + name'
    blob = (t + ' ' + str(e.get('detail') or '')).upper()
    if c['isin'] and c['isin'] in blob or c['lei'] and c['lei'] in blob: return c['key'], 'identifier in the release'
    if re.search(r'company page|issuer page|newsroom|organization page|/company/|/news/company', rb, re.I) and names_agree(c, t): return c['key'], "the company's wire page"
    if LAW.search(t) and not names_agree(c, t): return None, 'law-firm or investor-alert notice'
    return None, 'not linked by identity (name or search match only)'
# ---------- read every item ----------
def norm_title(t, c):
    s = nrm(t)
    for n in (c or {}).get('names', []):
        nn = nrm(n)
        if nn and len(nn) > 3: s = s.replace(nn, ' ')
    s = re.sub(r'\b(english|deutsch|français|francais|en|de|fr|uk|us|eu|apac|emea|press release|news release|pressemitteilung|communiqué|globenewswire|business wire|pr newswire|eqs news|ad hoc)\b', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()[:160]
items = []; removed = collections.Counter(); unlinked = collections.Counter(); review = collections.Counter(); depth = {}
fx = gj('backfill/facts.json') or {}
names = [b.name for b in C.list_blobs(name_starts_with='backfill/')]
def year_file(y, root):
    for mn in [n for n in names if n.startswith(f'backfill/{y}/manifest') and n.endswith('.json')]:
        m = gj(mn)
        if m and m.get('hash_tree_root') == root and str(m.get('rows_file') or '').startswith(f'backfill/{y}/rows-') and 'rows-hist-' not in str(m.get('rows_file')): return m
    return None
def stream(name):
    buf = b''
    for ch in C.get_blob_client(name).download_blob(max_concurrency=4).chunks():
        buf += ch; *ls, buf = buf.split(b'\n')
        for l in ls:
            if l.strip(): yield json.loads(l)
    if buf.strip(): yield json.loads(buf)
def key_of_row(r):
    """the company a backfill row was read under: its exchange and ticker on this node, else its ISIN / LEI"""
    tk = str(r.get('ticker') or '').upper()
    for k in TICK.get(tk, ()):
        return k
    if (r.get('isin') or '').upper() in ISIN: return ISIN[r['isin'].upper()]
    if (r.get('lei') or '').upper() in LEI: return LEI[r['lei'].upper()]
    return None
refused_seen = []
def take(e, k0, era):
    d = str(e.get('date') or '')[:10]
    if not d or d < EPOCH: removed['before the epoch'] += 1; return
    src_cls, fam, nd = source_of(e)
    if src_cls == 'wire' and fam.replace(' (RNS service)', '') in ('GlobeNewswire', 'Business Wire', 'Newsfile', 'Actusnews'):
        c0 = CO.get(k0) or CO.get(LINE2.get(k0 or '', ''))
        if c0 and d >= EPOCH: refused_seen.append((c0['key'], norm_title(e.get('title'), c0), d))
    if src_cls == 'nondisclosure': removed[nd] += 1; return
    k, why = link(e, k0, src_cls, fam)
    if k is None:
        if why in ("tagged with another company's ticker", 'law-firm or investor-alert notice'): removed['third party: ' + why] += 1
        elif why == 'company not on the record': removed['company not on the record'] += 1
        else: unlinked[fam] += 1; removed['third party: ' + why] += 1
        return
    cls, tp = classify(e, src_cls, fam)
    if cls == 'third_party': removed['third party: ' + tp] += 1; return
    off = 0 if src_cls in ('exchange', 'regulator') else (1 if src_cls == 'wire' else 2)
    items.append({'k': k, 'd': d, 't': e.get('title'), 'u': e.get('url'), 'c': cls, 'ty': etype(e, fam, cls), 'f': fam, 'sc': {'exchange_or_company': 'exchange' if off == 0 else 'company'}.get(src_cls, src_cls),
                  'o': off, 'm': why, 'e': era, 'lang': e.get('language')})
for y, yv in sorted((fx.get('years') or {}).items()):
    m = year_file(y, yv.get('root'))
    if not m: depth[y] = {'state': 'no rows file matches the year root'}; continue
    n0 = len(items)
    for r in stream(m['rows_file']):
        take(r, key_of_row(r), 'backfill')
    depth[y] = {'read_from': max(m['window'][0], EPOCH), 'until': m['window'][1], 'sources': m.get('sources'), 'archive': m.get('archive'), 'items_kept': len(items) - n0}
    log(f'{CC} backfill {y}: kept {len(items) - n0}')
evs = [b.name for b in C.list_blobs(name_starts_with='door/events/') if b.name.endswith('.json')]
def rde(name):
    try: return name, json.loads(C.get_blob_client(name).download_blob().readall())
    except Exception: return name, []
with ThreadPoolExecutor(24) as p:
    for name, ev in p.map(rde, evs):
        _, _, ex, code = name.split('/', 3); k0 = f'{NODE}/{ex}/{code[:-5]}'
        for e in ev if isinstance(ev, list) else []: take(e, k0, 'live')
# CEO note 2026-11-28: where a wire refuses machines, the release is read from the official filing — EDGAR Exhibit 99 press releases (edgar_ex99.py landings)
ex99 = [b.name for b in C.list_blobs(name_starts_with='ex99/') if b.name.endswith('.jsonl')]; n99 = 0
for name in ex99:
    for f in stream(name):
        k0 = key_of_row({'ticker': f.get('ticker'), 'exchange': f.get('exchange')}) or (f"{NODE}/{f.get('exchange')}/{f.get('ticker')}" if f.get('exchange') else None)
        for d in f.get('docs') or []:
            if not d.get('release'): continue
            n99 += 1
            take({'date': f['date'], 'title': d.get('headline') or d.get('desc') or f"{f['form']} — press release", 'url': d['url'], 'category': d['type'], 'source': 'SEC EDGAR (Exhibit 99)',
                  'wire': 'EDGAR', 'event_type': f"press release (Exhibit 99 to {f['form']})", 'detail': f['filing_url'], 'read_by': 'EDGAR filing index + Exhibit 99 (edgar_ex99.py)'}, k0, 'ex99')
log(CC, 'Exhibit 99 releases read', n99, 'from', len(ex99), 'landings')
# the wire-page reader's landings (wire_pages.py, one paced reader per wire): wirepages/<wire>/<EX>/<code>.jsonl, each page verified to the company by its
# exchange-and-ticker tag or an identifier in its own releases; every release on a verified page is the company's (matched_by: "the company's wire page")
wp = [b.name for b in C.list_blobs(name_starts_with='wirepages/') if b.name.endswith('.jsonl')]
for name in wp:
    _, wire, ex, code = name.split('/', 3); k0 = f'{NODE}/{ex}/{code[:-6]}'
    for e in stream(name):
        e = dict(e, read_by=f"{wire} company page (verified: {e.get('verified_by', 'ticker tag')})"); take(e, k0, 'wirepage')
log(CC, 'items kept before counting once', len(items), '| wire-page landings read', len(wp), '| removed', dict(removed))
# ---------- counted once ----------
by = collections.defaultdict(list)
for it in items: by[(it['k'], norm_title(it['t'], CO.get(it['k'])))].append(it)
DISC = []; dup = 0
for (k, nt), its in by.items():
    its.sort(key=lambda x: (x['d'], x['o'])); cur = None
    for it in its:
        if cur and nt and (datetime.date.fromisoformat(it['d']) - datetime.date.fromisoformat(cur['d'])).days <= 1:
            if not any(l['u'] == it['u'] for l in cur['links']): cur['links'].append({'u': it['u'], 'f': it['f'], 'sc': it['sc']}); dup += 1
            if it['o'] < cur['o']: cur.update({'t': it['t'], 'o': it['o'], 'f': it['f'], 'sc': it['sc'], 'c': it['c'] if it['c'] != 'release' else cur['c'], 'ty': it['ty']})
            if it['t'] and it['t'] not in cur['titles']: cur['titles'].append(it['t'])
            continue
        cur = dict(it, links=[{'u': it['u'], 'f': it['f'], 'sc': it['sc']}], titles=[it['t']] if it['t'] else []); DISC.append(cur)
REFUSED = ('GlobeNewswire', 'Business Wire', 'Newsfile', 'Actusnews')
cand = [x for x in refused_seen]
cover = collections.defaultdict(set)
for d in DISC:
    if d['sc'] in ('exchange', 'regulator') or any(l['sc'] in ('exchange', 'regulator') for l in d['links']):
        cover[(d['k'], norm_title(d['t'], CO.get(d['k'])))].add(d['d'])
rec = 0
for k, nt, dd in cand:
    ds = cover.get((k, nt)) or set()
    if any(abs((datetime.date.fromisoformat(x) - datetime.date.fromisoformat(dd)).days) <= 1 for x in ds): rec += 1
REFUSED_RECOVERY = {'refused_wires': list(REFUSED), 'candidate_items': len(cand), 'recovered_by_official_route': rec, 'share': round(rec / len(cand), 4) if cand else None,
                    'note': 'candidate items = releases on a refusing wire that the record held for a company (by search or tag); recovered = the same release found on the exchange or regulator feed (Exhibit 99 included), same company, within one day, same title once normalised'}
for d in DISC: d['links'].sort(key=lambda l: {'exchange': 0, 'regulator': 0, 'wire': 1}.get(l['sc'], 2))
log(CC, 'disclosures', len(DISC), '| duplicates collapsed', dup)
# ---------- per company ----------
per = collections.defaultdict(list)
for d in DISC: per[d['k']].append(d)
CLS = {'release': 'company_releases', 'statutory': 'statutory_filings', 'insider': 'insider_and_holder_filings'}
facts = {'node': NODE, 'run': RUN, 'parser': PARSER, 'built_utc': T0.isoformat(), 'companies': len(CO), 'companies_with_disclosures': len(per), 'disclosures': len(DISC),
         'by_class': dict(collections.Counter(CLS[d['c']] for d in DISC)), 'by_year': {}, 'removed': dict(removed), 'duplicates_collapsed': dup, 'depth': depth,
         'live_record_began': fx.get('live_record_began'), 'history_from': fx.get('history_from'), 'wires_linked': {}, 'multi_wire': {'companies': 0, 'switches': 0}, 'review_list': dict(unlinked)}
for d in DISC: facts['by_year'].setdefault(d['d'][:4], collections.Counter())[CLS[d['c']]] += 1
facts['by_year'] = {y: dict(v) for y, v in sorted(facts['by_year'].items(), reverse=True)}
wl = collections.Counter(); mw = 0; sw = 0
def company_doc(k, ds):
    global mw, sw
    c = CO[k]; ds.sort(key=lambda x: (x['d'], x['t'] or ''), reverse=True); years = {}
    for d in ds: years.setdefault(d['d'][:4], collections.Counter())[CLS[d['c']]] += 1
    src = {}
    for d in ds:
        for l in d['links']:
            s = src.setdefault((l['sc'], l['f']), {'class': l['sc'], 'source': l['f'], 'first': d['d'], 'last': d['d'], 'matched_by': set(), 'n': 0})
            s['first'] = min(s['first'], d['d']); s['last'] = max(s['last'], d['d']); s['n'] += 1; s['matched_by'].add(d['m'])
    wires = sorted({s['source'].replace(' (RNS service)', '') for s in src.values() if s['class'] == 'wire'})
    for w in wires: wl[w] += 1
    if len(wires) > 1:
        mw += 1; seq = [d['f'].replace(' (RNS service)', '') for d in sorted(ds, key=lambda x: x['d']) if d['sc'] == 'wire']
        sw += sum(1 for a, b in zip(seq, seq[1:]) if a != b)
    return {'cmr': k, 'node': NODE, 'built_utc': T0.isoformat(), 'run': RUN, 'epoch': EPOCH, 'listed': c.get('listed'),
            'years': {y: {'company_releases': v.get('company_releases', 0), 'statutory_filings': v.get('statutory_filings', 0), 'insider_and_holder_filings': v.get('insider_and_holder_filings', 0)} for y, v in sorted(years.items(), reverse=True)},
            'sources': [dict(s, matched_by=sorted(s['matched_by'])) for s in sorted(src.values(), key=lambda s: (s['class'] != 'exchange', s['class'] != 'regulator', -s['n']))],
            'items': [{'date': d['d'], 'title': d['t'], 'titles': d['titles'] if len(d['titles']) > 1 else None, 'type': d['ty'], 'class': d['c'], 'links': d['links'], 'matched_by': d['m']} for d in ds]}
docs = {k: company_doc(k, ds) for k, ds in per.items()}
facts['wires_linked'] = dict(wl); facts['multi_wire'] = {'companies': mw, 'switches': sw}
def wdoc(kv):
    k, doc = kv; _, ex, code = k.split('/', 2)
    put_mutable(f'history/{ex}/{re.sub(r"[^A-Za-z0-9.\-]", "_", code)}.json', json.dumps(doc, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
with ThreadPoolExecutor(24) as p: list(p.map(wdoc, docs.items()))
log(CC, 'company history files', len(docs))
# ---------- Data Vintage: the new edition per market-year, beside the sealed ones ----------
try:
    import backfill as BF; signer_ok = bool(os.environ.get('CMR_SIGNING_JWK')) or os.path.exists(r'C:\ALLOOLOO\AGENT KEYS\cmr-signing-jwk.txt')
except Exception: BF = None; signer_ok = False
editions = {}
for y in sorted({d['d'][:4] for d in DISC}, reverse=True):
    rows = []
    for d in sorted((d for d in DISC if d['d'][:4] == y), key=lambda d: (d['d'], d['k'], d['links'][0]['u'] or '')):
        r = {'cmr': d['k'], 'node': NODE, 'date': d['d'], 'title': d['t'], 'titles': d['titles'] if len(d['titles']) > 1 else None, 'class': d['c'], 'type': d['ty'], 'sources': d['links'],
             'matched_by': d['m'], 'era': 'history', 'history_run_id': RUN, 'parser_version': PARSER}
        rows.append(BF.sign(r) if (BF and signer_ok and not LOCAL) else r)
    hashes = [hashlib.sha256((BF.canon(r) if BF else json.dumps(r, sort_keys=True).encode())).hexdigest() for r in rows]
    root = BF.merkle(hashes) if BF else hashlib.sha256(''.join(sorted(hashes)).encode()).hexdigest()
    rf = put(f'backfill/{y}/rows-hist-{RUN}.jsonl', ('\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in rows) + '\n').encode('utf-8'), 'application/x-ndjson')
    cnt = collections.Counter(CLS[r['class']] for r in rows)
    man = {'dataset': 'Allooloo Datasets — Data Vintage (company disclosures, cleaned)', 'edition': 'history', 'market': CC, 'node': NODE, 'year': int(y), 'rows': len(rows),
           'by_class': dict(cnt), 'issuers': len({r['cmr'] for r in rows}), 'hash_tree_root': root, 'hash_tree': 'sha256 binary tree over the sorted sha256 of each signed row (canonical JSON)',
           'depth': depth.get(y) or {'read_from': f'{y}-01-01' if y > (fx.get('live_record_began') or '9')[:4] else None, 'source': 'the live record'}, 'sources': sorted({l['f'] for r in rows for l in r['sources']}),
           'removed': {'note': 'counted for the market across all years in history/facts.json'}, 'parser_version': PARSER, 'run': RUN, 'written_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
           'rows_file': rf, 'beside': 'earlier editions of this market-year are untouched (manifest.json, manifest-<n>.json)'}
    man = BF.sign(man) if (BF and signer_ok and not LOCAL) else man
    n = 1; mn = f'backfill/{y}/manifest-hist.json'
    existing = set(names)
    while mn in existing: n += 1; mn = f'backfill/{y}/manifest-hist-{n}.json'
    put(mn, json.dumps(man, ensure_ascii=False, indent=1).encode('utf-8')); editions[y] = {'manifest': mn, 'rows': len(rows), 'root': root, 'by_class': dict(cnt)}
    log(f'{CC} Data Vintage {y}: {len(rows)} rows · root {root[:16]} · {mn}')
facts['editions'] = editions; facts['refused_wire_recovery'] = REFUSED_RECOVERY; facts['exhibit99_releases_read'] = n99
put_mutable('history/facts.json', json.dumps(facts, ensure_ascii=False, indent=1, default=lambda o: dict(o) if isinstance(o, collections.Counter) else str(o)).encode('utf-8'))
log(CC, 'done', json.dumps({k: facts[k] for k in ('companies', 'disclosures', 'by_class', 'duplicates_collapsed', 'multi_wire')}, ensure_ascii=False))
