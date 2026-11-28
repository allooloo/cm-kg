r"""patch_worker.py — GETISSUER-HISTORY-01 §6 on the market hosts' Worker (CM-KG\ESTATE\worker\issuer-site.js): the company page in the guide's order (6.1),
the history line by year with its year pages (6.2, 6.3), the investor relations form (6.4: formspree xljbklng, hidden site / issuer_key / market / page_url /
_subject / _gotcha) on company, year, exchange and market pages, the regulator from the Book of Markets (6.5) and the clean-ups of 6.6 (labelled links, the
source address only, "For agents" from 1, the auditor's report year). "Powered by getissuernews.ai" under every disclosure section (§7). .pre copy beside."""
import os, shutil
P = r'C:\ALLOOLOO\CM-KG\ESTATE\worker\issuer-site.js'; pre = P[:-3] + '.pre-history01-2026-11-28.js'
if not os.path.exists(pre): shutil.copy2(P, pre)
s = open(P, encoding='utf-8').read()
def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:100]); s = s.replace(a, b, 1)
rep("import { fresh } from './sitemaps.js';   // ALLOOLOO-CACHE-01", """import { fresh } from './sitemaps.js';   // ALLOOLOO-CACHE-01
import REG from './regulators-bom.json';   // GETISSUER-HISTORY-01 §6.5: each market's regulator as its Book of Markets chapter names it, with that chapter's source
const IRFORM = 'https://formspree.io/f/xljbklng';   // §6.4: the getissuer.ai investor relations form
const POWERED = `<p class="muted">Powered by <a href="https://getissuernews.ai/">getissuernews.ai</a></p>`;
const cleanUrl = u => (String(u || '').match(/https?:\\/\\/[^\\s\\[\\]()<>"']+/) || [''])[0];   // §6.6: the source address only (no spaces, no bracketed identifier)""")
# the investor relations form (6.4)
rep("const exampleCall = cmr =>", """function irForm(pageUrl, co, sent) {   // §6.4: one form, the same fields everywhere; the issuer fields are empty on market and exchange pages and on the home page
  const hid = { site: SITE, issuer_key: co.key || '', market: co.cc || '', page_url: pageUrl, _subject: `IR · ${co.name || 'a listed company'} · ${co.country || co.cc || ''}` };
  const next = pageUrl + (pageUrl.includes('?') ? '&' : '?') + 'sent=1#contact';
  return `<section class="sec contact"><h2 id="contact-h">Is this your company?</h2>${sent ? '<p class="lead"><strong>Thank you. We will reply to your work email.</strong></p>' : ''}
<p>${co.name ? `For the investor relations team at ${esc(co.name)}.` : 'For the investor relations team at a listed company.'}</p>
<form id="contact" action="${IRFORM}" method="POST" accept-charset="UTF-8">${Object.entries(hid).map(([k, v]) => `<input type="hidden" name="${esc(k)}" value="${esc(v)}">`).join('')}<input type="hidden" name="_next" value="${esc(next)}"><input type="text" name="_gotcha" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<label for="f-name">Name</label><input id="f-name" type="text" name="name" required autocomplete="name"><label for="f-company">Company</label><input id="f-company" type="text" name="company" required autocomplete="organization">
<label for="f-email">Work email</label><input id="f-email" type="email" name="email" required autocomplete="email"><label for="f-message">Message</label><textarea id="f-message" name="message" rows="5" required></textarea><button type="submit">Send</button></form></section>`;
}
const exampleCall = cmr =>""")
rep("${h2('agents', 'For agents')}${num(3, [`This market's MCP: ${link(m.mcp)}`", "${h2('agents', 'For agents')}${num(1, [`This market's MCP: ${link(m.mcp)}`")
rep("${form('Questions', base, { market: m.cc }, u.searchParams.get('sent') === '1')}`;", "${irForm(base, { cc: m.cc, country: m.country }, u.searchParams.get('sent') === '1')}`;")
rep("${form('Questions', addr, { market: m.cc, exchange: x.code }, u.searchParams.get('sent') === '1')}`;", "${irForm(addr, { cc: m.cc, country: m.country }, u.searchParams.get('sent') === '1')}`;")
# 6.6 links and sources
rep("const fieldVal = v => { const x = v && v.value; return /^https?:\\/\\//.test(String(x || '')) ? link(x, String(x).replace(/^https?:\\/\\//, '').slice(0, 70)) : esc(x); };",
    """const yearOf = v => { const t = `${(v && (v.period || v.period_end || v.fiscal_year || v.report_year)) || ''} ${(v && v.value) || ''}`; const m = t.match(/20\\d\\d/); return m ? m[0] : ''; };
const dateOf = v => String((v && (v.filed || v.filing_date || v.date || v.read_at)) || '').slice(0, 10);
const fieldVal = (v, f) => { const x = v && v.value; if (!/^https?:\\/\\//.test(String(x || ''))) return esc(x);   // §6.6: every link gets a label, never a bare or cut address
  const lab = f === 'annual_report' ? `Annual report ${yearOf(v)}${dateOf(v) ? ', filed ' + dateOf(v) : ''}`.replace('Annual report ,', 'Annual report,') : `${LABEL(f || 'link')}${dateOf(v) ? ', read ' + dateOf(v) : ''}`;
  return link(cleanUrl(x) || x, lab.trim()); };""")
rep("const srcOf = v => v && v.source_url && /^https?:\\/\\//.test(v.source_url) ? ` <span class=\"muted\">· ${link(v.source_url, 'source')}",
    "const srcOf = v => v && cleanUrl(v.source_url) ? ` <span class=\"muted\">· ${link(cleanUrl(v.source_url), 'source')}")
# the company page in the guide's order
rep("""  const filings = FILING_FIELDS.filter(f => I[f] && I[f].value != null && I[f].value !== '' && I[f].value !== 'None').map(f => [LABEL(f), fieldVal(I[f]) + srcOf(I[f])]);
  const aud = I.auditor && I.auditor.value ? [['Auditor', esc(I.auditor.value) + srcOf(I.auditor)]] : [];
  const dis = (D.latest || []).map(e => [esc(e.date), e.url ? link(e.url, e.title || e.url) : esc(e.title), esc(e.source || '')]);""",
    """  const held = v => v && v.value != null && v.value !== '' && v.value !== 'None';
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
                 : (D.latest || []).map(e => [esc(e.date), e.url ? link(cleanUrl(e.url) || e.url, e.title || 'the disclosure') : esc(e.title), '', esc(e.source || '')]);""")
rep("""${h2('listings', 'Listings')}${table(['exchange', 'ticker', 'as the exchange names it', 'source'], listRows)}
${h2('identifiers', 'Identifiers')}<p>Legal Entity Identifier: ${leiF}. ISIN: ${isinF}.</p>
${h2('filings', 'Filings')}${filings.length || aud.length ? `<dl>${filings.concat(aud).map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join('')}</dl>` : '<p class="muted">The record holds no filing system or auditor for this issuer.</p>'}<p class="muted">Regulator: the record does not name one for this issuer.</p>
${h2('disclosures', 'Latest disclosures')}${dis.length ? table(['date', 'disclosure', 'source'], dis) : '<p class="muted">The record holds no dated disclosure for this issuer.</p>'}""",
    """${company.length ? h2('company', 'Company') + `<dl>${company.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join('')}</dl>` : ''}
${h2('listings', 'Listings')}${table(['exchange', 'ticker', 'as the exchange names it', 'source'], listRows)}
${h2('identifiers', 'Identifiers')}<p>Legal Entity Identifier: ${leiF}. ISIN: ${isinF}.</p>
${histSec}
${h2('disclosures', 'Latest disclosures')}${dis.length ? table(['date', 'disclosure', 'type', 'source'], dis) + (Hh ? POWERED : '') : '<p class="muted">The record holds no dated disclosure for this issuer.</p>'}
${h2('filings', 'Filings')}${filings.length || aud.length ? `<dl>${filings.concat(aud).map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join('')}</dl>` : '<p class="muted">The record holds no filing system or auditor for this issuer.</p>'}""")
rep("${h2('agents', 'For agents')}${num(3, [`The call that returns this record", "${h2('agents', 'For agents')}${num(1, [`The call that returns this record")
rep("""${form('Is this your company?', addr, { market: m.cc, key }, u.searchParams.get('sent') === '1')}`;
  return html(page({ host: m.host, title: `${name} — issuer record · ${m.country}`""",
    """${irForm(addr, { cc: m.cc, key, name, country: m.country }, u.searchParams.get('sent') === '1')}`;
  return html(page({ host: m.host, title: `${name} — issuer record · ${m.country}`""")
# year pages (6.3)
rep("// ---------- the market host's own llms.txt", """// ---------- a year page (§6.3): every company release and statutory filing of the year, then insider and holder filings; 500 a page
async function yearPage(env, m, key, year, u) {
  const pg = Math.max(1, parseInt(u.searchParams.get('page') || '1', 10) || 1); const addr = `https://${m.host}/${enc(key)}/${year}`;
  const Y = await blob(env, `${m.cc}/y/${enc(key)}/${year}/${pg}.json`, 300);
  if (!Y) return notHeld(m, `${key}/${year}`, u, 'No year of disclosures is held at this address.');
  const row = x => [esc(x.date), (x.links && x.links[0] && x.links[0].u) ? link(cleanUrl(x.links[0].u) || x.links[0].u, x.title || 'the disclosure') : esc(x.title), esc(x.type || ''), (x.links || []).map(l => l.u ? link(cleanUrl(l.u) || l.u, l.f || 'source') : esc(l.f || '')).join(' · ')];
  const main = Y.items.filter(x => x.class !== 'insider'), ins = Y.items.filter(x => x.class === 'insider');
  const pager = Y.pages > 1 ? `<p class="muted">Page ${int(pg)} of ${int(Y.pages)} · ${pg > 1 ? link(addr + (pg - 1 > 1 ? '?page=' + (pg - 1) : ''), 'previous') + ' · ' : ''}${pg < Y.pages ? link(addr + '?page=' + (pg + 1), 'next') : ''}</p>` : '';
  const c = Y.counts || {};
  const body = `<p class="kicker">ISSUER RECORD · ${esc(m.country.toUpperCase())} · ${esc(year)}</p>
<p class="mono accent"><code>${esc(addr.replace(/^https:\\/\\//, ''))}</code></p>
<p class="lead"><strong>The disclosures of ${esc(Y.name)} in ${esc(year)}, as held on the record for ${esc(the(m.country))}.</strong></p>
<p>Company releases ${String(c.company_releases || 0)} · statutory filings ${String(c.statutory_filings || 0)} · insider and holder filings ${String(c.insider_and_holder_filings || 0)}</p>
${h2('disclosures', 'Company releases and statutory filings')}${main.length ? table(['date', 'disclosure', 'type', 'sources'], main.map(row)) : '<p class="muted">None on this page.</p>'}
${ins.length ? h2('insider', 'Insider and holder filings') + table(['date', 'filing', 'type', 'sources'], ins.map(row)) : ''}${pager}${POWERED}
<p class="muted">${link(`https://${m.host}/${enc(key)}`, `The record of ${Y.name}`)} · ${link(`https://${m.host}/`, `All issuer pages for ${m.country}`)}</p>
${irForm(addr, { cc: m.cc, key, name: Y.name, country: m.country }, u.searchParams.get('sent') === '1')}`;
  return html(page({ host: m.host, title: `${Y.name} — disclosures ${year} · ${m.country}`, desc: `The disclosures of ${Y.name} in ${year}, as held on the Allooloo issuer record for ${the(m.country)}.`, h1: `${Y.name} · ${year}`, body, eyebrow: `Issuer record · ${m.country}`, state: 'record', path: `/${enc(key)}/${year}`, nocurrent: true }), meta());
}

// ---------- the market host's own llms.txt""")
rep("""  let key; try { key = decodeURIComponent(u.pathname.slice(1)); } catch (e) { key = u.pathname.slice(1); }""",
    """  const yp = /^\\/([^/]+)\\/(20\\d\\d)$/.exec(u.pathname.replace(/\\/+$/, ''));
  if (yp) { let k0; try { k0 = decodeURIComponent(yp[1]); } catch (e) { k0 = yp[1]; } return yearPage(env, m, k0, yp[2], u); }   // §6.3
  let key; try { key = decodeURIComponent(u.pathname.slice(1)); } catch (e) { key = u.pathname.slice(1); }""")
open(P, 'w', encoding='utf-8', newline='').write(s); print('issuer-site.js patched')
