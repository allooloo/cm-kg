// issuer-site.js — GETISSUER-PAGES-01 (CEO, 2026-11-27; Build Guide getissuer v1, sections 6 to 10): the market hosts of getissuer.ai, their own Worker (getissuer-pages).
//   <market>.getissuer.ai          the market page; one host per live roster market (the host label is the roster node's own, never a page address built from a code)
//   <market>.getissuer.ai/<EX>      an exchange page: that exchange's issuers
//   <market>.getissuer.ai/<key>     an issuer page; key = Legal Entity Identifier, else ISIN, else EXCHANGE-TICKER (never the issuer's name), fixed once chosen
// getissuer.ai itself, mcp. and agent. stay where they are (estate-pages and the router): this Worker has a route on each market host only.
// Every page is a render of the record: the page set (keys, lists, dates) is written by the page job (issuer-pages, its own store) from the signed record each
// market's node publishes; an issuer page reads that node's signed record at render, from the market's MCP address on the roster (list_nodes). No prices, no
// figure about use, no typed count: numbers are live tiles. The form posts to the form getissuer.ai already carries.
import { OPERATOR, CORPORATE, FORM, ROBOTS, esc, int, num, table, scale, page, html, text, headers } from './chrome.js';
import * as N2 from './nav02.js';
import { pageFile, withView } from './pagefiles.js';
import { fresh } from './sitemaps.js';   // ALLOOLOO-CACHE-01
import REG from './regulators-bom.json';   // GETISSUER-HISTORY-01 §6.5: each market's regulator as its Book of Markets chapter names it, with that chapter's source
const IRFORM = 'https://formspree.io/f/xljbklng';   // §6.4: the getissuer.ai investor relations form
const POWERED = `<p class="muted">Powered by <a href="https://getissuernews.ai/">getissuernews.ai</a></p>`;
const cleanUrl = u => (String(u || '').match(/https?:\/\/[^\s\[\]()<>"']+/) || [''])[0];   // §6.6: the source address only (no spaces, no bracketed identifier)
const SITE = 'getissuer.ai'; const HOME = `https://${SITE}/`; const ROUTER = 'https://mcp.getissuer.ai/mcp';
const KEYRING = 'https://allooloo.ai/.well-known/jwks.json'; const KID = 'allooloo-cmr-2026-10';
const UA = { 'user-agent': 'Allooloo estate (getissuer pages)', accept: 'application/json' };
const THE = new Set(['United Kingdom', 'United States', 'Netherlands', 'Cayman Islands', 'United Arab Emirates', 'Czech Republic']);
const the = c => (THE.has(c) ? 'the ' : '') + c;
const h2 = (id, t) => `<h2 id="${id}">${esc(t)}</h2>`;
const link = (u, t) => `<a href="${esc(u)}">${esc(t || String(u).replace(/^https:\/\//, '').replace(/\/$/, ''))}</a>`;
const big = n => (typeof n === 'number' && n > 0) ? n.toLocaleString('en-US') : '';
const meta = () => ({ node: 'getissuer', as_of: new Date().toISOString().slice(0, 10) });
const enc = k => encodeURIComponent(k).replace(/[!'()*]/g, c => '%' + c.charCodeAt(0).toString(16).toUpperCase());   // == the job's blob name (quote, safe '-_.~')

// ---------- the roster (list_nodes) and the page set (the job's own store, read-only SAS in the secret IP_STORE)
async function markets() {
  const nodes = (await N2.nodes().catch(() => [])).filter(n => n && n.live);
  return nodes.map(n => { const cc = String(n.node).split('-')[0]; return { cc, node: n.node, country: n.country, mcp: n.regional_door, base: String(n.regional_door || '').replace(/\/mcp\/?$/, ''), host: `${cc}.${SITE}` }; });
}
let STORE = null;
async function blob(env, path, ttl) {
  if (!STORE) { try { STORE = JSON.parse(env.IP_STORE); } catch (e) { return null; } }
  try {
    const r = await fetch(`${STORE.base}/${path.split('/').map(s => encodeURIComponent(s)).join('/')}?${STORE.sas}`, { cf: { cacheTtl: ttl == null ? 300 : ttl, cacheEverything: true }, signal: AbortSignal.timeout(9000) });
    if (r.status !== 200) return null;
    if (!path.endsWith('.gz')) return await r.json();
    const b = new Uint8Array(await r.arrayBuffer());   // raw gzip, or already decoded where the blob was stored with content-encoding gzip
    return JSON.parse(b[0] === 0x1f && b[1] === 0x8b ? await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).text() : new TextDecoder().decode(b));
  } catch (e) { return null; }
}
async function record(m, cmr) {   // the node's own signed record, as it serves it (GET /record/<EX>/<code>)
  const [, ex, code] = cmr.split('/');
  try { const r = await fetch(`${m.base}/record/${encodeURIComponent(ex)}/${encodeURIComponent(code)}`, { headers: UA, cf: { cacheTtl: 300, cacheEverything: true }, signal: AbortSignal.timeout(9000) }); return r.status === 200 ? await r.json() : null; } catch (e) { return null; }
}
async function cpFirm(m, lei) {   // getcounterparty.ai: the firm numbers this market's counterparty record holds for the same LEI (GET <market MCP>/counterparty/lei/<LEI>)
  if (!lei) return [];
  try { const r = await fetch(`${m.base}/mcp/counterparty/lei/${encodeURIComponent(lei)}`, { headers: UA, cf: { cacheTtl: 3600, cacheEverything: true }, signal: AbortSignal.timeout(6000) }); const j = r.status === 200 ? await r.json() : null; return (j && j.firm_numbers) || []; } catch (e) { return []; }
}

// ---------- the form (guide, section 8): the form getissuer.ai already carries (https://formspree.io/f/moeqzgll, hidden site = getissuer.ai)
function form(heading, pageUrl, hidden, sent) {
  const hid = Object.entries({ site: SITE, page: pageUrl, ...hidden }).map(([k, v]) => `<input type="hidden" name="${esc(k)}" value="${esc(v == null ? '' : v)}">`).join('');
  const next = pageUrl + (pageUrl.includes('?') ? '&' : '?') + 'sent=1#contact';
  return `<section class="sec contact"><h2 id="contact-h">${esc(heading)}</h2>${sent ? '<p class="lead"><strong>Thank you. We will reply to your work email.</strong></p>' : ''}
<form id="contact" action="${FORM}" method="POST" accept-charset="UTF-8">${hid}<input type="hidden" name="_subject" value="${esc(SITE)} contact"><input type="hidden" name="_next" value="${esc(next)}"><input type="text" name="_gotcha" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<label for="f-name">Name</label><input id="f-name" type="text" name="name" required autocomplete="name"><label for="f-company">Company</label><input id="f-company" type="text" name="company" required autocomplete="organization">
<label for="f-email">Work email</label><input id="f-email" type="email" name="email" required autocomplete="email"><label for="f-message">Message</label><textarea id="f-message" name="message" rows="5" required></textarea><button type="submit">Send</button></form></section>`;
}
function irForm(pageUrl, co, sent) {   // §6.4: one form, the same fields everywhere; the issuer fields are empty on market and exchange pages and on the home page
  const hid = { site: SITE, issuer_key: co.key || '', market: co.cc || '', page_url: pageUrl, _subject: `IR · ${co.name || 'a listed company'} · ${co.country || co.cc || ''}` };
  const next = pageUrl + (pageUrl.includes('?') ? '&' : '?') + 'sent=1#contact';
  return `<section class="sec contact"><h2 id="contact-h">Is this your company?</h2>${sent ? '<p class="lead"><strong>Thank you. We will reply to your work email.</strong></p>' : ''}
<p>${co.name ? `For the investor relations team at ${esc(co.name)}.` : 'For the investor relations team at a listed company.'}</p>
<form id="contact" action="${IRFORM}" method="POST" accept-charset="UTF-8">${Object.entries(hid).map(([k, v]) => `<input type="hidden" name="${esc(k)}" value="${esc(v)}">`).join('')}<input type="hidden" name="_next" value="${esc(next)}"><input type="text" name="_gotcha" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<label for="f-name">Name</label><input id="f-name" type="text" name="name" required autocomplete="name"><label for="f-company">Company</label><input id="f-company" type="text" name="company" required autocomplete="organization">
<label for="f-email">Work email</label><input id="f-email" type="email" name="email" required autocomplete="email"><label for="f-message">Message</label><textarea id="f-message" name="message" rows="5" required></textarea><button type="submit">Send</button></form></section>`;
}
const exampleCall = cmr => `<pre>${esc(JSON.stringify({ name: 'get_record', arguments: { identifier: cmr } }))}</pre>`;

// ---------- a market page (guide 6.3)
async function marketPage(env, m, u, F) {
  const base = `https://${m.host}/`; const q = (u.searchParams.get('q') || '').trim().slice(0, 120); const pg = Math.max(1, parseInt(u.searchParams.get('page') || '1', 10) || 1);
  let rows = [], pages = 1;
  if (F && q) { const S = await blob(env, `${m.cc}/search.json.gz`, 600) || []; const n = q.toLowerCase(); rows = S.filter(r => r.some(x => String(x || '').toLowerCase().includes(n))).slice(0, 100).map(r => [r[0], r[1], r[3].replace(/ /g, ' · ').replace(/:/g, ': ')]); }
  else if (F) { const P = await blob(env, `${m.cc}/list/all/${pg}.json`); if (P) { rows = P.rows; pages = P.pages; } }
  const tiles = F ? scale([[big(F.issuers), 'issuer pages', `live, as of ${esc(F.lastmod || '')}`, 'issuer'], [F.exchanges.length ? String(F.exchanges.length) : '', 'exchanges', 'live', 'ring']]) : '';
  const exRows = F ? F.exchanges.map(x => [link(base + enc(x.code), x.name), `<code>${esc(x.code)}</code>`, `<strong>${big(x.issuers)}</strong> issuer pages`]) : [];
  const pager = !q && pages > 1 ? `<p class="muted">Page ${int(pg)} of ${int(pages)} · ${pg > 1 ? link(base + (pg - 1 > 1 ? '?page=' + (pg - 1) : ''), 'previous') + ' · ' : ''}${pg < pages ? link(base + '?page=' + (pg + 1), 'next') : ''}</p>` : '';
  const body = `<p class="kicker">ISSUER RECORD · ${esc(m.country.toUpperCase())}</p>
<p class="mono accent"><code>${esc(m.host)}</code></p>
<p class="lead"><strong>The listed companies of ${esc(the(m.country))}, as held on the Allooloo issuer record.</strong></p>
${tiles}
${h2('exchanges', 'Exchanges')}${exRows.length ? table(['exchange', 'code', 'issuer pages'], exRows) : '<p class="muted">No exchange is held for this market yet.</p>'}
${h2('issuers', 'Issuers')}<form class="search" action="${esc(base)}" method="GET"><label for="q">Find by name, ticker or identifier</label><input id="q" type="search" name="q" value="${esc(q)}"><button type="submit">Find</button></form>
${rows.length ? `<div class="wrap">${table(['legal name', 'key', 'exchange and ticker'], rows.map(r => [link(base + enc(r[0]), r[1]), `<code>${esc(r[0])}</code>`, esc(r[2])]))}</div>` : `<p class="muted">${q ? 'No issuer found for that name, ticker or identifier.' : 'No issuers are held for this market yet.'}</p>`}${pager}
${h2('agents', 'For agents')}${num(1, [`This market's MCP: ${link(m.mcp)}`, `The router: ${link(ROUTER)}`, `One call (an example from this market's record): ${exampleCall(F && F.example ? F.example : `${m.node}/<EXCHANGE>/<code>`)}`])}
${h2('more', 'More')}<p>${link(`https://sm-eco-10060.org/market/${m.cc}/`, "This market's chapter in the Book of Markets")} · ${link(`https://${m.cc}.getcounterparty.ai/`, "This market's counterparty page")} · ${link(`https://getresearch.ai/${m.cc}`, "This market's research page")} · ${link(HOME, 'All markets')}</p>
${irForm(base, { cc: m.cc, country: m.country }, u.searchParams.get('sent') === '1')}`;
  return html(page({ host: m.host, title: `${m.country} — issuer record · Allooloo`, desc: `The listed companies of ${the(m.country)}, as held on the Allooloo issuer record. Read by any agent over MCP.`, h1: m.country, body, eyebrow: `Issuer record · ${m.country}`, state: 'live', path: '/', nocurrent: true }), meta());
}

// ---------- an exchange page
async function exchangePage(env, m, x, u) {
  const base = `https://${m.host}/`; const addr = base + enc(x.code); const pg = Math.max(1, parseInt(u.searchParams.get('page') || '1', 10) || 1);
  const P = await blob(env, `${m.cc}/list/x-${x.code}/${pg}.json`); const rows = (P && P.rows) || []; const pages = (P && P.pages) || 1;
  const pager = pages > 1 ? `<p class="muted">Page ${int(pg)} of ${int(pages)} · ${pg > 1 ? link(addr + (pg - 1 > 1 ? '?page=' + (pg - 1) : ''), 'previous') + ' · ' : ''}${pg < pages ? link(addr + '?page=' + (pg + 1), 'next') : ''}</p>` : '';
  const body = `<p class="kicker">ISSUER RECORD · ${esc(m.country.toUpperCase())} · ${esc(x.code)}</p>
<p class="mono accent"><code>${esc(addr.replace(/^https:\/\//, ''))}</code></p>
<p class="lead"><strong>The issuers listed on ${esc(x.name)}, as held on the Allooloo issuer record for ${esc(the(m.country))}.</strong></p>
${scale([[big(x.issuers), 'issuer pages', `live, as of ${esc(x.lastmod || '')}`, 'issuer']])}
${rows.length ? `<div class="wrap">${table(['legal name', 'key', 'exchange and ticker'], rows.map(r => [link(base + enc(r[0]), r[1]), `<code>${esc(r[0])}</code>`, esc(r[2])]))}</div>` : '<p class="muted">No issuers are held for this exchange.</p>'}${pager}
<p class="muted">${link(base, `All issuer pages for ${m.country}`)}</p>
${irForm(addr, { cc: m.cc, country: m.country }, u.searchParams.get('sent') === '1')}`;
  return html(page({ host: m.host, title: `${x.name} — issuer record · ${m.country}`, desc: `The issuers listed on ${x.name}, as held on the Allooloo issuer record for ${the(m.country)}.`, h1: x.name, body, eyebrow: `Issuer record · ${m.country}`, state: 'live', path: '/' + enc(x.code), nocurrent: true }), meta());
}

// ---------- an issuer page (guide 6.4)
const FILING_FIELDS = [   // the record's own fields that name a filing system or register entry, shown under the record's own field name; nothing is added
  'edgar_filer_page', 'cik', 'filer_category', 'sedar_profile', 'sedi_link', 'nsm_link', 'companies_house_profile', 'companies_house_number', 'accounts_filing', 'amf_bdif_link', 'afm_register_link', 'kvk_link',
  'edinet_code', 'dart_corp_code', 'sgxnet_link', 'acra_link', 'asx_announcements_link', 'asic_link', 'zefix_excerpt', 'register_link', 'infogreffe_link', 'register_authority', 'register_id', 'annual_report'];
const LABEL = f => f.replace(/_/g, ' ').replace(/\b(edgar|cik|sedar|sedi|nsm|amf|bdif|afm|kvk|edinet|dart|sgxnet|acra|asx|asic|zefix)\b/g, s => s.toUpperCase()).replace(/^./, c => c.toUpperCase());
const yearOf = v => { const t = `${(v && (v.period || v.period_end || v.fiscal_year || v.report_year)) || ''} ${(v && v.value) || ''}`; const m = t.match(/20\d\d/); return m ? m[0] : ''; };
const dateOf = v => String((v && (v.filed || v.filing_date || v.date || v.read_at)) || '').slice(0, 10);
const fieldVal = (v, f) => { const x = v && v.value; if (!/^https?:\/\//.test(String(x || ''))) return esc(x);   // §6.6: every link gets a label, never a bare or cut address
  const lab = f === 'annual_report' ? `Annual report ${yearOf(v)}${dateOf(v) ? ', filed ' + dateOf(v) : ''}`.replace('Annual report ,', 'Annual report,') : `${LABEL(f || 'link')}${dateOf(v) ? ', read ' + dateOf(v) : ''}`;
  return link(cleanUrl(x) || x, lab.trim()); };
const srcOf = v => v && cleanUrl(v.source_url) ? ` <span class="muted">· ${link(cleanUrl(v.source_url), 'source')}${v.state ? ' · ' + esc(v.state) : ''}</span>` : (v && v.state ? ` <span class="muted">· ${esc(v.state)}${v.read_by ? ' · ' + esc(String(v.read_by).slice(0, 80)) : ''}</span>` : '');
function notHeld(m, key, u, why) {
  const addr = `https://${m.host}/${enc(key)}`;
  return new Response(page({ host: m.host, title: `Not held — issuer record · ${m.country}`, desc: 'No issuer with this key is held for this market.', h1: 'Not held', eyebrow: `Issuer record · ${m.country}`, state: 'record', path: '/' + enc(key), nocurrent: true,
    body: `<p class="lead"><strong>No issuer with the key <code>${esc(key)}</code> is held for ${esc(the(m.country))}.</strong></p><p>${esc(why || 'An issuer is found by its Legal Entity Identifier, else its ISIN, else its exchange and ticker.')} ${link(`https://${m.host}/`, `All issuer pages for ${m.country}`)}</p>${form('Questions', addr, { market: m.cc, key }, u.searchParams.get('sent') === '1')}` }),
    { status: 404, headers: headers(meta(), { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'public, max-age=60' }) });
}
async function issuerPage(env, m, key, u) {
  const D = await blob(env, `${m.cc}/i/${enc(key)}.json`, 300); const addr = `https://${m.host}/${enc(key)}`;
  if (!D) return notHeld(m, key, u);
  if (D.status === 'merged' && D.alias_of) return new Response(null, { status: 301, headers: { location: `https://${m.host}/${enc(D.alias_of)}`, 'cache-control': 'public, max-age=3600' } });
  if (D.status === 'moved') return html(page({ host: m.host, title: `${D.name || key} — issuer record · ${m.country}`, desc: `The page of ${D.name || key} is on its home market's record, ${D.home_country}.`, h1: D.name || key, eyebrow: `Issuer record · ${m.country}`, state: 'record', path: '/' + enc(key), nocurrent: true,
    body: `<p class="kicker">ISSUER RECORD · ${esc(m.country.toUpperCase())}</p><p class="mono accent"><code>${esc(addr.replace(/^https:\/\//, ''))}</code></p><p class="lead"><strong>Since ${esc(D.since)}, the page of ${esc(D.name || key)} is on the record of its home market, ${esc(the(D.home_country))}.</strong></p><p>${link(`https://${D.home_host}/?q=${encodeURIComponent(key)}`, `Find it on ${D.home_host}`)} · ${link(`https://${m.host}/`, `All issuer pages for ${m.country}`)}</p>${form('Is this your company?', addr, { market: m.cc, key }, u.searchParams.get('sent') === '1')}` }), meta());
  if (D.status === 'left') return html(page({ host: m.host, title: `${D.name || key} — no longer listed · ${m.country}`, desc: `${D.name || key} is no longer on the Allooloo issuer record for ${the(m.country)}.`, h1: D.name || key, eyebrow: `Issuer record · ${m.country}`, state: 'record', path: '/' + enc(key), nocurrent: true,
    body: `<p class="kicker">ISSUER RECORD · ${esc(m.country.toUpperCase())}</p><p class="mono accent"><code>${esc(addr.replace(/^https:\/\//, ''))}</code></p><p class="lead"><strong>${esc(D.name || key)} is no longer listed on the record for ${esc(the(m.country))}. It left the record on ${esc(D.left_on)}.</strong></p><p>This address is kept and is not reused. ${link(`https://${m.host}/`, `All issuer pages for ${m.country}`)}</p>${form('Is this your company?', addr, { market: m.cc, key }, u.searchParams.get('sent') === '1')}` }), meta());
  const recs = (await Promise.all(D.listings.map(l => record(m, l.cmr)))); const R = recs.find(Boolean);
  if (!R) return notHeld(m, key, u, "This market's record did not answer just now; read it over MCP.");
  const I = R.identity || {}; const name = (I.name && I.name.value) || D.name; const read = recs.filter(Boolean).map(r => r.as_of).sort().pop() || D.read;
  const firms = await cpFirm(m, D.lei);
  const listRows = D.listings.map((l, i) => { const r = recs[i] || {}; const x = r.identity || {}; return [esc(l.ex), `<code>${esc(l.ticker)}</code>`, esc((x.exchange && x.exchange.value) || l.exname || ''), x.ticker ? srcOf(x.ticker) : '']; });
  const leiF = I.lei && I.lei.value ? `<code>${esc(I.lei.value)}</code>${srcOf(I.lei)}` : 'not held';
  const isinF = D.listings.length > 1 ? (D.isins.length ? D.isins.map(x => `<code>${esc(x)}</code>`).join(' · ') + srcOf(I.isin) : 'not held') : (I.isin && I.isin.value ? `<code>${esc(I.isin.value)}</code>${srcOf(I.isin)}` : 'not held');
  const held = v => v && v.value != null && v.value !== '' && v.value !== 'None';
  const reg = REG[m.cc] || {};
  const filings = [['Regulator', reg.name ? (cleanUrl(reg.source) ? `${esc(reg.name)} <span class="muted">· ${link(cleanUrl(reg.source), 'Book of Markets source')}</span>` : esc(reg.name)) : '']].filter(x => x[1])
    .concat(FILING_FIELDS.filter(f => held(I[f])).map(f => [LABEL(f), fieldVal(I[f], f) + srcOf(I[f])]));
  const audY = I.auditor ? (yearOf(I.auditor) || yearOf(I.annual_report) || String((I.accounts_period_end && I.accounts_period_end.value) || '').slice(0, 4)) : '';
  const aud = held(I.auditor) ? [['Auditor', esc(I.auditor.value) + (audY ? ` <span class="muted">· from the ${esc(audY)} report</span>` : '') + srcOf(I.auditor)]] : [];
  const company = [['Sector', I.sector], ['Jurisdiction', I.jurisdiction || I.incorporation_jurisdiction], ['Head office', I.hq_city || I.head_office], ['Transfer agent', I.transfer_agent || I.registrar]].filter(([, v]) => held(v)).map(([k, v]) => [k, esc(v.value) + srcOf(v)]);
  const Hh = D.history; const listedY = Hh && Hh.listed ? String(Hh.listed).slice(0, 4) : '';
  const yrs = Hh ? Object.entries(Hh.years).filter(([y]) => !listedY || y >= listedY).sort((a, b) => b[0].localeCompare(a[0])) : [];
  const F0 = await blob(env, `${m.cc}/facts.json`, 300); const dep = (F0 && F0.history_depth) || {};
  const part = yrs.map(([y]) => y).filter(y => dep[y] && dep[y].read_from && dep[y].read_from > `${y}-01-01`).sort();
  const partLine = part.length ? `<p class="muted">${esc(part[0])}${part.length > 1 ? '–' + esc(part[part.length - 1]) : ''} read from ${esc(dep[part[0]].read_from)}, ${esc((dep[part[0]].sources || []).join(', ') || dep[part[0]].archive || 'the record')}.</p>` : '';
  const histSec = yrs.length ? `${h2('on-record', 'Disclosures on record')}${table(['year', 'company releases', 'statutory filings', 'insider and holder filings'], yrs.map(([y, v]) => [link(`${addr}/${y}`, y), String(v.company_releases || 0), String(v.statutory_filings || 0), String(v.insider_and_holder_filings || 0)]))}${partLine}
<p class="muted">Sources: ${Hh.sources.map(z => `${esc(z[1])} (${esc(String(z[2]).slice(0, 4))}${String(z[3]).slice(0, 4) !== String(z[2]).slice(0, 4) ? '–' + esc(String(z[3]).slice(0, 4)) : ''})`).join(' · ')}</p>${POWERED}` : '';
  const dis = Hh ? Hh.latest.map(e => [esc(e.date), e.url ? link(cleanUrl(e.url) || e.url, e.title || 'the disclosure') : esc(e.title), esc(e.type || ''), esc(e.source || '')])
                 : (D.latest || []).map(e => [esc(e.date), e.url ? link(cleanUrl(e.url) || e.url, e.title || 'the disclosure') : esc(e.title), '', esc(e.source || '')]);
  const more = [D.listings.find(l => l.research) ? link(`https://getresearch.ai/${m.cc}/${D.listings.find(l => l.research).ex}/${encodeURIComponent(D.listings.find(l => l.research).code)}`, 'Its research page on getresearch.ai') : ''].concat(firms.map(n => link(`https://${m.cc}.getcounterparty.ai/${encodeURIComponent(n)}`, `Its firm page on getcounterparty.ai (${n})`))).filter(Boolean);
  const body = `<p class="kicker">ISSUER RECORD · ${esc(m.country.toUpperCase())}</p>
<p class="mono accent"><code>${esc(addr.replace(/^https:\/\//, ''))}</code></p>
<p class="lead"><strong>This is the record of ${esc(name)}, a company listed in ${esc(the(m.country))}, read on ${esc(read)}.</strong></p>${D.native ? `<p class="muted">In its own script: ${esc(D.native)}</p>` : ''}
${company.length ? h2('company', 'Company') + `<dl>${company.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join('')}</dl>` : ''}
${h2('listings', 'Listings')}${table(['exchange', 'ticker', 'as the exchange names it', 'source'], listRows)}
${h2('identifiers', 'Identifiers')}<p>Legal Entity Identifier: ${leiF}. ISIN: ${isinF}.</p>
${histSec}
${h2('disclosures', 'Latest disclosures')}${dis.length ? table(['date', 'disclosure', 'type', 'source'], dis) + (Hh ? POWERED : '') : '<p class="muted">The record holds no dated disclosure for this issuer.</p>'}
${h2('filings', 'Filings')}${filings.length || aud.length ? `<dl>${filings.concat(aud).map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join('')}</dl>` : '<p class="muted">The record holds no filing system or auditor for this issuer.</p>'}
${h2('source', 'Source')}<p>Every line above was read from the source linked beside it, on the date shown. If the source and this page differ, the source is right. Artificial intelligence makes mistakes; read the source.</p>
${h2('about', 'About this record')}<p>This record is published by ${link(CORPORATE + '/', OPERATOR)} from public sources. It is not a statement by ${esc(name)}, and it does not show any dealing between ${esc(name)} and Allooloo.</p>
${more.length ? h2('more', 'More') + `<p>${more.join(' · ')}</p>` : ''}
${h2('agents', 'For agents')}${num(1, [`The call that returns this record${D.listings.length > 1 ? ' (one per listing)' : ''}: ${D.listings.map(l => exampleCall(l.cmr)).join('')}`, `Signature key id: <code>${esc((R.signature && R.signature.kid) || D.kid || KID)}</code> · keys: ${link(KEYRING)}`, `This market's MCP: ${link(m.mcp)} · the router: ${link(ROUTER)}`])}
<p class="muted">${link(`https://${m.host}/`, `All issuer pages for ${m.country}`)}</p>
${irForm(addr, { cc: m.cc, key, name, country: m.country }, u.searchParams.get('sent') === '1')}`;
  return html(page({ host: m.host, title: `${name} — issuer record · ${m.country}`, desc: `The record of ${name}, a company listed in ${the(m.country)}, read on ${read}.`, h1: name, body, eyebrow: `Issuer record · ${m.country}`, state: 'record', path: '/' + enc(key), nocurrent: true }), meta());
}

// ---------- a year page (§6.3): every company release and statutory filing of the year, then insider and holder filings; 500 a page
async function yearPage(env, m, key, year, u) {
  const pg = Math.max(1, parseInt(u.searchParams.get('page') || '1', 10) || 1); const addr = `https://${m.host}/${enc(key)}/${year}`;
  const Y = await blob(env, `${m.cc}/y/${enc(key)}/${year}/${pg}.json`, 300);
  if (!Y) return notHeld(m, `${key}/${year}`, u, 'No year of disclosures is held at this address.');
  const row = x => [esc(x.date), (x.links && x.links[0] && x.links[0].u) ? link(cleanUrl(x.links[0].u) || x.links[0].u, x.title || 'the disclosure') : esc(x.title), esc(x.type || ''), (x.links || []).map(l => l.u ? link(cleanUrl(l.u) || l.u, l.f || 'source') : esc(l.f || '')).join(' · ')];
  const main = Y.items.filter(x => x.class !== 'insider'), ins = Y.items.filter(x => x.class === 'insider');
  const pager = Y.pages > 1 ? `<p class="muted">Page ${int(pg)} of ${int(Y.pages)} · ${pg > 1 ? link(addr + (pg - 1 > 1 ? '?page=' + (pg - 1) : ''), 'previous') + ' · ' : ''}${pg < Y.pages ? link(addr + '?page=' + (pg + 1), 'next') : ''}</p>` : '';
  const c = Y.counts || {};
  const body = `<p class="kicker">ISSUER RECORD · ${esc(m.country.toUpperCase())} · ${esc(year)}</p>
<p class="mono accent"><code>${esc(addr.replace(/^https:\/\//, ''))}</code></p>
<p class="lead"><strong>The disclosures of ${esc(Y.name)} in ${esc(year)}, as held on the record for ${esc(the(m.country))}.</strong></p>
<p>Company releases ${String(c.company_releases || 0)} · statutory filings ${String(c.statutory_filings || 0)} · insider and holder filings ${String(c.insider_and_holder_filings || 0)}</p>
${h2('disclosures', 'Company releases and statutory filings')}${main.length ? table(['date', 'disclosure', 'type', 'sources'], main.map(row)) : '<p class="muted">None on this page.</p>'}
${ins.length ? h2('insider', 'Insider and holder filings') + table(['date', 'filing', 'type', 'sources'], ins.map(row)) : ''}${pager}${POWERED}
<p class="muted">${link(`https://${m.host}/${enc(key)}`, `The record of ${Y.name}`)} · ${link(`https://${m.host}/`, `All issuer pages for ${m.country}`)}</p>
${irForm(addr, { cc: m.cc, key, name: Y.name, country: m.country }, u.searchParams.get('sent') === '1')}`;
  return html(page({ host: m.host, title: `${Y.name} — disclosures ${year} · ${m.country}`, desc: `The disclosures of ${Y.name} in ${year}, as held on the Allooloo issuer record for ${the(m.country)}.`, h1: `${Y.name} · ${year}`, body, eyebrow: `Issuer record · ${m.country}`, state: 'record', path: `/${enc(key)}/${year}`, nocurrent: true }), meta());
}

// ---------- the market host's own llms.txt: what this host holds, with the live issuer-page count and its date (add-on, 2026-11-28)
function hostLlms(m, F) {
  const base = `https://${m.host}/`;
  return [`# ${m.host} — issuer pages of ${the(m.country)} (getissuer.ai, Allooloo)`, '',
    `> One page per listed issuer of ${the(m.country)} on the Allooloo issuer record, on this host only, each generated from the record this market's node signs. A page carries the issuer's listings, identifiers, filings, latest dated disclosures and the MCP call that returns its signed record. No prices.`, '',
    '## What this host holds (live, read from the page set at this request)',
    F ? `- issuer pages: ${F.issuers} (as of ${F.lastmod})` : '- issuer pages: not generated yet',
    F ? `- exchanges: ${F.exchanges.map(x => `${x.code} (${x.issuers} issuer pages)`).join(', ')}` : '', '',
    '## Addresses', `- Market page: ${base}`, `- Exchange page: ${base}<EXCHANGE> (e.g. ${base}${F && F.exchanges[0] ? F.exchanges[0].code : '<EXCHANGE>'})`,
    `- Issuer page: ${base}<key> — key = Legal Entity Identifier, else ISIN, else EXCHANGE-TICKER; never the issuer's name`, `- Sitemap: ${base}sitemap.xml`, '',
    '## MCP', `- This market's MCP: ${m.mcp}`, `- The router: ${ROUTER}`, `- The call: get_record {"identifier":"${F && F.example ? F.example : m.node + '/<EXCHANGE>/<code>'}"}`, `- Agent card and MCP server card: ${HOME}.well-known/agent-card.json · ${HOME}mcp.json`, '',
    '## Contact', `- The form on every page of this host (${FORM})`, `- ${OPERATOR}, ${CORPORATE}/`, ''].filter(x => x !== null).join('\n');
}

// ---------- the Worker
const xml = body => new Response(body, { headers: headers(meta(), { 'content-type': 'application/xml; charset=utf-8', 'cache-control': 'public, max-age=3600' }) });
const robots = host => ROBOTS(host).replace(/\nAgentmap:.*\n/, '\n').replace(/# llms\.txt: .*/, `# llms.txt: ${HOME}llms.txt`);
const POINTERS = ['/.well-known/agent-card.json', '/.well-known/agent.json', '/mcp.json', '/.well-known/mcp.json', '/.well-known/mcp/server-card.json', '/.well-known/security.txt', '/llms-full.txt', '/facts.json', '/docs', '/.well-known/jwks.json', '/.well-known/ard.json', '/.well-known/ai-catalog.json', '/.well-known/api-catalog'];
async function route(request, env, ctx) {
  const u = new URL(request.url); const host = u.hostname.toLowerCase(); const p = u.pathname.replace(/\/+$/, '') || '/';
  const pf = pageFile(request); if (pf) return pf;
  if (request.method !== 'GET' && request.method !== 'HEAD') return new Response('method not allowed', { status: 405, headers: { allow: 'GET, HEAD' } });
  if (/\.(ico|png|svg|webmanifest|css|js)$/.test(p) && env.ASSETS) { const a = await env.ASSETS.fetch(new Request(new URL(p, 'https://assets.local'), request)); if (a.status === 200) return a; }
  if (!host.endsWith('.' + SITE)) return Response.redirect(HOME, 302);
  const cc = host.slice(0, -(SITE.length + 1)); const ms = await markets(); const m = ms.find(x => x.cc === cc);
  if (!m) return Response.redirect(HOME, 302);   // a host that is not a live roster market
  if (POINTERS.includes(p)) return new Response(null, { status: 301, headers: { location: `https://${SITE}${p}`, 'cache-control': 'public, max-age=3600' } });   // one agent card, one MCP server card: getissuer.ai's
  if (p === '/robots.txt') return text(robots(host), meta());
  const F = await blob(env, `${cc}/facts.json`, 300);
  if (p === '/llms.txt') return text(hostLlms(m, F), meta(), 'text/plain; charset=utf-8');
  if (p === '/sitemap.xml') { const n = (F && F.sitemaps) || 0; const lm = (F && F.sitemap_lastmods) || [];
    return xml(`<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><sitemap><loc>https://${host}/sitemap-0.xml</loc>${F && F.lastmod ? `<lastmod>${F.lastmod}</lastmod>` : ''}</sitemap>${Array.from({ length: n }, (_, i) => `<sitemap><loc>https://${host}/sitemap-${i + 1}.xml</loc>${lm[i] ? `<lastmod>${lm[i]}</lastmod>` : ''}</sitemap>`).join('')}</sitemapindex>\n`); }
  const sm = /^\/sitemap-(\d+)\.xml$/.exec(p);
  if (sm) { const L = await blob(env, `${cc}/sitemap/${parseInt(sm[1], 10)}.json`, 3600); if (!L) return new Response('not found', { status: 404 });
    return xml(`<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${L.map(([path, d]) => `<url><loc>https://${host}${esc(path)}</loc><lastmod>${esc(d)}</lastmod></url>`).join('')}</urlset>\n`); }
  const isPage = !/\.(json|txt|xml)$/.test(p) && !p.startsWith('/.well-known/');
  if (isPage) await Promise.all([N2.doorCheck(ctx), N2.deskCheck(ctx)]);   // the footer's live rows, as on every Allooloo site
  if (p === '/') return marketPage(env, m, u, F);
  const yp = /^\/([^/]+)\/(20\d\d)$/.exec(u.pathname.replace(/\/+$/, ''));
  if (yp) { let k0; try { k0 = decodeURIComponent(yp[1]); } catch (e) { k0 = yp[1]; } return yearPage(env, m, k0, yp[2], u); }   // §6.3
  let key; try { key = decodeURIComponent(u.pathname.slice(1)); } catch (e) { key = u.pathname.slice(1); }
  const x = F && F.exchanges.find(e => e.code === key); if (x) return exchangePage(env, m, x, u);
  return issuerPage(env, m, key, u);
}
// The estate's content policy lets a form post to formspree.io and allooloo.io; this site's forms also come back to its own hosts (the search is a GET to the
// market host; the contact form returns to the page): those hosts are added to form-action here. Nothing else in the policy changes.
function formAction(r) {
  const c = r.headers.get('Content-Security-Policy'); if (!c || !c.includes('form-action ')) return r;
  const h = new Headers(r.headers); h.set('Content-Security-Policy', c.replace('form-action ', `form-action 'self' https://${SITE} https://*.${SITE} `));
  return new Response(r.body, { status: r.status, statusText: r.statusText, headers: h });
}
export default { async fetch(request, env, ctx) { const r = fresh(request, formAction(await route(request, env, ctx))); return request.method === 'GET' ? withView(r) : r; } };
