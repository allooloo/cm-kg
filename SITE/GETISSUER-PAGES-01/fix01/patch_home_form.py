r"""patch_home_form.py — ALLOOLOO-FIX-01 item 1: the getissuer.ai home carries the Build Guide getissuer v1 section 8 form, the same as its market and issuer pages:
heading Questions; Name · Company · Work email · Message; hidden site = getissuer.ai and page = https://getissuer.ai/; after sending, the plain line on the same page.
Nothing else on the page changes. The page's content policy lets the form return to getissuer.ai (browsers apply form-action to the return). Before-copies beside."""
import os, shutil
W = 'C:\\ALLOOLOO\\CM-KG\\ESTATE\\worker\\'
def edit(f, pairs):
    p = W + f; pre = W + f[:-3] + '.pre-fix01-2026-11-28.js'
    if not os.path.exists(pre): shutil.copy2(p, pre)
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (f, s.count(a), a[:90]); s = s.replace(a, b, 1)
    open(p, 'w', encoding='utf-8', newline='').write(s); print(f, 'ok', len(pairs))
edit('doors027.js', [
 ("${marketsSection(ctx)}${contactSection(host)}`;", "${marketsSection(ctx)}${giForm(host, ctx)}`;"),
 ("export function getissuerBody(ctx, host) {",
  """// ALLOOLOO-FIX-01 (CEO, 2026-11-28): the home's form is the guide's section 8 form, as on the market and issuer pages (issuer-site.js form()); posts to the form of record
function giForm(host, ctx) {
  const page = `https://${host}/`; const next = page + '?sent=1#contact';
  return `<section class="sec contact"><h2 id="contact-h">Questions</h2>${ctx && ctx.sent ? '<p class="lead"><strong>Thank you. We will reply to your work email.</strong></p>' : ''}
<form id="contact" action="https://formspree.io/f/moeqzgll" method="POST" accept-charset="UTF-8"><input type="hidden" name="site" value="${esc(host)}"><input type="hidden" name="page" value="${esc(page)}"><input type="hidden" name="_subject" value="${esc(host)} contact"><input type="hidden" name="_next" value="${esc(next)}"><input type="text" name="_gotcha" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<label for="f-name">Name</label><input id="f-name" type="text" name="name" required autocomplete="name"><label for="f-company">Company</label><input id="f-company" type="text" name="company" required autocomplete="organization">
<label for="f-email">Work email</label><input id="f-email" type="email" name="email" required autocomplete="email"><label for="f-message">Message</label><textarea id="f-message" name="message" rows="5" required></textarea><button type="submit">Send</button></form></section>`;
}
export function getissuerBody(ctx, host) {"""),
])
edit('surfaces.js', [
 ("      if (c.kind === 'getissuer') { ctx.ipm = await D27.ipMarkets(); ctx.live = ctx.live || live; }",
  "      if (c.kind === 'getissuer') { ctx.ipm = await D27.ipMarkets(); ctx.live = ctx.live || live; ctx.sent = url.searchParams.get('sent') === '1'; }"),
 ("        if (c.kind === 'zone02') r0.headers.set('cache-control', 'public, max-age=60, must-revalidate, no-transform');",
  "        if (c.kind === 'zone02') r0.headers.set('cache-control', 'public, max-age=60, must-revalidate, no-transform');\n        if (c.kind === 'getissuer') { const csp = r0.headers.get('Content-Security-Policy') || ''; if (csp.includes('form-action ')) r0.headers.set('Content-Security-Policy', csp.replace('form-action ', `form-action 'self' https://${host} `)); }   // ALLOOLOO-FIX-01: the home form returns to this page"),
])
