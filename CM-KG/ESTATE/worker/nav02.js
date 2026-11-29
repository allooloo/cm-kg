// nav02.js — NAV-02 (CEO, 2026-11-01): the footer of record's live parts, the machine files every surface carries, the Organization schema, and the
// About/Investor page. Wired in protocols.js (the entry of estate-pages), so every host the estate serves has them, whatever module renders its page.
//   doorCheck   the door check the digest uses (job_digest.py, DIGEST-CAP-01): list_nodes on the resolver, then each live node's public door /mcp.json → 200;
//               cached five minutes in the isolate (refreshed in the background once stale); the footer's "All doors answering" readout (chrome.js setDoors)
//   jwks        /.well-known/jwks.json on every surface: the Allooloo keyring of record (https://allooloo.ai/.well-known/jwks.json), served as the surface's own file
//   llmsFull    /llms-full.txt on every surface: the page's full text (the page itself, as markdown, by the same converter the Accept: text/markdown answer
//               uses) plus the door's tool list (the surface's own descriptor; else the door it names, tools/list) — generated from the page's source, never typed
//   withOrg     the Organization schema on every HTML page: sameAs LinkedIn, X, Crunchbase; the Richmond address
//   about       about.allooloo.ai and investor.allooloo.ai: one page, the same body on both hosts (served as about.allooloo.ai); investor lands at Investor
//               Relations (/about.js scrolls there on that host); the eight live tiles read from the record at render; no form (the CEO footer line is the contact)
import { OPERATOR, CORPORATE, CONTACT, SURFACES_VERSION, ICONS, ROBOTS, SECURITY, esc, int, today, page, scale, text, json, headers, sitemap, setDoors, setDesks, contactSection, setRegions } from './chrome.js';   // ABOUT-05: contactSection
import * as AEO from './aeo.js';
import { NEWS } from './docs.js';
import COPY from './about-copy.js';
import { DESKS } from './desks.js';   // DOORS-01
const UA = { 'user-agent': 'Allooloo estate (NAV-02)' };
const APEX = 'https://mcp.getissuer.ai/mcp';
export const SAME_AS = ['https://www.linkedin.com/company/allooloo-technologies-corp/', 'https://x.com/allooloo_ai', 'https://www.crunchbase.com/organization/allooloo'];
export const ADDRESS = { '@type': 'PostalAddress', streetAddress: '260-4611 Viking Way', addressLocality: 'Richmond', addressRegion: 'BC', postalCode: 'V6V 2K9', addressCountry: 'CA' };
export const ORG = { '@context': 'https://schema.org', '@type': 'Organization', name: OPERATOR, url: CORPORATE, logo: `${CORPORATE}/icon-512.png`, address: ADDRESS, sameAs: SAME_AS };
const rpc = (url, method, params) => fetch(url, { method: 'POST', headers: { ...UA, 'content-type': 'application/json', accept: 'application/json, text/event-stream' }, body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params: params || {} }), signal: AbortSignal.timeout(9000) })
  .then(async r => { const t = await r.text(); return JSON.parse(t.slice(t.indexOf('{'))); });
// ---------- the door check (the digest's own method, read at render)
let NODES = null, NODES_AT = 0;
export async function nodes() {
  if (NODES && Date.now() - NODES_AT < 300000) return NODES;
  try { const j = await rpc(APEX, 'tools/call', { name: 'list_nodes', arguments: {} }); NODES = j.result.structuredContent.nodes; NODES_AT = Date.now(); setRegions(new Set(NODES.filter(x => x.live).map(x => x.region && x.region.azure).filter(Boolean)).size || null); }   /* ABOUT-06: the strip's count, from this same read */ catch (e) { NODES = NODES || []; }
  return NODES;
}
let DOORS = null, DOORS_AT = 0, DOORS_RUN = null;
async function runCheck() {
  const nl = (await nodes()).filter(n => n.live); if (!nl.length) return DOORS;
  const up = await Promise.all(nl.map(async n => {
    let d = String(n.regional_door || n.door || '').replace(/\/+$/, ''); if (d.endsWith('/mcp')) d = d.slice(0, -4);
    try {   // the digest follows a redirect from outside; a <cc>.eu-cm-kg.ai /mcp.json is the zone's 301 to eu-issuer.ai (this Worker), which a subrequest cannot follow
      const r = await fetch(d + '/mcp.json', { headers: UA, redirect: 'manual', cf: { cacheTtl: 300 }, signal: AbortSignal.timeout(8000) }); if (r.status === 200) return true;
      if (r.status >= 300 && r.status < 400) { const w = await fetch(d + '/mcp', { method: 'POST', headers: { ...UA, 'content-type': 'application/json', accept: 'application/json, text/event-stream' }, body: '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}', redirect: 'manual', signal: AbortSignal.timeout(8000) }); return w.status === 200; }   // the door itself at its gate (tools/list), never a path this Worker serves (.11 read /.well-known/mcp.json, which the estate serves: a loop)
      return false; } catch (e) { return false; }
  }));
  DOORS = { live: nl.length, answering: up.filter(Boolean).length, read_at: new Date().toISOString(), method: 'list_nodes, then each live door /mcp.json (the digest\'s door check)' }; DOORS_AT = Date.now(); setDoors(DOORS);
  return DOORS;
}
// DOORS-01 fix: the desk check (FOR DESKS) — its own, fast, independent of the node check
let DK = null, DK_AT = 0, DK_RUN = null; const DK_MISS = new Set(); setDesks(DESKS.map(([t, u]) => [t, u]));   // GETISSUER-PAGES-01 (CEO, 2026-11-28): a fresh instance shows the full FOR DESKS row; a desk leaves only after its own check fails, never while the first check is pending const GATE_TOOL = { get_issuer: 'resolve_issuer' };
async function runDesks() {
  const gateP = Promise.any(['https://mcp.us-cm-kg.ai/mcp', 'https://mcp.ca-cm-kg.ai/mcp', 'https://mcp.uk-cm-kg.ai/mcp'].map(g => rpc(g, 'tools/list').then(j => { const t = (j.result && j.result.tools) || []; if (!t.length) throw new Error('no tools'); return new Set(t.map(x => x.name)); }))).catch(() => new Set());
  const apexP = Promise.any(['https://mcp.getissuer.ai/mcp', 'https://mcp.capitalmarketsknowledgegraph.ai/mcp'].map(g => rpc(g, 'tools/list').then(j => { const t = (j.result && j.result.tools) || []; if (!t.length) throw new Error('no tools'); return new Set(t.map(x => x.name)); }))).catch(() => new Set());   // USR-03: get_research is on the router's own tool list; two hosts of the one router, since a Worker on one of their zones cannot fetch that zone's own route
  const fileOk = Object.fromEntries(await Promise.all(DESKS.filter(d => d[2]).map(async ([t, , mj]) => { try { const r = await fetch(mj, { headers: UA, redirect: 'manual', cf: { cacheTtl: 300 }, signal: AbortSignal.timeout(4000) }); return [t, r.status === 200 ? 'ok' : 'no']; } catch (e) { return [t, 'unsure']; } })));   // GETISSUER-PAGES-01: all at once
  const [gate, apexTools] = await Promise.all([gateP, apexP]);
  const was = new Set((DK || []).map(x => x[0]));   // GETISSUER-PAGES-01 (2026-11-28): a desk that answered last time stays through one timeout or network error
  const live = await Promise.all(DESKS.map(async ([t, u, mj]) => { if (!mj) return apexTools.has(t) ? [t, u] : null; const ok = fileOk[t] === 'ok', unsure = fileOk[t] === 'unsure';
    if (ok || gate.has(GATE_TOOL[t] || t)) { DK_MISS.delete(t); return [t, u]; }
    if (unsure && was.has(t) && !DK_MISS.has(t)) { DK_MISS.add(t); return [t, u]; }   // one miss with no answer: kept; a second miss in a row, or a definite non-200, drops it
    return null; }));
  DK = live.filter(Boolean); DK_AT = Date.now(); setDesks(DK); return DK;
}
export async function deskCheck(ctx) {
  if (DK && Date.now() - DK_AT < 300000) return DK;
  if (!DK_RUN) { DK_RUN = runDesks().catch(() => DK).finally(() => { DK_RUN = null; }); if (ctx && ctx.waitUntil) ctx.waitUntil(DK_RUN); }
  if (DK) return DK;   // stale: answer with the last check, refresh behind
  try { return await Promise.race([DK_RUN, new Promise(r => setTimeout(() => r(DK), 4500))]); } catch (e) { return DK; }
}
export async function doorCheck(ctx) {
  if (DOORS && Date.now() - DOORS_AT < 300000) return DOORS;
  if (DOORS && ctx && ctx.waitUntil) { if (!DOORS_RUN) { DOORS_RUN = runCheck().finally(() => { DOORS_RUN = null; }); ctx.waitUntil(DOORS_RUN); } return DOORS; }   // stale: answer with the last check, refresh behind
  if (!DOORS_RUN) { DOORS_RUN = runCheck().finally(() => { DOORS_RUN = null; }); if (ctx && ctx.waitUntil) ctx.waitUntil(DOORS_RUN.catch(() => null)); }
  try { return await Promise.race([DOORS_RUN, new Promise(r => setTimeout(() => r(DOORS), 5000))]); } catch (e) { return DOORS; }   // a first check waits five seconds at most, then finishes behind
}
// ---------- the keyring
let KEYS = null, KEYS_AT = 0;
export async function jwks() {
  if (!KEYS || Date.now() - KEYS_AT > 300000) { try { const r = await fetch('https://allooloo.ai/.well-known/jwks.json', { headers: UA, cf: { cacheTtl: 300 }, signal: AbortSignal.timeout(8000) }); if (r.ok) { KEYS = await r.json(); KEYS_AT = Date.now(); } } catch (e) { /* the last one read */ } }
  return KEYS;
}
// ---------- llms-full.txt
const TOOLS = new Map();
async function doorTools(url) {
  const c = TOOLS.get(url); if (c && Date.now() - c.at < 300000) return c.tools;
  try { const j = await rpc(url, 'tools/list'); const t = ((j.result || {}).tools || []).map(x => ({ name: x.name, title: x.title, description: x.description })); TOOLS.set(url, { at: Date.now(), tools: t }); return t; } catch (e) { return c ? c.tools : null; }
}
export async function llmsFull(request, env, ctx, handler, host) {
  const base = new URL(request.url); const sub = p => handler(new Request(new URL(p, base), { headers: { accept: p === '/' ? 'text/html' : 'application/json', 'user-agent': 'Allooloo llms-full (NAV-02)' } }), env, ctx);
  const pr = await sub('/'); const html = pr.status === 200 ? await pr.text() : '';
  const md = html ? AEO.toMarkdown(html, host).trim() : '(this host serves no page of its own)';
  let d = null; try { const r = await sub('/.well-known/mcp.json'); if (r.status === 200) d = await r.json(); } catch (e) { d = null; }
  let tools = d && Array.isArray(d.tools) ? d.tools.filter(t => t && t.name) : null; const door = d && (d.url || (d.endpoints && d.endpoints[0] && d.endpoints[0].url)) || null;
  if ((!tools || !tools.length) && door) tools = await doorTools(door);
  const L = [`# ${host} — llms-full.txt`, '', `The page's full text and the door's tool list, generated from the page's own source at ${new Date().toISOString().slice(0, 16)}Z (surface ${SURFACES_VERSION}). The short index is /llms.txt.`, '', '## The page', '', md, '', '## The door'];
  if (door) L.push('', `Door (Streamable HTTP MCP): ${door}`);
  if (tools && tools.length) { L.push('', 'Tools:'); for (const t of tools) L.push(`- ${t.name}${t.title ? ' — ' + t.title : ''}${t.description ? ': ' + t.description : ''}${t.note ? ' (' + t.note + ')' : ''}`); }
  else if (d && Array.isArray(d.doors)) L.push('', 'No MCP door on this host. The doors it names:', ...d.doors.map(x => `- ${x}`));
  else if (!door) L.push('', 'No MCP door on this host; the resolver for every listed issuer is ' + APEX + '.');
  L.push('', `Operator: ${OPERATOR}. Corporate: ${CORPORATE}.`);
  return text(L.join('\n') + '\n', { node: 'estate', as_of: today() }, 'text/plain; charset=utf-8', 'public, max-age=300');
}
// ---------- the Organization schema on every HTML page
export async function withOrg(r) {
  const ct = r.headers.get('content-type') || ''; if (r.status !== 200 || !ct.includes('text/html')) return r;
  let b = await r.text(); const h = new Headers(r.headers); h.delete('content-length');
  if (!b.includes('"sameAs"') && b.includes('</head>')) b = b.replace('</head>', `<script type="application/ld+json">${JSON.stringify(ORG)}</script></head>`);
  return new Response(b, { status: r.status, headers: h });
}
// ---------- the About/Investor page
export const ABOUT_HOSTS = ['about.allooloo.ai', 'investor.allooloo.ai'];
export const isAbout = h => ABOUT_HOSTS.includes(String(h || '').replace(/^www\./, ''));
const ABOUT = 'about.allooloo.ai';
async function getJson(u) { try { const r = await fetch(u, { headers: { ...UA, accept: 'application/json' }, cf: { cacheTtl: 300 }, signal: AbortSignal.timeout(9000) }); return r.ok ? await r.json() : null; } catch (e) { return null; } }
const LAST = {}; let LAST_AT = 0;
const keep = v => { const now = Date.now(); for (const k of Object.keys(v)) { if (k === 'sources') continue; if (v[k] != null) LAST[k] = v[k]; else if (now - LAST_AT < 300000 && LAST[k] != null) v[k] = LAST[k]; } if (Object.entries(v).every(([k, x]) => k === 'sources' || x != null)) LAST_AT = now; return v; };
/* ABOUT-05: exported (allooloo.io/about) */ export async function tileData(env, url) { return keep(await tileRead(env, url)); }
async function tileRead(env, url) {
  const [nl, radar, iw, ark, ops] = await Promise.all([nodes(), env.ASSETS.fetch(new Request(new URL('/estate-traffic.json', url))).then(r => r.ok ? r.json().then(et => ({ estate_traffic: et })) : null).catch(() => null), getJson('https://getissuernews.ai/facts.json'),   // radar's own source for the calls (agentic-radar.ai is this Worker: a subrequest cannot reach it)
    env.ASSETS.fetch(new Request(new URL('/swap/ark.json', url))).then(r => r.ok ? r.json() : null).catch(() => null),
    env.ASSETS.fetch(new Request(new URL('/ops/agents.json', url))).then(r => r.ok ? r.json() : null).catch(() => null)]);
  const live = nl.filter(n => n.live); const sum = k => live.reduce((a, n) => a + (Number(n[k]) || 0), 0);   // HOME-02: each tile keeps its last good reading (LAST), five minutes
  const regions = new Set(live.map(n => n.region && n.region.azure).filter(Boolean));
  return {
    countries: live.length ? new Set(live.map(n => n.country)).size : null, issuers: live.length ? sum('records') : null, events: live.length ? sum('events') : null, history: live.reduce((a, n) => a + ((n.backfill && Number(n.backfill.rows)) || 0), 0) || null,   // ALLOOLOO-TILE-01: the history rows from 2021, summed (list_nodes, field backfill.rows)
    iw_rows: iw && iw.signed_rows != null ? iw.signed_rows : (radar && radar.issuerwire && radar.issuerwire.signed_rows), calls30: radar && radar.estate_traffic ? radar.estate_traffic.estate_requests_30d : null,
    opsagents: ops && ops.scheduled_jobs != null ? ops.scheduled_jobs : null, regions: regions.size || null, arks: ark && ark.nodes ? Object.keys(ark.nodes).length : null,
    sources: { countries: 'list_nodes (live nodes, by country)', issuers: 'list_nodes', events: 'list_nodes', history: 'list_nodes (backfill.rows of the live nodes, summed)', iw_rows: 'getissuernews.ai/facts.json', calls30: 'estate-traffic.json (the source agentic-radar.ai/radar.json reads)', opsagents: 'ops/agents.json (the scheduled jobs of the fleet, from the capacity snapshot of the job definitions)', regions: 'list_nodes (region.azure of the live nodes)', arks: 'swap/ark.json (the ark bucket per node)' } };
}
const n = v => v == null ? '' : int(Number(v));
function tiles(v) {
  return scale([[n(v.countries), 'Countries live', '', 'ring'], [n(v.issuers), 'Issuers on the record', '', 'issuer'], [n(v.history), 'Dated disclosures', '', 'record'], [n(v.iw_rows), 'Issuer News signed rows', '', 'pulse']])
    + scale([[n(v.calls30), 'AI-agent calls, 30 days', '', 'desk'], [n(v.opsagents), 'OpsAgents on the fleet, weekly', '', 'key'], [n(v.regions), 'Azure regions, in-country', '', 'ring'], [n(v.arks), 'AWS arks, 60-minute standby', '', 'receipt']]);
}
function blocks(list, v) {
  return list.map(b => b[0] === 'tiles' ? tiles(v) : b[0] === 'lead' ? `<p><strong>${esc(b[1])}</strong> ${esc(b[2])}</p>` : b[0] === 'news' ? `<p><strong>${esc(b[1])}</strong> ${NEWS[0] ? `<a href="${esc(NEWS[0].url)}">${esc(NEWS[0].title)}</a> · ${esc(NEWS[0].date)}` : ''}</p>` : `<p>${esc(b[1])}</p>`).join('\n');
}
export const aboutBody = v => `${blocks(COPY.about.blocks, v)}
<p class="kicker" id="investor-relations">${esc(COPY.investor.label)}</p><h2>${esc(COPY.investor.head)}</h2>
${blocks(COPY.investor.blocks, v)}`;
const ABOUT_JS = "(function(){if(/^investor\\./.test(location.hostname)&&!location.hash){var e=document.getElementById('investor-relations');if(e)e.scrollIntoView();}})();\n";
const TITLE = 'About Us · Investor Relations — Allooloo Technologies Corp.';
export async function about(request, env, ctx, inner) {
  const url = new URL(request.url); const p = url.pathname.replace(/\/+$/, '') || '/'; const host = ABOUT; const meta = { node: 'allooloo', as_of: today() };
  if (ICONS.includes(p) || p === '/estate.css' || p === '/webmcp.js' || p.startsWith('/swap/') || p.startsWith('/ops/')) return inner.fetch(new Request(`https://allooloo.io${p}${url.search}`, request), env, ctx);
  if (p === '/about.js') return text(ABOUT_JS, meta, 'text/javascript; charset=utf-8', 'public, max-age=300');
  if (p === '/robots.txt') return text(ROBOTS(host), meta, 'text/plain; charset=utf-8', 'public, max-age=86400');
  if (p === '/.well-known/security.txt') return text(SECURITY(host), meta, 'text/plain; charset=utf-8', 'public, max-age=86400');
  const desc = COPY.about.head + ' ' + COPY.investor.head;
  if (p === '/') { const v = await tileData(env, url); return new Response(page({ host, title: TITLE, desc, h1: COPY.about.head, state: 'record', eyebrow: COPY.about.label, asOf: today(), body: aboutBody(v), head: '<script src="/about.js" defer></script>', nocurrent: true }), { headers: headers(meta, { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'public, max-age=60, must-revalidate', 'Vary': 'Accept' }) }); }
  if (p === '/llms.txt') return text([`# ${host} — About Us · Investor Relations`, `1. ${COPY.about.head}`, `2. ${COPY.investor.head}`, `3. One page on two hosts: https://about.allooloo.ai (About Us) and https://investor.allooloo.ai (Investor Relations), the same body. Contact: the CEO footer line. Copy of record v${COPY.version}.`, `4. Operator: ${OPERATOR}. Surface version: ${SURFACES_VERSION}. Full text: /llms-full.txt.`].join('\n') + '\n', meta);
  if (p === '/facts.json') { const v = await tileData(env, url); return json({ domain: host, hosts: ABOUT_HOSTS, kind: 'the About/Investor page', operator: OPERATOR, corporate: CORPORATE, copy_of_record: 'v' + COPY.version, tiles: v, surface_version: SURFACES_VERSION, as_of: today() }, meta); }
  if (p === '/.well-known/mcp.json' || p === '/mcp.json' || p === '/.well-known/mcp/server-card.json') return json({ name: 'about-allooloo', kind: 'page (no MCP door on this host)', page: 'https://about.allooloo.ai/', doors: ['https://mcp.getissuer.ai/mcp', 'https://mcp.getorderability.ai/mcp', 'https://mcp.gettargetmarket.ai/mcp', 'https://mcp.getasof.ai/mcp', 'https://mcp.getfilings.ai/mcp', 'https://mcp.getticker.ai/mcp', 'https://mcp.getauditor.ai/mcp', 'https://mcp.getissuernews.ai/mcp'], operator: OPERATOR }, meta);   // DOORS-01: the doors order
  if (p === '/.well-known/agent-card.json' || p === '/.well-known/agent.json') return json({ name: 'Allooloo — About Us · Investor Relations', description: desc, url: 'https://about.allooloo.ai/', provider: { organization: OPERATOR, url: CORPORATE }, version: SURFACES_VERSION, capabilities: {}, skills: [], defaultInputModes: ['text/plain'], defaultOutputModes: ['text/html'], supportedInterfaces: [] }, meta);
  if (p === '/sitemap.xml') return text(sitemap(host, ['/', '/llms.txt', '/llms-full.txt']), meta, 'application/xml; charset=utf-8', 'public, max-age=3600');
  return json({ error: 'not_found', status: 404, paths: ['/', '/llms.txt', '/llms-full.txt', '/facts.json', '/.well-known/mcp.json', '/.well-known/agent-card.json', '/.well-known/jwks.json', '/.well-known/security.txt'] }, meta, 'no-store', 404);
}

// ---------- ABOUT-05 (CEO, 2026-11-20): the one About page, https://allooloo.io/about (routed in surfaces.js). The About Us + Investor Relations copy of
// record (about-copy.js) with the order's items 2-6. Outlet names are text links only; no logo. Spaces in the addresses are encoded (%20).
export const ABOUT_IO = { title: TITLE, desc: COPY.about.head + ' ' + COPY.investor.head, h1: COPY.about.head, eyebrow: COPY.about.label };
const FOUNDER = `<p><strong>About Matthew Keddy</strong></p>
<p><img src="/about/Matthew_Keddy.jpg" width="339" height="226" alt="Matthew Keddy, Founder and Chief Executive Officer of Allooloo" loading="lazy"></p>
<p>Matthew Keddy is Founder and Chief Executive Officer of Allooloo Technologies Corp., which makes agent-ready data on listed companies for capital markets. He secured the company's Microsoft AI Cloud Partner Program position. He is based in Vancouver.</p>
<p>As a thought leader, he is now building at a new inflection point: the agentic era. Programmers live inside the code. He has lived at the joins, where a new capability turns into something people pay for. That vantage point produced <a href="https://sri-10060.org/">Structured Rule Implosion (SRI)</a>, which he coined in March 2026, and it is a design principle for the Second Wave of the agentic era: agents consume the result of the rules, not the rules themselves. Deployed across his companies in 2026, SRI now serves more than 100 million in monthly AI agent traffic. He also coined the Know Your Product (KYP) model and the Agentic Private Office. As agents write more of the code, the scarce skill moves from writing it to knowing what should be built and why.</p>
<p>He started his career in the 1990s as Founder and Chief Executive Officer of a software company that built a comparison-shopping search engine, licensed to third parties and loaded with merchant inventory, alongside one of the early web customer relationship management (CRM) tools. It was his first inflection point, where technology met business, from the mid-1990s to the mid-2000s. In 1999 he bought and installed his first NVIDIA chips himself: the GeForce 256, the first graphics processing unit (GPU), for Quake III Arena sessions. He went on to build e-commerce for 50,000+ merchants, and he started and exited software companies and developed international teams.</p>
<p>Matthew Keddy is a globally recognized voice on the agentic economy, quoted in more than 30 countries and reaching an audience of over 1 billion. His insights have been featured in the Wall Street Journal, Dow Jones, MarketWatch, AP News, Morningstar, Fidelity and Seeking Alpha, on WGN-TV and KTLA 5, and in Nikkei, the South China Morning Post, The Globe and Mail, Les Échos and Manager Magazin, across several thousand outlets worldwide. He is a sought-after keynote speaker at select global events.</p>
<p>In the United States his coverage includes the Wall Street Journal, Dow Jones, MarketWatch, AP News, Morningstar, Fidelity, Seeking Alpha, TheStreet, StreetInsider, MSN, AOL, Webull, LatinFinance, Chain Drug Review, Store Brands, Washington City Paper, the Portland Tribune and Chinese Wire, with television on WGN-TV Chicago, KTLA 5 and PIX11. In Canada it includes The Globe and Mail, Yahoo! Finance Canada, The Canadian Business Journal, Canadian Manufacturing and CanTech Letter. In Latin America his coverage includes Revista Fortuna, Revista Cambio, Revista SuperMujer, Energía Hoy and Alcaldes de México in Mexico, Noticias Panamá 24 Horas, and Yahoo! Finanzas.</p>
<p>In the UK he has appeared in PA Media, AI Magazine, Technology Magazine, Sustainability Magazine, Supply Chain Magazine, Business Chief, The AI Journal, AI Forum, Sharecast, ADVFN, TradingView and Benzinga. In Germany his coverage includes Manager Magazin, Frankfurter Rundschau, Münchner Merkur, tz München, Augsburger Allgemeine, Lübecker Nachrichten, Main-Post, Express, Yahoo! Finanzen, onvista, boerse.de, wallstreet:online, FinanzNachrichten.de and Targobank. Across the rest of Europe it includes Les Échos, The Parisian Times and Central Charts in France; Le Soir in Belgium; Aargauer Zeitung and Bote der Urschweiz in Switzerland; Adnkronos and La Ragione in Italy; Europa Press, MercadoFinanciero and Bolsamanía in Spain; and Placera in Sweden.</p>
<p>In Asia-Pacific he has been quoted by Nikkei Shimbun, The Tokyo News, AI Watch and Moomoo Japan in Japan; IT Biz News, HAPS Magazine and The K Beauty Science in South Korea; We Do Any in Beijing; the South China Morning Post, Quamnet and Enterprise Asia in Hong Kong; The Malaysian Reserve; Tirto.id in Indonesia; The Saigon Times in Vietnam; Thailand Business News; Cambodia Investment Review; The Manila Times in the Philippines; Fibre2Fashion in India; AAP, Sky Digital, Telegraph Magazine and Startup News Asia in Australia; Macau Business; Taiwan News; and Vulcan Post, DeepTech Times, TNGlobal and New Gravitē in Singapore.</p>
<p>For keynote and media requests, <a href="https://allooloo.io/about#contact">contact Matthew Keddy</a>.</p>`;   /* BIO-05 (CEO, 2026-11-28; supersedes BIO-01 to 04): the bio in full, exactly as written; before-copy nav02.pre-bio01-2026-11-28.js */
const enc = u => u.replace(/ /g, '%20');
import { RELEASES, ALL_RELEASES, countLine } from './releases.js';   // ALLOOLOO-PRESS-01: the releases in one list
const link = (t, u, dl) => `<a href="${esc(enc(u))}"${dl ? ' download' : ''}>${esc(t)}</a>`;
const ul = items => `<ul>\n${items.map(x => `<li>${x}</li>`).join('\n')}\n</ul>`;   // one item a line: the Markdown twin keeps them apart
// ABOUT-08 (CEO, 2026-11-20): the 20 November 2026 release at the top of In the news; the 22 October release beneath as it was
// CEO paste, 2026-11-21: the 20 November release's reach line and its 43 outlets, from PR Newswire's pickup report — names and addresses as given
const LATEST = [RELEASES[0].headline, RELEASES[0].link, RELEASES[0].date];   // the Investor Relations line: the newest release
const releaseRow = r => `<p>${link(r.headline, r.link)} · ${esc(r.date)}</p>
<p>${esc(countLine(r))}</p>
<p>As carried by:</p>
${ul(r.carried.map(([t, u]) => (u ? link(t, u) : esc(t)))).replace('<ul>', '<ul class="cols">')}`;   // ALLOOLOO-PRESS-02: the outlets in columns (estate.css .cols), down each column then across, in the list's order
const NEWS_BLOCK = `<p><strong>In the news</strong></p>
${RELEASES.map(releaseRow).join('\n')}
<p>${link('All releases', ALL_RELEASES)}</p>`;
const DOWNLOADS = `<p><strong>Downloads</strong></p>
${ul([link('CEO photo', '/about/Matthew_Keddy.jpg', true)])}`;   // ALLOOLOO-RADAR-01 (2026-11-21): the data download line is gone
function tilesIo(v) {   // item 3: the 30-day calls tile becomes typed text
  return scale([[n(v.countries), 'Countries live', '', 'ring'], [n(v.issuers), 'Issuers on the record', '', 'issuer'], [n(v.history), 'Dated disclosures', '', 'record'], [n(v.iw_rows), 'Issuer News signed rows', '', 'pulse']])
    + scale([['100M', 'AI agent traffic a month', '', 'desk'], [n(v.opsagents), 'OpsAgents on the fleet', '', 'key'], [n(v.regions), 'Azure regions, in-country', '', 'ring'], [n(v.arks), 'AWS arks, 60-minute standby', '', 'receipt']]);
}
function blocksIo(list, v) {
  return list.map(b => b[0] === 'tiles' ? tilesIo(v) : b[0] === 'news' ? NEWS_BLOCK : (b[0] === 'lead' && b[1] === "Who's behind it.") ? FOUNDER
    : (b[0] === 'lead' && b[1] === 'For investors.') ? `<p><strong>Latest release.</strong> ${link(LATEST[0], LATEST[1])} · ${esc(LATEST[2])} · ${link('All releases', ALL_RELEASES)}</p>\n<p><strong>${esc(b[1])}</strong> ${esc(b[2])}</p>`   /* ABOUT-08 2 */
    : b[0] === 'lead' ? `<p><strong>${esc(b[1])}</strong> ${esc(b[2])}</p>` : `<p>${esc(b[1])}</p>`).join('\n');
}
export const aboutIoBody = (v, host) => `${blocksIo(COPY.about.blocks, v)}
<p class="kicker" id="investor-relations">${esc(COPY.investor.label)}</p><h2>${esc(COPY.investor.head)}</h2>
${blocksIo(COPY.investor.blocks, v)}
${DOWNLOADS}
${contactSection(host)}`;
// item 7: the two hosts forward, every path; investor lands at the Investor Relations section
export const aboutForward = u => new Response(null, { status: 301, headers: { location: /^(www\.)?investor\./.test(u.hostname) ? 'https://allooloo.io/about#investor-relations' : 'https://allooloo.io/about', 'cache-control': 'public, max-age=3600' } });

// ABOUT-06 (CEO, 2026-11-20): agentic-radar.ai (and its .com/.org/.io twins) forwards 301, every path, to the one About page
export const isRadar = h => /^agentic-radar\.(ai|com|org|io)$/.test(String(h || '').replace(/^www\./, ''));
export const radarForward = () => new Response(null, { status: 301, headers: { location: 'https://allooloo.io/about', 'cache-control': 'public, max-age=3600' } });
