// Estate surfaces Worker — ORDER-020 (Sept 12 2026), on top of ORDER-019. One Worker, every Allooloo surface, one chrome (chrome.js).
// Hosts: allooloo.io (§4, record pages §3, status §6) · twelve node surfaces (<cc>-cm-kg.ai; .org/.com 301) · eight product roots (agentic-*.ai; .com/.org/.io 301; RADAR §7)
// · the estate roots and cm-record hosts. Every host: /llms.txt /facts.json /.well-known/agent-card.json /.well-known/security.txt /sitemap.xml /robots.txt.
// Scheduled: the §6 probe every five minutes → KV. Counts and dates are live from list_nodes on every render; nothing typed. Previous Workers kept beside (index.js, index-v1-*.js).
import { VENUES } from './venues-data.js';   // USR-01
import NODE_DATA from './nodes.js';
import { setRoster } from './roster.js';   // ENUM-01 (DAY ORDER 6): every list_nodes read sets the roster the modules read
import EXAMPLES from './examples.js';
import { OPERATOR, CORPORATE, CONTACT, CONTACT2, APEX, APEX_AGENT, SURFACES_VERSION, COMPANY_TITLE, REGION_FULL, ROBOTS, SECURITY, ICONS, esc, int, today, dl, num, table, form, contactSection, headers, html, markdown, notFound, text, json, sitemap, page, scale } from './chrome.js';
import * as AEO from './aeo.js';
import { PRODUCTS, ORDER, DUTY, nodesTable, totals } from './products.js';
import { heroRecord, homeBody, homeMeta, homeActions, HOME_SUB, homeSub, CONNECT, connectBody, recordPageBody, PAGES, readStatus, statusBody, statusJson, probe } from './site.js';
const HOME_H1 = 'AI agents for capital markets.';   // HOME HEADLINE (CEO, 2026-10-28); was 'Sovereign capital-markets datasets, by Allooloo.' (SITE-02 §4)   // SITE-02 §4 (2026-10-28): the hero of record
// §12.3 — Toronto and London above the fold on their node pages
const FOCUS = { ca: { buyer: 'investment dealers and wealth platforms under CIRO; the fund managers who feed them', duty: 'KYP — every product on the shelf, known continuously, and the file that proves it', pain: 'a 15-to-30-person data floor doing it by hand across TSX, TSXV, CSE and Cboe Canada', first: 'an Agentic Desk on the Canada node + Coverage on their shelf', proof: 'served from Canada Central (Toronto, Canada); public-record only; source and read date on every field' },
  uk: { buyer: 'brokers, wealth managers and platforms under the FCA product governance rules (PROD); the compliance consultancies that serve them', duty: 'know the product and its target market, and show your work', pain: 'the same data floor across Main Market, AIM and Aquis, with RNS as the firehose', first: 'an Agentic Desk on the UK node + Disclosure as the feed', proof: 'served from UK South (London, United Kingdom); FCA NSM and Companies House as sources; nothing licensed on the wire' } };
import { radarData, radarBody, radarCsv } from './radar.js';
import { KYP_COPY, kypBody, kypFacts, kypLlms, kypVals } from './kyp.js';
import { handlePaid, paidStats, handleApi, handleSettled, handlePricing, receiptJwks, receiptLookup, openapi as x402Openapi } from './x402.js';
import * as OAUTH from './oauth.js';
import { docsBody, supportBody, newsBody, NEWS_AS_OF, setupBody } from './docs.js';
import * as N2 from './nav02.js';   // NAV-02: sameAs on the home page's Organization
import * as D27 from './doors027.js';   // ORDER-027: six duty doors, getissuer.ai, cite-fact.ai / cite-dd.ai
import * as S34 from './sovereign034.js';   // ORDER-034: twelve <country>-issuer.ai node pages, gb-issuer.ai → uk-issuer.ai, kyp-model.org + issuerwire.org standards
// §5 — the paid door on every surface: /api answers 402 with the surface's own one-resource statement; the receipt resolves on the surface that served it
const PAID = host => `13. Paid door: https://${host}/api — HTTP 402 (x402 v2, scheme exact), $0.01 USDC on Base; the settled call returns this surface's statement of record and an EdDSA-signed receipt at https://${host}/x402/receipt/{nonce} (key https://${host}/x402/jwks.json, kid allooloo-x402-receipts-2026-09). Doctrine: https://agentic-x402.ai/.\n`;
async function paidResource(c, host, url, live) {
  const ctx = ctxOf(live);
  if (c.kind === 'node') { const n = live[`${c.cc}-cm-kg`]; return { data: { surface: host, statement: 'list_nodes line', node: n || { node: `${c.cc}-cm-kg`, live: false, note: 'door not live' }, as_of: today() }, status: 200 }; }
  if (c.kind === 'product') return { data: { surface: host, statement: 'record of record', record: productFacts(host, c.product, live) }, status: 200 };
  if (c.kind === 'site') return { data: { surface: host, statement: 'estate scale block', ...siteFacts(live).estate, as_of: today() }, status: 200 };
  if (c.kind === 'kyp') return { data: { surface: host, statement: 'record of record', record: kypFacts(host, ctx) }, status: 200 };
  return { data: { surface: host, statement: 'record of record', record: rootFacts(host, c, live) }, status: 200 };
}

const REGISTRY = 'registry.modelcontextprotocol.io · io.github.allooloo/cm-kg';
let LIVE = null, LIVE_AT = 0;
async function liveNodes() {
  if (LIVE && Date.now() - LIVE_AT < 300000) return LIVE;
  try {
    const r = await fetch(APEX + '/mcp', { method: 'POST', headers: { 'content-type': 'application/json', accept: 'application/json' }, body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'list_nodes', arguments: {} } }) });
    const j = await r.json(); const m = {}; for (const n of j.result.structuredContent.nodes) m[n.node] = n; LIVE = m; LIVE_AT = Date.now(); setRoster(j.result.structuredContent.nodes);
  } catch (e) { LIVE = LIVE || {}; }
  return LIVE;
}
let ASK_UP = null, ASK_AT = 0;
async function askUp() { if (ASK_UP !== null && Date.now() - ASK_AT < 600000) return ASK_UP; try { const r = await fetch('https://ask.allooloo.io/', { method: 'HEAD', signal: AbortSignal.timeout(8000) }); ASK_UP = r.ok; } catch (e) { ASK_UP = false; } ASK_AT = Date.now(); return ASK_UP; }

function classify(host) {
  const h = host.replace(/^www\./, ''); let m;
  const n27 = D27.classify27(h); if (n27) return n27;   // ORDER-027 families: the .ai serves, every other zone 301s to it (path kept)
  if (h === 'allooloo.io') return { kind: 'site' };
  if (h === 'allooloo.ai') return { kind: 'redirect', canonical: 'https://allooloo.io', status: 308 };
  if (h === 'kyp-model.ai') return { kind: 'kyp' };
  if (/^(kyp-model|kypmodel)\.(com|org|io)$/.test(h)) return { kind: 'redirect', canonical: 'https://kyp-model.ai', status: 301 };   // six kyp zones → 301 → kyp-model.ai, path preserved, one hop (CEO, Sept 12 2026)   // CEO forward, Sept 12 2026: allooloo.ai + www → 308 → allooloo.io, path + query kept
  if ((m = h.match(/^([a-z]{2})-cm-kg\.(ai|org|com)$/)) && NODE_DATA[m[1]] && !NODE_DATA[m[1]].stub) return { kind: 'node', cc: m[1], tld: m[2], canonical: m[2] === 'ai' ? null : `https://${m[1]}-cm-kg.ai` };
  if ((m = h.match(/^agentic-([a-z0-9]+)\.(ai|com|org|io)$/)) && PRODUCTS[m[1]]) return { kind: 'product', product: m[1], tld: m[2], canonical: m[2] === 'ai' ? null : `https://agentic-${m[1]}.ai` };
  if (h === 'capitalmarketsknowledgegraph.ai') return { kind: 'redirect', canonical: 'https://getissuer.ai', status: 301 };   // CEO go, sweepREVIEW 2026-10-16 (2026-10-17): the human page 301s to getissuer.ai, path kept; mcp.capitalmarketsknowledgegraph.ai is a separate Worker host and is not touched
  if (h === 'capitalmarketsknowledgegraph.org') return { kind: 'root', role: 'standard' };
  if (h === 'capitalmarketsknowledgegraph.com') return { kind: 'redirect', canonical: 'https://getissuer.ai' };   // one hop (was via the .ai)
  if (h === 'cm-kg.org') return { kind: 'root', role: 'cmkg-standard' };
  if (h === 'cm-kg.io') return { kind: 'root', role: 'cmkg-twin' };
  if (h === 'cm-kg.ai') return { kind: 'redirect', canonical: 'https://getissuer.ai' };   // RADAR-02: one hop (was via capitalmarketsknowledgegraph.ai)
  if (h === 'cm-kg.com') return { kind: 'redirect', canonical: 'https://cm-kg.ai' };
  if (h === 'cm-record.org') return { kind: 'record', role: 'standard' };
  if (h === 'cm-record.ai') return { kind: 'record', role: 'resolver' };
  if (h === 'cm-record.io') return { kind: 'record', role: 'twin' };
  if (h === 'cm-record.com') return { kind: 'redirect', canonical: 'https://cm-record.org' };
  return { kind: 'unknown' };
}
const ctxOf = (live, extra) => { let n = 0; return { live, nodes: NODE_DATA, sec: () => ++n, h: t => t, form, ...(extra || {}) }; };

// ---------- node surfaces (ORDER-019, re-chromed)
function fill(s, v) { return String(s).replace(/\{\{issuers\}\}/g, v.issuers).replace(/\{\{events\}\}/g, v.events).replace(/\{\{drop\}\}/g, v.drop); }
function nodeVals(cc, live) {
  const n = live[`${cc}-cm-kg`] || {}; const isLive = !!n.live;
  return { live: isLive, issuers: isLive ? int(n.records) : '', events: isLive ? int(n.events) : '', drop: isLive ? (n.as_of || '') : '', exchanges: n.exchanges || [], version: isLive ? 1 : '' };
}
function nodeBody(host, cc, live) {
  const d = NODE_DATA[cc]; const v = nodeVals(cc, live); const node = `${cc}-cm-kg`; const ex = EXAMPLES[cc]; const partner = !!d.partner; const codes = d.idForms.map(x => `<code>${esc(x)}</code>`).join(' · ');
  const s1 = num(1, [`Jurisdiction: ${esc(d.country)}`, `Node ID: <code>${node}</code>`, `Coverage: ${esc(d.coverage)}`, `Issuer records: <code>${esc(v.issuers)}</code>`, `Dated disclosure events: <code>${esc(v.events)}</code>`, 'Disclosure period: trailing twelve months', `Drop date: <code>${esc(v.drop || 'none')}</code>`, `Operator: ${OPERATOR}`, 'Counts and drop date are populated from the node on each render. Counts render as integers. Dates render as <code>YYYY-MM-DD</code>.', esc(d.sweep)]);
  const s2 = partner
    ? num(2, ['MCP endpoint: none. This node has no door at Width 0.', 'Agent Card: none.', 'Answer scope: nothing is answered on this node; the roster is held, not served.', 'Tools: none.', 'Accepted identifiers: none.', `The other nodes on the roster answer through the apex router <code>${APEX}/mcp</code>; Hong Kong identifiers return not found there.`])
    : num(2, [`MCP endpoint: <code>https://mcp.${cc}-cm-kg.ai/mcp</code>`, 'Transport: <code>streamable-http</code>', `Agent Card: <code>https://agent.${cc}-cm-kg.ai</code>`, 'Agent protocol: A2A', `Answer scope: <code>${node}</code> only`, 'Tools (six): <code>resolve_issuer</code>; <code>get_record</code>; <code>get_signal</code>; <code>list_aliases</code>; <code>list_events_since</code>; <code>list_nodes</code>', `Accepted identifiers: ${codes}`,
      `Request:<pre>${esc(JSON.stringify({ tool: 'resolve_issuer', arguments: { identifier: d.example } }, null, 2))}</pre>`, `Response (captured from the wire ${esc(ex ? ex.captured : '')}):<pre>${esc(JSON.stringify(ex ? ex.response : { note: 'no capture' }, null, 2))}</pre>`]);
  const s3 = num(3, [`Storage region: Azure ${esc(REGION_FULL[cc])}${partner ? ' — no store; the roster is held in the build pond only' : ''}`, `Serving region: ${partner ? 'none' : `Azure ${esc(REGION_FULL[cc])}`}`, 'Apex router: <code>mcp.getissuer.ai</code>', 'Apex content: index only', 'The apex router forwards requests to the jurisdictional node.', 'No record body leaves the jurisdiction.', 'No-fallback rule: records are not served from another jurisdiction when this node is unavailable.', esc(d.residency)]);
  const s4 = num(4, [`Sources of record: ${esc(d.sources)}.`, `Field-class source mapping: ${esc(d.mapping)}.`, 'Source URL: carried on every field.', 'Read date: carried on every field.', 'Read-date format: <code>YYYY-MM-DD</code>.', 'Record <code>as_of</code> and field read dates remain separate fields.', 'Every field carries source URL and read date; none is served without both.', 'Confirmed: the field as read from its source of record.', 'Signed: Every record is signed (EdDSA, key allooloo-cmr-2026-10); verify against https://allooloo.ai/.well-known/jwks.json.', esc(d.engines)]);
  const s5 = num(5, [`${esc(d.gaps)} <span class="muted">(carried from: ${esc(d.gapsFrom)})</span>`]);
  const s6 = num(6, [`Exchange tiers: ${esc(d.tiers)}`, `Filing language: ${esc(d.language)}`, `Regulator: ${esc(d.regulator)}`, `Corporate register: ${esc(d.register)}`, `Disclosure channel: ${esc(d.channel)}`, `Fiscal-year convention: ${esc(d.fiscal)}`, `Identifier forms accepted by the door: ${codes}`, esc(d.auditorLine), `Duty served by the record in this market: ${esc(d.duty)}`]);
  const EU13_FIX01 = ['it', 'es', 'se', 'dk', 'no', 'fi', 'be', 'ie', 'at', 'pl', 'pt', 'gr', 'cz'];   // ALLOOLOO-FIX-01 item 5: these thirteen answer at <cc>.eu-cm-kg.ai/mcp and <cc>.eu-issuer.ai
  const s7 = num(7, ORDER.filter(x => x !== cc).map(x => { const ov = nodeVals(x, live); const eu = EU13_FIX01.includes(x); const site = eu ? `${x}.eu-issuer.ai` : `${x}-cm-kg.ai`; return `<code>${x}-cm-kg</code> · ${esc(REGION_FULL[x])} · <code>${eu ? `https://${x}.eu-cm-kg.ai/mcp` : `https://mcp.${x}-cm-kg.ai/mcp`}</code> · ${ov.live ? `${ov.issuers} records · ${ov.events} events` : 'door not live'} · <a href="https://${site}/">${site}</a>`; }));
  const focus = FOCUS[cc] ? `${scale([[esc(v.issuers), 'issuer records', 'list_nodes', 'issuer'], [esc(v.events), 'dated disclosure events', 'list_nodes', 'record'], [esc(v.drop || 'none'), 'drop date', 'list_nodes', 'pulse']])}<div class="duty">${dl([['buyer', esc(FOCUS[cc].buyer)], ['duty', esc(FOCUS[cc].duty)], ['pain', esc(FOCUS[cc].pain)], ['first product', esc(FOCUS[cc].first)], ['proof they check first', esc(FOCUS[cc].proof)]])}</div>` : '';
  const s8 = num(8, ['Machine instructions: <a href="/llms.txt"><code>/llms.txt</code></a>', 'Facts: <a href="/facts.json"><code>/facts.json</code></a>', partner ? 'Agent Card: none (no door). <a href="/.well-known/agent-card.json"><code>/.well-known/agent-card.json</code></a> on this host states that.' : `Agent Card: <a href="https://agent.${cc}-cm-kg.ai/.well-known/agent-card.json"><code>https://agent.${cc}-cm-kg.ai</code></a> (pointer at <code>/.well-known/agent-card.json</code> on this host)`, `Registry: <code>${REGISTRY}</code>`, partner ? 'Door descriptors: none.' : `Door descriptors: <a href="https://mcp.${cc}-cm-kg.ai/mcp.json"><code>mcp.json</code></a> · <a href="https://mcp.${cc}-cm-kg.ai/openapi.json"><code>openapi.json</code></a> (pointers at <code>/mcp.json</code> and <code>/openapi.json</code> here)`, 'Also on this host: <a href="/.well-known/security.txt"><code>/.well-known/security.txt</code></a> · <a href="/sitemap.xml"><code>/sitemap.xml</code></a> · <a href="/robots.txt"><code>/robots.txt</code></a>']);
  const s9 = contactSection(host);
  return `${focus}<p class="lead">${esc(fill(d.reason, v))}</p><h2>1 Scope</h2>${s1}<h2>2 Access</h2>${s2}<h2>3 Residency</h2>${s3}<h2>4 Provenance</h2>${s4}<h2>5 Known gaps</h2>${s5}<h2>6 Market particulars</h2>${s6}<h2>7 Estate</h2>${s7}<h2>8 Machine kit</h2>${s8}${s9}`;
}
function nodeFacts(host, cc, live) {
  const d = NODE_DATA[cc]; const v = nodeVals(cc, live); const node = `${cc}-cm-kg`;
  return { domain: host, kind: 'node surface', node, country: d.country, operator: OPERATOR, corporate: CORPORATE, contact: CONTACT, as_of: today(), surface_version: SURFACES_VERSION, source: 'public-record', live: v.live, issuer_records: v.live ? Number(v.issuers) : null, disclosure_events: v.live ? Number(v.events) : null, drop_date: v.drop || null, width: d.partner ? 0 : null,
    coverage: d.coverage, exchanges: v.exchanges, venues: (VENUES.by_node || {})[cc] || null, venue_roster: 'https://getresearch.ai/venues.json',   // USR-01: the venue roster block
    storage_region: d.region, serving_region: d.partner ? null : d.region, mcp_url: d.partner ? null : `https://mcp.${cc}-cm-kg.ai/mcp`, agent_card: d.partner ? null : `https://agent.${cc}-cm-kg.ai/.well-known/agent-card.json`, apex: `${APEX}/mcp`, apex_content: 'index only', no_fallback: true,
    sources_of_record: d.sources, field_source_mapping: d.mapping, known_gaps: d.gaps, gaps_carried_from: d.gapsFrom, duty: d.duty, local_partner: d.partner ? 'wanted' : undefined, identifier_forms: d.idForms, registry: REGISTRY,
    machine_paths: ['/llms.txt', '/facts.json', '/.well-known/agent-card.json', '/.well-known/security.txt', '/sitemap.xml', '/robots.txt'].concat(d.partner ? [] : ['/mcp.json', '/openapi.json']), counts_from: 'list_nodes (live on each render)' };
}
function nodeLlms(host, cc, live) {
  const d = NODE_DATA[cc]; const v = nodeVals(cc, live); const node = `${cc}-cm-kg`;
  return [`# ${host} — ${d.title}`, `1. Operator: ${OPERATOR}. Corporate: ${CORPORATE}. Contact: ${CONTACT}.`, `2. What this host is: the surface of the ${d.country} node (${node}) of the Capital Markets Knowledge Graph. The surface tells a human or a crawler the node exists and hands them to it; it answers nothing itself.`,
    `3. Node: ${node}. Live: ${v.live ? 'yes' : 'no'}. Issuer records: ${v.issuers}. Dated disclosure events: ${v.events}. Drop date: ${v.drop || 'none'}. Coverage: ${d.coverage}.`,
    d.partner ? '4. Door: none (Width 0 by order; local partner wanted). Agent Card: none.' : `4. Door (MCP, streamable-http, no auth): https://mcp.${cc}-cm-kg.ai/mcp. Agent Card (A2A): https://agent.${cc}-cm-kg.ai/.well-known/agent-card.json. Tools (six): resolve_issuer, get_record, get_signal, list_aliases, list_events_since, list_nodes. Answer scope: ${node} only.`,
    `5. Identifiers accepted: ${d.idForms.join('; ')}.`, `6. Residency: stored and served from Azure ${d.region}; the apex router ${APEX}/mcp holds an index and forwards; no record body leaves the jurisdiction; no fallback.`,
    `7. Sources of record: ${d.sources}.`, `8. Known gaps: ${d.gaps}`, `9. Registry: ${REGISTRY}.`, `10. Machine paths on this host: /llms.txt /facts.json /.well-known/agent-card.json /.well-known/security.txt /sitemap.xml /robots.txt${d.partner ? '' : ' /mcp.json /openapi.json'}.`,
    '11. Rules: public-record only; no prices, quotes or licensed market data; blank stays blank; nothing published before it answers; counts and dates are live from list_nodes, never typed.', `12. Surface version: ${SURFACES_VERSION}; prior renders are kept in the pond.`].join('\n') + '\n';
}
function nodeCard(host, cc, live) {
  const d = NODE_DATA[cc]; const v = nodeVals(cc, live); const node = `${cc}-cm-kg`;
  if (d.partner) return { name: `${d.country} node — Capital Markets Knowledge Graph (surface)`, description: `Surface of ${node}. No door and no agent at Width 0; local partner wanted. This host answers nothing itself.`, provider: { organization: OPERATOR, url: CORPORATE }, documentationUrl: `https://${host}/`, capabilities: {}, skills: [], version: '0', contact: CONTACT };
  return { name: `${d.country} node — Capital Markets Knowledge Graph (surface pointer)`, description: `Surface of ${node}: ${v.issuers} issuer records, ${v.events} dated disclosure events as of ${v.drop}. The node's agent is at https://agent.${cc}-cm-kg.ai; its MCP door is https://mcp.${cc}-cm-kg.ai/mcp. This host is documentation only.`,
    url: `https://mcp.${cc}-cm-kg.ai/mcp`, agentCard: `https://agent.${cc}-cm-kg.ai/.well-known/agent-card.json`, provider: { organization: OPERATOR, url: CORPORATE }, documentationUrl: `https://${host}/`, version: String(v.version || 1), protocolVersion: '0.3', capabilities: { streaming: false, pushNotifications: false }, defaultInputModes: ['application/json'], defaultOutputModes: ['application/json'],
    skills: [{ id: 'pointer', name: 'Where the node answers', description: `Resolve, read, alias, event and node listing calls for ${d.country} go to the node door; see agentCard.`, tags: ['capital-markets', cc] }], contact: CONTACT };
}
const nodePointer = (kind, cc) => ({ pointer: true, node: `${cc}-cm-kg`, [kind]: `https://mcp.${cc}-cm-kg.ai/${kind}.json`, note: 'this host is the node surface; the door descriptor is served by the door' });

// ---------- product roots
function productFacts(host, key, live) {
  const p = PRODUCTS[key]; const t = totals(ctxOf(live)); return { domain: host, kind: 'product surface', product: p.title, h1: p.h1, description: p.reason, operator: OPERATOR, corporate: CORPORATE, contact: CONTACT, canonical: `https://agentic-${key}.ai/`, as_of: today(), surface_version: SURFACES_VERSION, source: 'public-record', estate: 'Capital Markets Knowledge Graph (CM-KG)', apex: `${APEX}/mcp`, live_nodes: Object.values(live).filter(n => n.live).map(n => n.node), issuer_records_live: t.records, disclosure_events_live: t.events, last_drop: t.last, counts_from: 'list_nodes (live on each render)', machine_paths: ['/llms.txt', '/facts.json', '/.well-known/agent-card.json', '/.well-known/security.txt', '/sitemap.xml', '/robots.txt'].concat(key === 'radar' ? ['/radar.json', '/radar.csv'] : []) };
}
const productCard = (host, key) => { const p = PRODUCTS[key]; return { name: `${p.title.split(' — ')[0]} — Allooloo`, description: `${p.reason} No agent endpoint on this host; the estate agent is at ${APEX_AGENT}.`, provider: { organization: OPERATOR, url: CORPORATE }, documentationUrl: `https://${host}/`, capabilities: {}, skills: [], version: '0', contact: CONTACT, estate_agent_card: `${APEX_AGENT}/.well-known/agent-card.json` }; };
const productLlms = (host, key, live) => { const p = PRODUCTS[key]; const t = totals(ctxOf(live)); return [`# ${host} — ${p.title}`, `1. ${p.reason}`, `2. Operator: ${OPERATOR}. Contact: ${CONTACT}. Canonical: https://agentic-${key}.ai/ (.com .org .io forward here).`, `3. Estate: ${t.nodes} live nodes, ${t.records} issuer records, ${t.events} dated disclosure events at render (list_nodes); apex door ${APEX}/mcp; apex Agent Card ${APEX_AGENT}/.well-known/agent-card.json.`, '4. Machine paths: /llms.txt /facts.json /.well-known/agent-card.json /.well-known/security.txt /sitemap.xml /robots.txt' + (key === 'radar' ? ' /radar.json /radar.csv' : ''), '5. Rules: public-record only; no prices; nothing published before it answers; every number on the page is a door, a log or a ledger.', `6. Surface version: ${SURFACES_VERSION}.`].join('\n') + '\n'; };

// ---------- allooloo.io
function siteFacts(live) { const t = totals(ctxOf(live)); return { record: 'allooloo-facts', as_of: today(), surface_version: SURFACES_VERSION, legal_name: OPERATOR, jurisdiction: 'Canada', city: 'Richmond', region: 'BC', url: CORPORATE, contact: CONTACT, positioning: 'Agentic Capital Markets Global Desk', estate: { issuer_records: t.records, disclosure_events: t.events, nodes_live: t.nodes, last_drop: t.last, counts_from: 'list_nodes (live on each render)', apex: `${APEX}/mcp`, nodes: ORDER.map(cc => { const n = live[`${cc}-cm-kg`] || {}; return { node: `${cc}-cm-kg`, country: NODE_DATA[cc].country, live: !!n.live, records: n.live ? n.records : null, events: n.live ? n.events : null, surface: `https://${cc}-cm-kg.ai/` }; }) }, products: Object.keys(PRODUCTS).map(k => ({ product: PRODUCTS[k].title, url: `https://agentic-${k}.ai/` })), products_of_record: { KYP: 'https://getissuer.ai/', 'Issuerwire.ai': 'https://issuerwire.ai/', 'Data Now': 'https://data-now.ai/', 'Data Vintage': 'https://data-vintage.ai/', 'Data Ark': 'https://data-ark.ai/' }, licence_shapes: ['Agentic Desk', 'Agentic Issuers seat', 'Datalogs', 'Data Vintage per market-year'], rules: ['licence only, no services', 'public-record only: no prices, no quotes, no licensed market data', 'blank is blank; every field carries a source and a reader', 'nothing deleted; records versioned'], status: 'https://allooloo.io/status', radar: 'https://agentic-radar.ai/radar.json', machine_paths: ['/llms.txt', '/facts.json', '/.well-known/allooloo.json', '/.well-known/agent-card.json', '/.well-known/security.txt', '/sitemap.xml', '/robots.txt', '/status.json'] }; }
const siteLlms = (live) => { const t = totals(ctxOf(live)); return [`# allooloo.io — ${OPERATOR}`, '1. Agentic Capital Markets Global Desk. Richmond, BC, Canada. Contact: ' + CONTACT + '. Builder of the Capital Markets Knowledge Graph and the Capital Markets Record, served to AI agents over MCP and A2A.', `2. Estate at render: ${t.nodes} live nodes, ${t.records} issuer records, ${t.events} dated disclosure events (list_nodes); apex door ${APEX}/mcp; one regional door per node, each named by its roster entry (list_nodes, field door).`, '3. Products: KYP — Know Your Product, the issuer record — https://getissuer.ai/; Issuerwire.ai, the issuer news — https://issuerwire.ai/. Above them: Data Now — https://data-now.ai/ (Score, Timeline, Events); Data Vintage — https://data-vintage.ai/ (Replay, Bench, Cleanroom, Review); Data Ark — https://data-ark.ai/. The estate numbers: https://agentic-radar.ai/. The product line: https://agentic-trades.ai/.', '4. Licence shapes: Agentic Desk; Agentic Issuers seat; Datalogs; Data Vintage per market-year. Licence only, no services; no prices on the site.', '5. Rules: public-record only; no prices, quotes or licensed market data; blank stays blank; every field carries a source and a reader; records versioned, never deleted.', '6. Record pages: /connect (Connect an agent · Capital Markets Knowledge Graph — Allooloo) /news (News — releases of record, newest first) /setup (Enterprise setup — Capital Markets Knowledge Graph connector; markdown twin /setup.md) /support /status /terms /privacy /security /no-cookies. Machine: /facts.json /.well-known/allooloo.json /.well-known/agent-card.json /.well-known/security.txt /status.json /sitemap.xml /robots.txt.', `7. Surface version: ${SURFACES_VERSION}.`].join('\n') + '\n'; };
const siteCard = () => ({ name: 'Allooloo Technologies Corp. — corporate surface', description: `Corporate surface of the operator of the Capital Markets Knowledge Graph. The estate agent is at ${APEX_AGENT}; the apex MCP door at ${APEX}/mcp.`, url: `${APEX}/mcp`, agentCard: `${APEX_AGENT}/.well-known/agent-card.json`, provider: { organization: OPERATOR, url: CORPORATE }, documentationUrl: `${CORPORATE}/`, capabilities: {}, skills: [], version: '0', contact: CONTACT });

// ---------- roots and record hosts
function rootFacts(host, c, live) {
  const base = { domain: host, operator: OPERATOR, corporate: CORPORATE, contact: CONTACT, as_of: today(), surface_version: SURFACES_VERSION, source: 'public-record', estate: 'Capital Markets Knowledge Graph (CM-KG)', machine_paths: ['/llms.txt', '/facts.json', '/.well-known/agent-card.json', '/.well-known/security.txt', '/sitemap.xml', '/robots.txt'], counts_from: 'list_nodes (live on each render)' };
  const ln = Object.values(live);
  if (c.kind === 'root') return { ...base, kind: { graph: 'root of the graph', standard: 'standard mirror of the long-form root', 'cmkg-standard': 'CM-KG standard and beacon', 'cmkg-twin': 'CM-KG machine twin' }[c.role], live_nodes: ln.filter(n => n.live).map(n => n.node), global_door: `${APEX}/mcp`, apex_agent_card: `${APEX_AGENT}/.well-known/agent-card.json`, nodes: ORDER.map(cc => { const n = live[`${cc}-cm-kg`] || {}; return { node: `${cc}-cm-kg`, country: NODE_DATA[cc].country, live: !!n.live, records: n.live ? n.records : 0, events: n.live ? n.events : 0, as_of: n.live ? n.as_of : null, surface: `https://${cc}-cm-kg.ai/` }; }) };
  return { ...base, kind: { standard: 'Capital Markets Record — the object standard (schema, signing, versions)', resolver: 'CMR resolver door', twin: 'CMR machine twin' }[c.role], spec: 'CMR v0 (draft)', signing: 'EdDSA, kid allooloo-cmr-2026-10; keyring https://allooloo.ai/.well-known/jwks.json', resolver_live: false, records_served_by: `${APEX}/mcp` };
}
function rootBody(host, c, f, live) {
  if (c.kind === 'root') return `<p class="lead">${esc(f.kind)}. Issuers as nodes; insiders, holders, auditors, transfer agents, parents and subsidiaries, dual listings and newswires as edges. Sovereign market nodes, one per market on the roster, one apex router that holds an index and forwards. Public-record only.</p><p><strong>Live nodes: ${f.live_nodes.length ? esc(f.live_nodes.join(', ')) : 'none'}.</strong> The apex answers at <code>${esc(f.global_door)}</code> (Streamable HTTP MCP, no auth) and forwards by identifier to the node that holds the name.</p>${nodesTable(ctxOf(live))}<p>${c.role === 'graph' ? '<a href="/docs">Documentation — connect, tools, record shape, residency</a> · ' : ''}<a href="${APEX}/">Apex door</a> · <a href="${APEX_AGENT}/.well-known/agent-card.json">Apex Agent Card</a> · <a href="${APEX}/openapi.json">openapi.json</a> · <a href="${APEX}/mcp.json">mcp.json</a></p>${contactSection(host)}`;
  return `<p class="lead">${esc(f.kind)}. One record per listed company, keyed on ISIN, ticker and LEI. Versioned, sourced, never deleted; every field names the registry it came from or the engine that read it and carries a state.</p><p><strong>Status: ${c.role === 'resolver' ? 'resolver not live' : 'draft standard (CMR v0)'}.</strong> Every record is signed (EdDSA, key <code>allooloo-cmr-2026-10</code>); verify against <a href="https://allooloo.ai/.well-known/jwks.json">allooloo.ai/.well-known/jwks.json</a>. Records are served today by the apex at <code>${esc(f.records_served_by)}</code>.</p>${contactSection(host)}`;
}
const rootTitle = c => c.kind === 'root' ? { graph: 'Capital Markets Knowledge Graph', standard: 'Capital Markets Knowledge Graph — standard', 'cmkg-standard': 'CM-KG — standard and beacon', 'cmkg-twin': 'CM-KG — machine twin' }[c.role] : { standard: 'Capital Markets Record — the standard', resolver: 'Capital Markets Record — resolver', twin: 'Capital Markets Record — machine twin' }[c.role];
const rootLlms = (host, c, f) => [`# ${host}`, `Operator: ${OPERATOR}. Corporate: ${CORPORATE}. Contact: ${CONTACT}.`, `What this domain is: ${f.kind}.`, c.kind === 'root' ? `Live nodes: ${f.live_nodes.join(', ') || 'none'}. Apex door (Streamable HTTP MCP, no auth): ${f.global_door}. Tools (six): resolve_issuer, get_record, get_signal, list_aliases, list_events_since, list_nodes. Documentation: https://${host}/docs (connect, tools with wire examples, identifiers, record shape, residency, data handling, limits, support). Node surfaces: ${ORDER.map(cc => `https://${cc}-cm-kg.ai/`).join(' ')}` : `Spec: ${f.spec}. Signing: ${f.signing}. Records served by ${f.records_served_by}.`, 'Rules: public-record only; no prices, quotes or licensed market data; blank stays blank; nothing published before it answers.', 'Machine paths: /llms.txt, /facts.json, /.well-known/agent-card.json, /.well-known/security.txt, /sitemap.xml, /robots.txt', `Surface version: ${SURFACES_VERSION}.`].join('\n') + '\n';
const rootCard = (host, c, f) => ({ name: `${host} — Allooloo`, description: `${f.kind}. This host is documentation; the estate agent is at ${APEX_AGENT}.`, url: c.kind === 'root' ? `${APEX}/mcp` : undefined, agentCard: `${APEX_AGENT}/.well-known/agent-card.json`, provider: { organization: OPERATOR, url: CORPORATE }, documentationUrl: `https://${host}/`, capabilities: {}, skills: [], version: '0', contact: CONTACT });

export default {
  async scheduled(event, env, ctx) { ctx.waitUntil(probe(env)); },
  async fetch(request, env) {
    const url = new URL(request.url); const host = D27.serveAs(url.hostname) || url.hostname;   // GETORD-01: getorderability .com/.org/.io and every www answer as getorderability.ai (same body, no 301)
    const s34 = S34.classify34(host);   // ORDER-034 zones are served whole by their own module (own shell, no script, no paid route)
    if (s34) return s34.kind === 'redirect' ? Response.redirect(s34.canonical + url.pathname + url.search, s34.status) : S34.handle34(request, env, url, s34, liveNodes);
    const c = classify(host); const apex = host.replace(/^www\./, '');
    if (c.kind === 'redirect' || c.canonical) return Response.redirect(c.canonical + url.pathname + url.search, c.status || 301);
    if (host !== apex) return Response.redirect(`https://${apex}${url.pathname}${url.search}`, 301);
    const p = url.pathname.replace(/\/+$/, '') || '/';
    // x402 paid route (agentic-trades.ai only): the same record as the free apex route, $0.01 USDC on Base; free routes untouched
    const paid = c.kind === 'product' && c.product === 'trades' && p.match(/^\/x402\/record\/([a-z]{2}-cm-kg)\/([A-Za-z\-]+)\/(.+)$/i);
    if (paid) { if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: headers({}, { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'PAYMENT-SIGNATURE, X-PAYMENT, content-type', 'access-control-allow-methods': 'GET, OPTIONS' }) }); return handlePaid(request, env, url, paid); }
    // REGISTRIES GATE (TO 100): the authorization server on agentic-registries.ai; licensed routes gated by a bearer token, public routes untouched
    if (c.kind === 'product' && c.product === 'registries') {
      if (p === '/oauth/register' && request.method === 'POST') return OAUTH.register(request, env);
      if (p === '/oauth/token' && request.method === 'POST') return OAUTH.token(request, env);
      if (p === '/oauth/introspect' && request.method === 'POST') return OAUTH.introspect(request, env);
      if (p === '/oauth/revoke' && request.method === 'POST') return OAUTH.revoke(request, env);
      if (p === '/agent/identity' && request.method === 'POST') return OAUTH.identity(request, env);
      if (p === '/agent/identity/claim' && request.method === 'POST') return OAUTH.claim(request, env);
      if (p === '/agent/event/notify' && request.method === 'POST') return OAUTH.events(request, env);
      if ((p.startsWith('/oauth/') || p.startsWith('/agent/')) && request.method === 'OPTIONS') return new Response(null, { status: 204, headers: headers({}, { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'authorization, content-type', 'access-control-allow-methods': 'GET, POST, OPTIONS' }) });
      if (p === '/oauth/jwks.json') return json(await OAUTH.jwks(env), { node: 'registry' }, 'public, max-age=300');
      if (p.startsWith('/oauth/register/') && request.method === 'GET') { const v = await OAUTH.verify(request, env); const id = p.split('/').pop(); if (!v.ok || v.claims.sub !== id) return OAUTH.challenge(host, v.error); const ci = await OAUTH.clientInfo(env, id); return ci ? json(ci, { node: 'registry' }, 'no-store') : notFound([], { node: 'registry' }); }
      if (p === '/registry/whoami') { const v = await OAUTH.verify(request, env); if (!v.ok) return OAUTH.challenge(host, v.error); return json({ licensed: true, ...v.claims, note: 'a licensed call; receipted in the region of the call' }, { node: 'registry' }, 'no-store'); }
    }
    // AGENTIC-X402.AI (23rd surface): the paid endpoint, the receipt key and the receipt resolver
    if (c.kind === 'product' && c.product === 'x402') {
      if (p === '/openapi.json') return json(x402Openapi(), { node: 'x402' }, 'public, max-age=3600');
    }
    // §5 PAID DOOR ON EVERY SURFACE: /api → 402 (same facilitator, same payTo, same receipt key); receipts and the key resolve on the surface that served them
    if (p === '/api' && c.kind !== 'unknown' && !D27.isNew(c)) { if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: headers({}, { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'PAYMENT-SIGNATURE, X-PAYMENT, content-type', 'access-control-allow-methods': 'GET, POST, OPTIONS' }) }); const live0 = await liveNodes(); return handleApi(request, env, url, u => paidResource(c, host, u, live0)); }
    if (p === '/x402/pricing.json' && c.kind !== 'unknown' && !D27.isNew(c)) return handlePricing(env);   // ALLOOLOO-FIX-01 item 3
    if (p === '/x402/settled.json' && c.kind !== 'unknown' && !D27.isNew(c)) return handleSettled(env, url);   // ORDER AL-x402-01: the surface's register
    if (p === '/x402/jwks.json' && c.kind !== 'unknown' && !D27.isNew(c)) return json(await receiptJwks(env), { node: 'x402' }, 'public, max-age=300');
    const rc = c.kind !== 'unknown' && !D27.isNew(c) && p.match(/^\/x402\/receipt\/([a-f0-9]{32})$/); if (rc) { const r = await receiptLookup(env, rc[1]); return r ? json(r, { node: 'x402' }, 'public, max-age=31536000, immutable') : notFound(['/x402/receipt/{nonce}'], { node: 'x402' }); }
    const lic = c.kind === 'product' && c.product === 'trades' && p.match(/^\/licensed\/record\/([a-z]{2}-cm-kg)\/([A-Za-z\-]+)\/(.+)$/i);
    if (lic) { const v = await OAUTH.verify(request, env); if (!v.ok) return OAUTH.challenge(host, v.error); const r = await fetch(`${APEX}/record/${lic[1]}/${lic[2]}/${lic[3]}`, { headers: { accept: 'application/json' } }); return new Response(await r.text(), { status: r.status, headers: headers({ node: 'registry' }, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'X-Licensed-Client': v.claims.sub }) }); }
    if (request.method !== 'GET' && request.method !== 'HEAD') return new Response('Method Not Allowed', { status: 405, headers: headers({}, { 'content-type': 'text/plain' }) });
    if (ICONS.includes(p)) { const a = await env.ASSETS.fetch(new Request(url.origin + p)); const h = new Headers(a.headers); for (const [k, v] of Object.entries(headers({}))) h.set(k, v); h.set('cache-control', p === '/estate.css' ? 'public, max-age=300' : 'public, max-age=86400'); return new Response(a.body, { status: a.status, headers: h }); }
    if (p === '/robots.txt') return text(ROBOTS(host), {}, 'text/plain; charset=utf-8', 'public, max-age=86400');
    if (p === '/.well-known/security.txt') return text(SECURITY(host), {}, 'text/plain; charset=utf-8', 'public, max-age=86400');
    const live = await liveNodes(); const ctx = ctxOf(live);
    // ---- agent readiness kit (aeo.js): the same paths on every surface, pointing at the node door, the apex, or the beacon
    const cc0 = c.kind === 'node' ? c.cc : null; const T = D27.isNew(c) ? D27.target27(c) : AEO.target(c, cc0); const kmeta = { node: c.kind === 'node' ? `${c.cc}-cm-kg` : (c.kind === 'site' ? 'allooloo' : 'estate'), as_of: today() };
    const LINK = AEO.linkHeader(host, T);
    const label = D27.isNew(c) ? D27.label27(c) : c.kind === 'node' ? `${NODE_DATA[c.cc].country} node — Capital Markets Knowledge Graph` : c.kind === 'product' ? PRODUCTS[c.product].title : c.kind === 'site' ? 'Allooloo Technologies Corp. — Capital Markets Knowledge Graph' : c.kind === 'kyp' ? KYP_COPY.title : `${host} — Capital Markets Knowledge Graph`;
    const desc0 = D27.isNew(c) ? D27.desc27(c, live) : c.kind === 'node' ? fill(NODE_DATA[c.cc].meta, nodeVals(c.cc, live)) : c.kind === 'product' ? PRODUCTS[c.product].reason : c.kind === 'site' ? homeMeta(ctx) : c.kind === 'kyp' ? KYP_COPY.meta.replace(/\{records\}/g, kypVals(ctx).records).replace(/\{events\}/g, kypVals(ctx).events).replace(/\{live_nodes\}/g, kypVals(ctx).live_nodes) : 'Estate host of the Capital Markets Knowledge Graph; the apex router answers for every market.';
    const HTML = (body, m) => AEO.wantsMarkdown(request) ? markdown(AEO.toMarkdown(body, host), m, LINK) : html(body, m, LINK);
    if (c.kind === 'paygo' || c.kind === 'licence') {   // TMKT-02: a page with no door: its own descriptor (payment.page), no card, skills or OpenAPI
      if (p === '/mcp.json' || p === '/.well-known/mcp.json' || p === '/.well-known/mcp/server-card.json') return json(D27.descriptorP(c.kind), kmeta);
      if (p === '/openapi.json' || p === '/.well-known/skills.json' || p.startsWith('/.well-known/agent-skills') || p === '/.well-known/mcp/server-cards.json') return notFound(D27.paths27(c), kmeta);   // NAV-02 (R-043): the Agent card answers here (the FOR AGENTS row links it)
    }
    if (c.kind === 'desk') {   // DOORS-01: each door page's own card, descriptor and x402 file (the door is the router); no generic CM-KG card, skills or OpenAPI here
      if (p === '/.well-known/agent-card.json' || p === '/.well-known/agent.json') return json(D27.agentCardD(c, host), kmeta);
      if (p === '/mcp.json' || p === '/.well-known/mcp.json' || p === '/.well-known/mcp/server-card.json' || p === '/.well-known/mcp/server-cards.json') return json(D27.descriptorD(c), kmeta);
      if (p === '/.well-known/x402.json' || p === '/.well-known/x402') return json(D27.x402D(c), kmeta);
      if (p === '/openapi.json' || p === '/.well-known/skills.json' || p.startsWith('/.well-known/agent-skills')) return notFound(D27.paths27(c), kmeta);
    }
    if (c.kind === 'asof') {   // ASOF-01: the As Of door's own card, descriptor and x402 file (the door is the router: mcp.getasof.ai); no generic CM-KG card, skills or OpenAPI here
      if (p === '/.well-known/agent-card.json' || p === '/.well-known/agent.json') return json(D27.agentCardA(host), kmeta);
      if (p === '/mcp.json' || p === '/.well-known/mcp.json' || p === '/.well-known/mcp/server-card.json' || p === '/.well-known/mcp/server-cards.json') return json(D27.descriptorA(), kmeta);
      if (p === '/.well-known/x402.json' || p === '/.well-known/x402') return json(D27.x402A(), kmeta);
      if (p === '/openapi.json' || p === '/.well-known/skills.json' || p.startsWith('/.well-known/agent-skills')) return notFound(D27.paths27(c), kmeta);
    }
    if (c.kind === 'tm') {   // TMKT-01: the Target Market door's own card and descriptor (the router serves this door from TMKT-02); no generic CM-KG card, skills or OpenAPI here
      if (p === '/.well-known/agent-card.json' || p === '/.well-known/agent.json') return json(D27.agentCardT(host), kmeta);
      if (p === '/mcp.json' || p === '/.well-known/mcp.json' || p === '/.well-known/mcp/server-card.json' || p === '/.well-known/mcp/server-cards.json') return json(D27.descriptorT(), kmeta);
      if (p === '/openapi.json' || p === '/.well-known/skills.json' || p.startsWith('/.well-known/agent-skills')) return notFound(D27.paths27(c), kmeta);
    }
    if (p === '/.well-known/oauth-authorization-server' || p === '/.well-known/openid-configuration') return json(OAUTH.metadata(), kmeta, 'public, max-age=3600');
    if (p === '/.well-known/api-catalog') return json(AEO.apiCatalog(host, T), kmeta, 'public, max-age=3600', 200, 'application/linkset+json');
    if (p === '/.well-known/oauth-protected-resource') return json(AEO.protectedResource(host, T), kmeta, 'public, max-age=3600');
    if (p === '/auth.md') return markdown(AEO.authMd(host, T), kmeta, LINK);
    if (p === '/.well-known/mcp/server-card.json' || p === '/.well-known/mcp/server-cards.json' || p === '/.well-known/mcp.json') return json(AEO.mcpServerCard(host, T, live, label), kmeta);
    if (p === '/.well-known/agent-card.json' || p === '/.well-known/agent.json') return json(AEO.agentCard(host, T, label, desc0, live, cc0), kmeta);
    if (p === '/.well-known/agent-skills/index.json' || p === '/.well-known/skills.json') return json(AEO.skillsIndex(host, T), kmeta);
    const sk = p.match(/^\/\.well-known\/agent-skills\/([a-z-]+)\/SKILL\.md$/); if (sk) { const md = AEO.skillMd(host, T, sk[1]); return md ? markdown(md, kmeta, LINK) : notFound([], kmeta); }
    const cat = () => { const a = AEO.aiCatalog(host, T, label, desc0); if (D27.isNew(c)) a.entries = a.entries.filter(e => !/:api:paid-call$/.test(e.identifier)); return a; };   // ORDER-027: no paid route on the product doors
    if (p === '/.well-known/ai-catalog.json') return json(cat(), kmeta, 'public, max-age=300', 200, 'application/ard+json; charset=utf-8');
    if (p === '/.well-known/ard.json') return json(cat(), kmeta, 'public, max-age=300', 200, 'application/ard+json; charset=utf-8');
    if (p.startsWith('/.well-known/') && p !== '/.well-known/allooloo.json') return notFound(['/.well-known/agent-card.json', '/.well-known/mcp.json', '/.well-known/mcp/server-card.json', '/.well-known/api-catalog', '/.well-known/oauth-protected-resource', '/.well-known/agent-skills/index.json', '/.well-known/skills.json', '/.well-known/ai-catalog.json', '/.well-known/ard.json', '/.well-known/security.txt'], kmeta);
    if (D27.isNew(c)) {   // ORDER-027: duty doors, getissuer.ai, cite quiet zones
      if (c.kind === 'tm') ctx.book = await D27.bookDataT(live);   // TMKT-01: every node's signed AIO section (manufacturer_evidence_accepted) and the AIO text version, read at render
      if (c.kind === 'desk') ctx.desk = await D27.deskData(env, c.key);   // DOORS-01: the gate's receipt counter, read at render
      if (c.kind === 'asof') ctx.asof = await D27.asofData(env, url);   // ASOF-01: the shelf ledger and the receipt counter, read at render
      if (c.kind === 'getord') ctx.book = await D27.bookDataG(live);   // GETORD-01: every node's signed AIO section and the gate version, read at render
      if (c.kind === 'swap') ctx.swap = await D27.swapData(env, url);   // ORDER-032 C.4: the serving cloud per node, live at render
      if (c.kind === 'zone02' && c.key === 'ark') ctx.ark = await D27.arkData(env, url);   // ZONES-02: data-ark.ai reads the ark log at render
      if (c.kind === 'zone02' && ['replay', 'bench', 'cleanroom', 'review', 'score', 'timeline', 'events'].includes(c.key)) ctx.shelf = await D27.shelfData(env, url);   // SHELF-01: the markets live per tool, from the ledger (shelf/state.json, written by the apex job)
      const a = D27.pageArgs27(c, ctx, host); const meta = a.meta; const paths = D27.paths27(c);
      if (p === '/') { const r0 = HTML((c.kind === 'swap' || c.kind === 'zone02' ? D27.stripScripts : (x => x))(page({ host, title: a.title, desc: desc0, h1: a.h1, state: a.state, asOf: a.asOf, version: a.version, vlabel: a.vlabel, eyebrow: a.eyebrow, body: a.body, jsonld: [{ '@context': 'https://schema.org', '@type': 'WebPage', name: a.title, description: desc0, url: `https://${host}/`, publisher: { '@type': 'Organization', name: OPERATOR, url: CORPORATE } }] })), meta);
        if (c.kind === 'zone02') r0.headers.set('cache-control', 'public, max-age=60, must-revalidate, no-transform');   // ZONES-02: the edge must not inject the Web Analytics beacon (house method of sovereign034.js)
        return r0; }
      if (p === '/index.md' && (c.kind === 'asof' || c.kind === 'desk')) return markdown(AEO.toMarkdown(page({ host, title: a.title, desc: desc0, h1: a.h1, state: a.state, asOf: a.asOf, body: a.body }), host), meta, LINK);   // ASOF-01: the Markdown twin by path
      if (p === '/llms.txt') return text(D27.llms27(c, host, live, ctx), meta, undefined, c.kind === 'swap' ? 'public, max-age=60' : undefined);
      if (p === '/facts.json') return json(D27.facts27(c, host, live, ctx), meta, c.kind === 'swap' ? 'public, max-age=60' : undefined);
      if (p === '/sitemap.xml') return text(sitemap(host, paths.filter(x => x === '/' || x === '/docs' || x === '/llms.txt' || x === '/facts.json')), meta, 'application/xml; charset=utf-8', 'public, max-age=3600');
      if ((p === '/mcp.json' || p === '/openapi.json') && c.kind !== 'cite' && c.kind !== 'zone02') return json(D27.pointer27(c, p === '/mcp.json' ? 'mcp' : 'openapi'), meta);
      // the documentation page moves with the human page (capitalmarketsknowledgegraph.ai/docs 301s here, path kept); copy unchanged until ORDER-028
      if (c.kind === 'tm' && (p === '/docs' || p === '/docs/emt' || p === '/file')) {   // TMKT-01: the pages the copy names
        const tt = { '/docs': ['Documentation — gettargetmarket, the Target Market door for AI agents', 'Documentation — the Target Market door', D27.docsBodyT()],
          '/docs/emt': ['The EMT mapping — gettargetmarket', 'The European MiFID Template mapping', D27.emtBodyT()],   // TMKT-02: written
          '/file': ['Request a filer identity — gettargetmarket', 'Request a filer identity', D27.fileBodyT()] }[p];
        return HTML(page({ host, title: tt[0], desc: tt[1], h1: tt[1], state: 'live', asOf: a.asOf, version: a.version, vlabel: a.vlabel, path: p, nocurrent: true, body: tt[2] }), meta);
      }
      if (p === '/docs' && c.kind === 'getord') return HTML(page({ host, title: 'Documentation — getorderability, the orderability door for AI agents', desc: 'Connector documentation for the orderability door: access, one call, the signal, the outcome and its provenance.', h1: 'Documentation — the orderability door', state: 'live', asOf: a.asOf, version: a.version, vlabel: a.vlabel, path: '/docs', nocurrent: true, body: D27.docsBodyG() }), meta);   // GETORD-01
      if (p === '/docs' && c.kind === 'getissuer') return HTML(page({ host, title: 'Documentation — Capital Markets Knowledge Graph apex door for AI agents', desc: 'Connector documentation for the apex door: connect, six read-only tools with wire examples, identifiers, the record shape, residency by node, data handling, limits and versioning, support.', h1: 'Documentation — the apex door', state: 'live', asOf: today(), path: '/docs', nocurrent: true, body: docsBody(live) }), meta);
      return notFound(paths, meta);
    }
    if (c.kind === 'kyp') {
      const v = kypVals(ctx); const meta = { node: 'kyp-model', as_of: v.last || today() }; const paths = ['/', '/api', '/llms.txt', '/facts.json', '/.well-known/agent-card.json', '/.well-known/security.txt'];
      if (p === '/') return HTML(page({ host, title: KYP_COPY.title, desc: desc0, h1: KYP_COPY.h1, state: 'live', asOf: v.last || today(), body: kypBody(ctx, host), jsonld: [{ '@context': 'https://schema.org', '@type': 'Article', headline: KYP_COPY.h1, name: KYP_COPY.title, description: desc0, url: `https://${host}/`, datePublished: '2026-09-12', author: { '@type': 'Person', name: 'Matthew Keddy', jobTitle: 'CEO', worksFor: { '@type': 'Organization', name: OPERATOR, url: CORPORATE } }, publisher: { '@type': 'Organization', name: OPERATOR, url: CORPORATE } }] }), meta);
      if (p === '/llms.txt') return text(kypLlms(host, ctx) + PAID(host), meta);
      if (p === '/facts.json') return json(kypFacts(host, ctx), meta);
      if (p === '/sitemap.xml') return text(sitemap(host, paths), meta, 'application/xml; charset=utf-8', 'public, max-age=3600');
      return notFound(paths, meta);
    }
    if (c.kind === 'site') {
      const meta = { node: 'allooloo', as_of: today() }; const t = totals(ctx);
      const paths = ['/', '/connect', '/news', '/support', '/setup', '/status', '/terms', '/privacy', '/security', '/no-cookies', '/api', '/llms.txt', '/facts.json', '/status.json', '/.well-known/allooloo.json', '/.well-known/agent-card.json', '/.well-known/security.txt'];
      if (p === '/radar') return Response.redirect('https://agentic-radar.ai/' + url.search, 308);
      if (p === '/contact') return Response.redirect(CORPORATE + '/#contact', 302);
      // ORDER-022 (Sept 16 2026): enterprise setup for the connector — HTML on the shared template, markdown twin by Accept negotiation and at /setup.md, in the register (sitemap + llms.txt).
      if (p === '/setup' || p === '/setup.md') { const pg = page({ host, title: 'Enterprise setup — Capital Markets Knowledge Graph connector', desc: 'Enterprise setup for the Capital Markets Knowledge Graph connector: server URL and transport, agent card, authentication (none), the six read-only tools, data handling, support and privacy.', h1: 'Enterprise setup — Capital Markets Knowledge Graph connector', state: 'live', asOf: today(), path: '/setup', nocurrent: true, body: setupBody(host) }); return p === '/setup.md' ? markdown(AEO.toMarkdown(pg, host), meta, LINK) : HTML(pg, meta); }
      // Surface refurb (Site Book + Addendum A §1): /connect on the shared chrome; in the register (sitemap + llms.txt item 6); markdown twin by Accept negotiation, as every page.
      if (p === '/connect') return HTML(page({ host, title: CONNECT.title, desc: CONNECT.desc, h1: CONNECT.h1, sub: CONNECT.sub, state: 'live', asOf: today(), path: '/connect', nocurrent: true, body: connectBody(host) }), meta);
      // NEWS-01 (2026-10-27): allooloo.io/news on the shared template, no nav tab (like a node page); in the register (sitemap + llms.txt item 6).
      if (p === '/news') return HTML(page({ host, title: 'News — Allooloo', desc: 'News from Allooloo Technologies Corp., newest first: releases of record with their dates and links.', h1: 'News', state: 'live', asOf: NEWS_AS_OF, path: '/news', nocurrent: true, body: newsBody() }), meta);
      if (p === '/support') return HTML(page({ host, title: 'Support — Allooloo', desc: 'Support for the Allooloo estate doors: what to bring, the contact form of record, status, security and documentation links.', h1: 'Support', state: 'live', asOf: today(), path: '/support', nocurrent: true, body: supportBody(host) }), meta);
      if (p === '/') return HTML(page({ host, title: COMPANY_TITLE, desc: homeMeta(ctx), h1: HOME_H1, sub: homeSub(ctx), actions: homeActions(), state: 'live', asOf: t.last || today(), body: homeBody(ctx, host), jsonld: [{ '@context': 'https://schema.org', '@type': 'Organization', name: OPERATOR, url: CORPORATE, logo: `${CORPORATE}/icon-512.png`, address: { '@type': 'PostalAddress', streetAddress: '260-4611 Viking Way', addressLocality: 'Richmond', addressRegion: 'BC', postalCode: 'V6V 2K9', addressCountry: 'CA' }, sameAs: N2.SAME_AS, contactPoint: { '@type': 'ContactPoint', url: CONTACT, contactType: 'support' } }] }), meta);   // NAV-02: sameAs
      if (p === '/record') { const rec = await heroRecord(); return HTML(page({ host, title: 'What a record looks like — a live Capital Markets Record for AI agents — Allooloo', desc: 'One live Capital Markets Record from the Canada door, every field with its value, source, reader and state — the shape AI agents read on every node.', h1: 'What a record looks like: one live Capital Markets Record from the Canada door.', state: rec ? 'live' : 'record', asOf: rec ? rec.as_of : today(), version: rec ? `${SURFACES_VERSION} · record v${rec.version}` : SURFACES_VERSION, path: '/record', body: recordPageBody(rec) }), { node: 'ca-cm-kg', as_of: rec ? rec.as_of : today(), version: rec ? rec.version : '' }); }
      if (p === '/status') { const st = await readStatus(env); return HTML(page({ host, title: 'Status — Allooloo estate doors', desc: 'Every live node door on the roster probed every five minutes with one real resolve_issuer; response times, 24h median, last drop.', h1: 'Status — the node doors', state: 'live', asOf: today(), body: statusBody(ctx, st) }), meta); }
      if (p === '/status.json') { const st = await readStatus(env); return json(statusJson(ctx, st), meta, 'public, max-age=60'); }
      const pg = PAGES[p.slice(1)]; if (pg) return HTML(page({ host, title: pg.title, desc: `${pg.h1}. ${OPERATOR}, record-grade page, as of 2026-09-12.`, h1: pg.h1, state: pg.state, asOf: '2026-09-12', version: '0.1', body: pg.body() }), meta);
      if (p === '/llms.txt') return text(siteLlms(live) + PAID(host), meta);
      if (p === '/facts.json') return json(siteFacts(live), meta);
      if (p === '/.well-known/allooloo.json') { const a = await env.ASSETS.fetch(new Request(url.origin + '/site/.well-known/allooloo.json')); return json(a.ok ? await a.json() : { error: 'not_found' }, meta, 'public, max-age=3600'); }
      if (p === '/.well-known/agent-card.json' || p === '/.well-known/agent.json') return json(siteCard(), meta);
      if (p === '/sitemap.xml') return text(sitemap(host, paths.filter(x => !x.endsWith('.json') && !x.endsWith('.txt'))), meta, 'application/xml; charset=utf-8', 'public, max-age=3600');
      return notFound(paths, meta);
    }
    if (c.kind === 'node') {
      const cc = c.cc; const v = nodeVals(cc, live); const d = NODE_DATA[cc]; const meta = { node: `${cc}-cm-kg`, as_of: v.drop || today(), version: v.version };
      const paths = ['/', '/api', '/llms.txt', '/facts.json', '/.well-known/agent-card.json', '/.well-known/security.txt'].concat(d.partner ? [] : ['/mcp.json', '/openapi.json']);
      if (p === '/') return HTML(page({ host, title: d.title, desc: fill(d.meta, v), h1: d.h1, state: v.live ? 'live' : (d.partner ? 'width 0' : 'not live'), asOf: v.drop || today(), version: v.live ? `${SURFACES_VERSION} · record v${v.version}` : SURFACES_VERSION, body: nodeBody(host, cc, live), jsonld: [{ '@context': 'https://schema.org', '@type': 'Dataset', name: d.title, description: fill(d.meta, v), url: `https://${host}/`, creator: { '@type': 'Organization', name: OPERATOR, url: CORPORATE }, license: 'public-record only', spatialCoverage: d.country, ...(v.live ? { distribution: [{ '@type': 'DataDownload', encodingFormat: 'application/json', contentUrl: `https://mcp.${cc}-cm-kg.ai/mcp` }] } : {}) }] }), meta);
      if (p === '/llms.txt') return text(nodeLlms(host, cc, live) + PAID(host), meta);
      if (p === '/facts.json') return json(nodeFacts(host, cc, live), meta);
      if (p === '/.well-known/agent-card.json' || p === '/.well-known/agent.json') return json(nodeCard(host, cc, live), meta);
      if (p === '/sitemap.xml') return text(sitemap(host, paths), meta, 'application/xml; charset=utf-8', 'public, max-age=3600');
      if ((p === '/mcp.json' || p === '/openapi.json') && !d.partner) return json(nodePointer(p.slice(1, -5), cc), meta);
      return notFound(paths, meta);
    }
    if (c.kind === 'product') {
      const key = c.product; const pr = PRODUCTS[key]; const meta = { node: 'estate', as_of: today() }; const t = totals(ctx);
      const paths = ['/', '/api', '/llms.txt', '/facts.json', '/.well-known/agent-card.json', '/.well-known/security.txt'].concat(key === 'radar' ? ['/radar.json', '/radar.csv'] : key === 'x402' ? ['/openapi.json', '/x402/jwks.json'] : []);   // ESTATE-FIX-01: the receipt path is a template, not a page; it stays in openapi.json, not in the sitemap
      if (key === 'radar' && (p === '/' || p === '/radar.json' || p === '/radar.csv')) {
        const st = await readStatus(env); const d = await radarData(ctx, env, url.origin, st); const ps = await paidStats(env); d.paid_calls = { settled: ps.paid_calls, source: ps.source };   // RADAR-01 (2026-10-26): one line, no spend
        if (p === '/radar.json') return json(d, meta, 'public, max-age=60');
        if (p === '/radar.csv') return text(radarCsv(d), meta, 'text/csv; charset=utf-8', 'public, max-age=60');
        const body = page({ host, title: pr.title, desc: pr.reason, h1: pr.h1, state: 'live', asOf: d.as_of.slice(0, 10), version: 'v1.0 · ' + SURFACES_VERSION, body: `<p class="lead">${esc(pr.reason)}</p>${radarBody(ctx, host, d)}`, mono: true });
        if (AEO.wantsMarkdown(request)) return markdown(AEO.toMarkdown(body, host), meta, LINK);
        return new Response(body, { headers: headers(meta, { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'public, max-age=60', 'Vary': 'Accept', 'Link': LINK, 'Content-Security-Policy': "default-src 'none'; img-src 'self' data:; style-src 'self'; script-src 'self'; base-uri 'none'; form-action https://formspree.io https://allooloo.io; frame-ancestors *; upgrade-insecure-requests", 'X-Frame-Options': 'ALLOWALL' }) });
      }
      if (p === '/') { const ask = key === 'ask' ? await askUp() : false; return HTML(page({ host, title: pr.title, desc: pr.reason, h1: pr.h1, state: 'live', asOf: t.last || today(), body: `<p class="lead">${esc(pr.reason)}</p>${pr.body(ctxOf(live, { askUp: ask }), host)}` }), meta); }
      if (p === '/facts.json') return json(productFacts(host, key, live), meta);
      if (p === '/llms.txt') return text(productLlms(host, key, live) + PAID(host), meta);
      if (p === '/.well-known/agent-card.json' || p === '/.well-known/agent.json') return json(productCard(host, key), meta);
      if (p === '/sitemap.xml') return text(sitemap(host, paths), meta, 'application/xml; charset=utf-8', 'public, max-age=3600');
      return notFound(paths, meta);
    }
    if (c.kind === 'root' || c.kind === 'record') {
      const f = rootFacts(host, c, live); const meta = { node: c.kind === 'root' ? 'global' : 'cm-record', as_of: f.as_of }; const paths = ['/', '/api', '/llms.txt', '/facts.json', '/.well-known/agent-card.json', '/.well-known/security.txt'];
      const isGraph = c.kind === 'root' && c.role === 'graph'; const helpLink = isGraph ? '<link rel="help" href="/docs" title="Connector documentation">' : '';
      if (p === '/') return HTML(page({ host, title: rootTitle(c), desc: `${rootTitle(c)}. Operator: ${OPERATOR}. Public-record only.`, h1: rootTitle(c), state: c.kind === 'root' ? 'live' : 'draft', asOf: today(), head: helpLink, body: rootBody(host, c, f, live) }), meta);
      if (p === '/docs' && isGraph) return HTML(page({ host, title: 'Documentation — Capital Markets Knowledge Graph apex door for AI agents', desc: 'Connector documentation for the apex door: connect, six read-only tools with wire examples, identifiers, the record shape, residency by node, data handling, limits and versioning, support.', h1: 'Documentation — the apex door', state: 'live', asOf: today(), path: '/docs', head: helpLink, nocurrent: true, body: docsBody(live) }), meta);
      if (p === '/llms.txt') return text(rootLlms(host, c, f) + PAID(host), meta);
      if (p === '/facts.json') return json(f, meta);
      if (p === '/.well-known/agent-card.json' || p === '/.well-known/agent.json') return json(rootCard(host, c, f), meta);
      if (p === '/sitemap.xml') return text(sitemap(host, paths), meta, 'application/xml; charset=utf-8', 'public, max-age=3600');
      return notFound(paths, meta);
    }
    return json({ error: 'not_found', note: 'an Allooloo Technologies Corp. domain with no page of its own', corporate: CORPORATE }, {}, 'no-store', 404);
  }
};
