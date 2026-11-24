"""Instagram landing page /ig/ (v25). Mobile-first, noindex, 2-field sign-up saved with source = 'ig'.
Spec: claude/instagram-campaign.md, Step 1 (CUSTOMERS chat, 24 Nov 2026)."""
from __future__ import annotations

import json
import os
from pathlib import Path

import legal
from sitegen import SITE_URL, _product_groups, _tg, e, page

EXAMPLE_ID = "ea828995f8961172"   # LIFT scheme, DGFT Trade Notice 36/2026-27 (17 Nov 2026)
INSTAGRAM = "https://www.instagram.com/dharalabs_/"


def pick_example(notices: list[dict]) -> dict | None:
    """The notice named in the spec; if it is missing, the newest high-impact notice with a summary."""
    ok = [n for n in notices if n.get("summary")]
    for n in ok:
        if n.get("id") == EXAMPLE_ID:
            return n
    ok.sort(key=lambda n: str(n.get("notice_date") or ""), reverse=True)
    return next((n for n in ok if n.get("impact") == "high"), ok[0] if ok else None)


def example_card(n: dict | None) -> str:
    if not n:
        return ""
    s = n["summary"]
    rows = [("Who", s.get("who_is_affected")), ("What to do", s.get("action_required")), ("Deadline", s.get("deadline"))]
    body = "".join(f"<p><b>{k}:</b> {e(v)}</p>" for k, v in rows if v)
    hi = f'<p class="deva" lang="hi">{e(s["headline_hi"])}</p>' if s.get("headline_hi") else ""
    return f"""<div class="card ig-ex"><div class="eyebrow"><i></i>Example alert</div>
<h2>{e(s.get('headline') or n['title'])}</h2>
<p class="m">{e(n['authority'])} {e(n['kind'])} {e(n.get('number') or '')} · {e(n.get('notice_date') or '')}</p>
{body}{hi}<p><a href="{SITE_URL}/n/{e(n['id'])}.html?ref=ig">Read the full alert</a></p></div>"""


def body(notices: list[dict]) -> str:
    cfg = json.dumps({"url": os.getenv("SUPABASE_URL", ""), "key": os.getenv("SUPABASE_ANON_KEY", "")})
    groups = json.dumps([{"n": g["name"], "k": [k.lower() for k in g.get("keywords", [])], "c": [str(c) for c in g["codes"]]}
                         for g in _product_groups()], ensure_ascii=False).replace("</", "<\\/")
    count = sum(1 for n in notices if n.get("summary"))
    tg = _tg()
    mail = e(legal.cfg()["email"])
    links = [f'<a href="{SITE_URL}/alerts.html?ref=ig">See all alerts</a>']
    if tg:
        links.append(f'<a href="https://t.me/{e(tg)}">Join on Telegram</a>')
    links.append(f'<a href="{INSTAGRAM}">Instagram @dharalabs_</a>')
    return f"""<style>.ig h1{{font-size:30px;line-height:1.2;margin:8px 0}}.ig .deva{{font-size:18px}}
.ig form input[type=email],.ig form input#ig-prod{{width:100%;font-size:17px}}.ig .btn{{width:100%;font-size:17px;margin-top:10px}}
.ig-ex h2{{font-size:20px;margin:6px 0}}.ig .proof{{font-size:14px}}.ig .links a{{margin-right:14px}}</style>
<div class="ig">
<h1>A new DGFT rule can change your export money. Know the same day.</h1>
<p class="deva" lang="hi">नया DGFT नियम आपके निर्यात के पैसे बदल सकता है। उसी दिन जानिए।</p>
<p>Tell us what you sell. We read every new DGFT notice and email you the ones that touch your product, in plain English
with a Hindi line. Free for 14 days, then a free weekly digest (or a paid plan if you want same-day alerts).</p>
<div class="card" id="signup"><form id="igf" autocomplete="on">
<label class="l" for="ig-prod">What do you sell?</label>
<input id="ig-prod" name="products" required maxlength="200" placeholder="e.g. wooden handicrafts, basmati rice, steel castings">
<div id="ig-codes" class="m" aria-live="polite"></div>
<label class="l" for="ig-email">Your email</label>
<input id="ig-email" name="email" type="email" autocomplete="email" required maxlength="254" placeholder="you@example.com">
<label class="m agree"><input type="checkbox" required> <span>I am 18 or older and agree to receive alert emails. I can unsubscribe
anytime. See the <a href="{SITE_URL}/privacy.html">Privacy Policy</a>.</span></label>
<div class="hp" aria-hidden="true"><label for="ig-web">Leave empty</label><input id="ig-web" name="website" tabindex="-1" autocomplete="off"></div>
<button class="btn">Send me free alerts</button>
<p class="m">No card. Unsubscribe any time.</p>
<div id="ig-msg" role="status" aria-live="polite"></div></form></div>
{example_card(pick_example(notices))}
<p class="proof m">{count}+ DGFT notices explained since Sep 2026 · Checked every day · Every alert links the official DGFT PDF</p>
<p class="m">We cover DGFT notices. Customs duty and BIS rules: not yet.</p>
<p class="links">{' · '.join(links)}</p>
<p class="m">Made in Jaipur by Naman Singhal, Sagarlekh · <a href="mailto:{mail}">{mail}</a></p>
</div>
<script>(function(){{const C={cfg},G={groups};
function codesFor(t){{const out=new Set();(t||'').toLowerCase().split(/[,;\\n]+/).map(s=>s.trim()).filter(Boolean).forEach(q=>{{
 const d=q.replace(/\\s/g,'');if(/^[0-9]{{2,8}}$/.test(d)){{out.add(d);return;}}
 G.forEach(g=>{{if(g.n.toLowerCase().includes(q)||g.k.some(k=>k.length>2&&(q.includes(k)||(q.length>=4&&k.includes(q)))))g.c.forEach(c=>out.add(c));}});}});
 return [...out].slice(0,60);}}
const prod=document.getElementById('ig-prod'),hint=document.getElementById('ig-codes');
prod.addEventListener('input',()=>{{const k=codesFor(prod.value);hint.textContent=k.length?('We will watch HS codes: '+k.slice(0,12).join(', ')+(k.length>12?' …':'')):'';}});
document.getElementById('igf').onsubmit=async ev=>{{ev.preventDefault();const f=ev.target,m=document.getElementById('ig-msg');
if(f.website.value){{m.textContent='Thank you.';return;}}m.textContent='Saving…';
const body={{email:f.email.value.trim().toLowerCase(),products:prod.value.trim().slice(0,200),hs_prefixes:codesFor(prod.value),source:'ig'}};
try{{const r=await fetch(C.url+'/rest/v1/subscribers',{{method:'POST',headers:{{apikey:C.key,Authorization:'Bearer '+C.key,
'Content-Type':'application/json',Prefer:'return=minimal'}},body:JSON.stringify(body)}});
if(r.ok||r.status===409){{m.textContent='Done. Within 24 hours you get a welcome email with the recent DGFT notices for your products. (If this email was already subscribed, nothing changes.)';
f.reset();hint.textContent='';window.slTrack&&window.slTrack('signup');}}
else m.textContent='Something went wrong. Please try again or write to {mail}.';}}catch(_){{m.textContent='Network error. Please try again.';}}}};}})();</script>"""


def build(root: str | Path = "public", notices: list[dict] | None = None) -> list[str]:
    d = Path(root) / "ig"
    d.mkdir(parents=True, exist_ok=True)
    html = page("Know the same day when DGFT rules change | Sagarlekh", body(notices or []),
                "Plain-English DGFT alerts for your product, with a Hindi line. Free.")
    html = html.replace('<meta name="description"', '<meta name="robots" content="noindex,nofollow"><meta name="description"', 1)
    (d / "index.html").write_text(html, encoding="utf-8")
    return ["ig/index.html"]
