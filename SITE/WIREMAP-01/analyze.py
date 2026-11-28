r"""analyze.py — ORDER ALLOOLOO-WIREMAP-01 (read only, local): from data\<cc>.jsonl.gz (extract.py), per market:
  1 disclosures by source class (wire / exchange feed / regulator feed / company site / news & other) and by year
  2 the top sources covering 90% of the market's disclosures
  3 issuers that used more than one wire over the years, and their switches (consecutive wire releases on different wires; a day carrying two wires is not a switch)
  4 the same release on two or more sources (same issuer, same title, same date)
  5 items on a company's record the company did not issue (third party), by rule: law-firm / investor-alert notices; news and aggregator sites; wire or company
    items whose title does not name the company. 10 examples overall.
  6 wire market or exchange-feed market, from the counts
Writes wiremap.json; prints a line per market. Nothing is written anywhere else."""
import os, json, gzip, re, glob, collections
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, 'data')
# source families: host suffix -> (family, class). Classes: wire, exchange, regulator, company, news
FAM = [
 ('businesswire.com', 'Business Wire', 'wire'), ('globenewswire.com', 'GlobeNewswire', 'wire'), ('prnewswire.co.uk', 'PR Newswire', 'wire'), ('prnewswire.com', 'PR Newswire', 'wire'),
 ('newswire.ca', 'Canada Newswire (CNW)', 'wire'), ('newsfilecorp.com', 'Newsfile', 'wire'), ('accessnewswire.com', 'ACCESS Newswire', 'wire'), ('accesswire.com', 'ACCESS Newswire', 'wire'),
 ('thenewswire.com', 'TheNewswire', 'wire'), ('eqs-news.com', 'EQS News', 'wire'), ('irw-press.com', 'IRW-Press', 'wire'), ('pressetext.com', 'pressetext', 'wire'),
 ('actusnews.com', 'Actusnews', 'wire'), ('media-outreach.com', 'Media OutReach', 'wire'), ('acnnewswire.com', 'ACN Newswire', 'wire'), ('medianet.com.au', 'Medianet', 'wire'),
 ('prwire.com.au', 'PRWire', 'wire'), ('newswire.iguana2.com', 'Iguana2 newswire', 'wire'),
 ('asx.com.au', 'ASX announcements', 'exchange'), ('nsx.com.au', 'NSX announcements', 'exchange'), ('hkexnews.hk', 'HKEXnews', 'exchange'), ('nseindia.com', 'NSE announcements', 'exchange'),
 ('nseindia.in', 'NSE announcements', 'exchange'), ('mops.twse.com.tw', 'TWSE MOPS', 'exchange'), ('view.news.eu.nasdaq.com', 'Nasdaq Nordic company news', 'exchange'),
 ('newsweb.oslobors.no', 'Oslo Bors NewsWeb', 'exchange'), ('gpw.pl', 'GPW ESPI/EBI', 'exchange'), ('bmv.com.mx', 'BMV EMISNET', 'exchange'), ('biva.mx', 'BIVA', 'exchange'),
 ('links.sgx.com', 'SGXNet', 'exchange'), ('athens.euronext.com', 'Euronext Athens', 'exchange'), ('direct.euronext.com', 'Euronext Dublin RIS', 'exchange'), ('live.euronext.com', 'Euronext', 'exchange'),
 ('b3.com.br', 'B3 Plantao de Noticias', 'exchange'), ('dfm.ae', 'DFM disclosures', 'exchange'), ('apps.tmx.com', 'TSX Venture bulletin', 'exchange'), ('thecse.com', 'CSE bulletin', 'exchange'),
 ('aquis.eu', 'Aquis announcements', 'exchange'), ('content.bsx.com', 'BSX', 'exchange'), ('csx.ky', 'CSX', 'exchange'), ('pse.cz', 'Prague Stock Exchange', 'exchange'),
 ('tisegroup.com', 'TISE market news', 'exchange'), ('jpx.co.jp', 'JPX', 'exchange'), ('deutsche-boerse.com', 'Eurex reference data (derivative expiries)', 'reference'), ('luxse.com', 'LuxSE OAM', 'exchange'),
 ('dart.fss.or.kr', 'DART (FSS)', 'regulator'), ('sec.gov', 'SEC EDGAR', 'regulator'), ('edinet-fsa.go.jp', 'EDINET (FSA)', 'regulator'), ('cvm.gov.br', 'CVM RAD/ENET', 'regulator'),
 ('company-information.service.gov.uk', 'Companies House', 'regulator'), ('emarketstorage.it', 'eMarket STORAGE (Consob OAM)', 'regulator'), ('1info.it', '1INFO (Consob OAM)', 'regulator'),
 ('amf-france.org', 'AMF BDIF', 'regulator'), ('cnmv.es', 'CNMV', 'regulator'), ('afm.nl', 'AFM register', 'regulator'), ('fsma.be', 'FSMA STORI', 'regulator'), ('cmvm.pt', 'CMVM SDI', 'regulator'),
 ('oekb.at', 'OeKB OAM', 'regulator'), ('shab.ch', 'SHAB commercial register', 'regulator'), ('bizfile.gov.sg', 'ACRA register', 'regulator'), ('asic.gov.au', 'ASIC register', 'regulator'),
 ('tipranks.com', 'TipRanks', 'news'), ('listcorp.com', 'Listcorp', 'news'), ('finance.yahoo.com', 'Yahoo Finance', 'news'), ('markets.ft.com', 'FT Markets', 'news'), ('wallstreet-online.de', 'wallstreet-online', 'news'),
 ('finanznachrichten.de', 'finanznachrichten', 'news'), ('naver.com', 'Naver News', 'news'), ('fnnews.com', 'Financial News (kr)', 'news'), ('stocktitan.net', 'Stock Titan', 'news'),
 ('marketscreener.com', 'MarketScreener', 'news'), ('reuters.com', 'Reuters', 'news'), ('investing.com', 'Investing.com', 'news'), ('seekingalpha.com', 'Seeking Alpha', 'news'), ('marketwatch.com', 'MarketWatch', 'news'),
 ('benzinga.com', 'Benzinga', 'news'), ('nasdaq.com', 'Nasdaq.com', 'news'), ('streetinsider.com', 'StreetInsider', 'news'),
]
def family(r):
    h = r['h'] or ''
    if h == 'investegate.co.uk':   # an aggregator of the UK's regulatory news services: the item's own service label says which
        w = str(r.get('w') or '') + ' ' + str(r.get('s') or '')
        if 'PRN' in w or 'PR Newswire' in w: return 'PR Newswire (RNS service)', 'wire'
        if 'GNW' in w or 'Globe' in w: return 'GlobeNewswire (RNS service)', 'wire'
        if 'BUS' in w or 'Business Wire' in w: return 'Business Wire (RNS service)', 'wire'
        if 'EQS' in w: return 'EQS (RNS service)', 'wire'
        return 'LSE RNS', 'exchange'
    if not h: return '(no source address)', 'regulator' if 'CNMV' in str(r.get('s')) else 'other'
    for suf, fam, cls in FAM:
        if h == suf or h.endswith('.' + suf): return fam, cls
    return h, None   # decided below: company site (one issuer's own host) or news / other
LAW = re.compile(r'class action|law firm|\bllp\b|reminds investors with losses|encourages .{0,40}investors|investors? with losses|deadline alert|edelson|investor alert|shareholder alert|investors? (who|with) (losses|lost)|securities fraud|investigation (of|into|on behalf)|lead plaintiff|'
                 r'rosen law|pomerantz|levi & korsinsky|bragar|faruqi|kessler topaz|bronstein|glancy|schall law|robbins geller|portnoy|halper sadeh|gainey mckenna|kirby mcinerney|block & leviton', re.I)
LEGAL = set('inc incorporated corp corporation co company ltd limited plc sa ag se nv n v s a p spa s p a asa ab publ oyj holdings holding group the and of de la le les et ltda bhd tbk kk k k gmbh kgaa ord shs'.split())
FIRM = re.compile(r'rosen law|pomerantz|levi & korsinsky|bragar|faruqi|kessler topaz|bronstein|glancy|schall law|robbins geller|portnoy law|halper sadeh|gainey mckenna|kirby mcinerney|block & leviton|edelson|wolf haldenstein|bfa law|bernstein liebhard|hagens berman|johnson fistel|frank r\. cruz|howard g\. smith|levi and korsinsky', re.I)
TAG = re.compile(r'\((?:NASDAQ|NYSE(?: AMERICAN| ARCA)?|TSX(?:-?V)?|CSE|ASX|OTC(?:QB|QX)?|LSE|AIM|CBOE|NEO|SIX|XETRA|FRA|TASE|HKEX|SGX)\s*:\s*([A-Z0-9][A-Z0-9.\-]{0,9})', re.I)
def named(n, tk, t, tn):
    """the title names the company: any name word of 3+ letters (legal forms aside), or its first two words as a phrase, or its ticker as a word"""
    ws = str(n or '').split(); toks = [w for w in ws if w not in LEGAL and len(w) >= 3]
    if any(re.search(r'\b' + re.escape(w) + r'\b', tn) for w in toks): return True
    if len(ws) >= 2 and re.search(r'\b' + re.escape(' '.join(ws[:2])) + r'\b', tn): return True
    return bool(tk) and bool(re.search(r'\b' + re.escape(tk.lower().split('.')[0]) + r'\b', tn))
def tnorm(t): return re.sub(r'\s+', ' ', re.sub(r'[^0-9a-z가-힣ぁ-んァ-ン一-龥]+', ' ', str(t or '').lower())).strip()[:120]
def wire_brand(fam): return fam.replace(' (RNS service)', '')
out = {'order': 'ALLOOLOO-WIREMAP-01', 'read_only': True, 'markets': {}}; examples = []
for f in sorted(glob.glob(os.path.join(D, '*.jsonl.gz'))):
    cc = os.path.basename(f).split('.')[0]; meta = json.load(open(os.path.join(D, f'{cc}.meta.json')))
    rows_iter = lambda: (json.loads(l) for l in gzip.open(f, 'rt', encoding='utf-8'))   # streamed twice (the United States carries 7.9M lines)
    # company-site test for unknown hosts: a host whose items all sit on one issuer's record
    unk = collections.defaultdict(set); allf = set()
    for r in rows_iter():
        fam, cls = family(r)
        allf.add(fam)
        if cls is None: unk[fam].add(r['k'].split('/')[-1])
    ref = collections.Counter(); byc = collections.Counter(); byy = collections.defaultdict(collections.Counter); byf = collections.Counter(); fcls = {}
    wires = collections.defaultdict(list); same = collections.defaultdict(set); tp = collections.Counter(); tp_ex = []
    for r in rows_iter():
        fam, cls = family(r)
        if cls is None: cls = 'company' if len(unk[fam]) == 1 else 'news'
        if cls == 'reference': ref[fam] += 1; continue   # not a disclosure: a derivative contract's expiry date from the exchange's reference data
        fcls[fam] = cls; byc[cls] += 1; byy[r['y'] or '?'][cls] += 1; byf[fam] += 1
        iss = r['k'].split('/')[-1].upper()
        tn = tnorm(r['t'])
        # third party
        why = None; t0 = str(r['t'] or ''); tk = iss.split('.')[0]
        tags = {x.upper().split('.')[0] for x in TAG.findall(t0)}
        if cls in ('wire', 'news', 'company') and (FIRM.search(t0) or (LAW.search(t0) and not named(r['n'], tk, t0, tn))): why = 'law firm / investor-alert notice'   # a named firm always; alert wording only when the title does not name the company
        elif cls == 'news': why = 'news or aggregator site'
        elif cls in ('wire', 'company') and tags and tk not in tags and not named(r['n'], tk, t0, tn): why = "tagged with another company's ticker"
        elif cls in ('wire', 'company') and 'RNS service' not in fam and r['n'] and not named(r['n'], tk, t0, tn) and 'ad-hoc' not in tn and 'ad hoc' not in tn: why = 'possible: title names neither the company nor its ticker'
        if cls == 'wire' and not why: wires[iss].append((r['d'], wire_brand(fam)))   # the company's own releases only (third-party items aside)
        if len(allf) > 1 and tn and r['d'] and not why: same[(iss, r['d'], tn)].add(fam)
        if why:
            tp[why] += 1
            if not why.startswith('possible') and len(tp_ex) < 40: tp_ex.append({'market': cc, 'issuer': r['k'], 'company': r['n'], 'date': r['d'], 'source': fam, 'title': r['t'], 'url': r['u'], 'why': why})
    tot = sum(byc.values()); acc = 0; top = []
    for fam, n in byf.most_common():
        top.append({'source': fam, 'class': fcls[fam], 'disclosures': n, 'share': round(n / tot, 4)}); acc += n
        if acc / tot >= 0.9: break
    multi = {i: v for i, v in wires.items() if len({w for _, w in v}) > 1}; switches = 0
    for i, v in wires.items():
        days = collections.defaultdict(set)
        for d, w in v: days[d].add(w)
        seq = [next(iter(ws)) for d, ws in sorted(days.items()) if len(ws) == 1]
        switches += sum(1 for a, b in zip(seq, seq[1:]) if a != b)
    dup = [k for k, fams in same.items() if len(fams) > 1]
    wire_share = byc['wire'] / tot if tot else 0; official = (byc['exchange'] + byc['regulator']) / tot if tot else 0
    kind = 'wire market' if wire_share >= 0.5 else ('exchange-feed market' if byc['exchange'] >= byc['regulator'] else 'exchange-feed market (regulator feed leads)')
    out['markets'][cc] = {'disclosures': tot, 'years_on_record': sorted(y for y in byy if y != '?'), 'backfill_years': sorted(meta.get('backfill_years') or {}),
        'by_class': dict(byc), 'by_class_share': {k: round(v / tot, 4) for k, v in byc.items()}, 'by_year': {y: dict(c) for y, c in sorted(byy.items())},
        'top_90': top, 'wire_issuers': len(wires), 'issuers_more_than_one_wire': len(multi), 'wire_switches': switches,
        'same_release_on_2plus_sources': len(dup), 'duplicate_source_pairs': collections.Counter(' + '.join(sorted(same[k])) for k in dup).most_common(5), 'third_party': dict(tp), 'third_party_certain': sum(v for k, v in tp.items() if not k.startswith('possible')), 'third_party_possible': sum(v for k, v in tp.items() if k.startswith('possible')), 'not_disclosures': dict(ref), 'kind': kind, 'wire_share': round(wire_share, 4), 'official_share': round(official, 4)}
    examples += tp_ex
    m = out['markets'][cc]
    print(f"{cc:3} {tot:9} wire {wire_share:6.1%} exch {byc['exchange'] / tot:6.1%} reg {byc['regulator'] / tot:6.1%} co {byc['company']:5} news {byc['news']:5} | top90 {len(top):2} | multiwire {m['issuers_more_than_one_wire']:5} sw {switches:6} | dup {len(dup):6} | 3p {m['third_party_certain']:6}+{m['third_party_possible']:6}? | {kind}", flush=True)
# ten examples, spread over reasons and markets
pick = []; seen = set()
for why in ('law firm / investor-alert notice', "tagged with another company's ticker", 'news or aggregator site'):
    for e in examples:
        if e['why'] == why and e['market'] not in seen and len([p for p in pick if p['why'] == why]) < 4: pick.append(e); seen.add(e['market']); seen.add(e['issuer'])
for e in examples:
    if len(pick) >= 10: break
    if e not in pick and e['issuer'] not in seen: pick.append(e); seen.add(e['issuer'])
out['third_party_examples'] = pick[:10]
out['totals'] = {'disclosures': sum(m['disclosures'] for m in out['markets'].values()), 'markets': len(out['markets'])}
json.dump(out, open(os.path.join(H, 'wiremap.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('markets', len(out['markets']), 'disclosures', out['totals']['disclosures'])
