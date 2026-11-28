r"""Node-generic loader for the doors (replaces CM-KG\RAILS\ca-door\load.py from ORDER-010). Reads the CONFIRMED outputs of every live node:
   CM-KG\ISSUERS\<cc>-issuers.xlsx            -> one CMR v0 per row
   CM-KG\DISCLOSURE\events\<cc>-events.jsonl  -> events per issuer, newest first
and writes the door's data files under CM-KG\DOOR\data\ (Workers Static Assets; D1 and KV are refused by the account token):
   records/<node>/<EXCHANGE>/<TICKER>.json   events/<node>/<EXCHANGE>/<TICKER>.json   index.json (all nodes)   facts.json   nodes.json
Idempotent on (node, exchange, ticker): every file is rewritten from the workbook. Re-run after every weekly sweep, then `wrangler deploy` in CM-KG\DOOR.
Usage: python load_nodes.py [ca uk ...]   (default: every node with a workbook present). AS_OF_<CC> and CMR_VERSION_<CC> env vars per node."""
import openpyxl, json, os, re, datetime, sys, shutil
ROOT = r'C:\ALLOOLOO'; OUT = os.path.join(ROOT, r'CM-KG\DOOR\data')
NODES_TYPED_BEFORE_ENUM01 = [('ca', 'Canada'), ('uk', 'United Kingdom'), ('au', 'Australia'), ('sg', 'Singapore'), ('ch', 'Switzerland'), ('de', 'Germany'), ('fr', 'France'), ('nl', 'Netherlands'), ('hk', 'Hong Kong'), ('jp', 'Japan'), ('kr', 'South Korea'), ('us', 'United States')]
# ENUM-01 (DAY ORDER 6, 2026-10-25): the nodes (and their country and public door) are the roster of record; the typed twelve above stay as the record only
import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import roster
NODES = [(roster.cc_of(n), n['country']) for n in roster.load(live_only=False)]; DOORS = {roster.cc_of(n): n['door'].rstrip('/') for n in roster.load(live_only=False)}
def slug_ticker(t): return re.sub(r'[^A-Za-z0-9.\-]', '_', str(t))
def gaps_of(text):
    out = {}
    for part in (text or '').split('; '):
        if ':' in part:
            f, why = part.split(':', 1); out[f.strip()] = why.strip()
    return out
def nkey(s): return re.sub(r'[^a-z0-9]+', ' ', str(s).lower().replace('&', ' and ')).strip()
# ---- per-node column maps: cmr field -> (value col, source col, read-by col, state col, gaps label)
CA = {'tabs': {'TSX': 'TSX', 'TSXV': 'TSXV', 'CSE': 'CSE', 'Cboe Canada': 'CBOE-CANADA'}, 'ticker': 'Ticker', 'name': 'Legal name', 'default_as_of': '2026-09-10',
      'fields': {'name': ('Legal name', 'Roster source', 'Roster read by', None, None), 'ticker': ('Ticker', 'Roster source', 'Roster read by', None, None), 'exchange': ('Exchange', 'Roster source', 'Roster read by', None, None),
                 'security_type': ('Security type', 'Sector source', 'Sector read by', None, None), 'isin': ('ISIN', 'ISIN source', 'ISIN read by', 'ISIN state', 'ISIN'), 'lei': ('LEI', 'LEI source', 'LEI read by', 'LEI state', 'LEI'),
                 'sector': ('Sector', 'Sector source', 'Sector read by', None, 'Sector'), 'jurisdiction': ('Incorporation jurisdiction', 'Jurisdiction source', 'Jurisdiction read by', 'Incorporation jurisdiction state', 'Incorporation jurisdiction'),
                 'transfer_agent': ('Transfer agent', 'Transfer agent source', 'Transfer agent read by', 'Transfer agent state', 'Transfer agent'), 'auditor': ('Auditor', 'Auditor source', 'Auditor read by', 'Auditor state', 'Auditor'),
                 'newswire': ('Newswire of habit', 'Newswire releases seen', 'Newswire read by', 'Newswire of habit state', 'Newswire of habit'), 'hq_city': ('HQ city', 'HQ source', 'HQ read by', None, 'HQ city'), 'hq_region': ('HQ province/state', 'HQ source', 'HQ read by', None, 'HQ province/state'),
                 'tier': ('Listing tier', 'Roster source', 'Roster read by', None, 'Listing tier'), 'sedar_profile': ('SEDAR+ profile link', 'SEDAR+ source', 'SEDAR+ read by', None, 'SEDAR+ profile link'), 'sedi_link': ('SEDI link (unverified — HTTP 403 on fetch)', None, 'SEDI read by', None, 'SEDI link')},
      'second': {'isin': 'ISIN', 'lei': 'LEI', 'transfer_agent': 'Transfer agent', 'auditor': 'Auditor', 'newswire': 'Newswire of habit', 'jurisdiction': 'Incorporation jurisdiction'}, 'prefixes': ['TSX', 'TSXV', 'CSE', 'CBOE-CANADA']}
UK = {'tabs': {'LSE Main Market': 'LSE', 'AIM': 'AIM', 'Aquis Stock Exchange': 'AQSE'}, 'ticker': 'Ticker (TIDM)', 'name': 'Legal name', 'default_as_of': '2026-09-11',
      'fields': {'name': ('Legal name', 'Roster source', 'Roster read by', None, None), 'ticker': ('Ticker (TIDM)', 'Roster source', 'Roster read by', None, None), 'exchange': ('Exchange', 'Roster source', 'Roster read by', None, None),
                 'market_segment': ('Market segment', 'Roster source', 'Roster read by', None, None), 'security_type': ('Security type', 'Roster source', 'Roster read by', None, None),
                 'isin': ('ISIN', 'ISIN source', 'ISIN read by', 'ISIN State', 'ISIN'), 'sedol': ('SEDOL', 'SEDOL source', 'SEDOL read by', 'SEDOL State', 'SEDOL'), 'lei': ('LEI', 'LEI source', 'LEI read by', 'LEI State', 'LEI'),
                 'companies_house_number': ('Companies House number', 'Companies House source', 'Companies House read by', 'Companies House State', 'Companies House number'), 'companies_house_profile': ('Companies House profile link', 'Companies House source', 'Companies House read by', None, 'Companies House number'),
                 'registered_office': ('Registered office', 'Registered office source', 'Registered office read by', 'Registered office State', 'Registered office'), 'jurisdiction': ('Incorporation jurisdiction', 'Jurisdiction source', 'Jurisdiction read by', 'Jurisdiction State', 'Incorporation jurisdiction'),
                 'sic_codes': ('SIC code(s)', 'SIC source', 'SIC read by', 'SIC State', 'SIC code(s)'), 'sector': ('Sector (FTSE ICB)', 'Sector source', 'Sector read by', 'Sector State', 'Sector (FTSE ICB)'), 'sub_sector': ('Sub-sector', 'Sector source', 'Sector read by', None, None),
                 'auditor': ('Auditor', 'Auditor source', 'Auditor read by', 'Auditor State', 'Auditor'), 'accounts_filing': ('Accounts filing (Companies House)', None, 'Companies House read by', None, 'Companies House number'), 'accounts_period_end': ('Accounts period end', None, 'Accounts read by', None, None), 'going_concern': ('Going concern (accounts)', None, 'Accounts read by', None, None),
                 'registrar': ('Registrar', 'Registrar source', 'Registrar read by', 'Registrar State', 'Registrar'), 'newswire': ('Newswire of habit', 'Newswire releases seen', 'Newswire read by', 'Newswire State', 'Newswire of habit'),
                 'nsm_link': ('FCA NSM link (unverified — search entry)', None, 'NSM read by', None, 'FCA NSM link'), 'hq_city': ('HQ city', 'HQ source', 'HQ read by', 'HQ State', 'HQ city'), 'hq_country': ('HQ country', 'HQ source', 'HQ read by', None, 'HQ city'),
                 'website': ('Website', 'Website source', 'Website read by', None, None), 'admission_date': ('Admission date', 'Admission date source', 'Roster read by', None, 'Admission date')},
      'second': {'isin': 'ISIN', 'lei': 'LEI', 'companies_house_number': 'Companies House number', 'registrar': 'Registrar', 'auditor': 'Auditor', 'newswire': 'Newswire of habit', 'jurisdiction': 'Incorporation jurisdiction'}, 'prefixes': ['LSE', 'AIM', 'AQSE']}
AU = {'tabs': {'ASX': 'ASX', 'NSX': 'NSX', 'TMX Australia': 'TMX-AU'}, 'ticker': 'ASX code', 'name': 'Legal name', 'default_as_of': '2026-09-11',
      'fields': {'name': ('Legal name', 'Roster source', 'Roster read by', None, None), 'ticker': ('ASX code', 'Roster source', 'Roster read by', None, None), 'exchange': ('Exchange', 'Roster source', 'Roster read by', None, None),
                 'security_type': ('Security type', 'Roster source', 'Roster read by', None, None), 'share_description': ('Share description', 'Roster source', 'Roster read by', None, None),
                 'isin': ('ISIN', 'ISIN source', 'ISIN read by', 'ISIN State', 'ISIN'), 'lei': ('LEI', 'LEI source', 'LEI read by', 'LEI State', 'LEI'), 'lei_registration_status': ('LEI registration status', 'LEI source', 'LEI read by', None, 'LEI'),
                 'acn': ('ACN', 'ASIC source', 'ASIC read by', 'ASIC State', 'ACN'), 'abn': ('ABN', 'ASIC source', 'ASIC read by', 'ASIC State', 'ACN'), 'asic_link': ('ASIC link (unverified — search entry)', None, 'ASIC read by', None, 'ACN'),
                 'asic_status': ('ASIC status', 'ASIC source', 'ASIC read by', None, 'ASIC status'), 'asic_registration_date': ('ASIC registration date', 'ASIC source', 'ASIC read by', None, 'ACN'),
                 'registered_office': ('Registered office', 'Registered office source', 'Registered office read by', 'Registered office State', 'Registered office'), 'state': ('State', 'State source', 'State read by', 'State State', 'State'),
                 'jurisdiction': ('Incorporation jurisdiction', 'Jurisdiction source', 'Jurisdiction read by', 'Jurisdiction State', 'Incorporation jurisdiction'),
                 'sector': ('GICS sector', 'Sector source', 'Sector read by', 'Sector State', 'GICS sector'), 'industry_group': ('GICS industry group', 'Sector source', 'Sector read by', None, 'GICS sector'),
                 'auditor': ('Auditor', 'Auditor source', 'Auditor read by', 'Auditor State', 'Auditor'), 'annual_report': ('Annual report (ASX announcement)', 'Annual report source', 'Annual report read by', None, 'Annual report (ASX announcement)'),
                 'accounts_period_end': ('Accounts period end', 'Auditor source', 'Auditor read by', None, None), 'going_concern': ('Going concern (annual report)', 'Auditor source', 'Auditor read by', None, None),
                 'share_registry': ('Share registry', 'Share registry source', 'Share registry read by', 'Share registry State', 'Share registry'), 'newswire': ('Newswire of habit', 'Newswire releases seen', 'Newswire read by', 'Newswire State', 'Newswire of habit'),
                 'asx_announcements_12m': ('ASX announcements (12 months)', 'ASX announcements link', 'Newswire read by', None, 'Newswire of habit'), 'asx_announcements_link': ('ASX announcements link', 'ASX announcements link', 'Newswire read by', None, 'Newswire of habit'),
                 'hq_city': ('HQ city', 'HQ source', 'HQ read by', 'HQ State', 'HQ city'), 'website': ('Website', 'Website source', 'Roster read by', None, None), 'listing_date': ('Listing date', 'Listing date source', 'Roster read by', None, 'Listing date')},
      'second': {'isin': 'ISIN', 'lei': 'LEI', 'acn': 'ACN', 'share_registry': 'Share registry', 'auditor': 'Auditor', 'newswire': 'Newswire of habit', 'state': 'State'}, 'prefixes': ['ASX', 'NSX']}
SG = {'tabs': {'SGX Mainboard': 'SGX', 'SGX Catalist': 'SGX-CATALIST'}, 'ticker': 'SGX code', 'name': 'Legal name', 'default_as_of': '2026-09-11',
      'fields': {'name': ('Legal name', 'Roster source', 'Roster read by', None, None), 'ticker': ('SGX code', 'Roster source', 'Roster read by', None, None), 'exchange': ('Market', 'Roster source', 'Roster read by', None, None),
                 'security_type': ('Security type', 'Roster source', 'Roster read by', None, None), 'trading_name': ('Trading name', 'Roster source', 'Roster read by', None, None), 'manager': ('Manager / depositary (SGX metadata issuer name)', 'ISIN source', 'ISIN read by', None, None),
                 'isin': ('ISIN', 'ISIN source', 'ISIN read by', 'ISIN State', 'ISIN'), 'fisn': ('FISN', 'ISIN source', 'ISIN read by', None, None), 'lei': ('LEI', 'LEI source', 'LEI read by', 'LEI State', 'LEI'), 'lei_registration_status': ('LEI registration status', 'LEI source', 'LEI read by', None, 'LEI'),
                 'uen': ('UEN', 'ACRA source', 'ACRA read by', 'ACRA State', 'UEN'), 'acra_link': ('ACRA link (unverified — search entry)', None, 'ACRA read by', None, 'UEN'), 'acra_entity_type': ('ACRA entity type', 'ACRA source', 'ACRA read by', None, 'UEN'), 'acra_status': ('ACRA status', 'ACRA source', 'ACRA read by', None, 'UEN'), 'incorporation_date': ('Incorporation date', 'ACRA source', 'ACRA read by', None, 'UEN'),
                 'registered_office': ('Registered office', 'Registered office source', 'Registered office read by', 'Registered office State', 'Registered office'), 'jurisdiction': ('Incorporation jurisdiction', 'Jurisdiction source', 'Jurisdiction read by', 'Jurisdiction State', 'Incorporation jurisdiction'),
                 'sector': ('Sector (SGX)', 'Sector source', 'Sector read by', 'Sector State', 'Sector (SGX)'), 'ssic': ('Primary SSIC (ACRA)', 'ACRA source', 'ACRA read by', None, 'UEN'),
                 'auditor': ('Auditor', 'Auditor source', 'Auditor read by', 'Auditor State', 'Auditor'), 'annual_report': ('Annual report (SGXNet)', 'Annual report source', 'Annual report read by', None, 'Annual report (SGXNet)'),
                 'accounts_period_end': ('Accounts period end', 'Auditor source', 'Auditor read by', None, None), 'going_concern': ('Going concern (annual report)', 'Auditor source', 'Auditor read by', None, None),
                 'registrar': ('Share registrar', 'Share registrar source', 'Share registrar read by', 'Share registrar State', 'Share registrar'), 'newswire': ('Newswire of habit', 'Newswire releases seen', 'Newswire read by', 'Newswire State', 'Newswire of habit'),
                 'sgxnet_link': ('SGXNet announcements link', 'SGXNet announcements link', 'Newswire read by', None, None), 'hq_city': ('HQ city', 'HQ source', 'HQ read by', 'HQ State', 'HQ city'), 'listing_date': ('Listing date', 'Listing date source', 'Roster read by', None, 'Listing date'), 'trading_currency': ('Trading currency', 'Roster source', 'Roster read by', None, None)},
      'second': {'isin': 'ISIN', 'lei': 'LEI', 'uen': 'UEN', 'registrar': 'Share registrar', 'auditor': 'Auditor', 'newswire': 'Newswire of habit'}, 'prefixes': ['SGX', 'SGX-CATALIST']}
CH = {'tabs': {'SIX': 'SIX', 'BX Swiss': 'BX'}, 'ticker': 'Symbol', 'line_column': 'Trading currency', 'name': 'Legal name', 'default_as_of': '2026-09-11',
      'fields': {'name': ('Legal name', 'Roster source', 'Roster read by', None, None), 'ticker': ('Symbol', 'Roster source', 'Roster read by', None, None), 'exchange': ('Exchange', 'Roster source', 'Roster read by', None, None), 'valor': ('Valor', 'Roster source', 'Roster read by', None, None),
                 'security_type': ('Security type', 'Roster source', 'Roster read by', None, None), 'share_type': ('Share type', 'Roster source', 'Roster read by', None, None),
                 'isin': ('ISIN', 'ISIN source', 'ISIN read by', 'ISIN State', 'ISIN'), 'lei': ('LEI', 'LEI source', 'LEI read by', 'LEI State', 'LEI'), 'lei_registration_status': ('LEI registration status', 'LEI source', 'LEI read by', None, 'LEI'),
                 'uid': ('UID (Zefix)', 'Zefix source', 'Zefix read by', 'Zefix State', 'UID (Zefix)'), 'ch_id': ('CH-ID', 'Zefix source', 'Zefix read by', None, 'UID (Zefix)'), 'zefix_excerpt': ('Zefix link (cantonal excerpt)', 'Zefix source', 'Zefix read by', None, 'UID (Zefix)'), 'legal_form': ('Legal form (Zefix)', 'Zefix source', 'Zefix read by', None, 'UID (Zefix)'), 'register_status': ('Zefix status', 'Zefix source', 'Zefix read by', None, 'UID (Zefix)'), 'last_shab_date': ('Last SHAB date', 'Zefix source', 'Zefix read by', None, 'UID (Zefix)'),
                 'legal_seat': ('Legal seat', 'Legal seat source', 'Legal seat read by', 'Legal seat State', 'Legal seat'), 'registered_office': ('Registered office', 'Registered office source', 'Registered office read by', 'Registered office State', 'Registered office'),
                 'jurisdiction': ('Incorporation jurisdiction', 'Jurisdiction source', 'Jurisdiction read by', 'Jurisdiction State', 'Incorporation jurisdiction'), 'sector': ('Sector (SIX ICB)', 'Sector source', 'Sector read by', 'Sector State', 'Sector (SIX ICB)'),
                 'auditor': ('Auditor', 'Auditor source', 'Auditor read by', 'Auditor State', 'Auditor'), 'annual_report': ('Annual report', 'Annual report source', 'Annual report read by', None, 'Annual report'), 'accounts_period_end': ('Accounts period end', 'Auditor source', 'Auditor read by', None, None), 'going_concern': ('Going concern (annual report)', 'Auditor source', 'Auditor read by', None, None),
                 'registrar': ('Share registrar', 'Share registrar source', 'Share registrar read by', 'Share registrar State', 'Share registrar'), 'newswire': ('Newswire of habit', 'Newswire releases seen', 'Newswire read by', 'Newswire State', 'Newswire of habit'),
                 'hq_city': ('HQ city', 'HQ source', 'HQ read by', 'HQ State', 'HQ city'), 'listing_date': ('Listing date', 'Listing date source', 'Roster read by', None, 'Listing date'), 'trading_currency': ('Trading currency', 'Roster source', 'Roster read by', None, None), 'number_in_issue': ('Number in issue', 'Roster source', 'Roster read by', None, None)},
      'second': {'isin': 'ISIN', 'lei': 'LEI', 'uid': 'UID (Zefix)', 'registrar': 'Share registrar', 'auditor': 'Auditor', 'newswire': 'Newswire of habit'}, 'prefixes': ['SIX', 'BX']}
DE = {'tabs': {'Xetra': 'XETRA'}, 'ticker': 'Symbol', 'name': 'Legal name', 'default_as_of': '2026-09-11',
      'fields': {'name': ('Legal name', 'Roster source', 'Roster read by', None, None), 'ticker': ('Symbol', 'Roster source', 'Roster read by', None, None), 'wkn': ('WKN', 'Roster source', 'Roster read by', None, None), 'exchange': ('Exchange', 'Roster source', 'Roster read by', None, None), 'segment': ('Segment (Xetra group)', 'Roster source', 'Roster read by', None, None),
                 'security_type': ('Security type', 'Roster source', 'Roster read by', None, None), 'isin': ('ISIN', 'ISIN source', 'ISIN read by', 'ISIN State', 'ISIN'), 'lei': ('LEI', 'LEI source', 'LEI read by', 'LEI State', 'LEI'), 'lei_registration_status': ('LEI registration status', 'LEI source', 'LEI read by', None, 'LEI'),
                 'register_number': ('Register number (HR)', 'Register source', 'Register read by', 'Register State', 'Register number (HR)'), 'register_court': ('Register court', 'Register source', 'Register read by', None, 'Register number (HR)'), 'handelsregister_link': ('Handelsregister link (unverified — search entry)', None, 'Register read by', None, 'Register number (HR)'),
                 'registered_office': ('Registered office', 'Registered office source', 'Registered office read by', 'Registered office State', 'Registered office'), 'jurisdiction': ('Incorporation jurisdiction', 'Jurisdiction source', 'Jurisdiction read by', 'Jurisdiction State', 'Incorporation jurisdiction'),
                 'sector': ('Sector', 'Sector source', 'Sector read by', 'Sector State', 'Sector'), 'auditor': ('Auditor', 'Auditor source', 'Auditor read by', 'Auditor State', 'Auditor'), 'annual_report': ('Annual report (Bundesanzeiger)', 'Annual report source', 'Annual report read by', None, 'Annual report (Bundesanzeiger)'), 'accounts_period_end': ('Accounts period end', 'Auditor source', 'Auditor read by', None, None), 'going_concern': ('Going concern (annual report)', 'Auditor source', 'Auditor read by', None, None),
                 'registrar': ('Share registrar', 'Share registrar source', 'Share registrar read by', 'Share registrar State', 'Share registrar'), 'newswire': ('Newswire of habit', 'Newswire releases seen', 'Newswire read by', 'Newswire State', 'Newswire of habit'),
                 'hq_city': ('HQ city', 'HQ source', 'HQ read by', 'HQ State', 'HQ city'), 'designated_sponsor': ('Designated sponsor', 'Roster source', 'Roster read by', None, None), 'trading_currency': ('Trading currency', 'Roster source', 'Roster read by', None, None)},
      'second': {'isin': 'ISIN', 'lei': 'LEI', 'register_number': 'Register number (HR)', 'registrar': 'Share registrar', 'auditor': 'Auditor', 'newswire': 'Newswire of habit'}, 'prefixes': ['XETRA']}
FR = {'tabs': {'Euronext Paris': 'XPAR', 'Euronext Growth Paris': 'ALXP', 'Euronext Access Paris': 'XMLI'}, 'ticker': 'ISIN', 'name': 'Legal name', 'default_as_of': '2026-09-11',
      'fields': {'name': ('Legal name', 'Roster source', 'Roster read by', None, None), 'ticker': ('ISIN', 'Roster source', 'Roster read by', None, None), 'exchange': ('Exchange', 'Roster source', 'Roster read by', None, None),
                 'security_type': ('Security type', 'Roster source', 'Roster read by', None, None), 'cfi': ('CFI', 'Roster source', 'Roster read by', None, None), 'mic': ('MIC', 'Roster source', 'Roster read by', None, None), 'firds_short_name': ('FIRDS short name', 'Roster source', 'Roster read by', None, None),
                 'isin': ('ISIN', 'ISIN source', 'ISIN read by', 'ISIN State', 'ISIN'), 'lei': ('LEI', 'LEI source', 'LEI read by', 'LEI State', 'LEI'), 'lei_registration_status': ('LEI registration status', 'LEI source', 'LEI read by', None, 'LEI'),
                 'registered_office': ('Registered office', 'Registered office source', 'Registered office read by', 'Registered office State', 'Registered office'), 'jurisdiction': ('Incorporation jurisdiction', 'Jurisdiction source', 'Jurisdiction read by', 'Jurisdiction State', 'Incorporation jurisdiction'),
                 'sector': ('Sector', 'Sector source', 'Sector read by', 'Sector State', 'Sector'), 'auditor': ('Auditor', 'Auditor source', 'Auditor read by', 'Auditor State', 'Auditor'), 'annual_report': ('Annual report', 'Annual report source', 'Annual report read by', None, 'Annual report'), 'accounts_period_end': ('Accounts period end', 'Auditor source', 'Auditor read by', None, None), 'going_concern': ('Going concern (annual report)', 'Auditor source', 'Auditor read by', None, None),
                 'registrar': ('Share registrar', 'Share registrar source', 'Share registrar read by', 'Share registrar State', 'Share registrar'), 'newswire': ('Newswire of habit', 'Newswire releases seen', 'Newswire read by', 'Newswire State', 'Newswire of habit'),
                 'hq_city': ('HQ city', 'HQ source', 'HQ read by', 'HQ State', 'HQ city'), 'listing_date': ('Listing date', 'Listing date source', 'Roster read by', None, 'Listing date'), 'trading_currency': ('Trading currency', 'Roster source', 'Roster read by', None, None), 'status': ('Status', 'Roster source', 'Roster read by', None, None),
                 'siren': ('SIREN', 'Register source', 'Register read by', 'Register State', 'SIREN'), 'register_link': ('Register link (Annuaire des entreprises)', 'Register source', 'Register read by', None, 'SIREN'), 'infogreffe_link': ('Infogreffe link (unverified — search entry)', None, 'Register read by', None, 'SIREN'), 'legal_form': ('Legal form (nature juridique)', 'Register source', 'Register read by', None, 'SIREN'), 'register_status': ('Register status', 'Register source', 'Register read by', None, 'SIREN'), 'date_of_creation': ('Date of creation', 'Register source', 'Register read by', None, 'SIREN'), 'naf_code': ('NAF code', 'Register source', 'Register read by', None, 'SIREN'),
                 'amf_filer_token': ('AMF filer token (BDIF)', 'AMF source', 'AMF read by', None, 'AMF filer token (BDIF)'), 'amf_bdif_link': ('AMF BDIF link', 'AMF source', 'AMF read by', None, 'AMF filer token (BDIF)')},
      'second': {'isin': 'ISIN', 'lei': 'LEI', 'siren': 'SIREN', 'registrar': 'Share registrar', 'auditor': 'Auditor', 'newswire': 'Newswire of habit'}, 'prefixes': ['XPAR', 'ALXP', 'XMLI'], 'alias_from_lei_record': True}
NL = {'tabs': {'Euronext Amsterdam': 'XAMS', 'Euronext Growth Amsterdam': 'ALXA'}, 'ticker': 'ISIN', 'name': 'Legal name', 'default_as_of': '2026-09-11',
      'fields': {'name': ('Legal name', 'Roster source', 'Roster read by', None, None), 'ticker': ('ISIN', 'Roster source', 'Roster read by', None, None), 'exchange': ('Exchange', 'Roster source', 'Roster read by', None, None),
                 'security_type': ('Security type', 'Roster source', 'Roster read by', None, None), 'cfi': ('CFI', 'Roster source', 'Roster read by', None, None), 'mic': ('MIC', 'Roster source', 'Roster read by', None, None), 'firds_short_name': ('FIRDS short name', 'Roster source', 'Roster read by', None, None),
                 'isin': ('ISIN', 'ISIN source', 'ISIN read by', 'ISIN State', 'ISIN'), 'lei': ('LEI', 'LEI source', 'LEI read by', 'LEI State', 'LEI'), 'lei_registration_status': ('LEI registration status', 'LEI source', 'LEI read by', None, 'LEI'),
                 'registered_office': ('Registered office', 'Registered office source', 'Registered office read by', 'Registered office State', 'Registered office'), 'jurisdiction': ('Incorporation jurisdiction', 'Jurisdiction source', 'Jurisdiction read by', 'Jurisdiction State', 'Incorporation jurisdiction'),
                 'sector': ('Sector', 'Sector source', 'Sector read by', 'Sector State', 'Sector'), 'auditor': ('Auditor', 'Auditor source', 'Auditor read by', 'Auditor State', 'Auditor'), 'annual_report': ('Annual report', 'Annual report source', 'Annual report read by', None, 'Annual report'), 'accounts_period_end': ('Accounts period end', 'Auditor source', 'Auditor read by', None, None), 'going_concern': ('Going concern (annual report)', 'Auditor source', 'Auditor read by', None, None),
                 'registrar': ('Share registrar', 'Share registrar source', 'Share registrar read by', 'Share registrar State', 'Share registrar'), 'newswire': ('Newswire of habit', 'Newswire releases seen', 'Newswire read by', 'Newswire State', 'Newswire of habit'),
                 'hq_city': ('HQ city', 'HQ source', 'HQ read by', 'HQ State', 'HQ city'), 'listing_date': ('Listing date', 'Listing date source', 'Roster read by', None, 'Listing date'), 'trading_currency': ('Trading currency', 'Roster source', 'Roster read by', None, None), 'status': ('Status', 'Roster source', 'Roster read by', None, None),
                 'kvk_number': ('KVK number', 'Register source', 'Register read by', 'Register State', 'KVK number'), 'kvk_link': ('KVK link (unverified — search entry)', None, 'Register read by', None, 'KVK number'), 'legal_form': ('Legal form (GLEIF ELF code)', 'Register source', 'Register read by', None, 'KVK number'), 'afm_register_link': ('AFM issuer register link (unverified — search entry)', None, 'Register read by', None, None)},
      'second': {'isin': 'ISIN', 'lei': 'LEI', 'kvk_number': 'KVK number', 'registrar': 'Share registrar', 'auditor': 'Auditor', 'newswire': 'Newswire of habit'}, 'prefixes': ['XAMS', 'ALXA'], 'alias_from_lei_record': True}
JP = {'tabs': {'Prime Market': 'TSE-PRIME', 'Standard Market': 'TSE-STANDARD', 'Growth Market': 'TSE-GROWTH', 'PRO Market': 'TSE-PRO', 'REITs and funds': 'TSE-REIT'}, 'ticker': 'Symbol', 'name': 'Legal name (English, as published)', 'default_as_of': '2026-09-12',
      'fields': {'name': ('Legal name (English, as published)', 'Roster source', 'Roster read by', None, None), 'name_native': ('Legal name (Japanese)', 'Register source', 'Register read by', None, None), 'name_kana': ('Name (kana)', 'Register source', 'Register read by', None, None), 'ticker': ('Symbol', 'Roster source', 'Roster read by', None, None), 'exchange': ('Exchange', 'Roster source', 'Roster read by', None, None), 'market_section': ('JPX section', 'Roster source', 'Roster read by', None, None), 'index_size': ('Size (TOPIX index series)', 'Roster source', 'Roster read by', None, None),
                 'security_type': ('Security type', 'Roster source', 'Roster read by', None, None), 'isin': ('ISIN', 'ISIN source', 'ISIN read by', 'ISIN State', 'ISIN'), 'lei': ('LEI', 'LEI source', 'LEI read by', 'LEI State', 'LEI'), 'lei_registration_status': ('LEI registration status', 'LEI source', 'LEI read by', None, 'LEI'),
                 'jurisdiction': ('Incorporation jurisdiction', 'Jurisdiction source', 'Jurisdiction read by', 'Jurisdiction State', 'Incorporation jurisdiction'), 'sector': ('Sector', 'Sector source', 'Sector read by', 'Sector State', 'Sector'),
                 'auditor': ('Auditor', 'Auditor source', 'Auditor read by', 'Auditor State', 'Auditor'), 'annual_report': ('Annual report', 'Annual report source', 'Annual report read by', None, 'Annual report'), 'accounts_period_end': ('Accounts period end', 'Auditor source', 'Auditor read by', None, None), 'going_concern': ('Going concern (annual report)', 'Auditor source', 'Auditor read by', None, None),
                 'registrar': ('Share registrar', 'Share registrar source', 'Share registrar read by', 'Share registrar State', 'Share registrar'), 'newswire': ('Newswire of habit', 'Newswire releases seen', 'Newswire read by', 'Newswire State', 'Newswire of habit'),
                 'hq_city': ('HQ city', 'HQ source', 'HQ read by', 'HQ State', 'HQ city'), 'status': ('Status', 'Roster source', 'Roster read by', None, None),
                 'corporate_number': ('Corporate number (法人番号)', 'Register source', 'Register read by', 'Register State', 'Corporate number (法人番号)'), 'edinet_code': ('EDINET code', 'Register source', 'Register read by', None, 'EDINET code'), 'filer_type': ('Filer type (EDINET)', 'Register source', 'Register read by', None, None), 'capital_jpy_m': ('Capital (JPY million, EDINET)', 'Register source', 'Register read by', None, None), 'fiscal_year_end': ('Fiscal year end (EDINET)', 'Register source', 'Register read by', None, None),
                 'registered_office': ('Registered office (EDINET address, Japanese)', 'Registered office source', 'Registered office read by', 'Registered office State', 'Registered office'), 'sector_17': ('Sector (17)', 'Sector source', 'Sector read by', None, None), 'industry_native': ('Industry (EDINET, Japanese)', 'Register source', 'Register read by', None, None)},
      'second': {'isin': 'ISIN', 'lei': 'LEI', 'corporate_number': 'Corporate number (法人番号)', 'registrar': 'Share registrar', 'auditor': 'Auditor', 'newswire': 'Newswire of habit'}, 'prefixes': ['TSE-PRIME', 'TSE-STANDARD', 'TSE-GROWTH', 'TSE-PRO', 'TSE-REIT'], 'alias_from_lei_record': True}
KR = {'tabs': {'KOSPI': 'KOSPI', 'KOSDAQ': 'KOSDAQ', 'KONEX': 'KONEX'}, 'ticker': 'Symbol',
      'repeat_column': {'column': 'Region (KIND)', 'stands': ['전남광주통합특별시'], 'note': 'ALLOOLOO-FIX-02 (CEO ruling 2026-11-28): KIND lists this company twice, differing only in region; the merged 전남광주통합특별시 that KIND shows stands, this is the other value KIND shows'}, 'name': 'Legal name (English, DART)', 'default_as_of': '2026-09-12',
      'fields': {'name': ('Legal name (English, DART)', 'Register source', 'Register read by', None, None), 'name_native': ('Legal name (Korean)', 'Roster source', 'Roster read by', None, None), 'stock_name': ('Stock name (DART)', 'Register source', 'Register read by', None, None), 'ticker': ('Symbol', 'Roster source', 'Roster read by', None, None), 'exchange': ('Exchange', 'Roster source', 'Roster read by', None, None),
                 'security_type': ('Security type', 'Roster source', 'Roster read by', None, None), 'isin': ('ISIN', 'ISIN source', 'ISIN read by', 'ISIN State', 'ISIN'), 'lei': ('LEI', 'LEI source', 'LEI read by', 'LEI State', 'LEI'), 'lei_registration_status': ('LEI registration status', 'LEI source', 'LEI read by', None, 'LEI'),
                 'jurisdiction': ('Incorporation jurisdiction', 'Jurisdiction source', 'Jurisdiction read by', 'Jurisdiction State', 'Incorporation jurisdiction'), 'sector': ('Sector', 'Sector source', 'Sector read by', 'Sector State', 'Sector'),
                 'auditor': ('Auditor', 'Auditor source', 'Auditor read by', 'Auditor State', 'Auditor'), 'annual_report': ('Annual report', 'Annual report source', 'Annual report read by', None, 'Annual report'), 'accounts_period_end': ('Accounts period end', 'Auditor source', 'Auditor read by', None, None), 'going_concern': ('Going concern (annual report)', 'Auditor source', 'Auditor read by', None, None),
                 'registrar': ('Share registrar', 'Share registrar source', 'Share registrar read by', 'Share registrar State', 'Share registrar'), 'newswire': ('Newswire of habit', 'Newswire releases seen', 'Newswire read by', 'Newswire State', 'Newswire of habit'),
                 'hq_city': ('HQ city', 'HQ source', 'HQ read by', 'HQ State', 'HQ city'), 'status': ('Status', 'Roster source', 'Roster read by', None, None),
                 'corporate_registration_number': ('Corporate registration number (법인등록번호)', 'Register source', 'Register read by', 'Register State', 'Corporate registration number (법인등록번호)'), 'business_registration_number': ('Business registration number (사업자등록번호)', 'Register source', 'Register read by', 'Register State', 'Business registration number (사업자등록번호)'), 'dart_corp_code': ('DART corp code', 'Register source', 'Register read by', None, 'DART corp code'), 'corp_class': ('Corp class (DART)', 'Register source', 'Register read by', None, None), 'establishment_date': ('Establishment date (DART)', 'Register source', 'Register read by', None, None), 'fiscal_month': ('Fiscal month', 'Roster source', 'Roster read by', None, None),
                 'registered_office': ('Registered office (DART address, Korean)', 'Registered office source', 'Registered office read by', 'Registered office State', 'Registered office'), 'industry_code': ('Industry code (DART, KSIC)', 'Register source', 'Register read by', None, None), 'main_products_native': ('Main products (KIND, Korean)', 'Roster source', 'Roster read by', None, None), 'region_native': ('Region (KIND)', 'Roster source', 'Roster read by', None, None), 'listing_date': ('Listing date', 'Listing date source', 'Roster read by', None, 'Listing date'), 'website': ('Website', 'Roster source', 'Roster read by', None, None), 'ir_page': ('IR page', 'Register source', 'Register read by', None, None)},
      'second': {'isin': 'ISIN', 'lei': 'LEI', 'business_registration_number': 'Business registration number (사업자등록번호)', 'registrar': 'Share registrar', 'auditor': 'Auditor', 'newswire': 'Newswire of habit'}, 'prefixes': ['KOSPI', 'KOSDAQ', 'KONEX'], 'alias_from_lei_record': True}
HK = {'tabs': {'Main Board': 'HKEX', 'GEM': 'HKEX-GEM', 'REITs': 'HKEX-REIT'}, 'ticker': 'Stock code', 'name': 'Name of Securities (HKEX, English)', 'default_as_of': '2026-10-22',   # ORDER-035 (2026-10-22): Hong Kong a full node
      'fields': {'name': ('Name of Securities (HKEX, English)', 'Roster source', 'Roster read by', None, None), 'ticker': ('Stock code', 'Roster source', 'Roster read by', None, None), 'exchange': ('Exchange', 'Roster source', 'Roster read by', None, None),
                 'security_type': ('Security type', 'Roster source', 'Roster read by', None, None), 'sub_category': ('Sub-category (HKEX)', 'Roster source', 'Roster read by', None, None),
                 'isin': ('ISIN', 'ISIN source', 'ISIN read by', 'ISIN State', 'ISIN'), 'lei': ('LEI', 'LEI source', 'LEI read by', 'LEI State', 'LEI'), 'lei_registration_status': ('LEI registration status', 'LEI source', 'LEI read by', None, 'LEI'), 'legal_name_gleif': ('Legal name (GLEIF)', 'LEI source', 'LEI read by', None, 'LEI'),
                 'register_id': ('Register id (GLEIF registeredAs)', 'Register source', 'Register read by', 'Register State', 'Register id'), 'register_authority': ('Register authority (GLEIF registeredAt)', 'Register source', 'Register read by', None, 'Register id'),
                 'registered_office': ('Registered office (GLEIF legal address)', 'Registered office source', 'Registered office read by', 'Registered office State', 'Registered office'), 'jurisdiction': ('Incorporation jurisdiction', 'Jurisdiction source', 'Jurisdiction read by', 'Jurisdiction State', 'Incorporation jurisdiction'),
                 'sector': ('Sector', 'Sector source', 'Sector read by', 'Sector State', 'Sector'), 'auditor': ('Auditor', 'Auditor source', 'Auditor read by', 'Auditor State', 'Auditor'), 'annual_report': ('Annual report', 'Annual report source', 'Annual report read by', None, 'Annual report'),
                 'registrar': ('Share registrar', 'Share registrar source', 'Share registrar read by', 'Share registrar State', 'Share registrar'), 'newswire': ('Newswire of habit', 'Newswire releases seen', 'Newswire read by', 'Newswire State', 'Newswire of habit'),
                 'hq_city': ('HQ city', 'HQ source', 'HQ read by', 'HQ State', 'HQ city'), 'trading_currency': ('Trading currency', 'Roster source', 'Roster read by', None, None), 'board_lot': ('Board lot', 'Roster source', 'Roster read by', None, None), 'ccass': ('Admitted to CCASS', 'Roster source', 'Roster read by', None, None), 'status': ('Status', 'Roster source', 'Roster read by', None, None)},
      'second': {'isin': 'ISIN', 'lei': 'LEI', 'registrar': 'Share registrar', 'auditor': 'Auditor', 'newswire': 'Newswire of habit'}, 'prefixes': ['HKEX', 'HKEX-GEM', 'HKEX-REIT'], 'alias_from_lei_record': True}
# NODE-EU-01…14 (DAY ORDER 4, 2026-10-24): the European nodes on the Euronext pattern — ISIN-keyed, one tab per venue (RAILS\eu-nodeenues.json), the
# workbook written by RAILS\eu-node\eu_node.py from ESMA FIRDS and the national regulated-information store
def EU(venues, tabs=None):   # DAY ORDER 5: the sheet name from tabs.json (CEO tab rule 2026-10-24) when the market has one
    return {'tabs': {(tabs or {}).get(mic) or tab: mic for mic, tab in venues.items()}, 'alt_tabs': {(tabs or {}).get(mic) or tab: tab for mic, tab in venues.items()}, 'ticker': 'ISIN', 'name': 'Legal name', 'default_as_of': '2026-10-24',
            'fields': {'name': ('Legal name', 'Roster source', 'Roster read by', None, None), 'ticker': ('ISIN', 'Roster source', 'Roster read by', None, None), 'exchange': ('Exchange', 'Roster source', 'Roster read by', None, None),
                       'mic': ('MIC', 'Roster source', 'Roster read by', None, None), 'cfi': ('CFI', 'Roster source', 'Roster read by', None, None), 'trading_symbol': ('Ticker', 'Roster source', 'Roster read by', None, None),
                       'isin': ('ISIN', 'ISIN source', 'ISIN read by', 'ISIN State', 'ISIN'), 'lei': ('LEI', 'LEI source', 'LEI read by', 'LEI State', 'LEI')},
            'second': {'isin': 'ISIN', 'lei': 'LEI'}, 'prefixes': list(venues.keys())}
try:
    _EUV = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'eu-node', 'venues.json'), encoding='utf-8'))
except Exception: _EUV = {}
try:
    _TABS = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'eu-node', 'tabs.json'), encoding='utf-8'))
except Exception: _TABS = {}
EU_NAMES = {'it': 'Italy', 'es': 'Spain', 'se': 'Sweden', 'dk': 'Denmark', 'no': 'Norway', 'fi': 'Finland', 'be': 'Belgium', 'ie': 'Ireland', 'at': 'Austria', 'pl': 'Poland', 'pt': 'Portugal', 'lu': 'Luxembourg', 'gr': 'Greece', 'cz': 'Czech Republic', 'ky': 'Cayman Islands', 'bm': 'Bermuda', 'je': 'Jersey', 'in': 'India', 'tw': 'Taiwan', 'sa': 'Saudi Arabia', 'ae': 'United Arab Emirates', 'br': 'Brazil', 'mx': 'Mexico'}   # NODE-ROW (DAY ORDER 5, 2026-10-24)
MAPS = {'ca': CA, 'uk': UK, 'au': AU, 'sg': SG, 'ch': CH, 'de': DE, 'fr': FR, 'nl': NL, 'jp': JP, 'kr': KR, 'hk': HK}
for _cc, _v in _EUV.items():
    MAPS[_cc] = EU(_v, _TABS.get(_cc))
    if _cc not in [c for c, _ in NODES]: NODES.append((_cc, EU_NAMES.get(_cc, _cc)))
def field(d, spec, gaps):
    vcol, scol, rcol, stcol, glabel = spec
    v = d.get(vcol)
    if v in (None, ''): return {'value': None, 'source_url': None, 'read_by': None, 'state': None, 'reason': gaps.get(glabel or vcol, 'no source read')}
    src = (d.get(scol) or '') if scol else ''
    if isinstance(src, str) and '\n' in src: src = src.split('\n')[0]
    st = (d.get(stcol) or 'sourced') if stcol else ('unverified' if 'unverified' in vcol else 'sourced')
    o = {'value': v if not isinstance(v, str) else v.strip(), 'source_url': src or None, 'read_by': d.get(rcol) or None, 'state': st}
    if isinstance(o['value'], str) and '[TMX workbook says' in o['value']:
        m = re.match(r'^(.*?)\s*\[TMX workbook says ([^\]]+)\]$', o['value'])
        if m and m.group(1).strip(): o['value'] = m.group(1).strip(); o['note'] = f'TMX workbook says {m.group(2)}'
        elif m: o['value'] = m.group(2).strip(); o['source_url'] = 'https://www.tsx.com/en/resource/571'; o['read_by'] = 'TMX listed-companies workbook (exchange list, monthly)'; o['state'] = 'sourced'
    if isinstance(o['value'], str) and '  [search by' in o['value']: o['value'], o['note'] = o['value'].split('  [', 1)[0], o['value'].split('  [', 1)[1].rstrip(']')
    return o
import pond  # pond rule 2: the loader reads the latest versioned outputs in POND\<node>\assembled\; the canonical ISSUERS / DISCLOSURE paths are the fallback for nodes assembled before the pond
def load_node(cc, index, facts_nodes):
    M = MAPS[cc]; node = f'{cc}-cm-kg'; host = f'https://mcp.{node}.ai'
    xlsx = pond.latest_assembled(node, f'{cc}-issuers.xlsx') or os.path.join(ROOT, rf'CM-KG\ISSUERS\{cc}-issuers.xlsx')
    evfn = pond.latest_assembled(node, f'{cc}-events.jsonl') or os.path.join(ROOT, rf'CM-KG\DISCLOSURE\events\{cc}-events.jsonl')
    print(node, 'inputs:', xlsx, '|', evfn)
    as_of = os.environ.get(f'AS_OF_{cc.upper()}', M['default_as_of']); version = int(os.environ.get(f'CMR_VERSION_{cc.upper()}', '1'))
    ev_by = {}
    if os.path.exists(evfn):
        for line in open(evfn, encoding='utf-8'):
            e = json.loads(line); ev_by.setdefault((e['exchange'], e['ticker']), []).append(e)
    lei_legal_names = {}
    if M.get('alias_from_lei_record'):
        for lr in pond.read_jsonl_all(node, 'width0', 'lei_records.jsonl'):
            lid = lr.get('lei') or lr.get('key')
            if lid and lr.get('name'): lei_legal_names[lid] = (lr['name'], lr.get('src') or f'https://api.gleif.org/api/v1/lei-records/{lid}')
    wb = openpyxl.load_workbook(xlsx, read_only=True); n = 0; counts = {}
    seen = {}; dup_rows = []; line_rows = []; hand_rows = []; fold_rows = []   # FIX-02: fold_rows = the listing lines the fold takes by key
    # ALLOOLOO-FIX-01: a second row with the same exchange + symbol is never written over the first
    for tab, exs in M['tabs'].items():
        _alt = (M.get('alt_tabs') or {}).get(tab, tab)   # a drop assembled before the tab rule carries the official name (cut at 31)
        ws = next(wb[x] for x in (tab, tab[:31], _alt, _alt[:31]) if x in wb.sheetnames); it = ws.iter_rows(values_only=True); hdr = next(it)   # NODE-ROW (DAY ORDER 5): Excel caps a sheet name at 31 characters (The International Stock Exchange, National Stock Exchange of India)
        os.makedirs(os.path.join(OUT, 'records', node, exs), exist_ok=True); os.makedirs(os.path.join(OUT, 'events', node, exs), exist_ok=True)
        _rows = [dict(zip(hdr, row)) for row in it]; _drop = set(); _prior = {}; RC = M.get('repeat_column')
        if RC:   # ALLOOLOO-FIX-02 (CEO ruling 2026-11-28): two rows of one company that differ only in this column are one record; the value the latest read shows stands, the other rides as prior_values
            _g = {}
            for _i, _d in enumerate(_rows):
                if _d.get(M['ticker']): _g.setdefault(str(_d[M['ticker']]).strip(), []).append(_i)
            for _ix in _g.values():
                if len(_ix) < 2 or not all(str(_rows[_ix[0]].get(h)) == str(_rows[i].get(h)) for i in _ix[1:] for h in hdr if h != RC['column']): continue
                _w = next((i for i in _ix if str(_rows[i].get(RC['column']) or '').strip() in RC['stands']), None)
                if _w is None: continue   # neither row carries the standing value: left to the FIX-01 rule (a hand item), named
                for i in _ix:
                    if i != _w: _drop.add(i); _prior.setdefault(_w, []).append(_rows[i].get(RC['column']))
        for _i, d in enumerate(_rows):
            if not d.get(M['ticker']): continue
            t = str(d[M['ticker']]).strip(); key = f'{node}/{exs}/{t}'
            if _i in _drop: dup_rows.append(key); continue   # FIX-02: the same company's other row (counted in duplicate_rows)
            if key in seen:   # ALLOOLOO-FIX-01
                first = seen[key]; lc = M.get('line_column'); _diff = [h for h in hdr if str(first.get(h)) != str(d.get(h))]
                if all(str(first.get(h)) == str(d.get(h)) for h in hdr): dup_rows.append(key); continue
                if lc and d.get(lc) and str(d.get(lc)) != str(first.get(lc)) and all(str(first.get(h)) == str(d.get(h)) for h in hdr if h not in (lc, 'Gaps') and not str(h).startswith(lc)):
                    t = f"{t}.{str(d[lc]).strip()}"; key = f'{node}/{exs}/{t}'; line_rows.append(key)
                else:
                    j = 2
                    while f'{node}/{exs}/{t}.{j}' in seen: j += 1
                    t = f'{t}.{j}'; key = f'{node}/{exs}/{t}'; hand_rows.append(key)
                if lc and _diff and all(h in (lc, 'Listing date', 'Gaps') or str(h).startswith(lc) for h in _diff): fold_rows.append(key)   # FIX-02: a listing line of the record at this venue and symbol
            seen[key] = d; gaps = gaps_of(d.get('Gaps'))
            identity = {f: field(d, spec, gaps) for f, spec in M['fields'].items() if spec[0] in d}
            if _i in _prior:   # FIX-02: the value that did not stand, kept on the field with the same source
                _f = next((f for f, spec in M['fields'].items() if spec[0] == RC['column']), None)
                if _f and _f in identity: identity[_f]['prior_values'] = [{'value': x, 'source_url': identity[_f].get('source_url'), 'read_by': identity[_f].get('read_by'), 'note': RC['note']} for x in _prior[_i] if x not in (None, '') and str(x) != str(identity[_f].get('value'))]
            for f, col in M['second'].items():
                if f in identity and identity[f]['value'] is not None:
                    s2 = d.get(f'{col} second source'); r2 = d.get(f'{col} second read by')
                    if s2: identity[f]['second_source_url'] = str(s2).split('\n')[0]
                    if r2: identity[f]['second_read_by'] = r2
            aliases = []
            if d.get('Also known as'):
                names = [a.strip() for a in str(d['Also known as']).split(' | ')]; srcs = str(d.get('Alias source') or '').split('\n'); rbs = str(d.get('Alias read by') or '').split('\n')
                for i, a in enumerate(names):
                    if a: aliases.append({'value': a, 'source_url': srcs[i] if i < len(srcs) else None, 'read_by': rbs[i] if i < len(rbs) else None})
            # Euronext nodes (FIRDS names carry no legal suffix): the GLEIF legal name rides as a sourced alias so 'TotalEnergies SE' resolves
            lei_v = (identity.get('lei') or {}).get('value')
            if M.get('alias_from_lei_record') and lei_v and lei_v in lei_legal_names and nkey(lei_legal_names[lei_v][0]) != nkey(d[M['name']]) and not any(nkey(a['value']) == nkey(lei_legal_names[lei_v][0]) for a in aliases):
                aliases.append({'value': lei_legal_names[lei_v][0], 'source_url': lei_legal_names[lei_v][1], 'read_by': 'GLEIF LEI record (legal name)'})
            evs = sorted(ev_by.get((tab, t)) or ev_by.get((_alt, t), []), key=lambda e: e['date'], reverse=True)   # AZURE-01 (2026-11-19): events carry the official exchange name; a market with a tab name (tabs.json) is joined on it too
            rec = {'cmr': key, 'node': node, 'as_of': as_of, 'version': version, 'identity': identity, 'aliases': aliases, 'events_url': f'{host}/events/{exs}/{t}', 'event_count': len(evs), 'gaps': [{'field': f, 'reason': w} for f, w in gaps.items()]}
            json.dump(rec, open(os.path.join(OUT, 'records', node, exs, slug_ticker(t) + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            for _j in range(2, len(_prior.get(_i) or []) + 2):   # FIX-02: the FIX-01 address of the other row (<sym>.2 …) serves the one record (file only; not counted, not indexed)
                json.dump(rec, open(os.path.join(OUT, 'records', node, exs, slug_ticker(f'{t}.{_j}') + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            json.dump([{k2: e.get(k2) for k2 in ('date', 'event_type', 'title', 'rns_category', 'ch_filing_type', 'asx_category', 'price_sensitive', 'sgx_category', 'reference', 'category', 'language', 'wire', 'source', 'url', 'read_by', 'state', 'detail', 'second_source', 'second_read_by', 'period_end', 'statement_date', 'auditor_named', 'going_concern', 'extract_read_by', 'hkex_category', 'time_hkt', 'file_type') if e.get(k2) not in (None, '')} for e in evs],
                      open(os.path.join(OUT, 'events', node, exs, slug_ticker(t) + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            index['keys'].append(key); index['ticker'].setdefault(t.upper(), []).append(key)
            root = t.split('.')[0].upper()
            if root != t.upper(): index['ticker'].setdefault(root, []).append(key)
            for a in aliases: index['alias'].setdefault(nkey(a['value']), []).append(key)
            index['name'].setdefault(nkey(d[M['name']]), []).append(key)
            if identity.get('isin', {}).get('value'): index['isin'].setdefault(identity['isin']['value'].upper(), []).append(key)
            if identity.get('lei', {}).get('value'): index['lei'].setdefault(identity['lei']['value'].upper(), []).append(key)
            counts[exs] = counts.get(exs, 0) + 1; n += 1
    # Reference records beside the issuer records (Eurex on de-cm-kg, CEO go 2026-09-11): <cc>-ref-records.jsonl / <cc>-ref-events.jsonl in the latest
    # assembled drop. Same record shape, own exchange code; their ISINs are not indexed (an ISIN lookup resolves to the issuer, never to a derivative);
    # when a record names its underlying's CMR key, the issuer record gets the product list written on it with the same provenance.
    rp = pond.latest_assembled(node, f'{cc}-ref-records.jsonl'); ep = pond.latest_assembled(node, f'{cc}-ref-events.jsonl'); ref_ev = {}; by_under = {}; extra_ex = []
    if rp:
        print(node, 'reference inputs:', rp, '|', ep)
        if ep:
            for line in open(ep, encoding='utf-8'):
                e = json.loads(line); ref_ev.setdefault((e['exchange'], e['ticker']), []).append(e)
        for line in open(rp, encoding='utf-8'):
            r = json.loads(line); exs = r['exchange']; t = str(r['ticker']); key = r['cmr']
            if exs not in extra_ex: extra_ex.append(exs); os.makedirs(os.path.join(OUT, 'records', node, exs), exist_ok=True); os.makedirs(os.path.join(OUT, 'events', node, exs), exist_ok=True)
            evs = sorted(ref_ev.get((exs, t), []), key=lambda e: e['date'], reverse=True)
            rec = {'cmr': key, 'node': node, 'as_of': r.get('as_of') or as_of, 'version': r.get('version', 1), 'kind': r.get('kind'), 'identity': r['identity'], 'aliases': r.get('aliases', []), 'events_url': f'{host}/events/{exs}/{t}', 'event_count': len(evs), 'gaps': r.get('gaps', []), 'sources': r.get('sources')}
            # ISIN disambiguation (2026-10-27): a reference record is a derivative — it keeps its own identifiers and links to the primary listing by
            # `parent` (the underlying's CMR when the underlying ISIN is on the roster; RAILS\door\isin_parents.json names it when it sits on another node)
            ui = r['identity'].get('underlying_isin') or r['identity'].get('isin') or {}; uc = r['identity'].get('underlying_cmr') or {}
            rec['parent'] = {'cmr': uc.get('value'), 'relation': 'derivative', 'isin': ui.get('value'), 'source_url': uc.get('source_url') or ui.get('source_url'), 'read_by': uc.get('read_by') or ui.get('read_by'),
                             'rule': 'an ISIN resolves to the primary listing record; a derivative keeps its own identifiers and never answers an ISIN lookup on its own (2026-10-27)'}
            json.dump(rec, open(os.path.join(OUT, 'records', node, exs, slug_ticker(t) + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            json.dump([{k2: e.get(k2) for k2 in ('date', 'event_type', 'title', 'reference', 'category', 'language', 'wire', 'source', 'url', 'read_by', 'state', 'detail') if e.get(k2) not in (None, '')} for e in evs], open(os.path.join(OUT, 'events', node, exs, slug_ticker(t) + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            index['keys'].append(key); index['ticker'].setdefault(t.upper(), []).append(key)
            for a in rec['aliases']: index['alias'].setdefault(nkey(a['value']), []).append(key)
            nm = (r['identity'].get('name') or {}).get('value') or r.get('name')
            if nm: index['name'].setdefault(nkey(nm), []).append(key)
            u = (r['identity'].get('underlying_cmr') or {}).get('value')
            if u: by_under.setdefault(u, []).append({'cmr': key, 'product': t, 'name': nm, 'product_line': (r['identity'].get('product_line') or {}).get('value'), 'source_url': (r['identity'].get('underlying_cmr') or {}).get('source_url'), 'read_by': (r['identity'].get('underlying_cmr') or {}).get('read_by')})
            counts[exs] = counts.get(exs, 0) + 1; n += 1
            if evs: ev_by[(exs, t)] = evs
        for ucmr, prods in by_under.items():
            parts = ucmr.split('/'); fp = os.path.join(OUT, 'records', parts[0], parts[1], slug_ticker(parts[2]) + '.json')
            if not os.path.exists(fp): continue
            irec = json.load(open(fp, encoding='utf-8'))
            irec['identity']['eurex_products'] = {'value': ', '.join(p['product'] for p in prods), 'records': [p['cmr'] for p in prods], 'source_url': prods[0]['source_url'], 'read_by': prods[0]['read_by'], 'state': 'sourced', 'note': 'Eurex products whose underlying ISIN is this issuer (reference-data door)'}
            json.dump(irec, open(fp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(node, 'reference records', sum(counts.get(x, 0) for x in extra_ex), extra_ex, '| issuer records linked', len(by_under))
    if dup_rows or line_rows or hand_rows: print(node, 'FIX-01 rows sharing an exchange + symbol: identical (not loaded twice)', len(dup_rows), '| trading lines loaded apart', len(line_rows), '| other, loaded under .<n> (hand item)', len(hand_rows))
    facts_nodes[node] = {'as_of': as_of, 'version': version, 'records': n, 'records_by_exchange': counts, **({'duplicate_rows': len(dup_rows), 'duplicate_row_keys': sorted(set(dup_rows))} if dup_rows else {}), **({'hand_rows': hand_rows} if hand_rows else {}), **({'line_rows': fold_rows} if fold_rows else {}), 'events': sum(len(v) for v in ev_by.values()), 'issuers_with_events': len(ev_by), 'exchanges': list(M['tabs'].values()) + extra_ex}
    print(node, 'records', n, counts, '| events', facts_nodes[node]['events'], 'issuers with events', len(ev_by))
def main():
    want = [a for a in sys.argv[1:] if a in MAPS] or [cc for cc in MAPS if os.path.exists(os.path.join(ROOT, rf'CM-KG\ISSUERS\{cc}-issuers.xlsx'))]
    index = {'ticker': {}, 'isin': {}, 'lei': {}, 'alias': {}, 'name': {}, 'keys': []}; facts_nodes = {}
    for sub in ('records', 'events'): os.makedirs(os.path.join(OUT, sub), exist_ok=True)
    for cc in want: load_node(cc, index, facts_nodes)
    # facts.json is the estate's, not this run's: keep every node not loaded in this run from the previous file (a per-node sweep must not wipe the others' facts)
    _pf=os.path.join(OUT, 'facts.json')
    if os.path.exists(_pf):
        for _k,_v in (json.load(open(_pf, encoding='utf-8')).get('nodes') or {}).items():
            if _k not in facts_nodes: facts_nodes[_k]=_v
    json.dump(index, open(os.path.join(OUT, 'index.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    facts = {'as_of': max(v['as_of'] for v in facts_nodes.values()), 'records': sum(v['records'] for v in facts_nodes.values()), 'events': sum(v['events'] for v in facts_nodes.values()), 'nodes': facts_nodes,
             'source': 'public-record', 'operator': 'Allooloo Technologies Corp.', 'store': 'Cloudflare Workers Static Assets (one JSON per record and per issuer events)',
             'tools': ['resolve_issuer', 'get_record', 'list_events_since', 'list_aliases', 'list_nodes'], 'mcp': '/mcp (Streamable HTTP, JSON-RPC 2.0, no auth)'}
    json.dump(facts, open(os.path.join(OUT, 'facts.json'), 'w', encoding='utf-8'), indent=1)
    nodes = [{'node': f'{c}-cm-kg', 'country': nme, 'registry': f'{c}-cm-kg.org', 'door': DOORS.get(c, f'https://mcp.{c}-cm-kg.ai'), 'live': f'{c}-cm-kg' in facts_nodes, 'as_of': facts_nodes.get(f'{c}-cm-kg', {}).get('as_of'), 'records': facts_nodes.get(f'{c}-cm-kg', {}).get('records', 0), 'exchanges': facts_nodes.get(f'{c}-cm-kg', {}).get('exchanges', [])} for c, nme in NODES]
    json.dump(nodes, open(os.path.join(OUT, 'nodes.json'), 'w', encoding='utf-8'), indent=1)
    static_dir = os.path.join(ROOT, r'CM-KG\DOOR\static')
    if os.path.isdir(static_dir):
        for f in os.listdir(static_dir): shutil.copy(os.path.join(static_dir, f), os.path.join(OUT, f))
    # retire the pre-ORDER-010 flat layout (records/<EX>/…) once the node layout exists: the same records live under records/ca-cm-kg/
    for sub in ('records', 'events'):
        for ex in ('TSX', 'TSXV', 'CSE', 'CBOE-CANADA'):
            p = os.path.join(OUT, sub, ex)
            if os.path.isdir(p) and os.path.isdir(os.path.join(OUT, sub, 'ca-cm-kg', ex)): shutil.rmtree(p)
    nfiles = sum(len(fs) for _, _, fs in os.walk(OUT))
    # ORDER-024 (2026-09-18): the Workers static-assets file-cap check (20,000 per version, ORDER-010 Part A step 4) is struck — the Worker it guarded was deleted 2026-09-13; data/ now feeds the regional stores, which carry no such cap.
    print('index tickers', len(index['ticker']), 'isins', len(index['isin']), 'leis', len(index['lei']), '| files in data/', nfiles)
if __name__ == '__main__': main()
