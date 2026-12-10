"""Practice Desk page /desk/ (v26, 26 Nov 2026). Free 90-day check form + the one paid plan for firms.
Spec: claude/chat-sync.md, request "PRACTICE DESK SITE CHANGES" (REVIEW 2, claude/founder-review-2026-11.md).
The check form saves to Supabase pilot_interest with offer = 'desk'; requests show in the daily ops email."""
from __future__ import annotations

import json
import os
from pathlib import Path

import legal
import sitegen
from sitegen import SITE_URL, _cfg_pricing, _inr, e, page


def _plan() -> dict:
    for p in _cfg_pricing().get("plans", []):
        if p.get("desk"):
            return p
    return {}


def plan_box() -> str:
    p = _plan()
    if not p.get("monthly"):
        return ""
    m, y = p["monthly"], p["yearly"]
    feats = "".join(f'<li><span class="tick">✓</span><span>{e(f["text"])}</span></li>' for f in p.get("features", []))
    return f"""<div class="card" id="plan"><span class="plan">{e(p['name'])}</span><div class="m">{e(p.get('for', ''))}</div>
<div class="price">₹{_inr(m['price'])}<span class="m">/month</span></div>
<p class="m">or ₹{_inr(y['price'])}/year. Founding price: the first 10 firms that pay yearly keep ₹{_inr(y['price'])} a year
for as long as they stay (ends when 10 firms have joined or on 31 March 2027).</p>
<ul class="feats">{feats}</ul>
<div><a class="btn ghost" href="{e(m['url'])}">Monthly ₹{_inr(m['price'])}</a>
<a class="btn ghost" href="{e(y['url'])}">Yearly ₹{_inr(y['price'])}</a></div>
<p class="m">Pay with the email you use with us. Plans never renew automatically. 7-day refund on your first payment, and a full
refund in the first 60 days if we flagged nothing relevant to your clients. <a href="{SITE_URL}/refund.html">Refund Policy</a></p></div>"""


def body() -> str:
    cfg = json.dumps({"url": os.getenv("SUPABASE_URL", ""), "key": os.getenv("SUPABASE_ANON_KEY", "")})
    mail = e(legal.cfg()["email"])
    return f"""<style>.desk h1{{font-size:32px;line-height:1.2;margin:8px 0}}.desk textarea,.desk input[type=email]{{width:100%;font-size:16px;font-family:inherit}}
.desk .btn{{font-size:16px}}</style>
<div class="desk">
<div class="page-h"><div class="eyebrow"><i></i>Sagarlekh Practice Desk</div>
<h1>Every client. Every rule change. Every EO date.</h1>
<p class="m" style="font-size:17px">For EXIM consultants, CAs and customs brokers.</p></div>
<div class="card" id="signup"><h2 style="margin-top:0">Get a free 90-day check</h2>
<form id="dk" autocomplete="on">
<label class="l" for="dk-prod">What do your clients export? <span class="m">(product names only, no client names)</span></label>
<textarea id="dk-prod" name="details" rows="3" required maxlength="1000" placeholder="e.g. basmati rice, steel fasteners, cotton bedsheets, pharma APIs"></textarea>
<label class="l" for="dk-email">Your work email</label>
<input id="dk-email" name="email" type="email" autocomplete="email" required maxlength="254" placeholder="you@yourfirm.in">
<label class="m agree"><input type="checkbox" required> <span>I am 18 or older and agree to receive the check and emails about it.
See the <a href="{SITE_URL}/data-terms.html">Data terms</a> and <a href="{SITE_URL}/privacy.html">Privacy Policy</a>.</span></label>
<div class="hp" aria-hidden="true"><label for="dk-web">Leave empty</label><input id="dk-web" name="website" tabindex="-1" autocomplete="off"></div>
<button class="btn">Get a free 90-day check</button>
<div id="dk-msg" role="status" aria-live="polite"></div></form>
<p class="m">We email the check within 48 hours. Every item links the official PDF.</p></div>
{plan_box()}
<p class="m"><a href="{SITE_URL}/data-terms.html">Data terms for firms</a>: product names only, never client names; nothing shared;
not used to train AI; deleted within 7 days on request; Excel export any time.</p>
<p class="m">{e(sitegen.scope_line())} Port public notices are not covered.</p>
<p class="m">Made in Jaipur by Naman Singhal · <a href="mailto:{mail}">{mail}</a></p>
</div>
<script>(function(){{const C={cfg};
document.getElementById('dk').onsubmit=async ev=>{{ev.preventDefault();const f=ev.target,m=document.getElementById('dk-msg');
if(f.website.value){{m.textContent='Thank you.';return;}}m.textContent='Sending…';
const q=new URLSearchParams(location.search),ref=(q.get('ref')||q.get('utm_source')||'').replace(/[^\\w.-]/g,'').slice(0,40);
const body={{offer:'desk',email:f.email.value.trim().toLowerCase(),details:f.details.value.trim().slice(0,1000),
page:('/desk/'+(ref?'?ref='+ref:'')).slice(0,100)}};
try{{const r=await fetch(C.url+'/rest/v1/pilot_interest',{{method:'POST',headers:{{apikey:C.key,Authorization:'Bearer '+C.key,
'Content-Type':'application/json',Prefer:'return=minimal'}},body:JSON.stringify(body)}});
if(r.ok){{m.textContent='Thank you. We will email your free 90-day check within 48 hours.';f.reset();window.slTrack&&window.slTrack('pilot');}}
else m.textContent='Something went wrong. Please email {mail}.';}}catch(_){{m.textContent='Network error. Please email {mail}.';}}}};}})();</script>"""


def build(root: str | Path = "public") -> list[str]:
    d = Path(root) / "desk"
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(page("Practice Desk for EXIM consultants, CAs and customs brokers | Sagarlekh", body(),
                                       "Every client, every rule change, every export-obligation date. Free 90-day check."),
                                  encoding="utf-8")
    return ["desk/index.html"]
