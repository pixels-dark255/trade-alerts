"""Instagram landing page /ig/ (v25). Mobile-first, noindex, 2-field sign-up saved with source = 'ig'.
Spec: claude/instagram-campaign.md, Step 1 (CUSTOMERS chat, 24 Nov 2026)."""
from __future__ import annotations

import json
import os
from pathlib import Path

import legal
import sitegen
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


def recent_index(notices: list[dict], days: int = 90) -> list[dict]:
    """Small JSON index for the instant product check (v27): last `days` days, summaries only."""
    from datetime import date, timedelta
    cut = (date.today() - timedelta(days=days)).isoformat()
    out = []
    for n in notices:
        s = n.get("summary") or {}
        if not s or str(n.get("notice_date") or "") < cut:
            continue
        out.append({"i": n["id"], "h": s.get("headline") or n.get("title") or "", "d": n.get("notice_date") or "",
                    "k": f"{n.get('authority') or ''} {n.get('kind') or ''} {n.get('number') or ''}".strip(),
                    "a": s.get("action_required") or "", "dl": s.get("deadline") or "",
                    "c": [str(x) for x in (n.get("hs_codes") or [])],
                    "all": "Services & Procedures (all exporters)" in (n.get("sectors") or []) and n.get("impact") == "high",
                    "im": n.get("impact") or "low"})
    out.sort(key=lambda x: x["d"], reverse=True)
    return out


def body(notices: list[dict]) -> str:
    cfg = json.dumps({"url": os.getenv("SUPABASE_URL", ""), "key": os.getenv("SUPABASE_ANON_KEY", "")})
    groups = json.dumps([{"n": g["name"], "k": [k.lower() for k in g.get("keywords", [])], "c": [str(c) for c in g["codes"]]}
                         for g in _product_groups()], ensure_ascii=False).replace("</", "<\\/")
    count = sum(1 for n in notices if n.get("summary"))
    idx = json.dumps(recent_index(notices), ensure_ascii=False).replace("</", "<\\/")
    tg = _tg()
    mail = e(legal.cfg()["email"])
    links = [f'<a href="{SITE_URL}/alerts.html?ref=ig">See all alerts</a>']
    if tg:
        links.append(f'<a href="https://t.me/{e(tg)}">Join on Telegram</a>')
    links.append(f'<a href="{INSTAGRAM}">Instagram @dharalabs_</a>')
    return f"""<style>.ig h1{{font-size:30px;line-height:1.2;margin:8px 0}}.ig .deva{{font-size:18px}}
.ig form input[type=email],.ig form input#ig-prod{{width:100%;font-size:17px}}.ig #ig-res a{{word-break:break-word}}.ig .btn{{width:100%;font-size:17px;margin-top:10px}}
.ig-ex h2{{font-size:20px;margin:6px 0}}.ig .proof{{font-size:14px}}.ig .links a{{margin-right:14px}}</style>
<div class="ig">
<h1>Which trade rule changes hit your product?</h1>
<p class="deva" lang="hi">आपके प्रोडक्ट पर कौन से नियम बदले? अभी देखिए।</p>
<p>Type what you sell. See right now every {e(sitegen.COVERS)} change from the last 90 days that touched it, in plain English. Free, no sign-up.</p>
<div class="card" id="check"><form id="igc" role="search">
<label class="l" for="ig-prod">What do you sell?</label>
<input id="ig-prod" name="products" required maxlength="200" placeholder="e.g. basmati rice, wooden handicrafts, steel castings">
<button class="btn" type="submit">Check my product</button></form>
<div id="ig-res" aria-live="polite"></div></div>
<div class="card" id="signup" hidden><h2 style="margin-top:0;font-size:20px">Get the next change by email</h2>
<p class="m">We email you the same day a new notice touches your product. Free for 14 days, then a free weekly digest.</p>
<form id="igf" autocomplete="on">
<label class="l" for="ig-email">Your email</label>
<input id="ig-email" name="email" type="email" autocomplete="email" required maxlength="254" placeholder="you@example.com">
<label class="m agree"><input type="checkbox" required> <span>I am 18 or older and agree to receive alert emails. I can unsubscribe
anytime. See the <a href="{SITE_URL}/privacy.html">Privacy Policy</a>.</span></label>
<div class="hp" aria-hidden="true"><label for="ig-web">Leave empty</label><input id="ig-web" name="website" tabindex="-1" autocomplete="off"></div>
<button class="btn">Email me the next change</button>
<p class="m">No card. Unsubscribe any time.</p>
<div id="ig-msg" role="status" aria-live="polite"></div></form></div>
{example_card(pick_example(notices))}
<p class="proof m">{count}+ notices explained since Sep 2026. Checked every day. Every alert links the official PDF.</p>
<p class="m">{e(sitegen.scope_line())} BIS rules: not yet.</p>
<p class="links">{' · '.join(links)}</p>
<p class="m">Made in Jaipur by Naman Singhal, Sagarlekh · <a href="mailto:{mail}">{mail}</a></p>
</div>
<script>(function(){{const C={cfg},G={groups},N={idx};
function esc(t){{return String(t||'').replace(/[&<>"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}})[c]);}}
function codesFor(t){{const out=new Set();(t||'').toLowerCase().split(/[,;\\n]+/).map(s=>s.trim()).filter(Boolean).forEach(q=>{{
 const d=q.replace(/\\s/g,'');if(/^[0-9]{{2,8}}$/.test(d)){{out.add(d);return;}}
 G.forEach(g=>{{if(g.n.toLowerCase().includes(q)||g.k.some(k=>k.length>2&&(q.includes(k)||(q.length>=4&&k.includes(q)))))g.c.forEach(c=>out.add(c));}});}});
 return [...out].slice(0,60);}}
function card(n,tag){{return '<div class="grp" style="margin:10px 0"><b><a href="/n/'+esc(n.i)+'.html?ref=ig-check">'+esc(n.h)+'</a></b>'+
 '<div class="m">'+esc(n.k)+' · '+esc(n.d)+(tag?' · '+tag:'')+'</div>'+(n.a?'<div><b>What to do:</b> '+esc(n.a)+'</div>':'')+
 (n.dl?'<div><b>Deadline:</b> '+esc(n.dl)+'</div>':'')+'</div>';}}
const prod=document.getElementById('ig-prod'),res=document.getElementById('ig-res'),sign=document.getElementById('signup');
document.getElementById('igc').onsubmit=ev=>{{ev.preventDefault();const q=prod.value.trim();if(!q)return;const k=codesFor(q);
 const hit=N.filter(n=>k.length&&n.c.some(a=>k.some(b=>a.startsWith(b)||b.startsWith(a))));
 const all=N.filter(n=>n.all&&!hit.includes(n)).slice(0,3);
 let h='';
 if(!k.length)h='<p>We could not match <b>'+esc(q)+'</b> to HS codes yet. Try a simpler word (e.g. rice, carpets, steel) or type an HS code like 1006.</p>';
 else if(hit.length)h='<p><b>'+hit.length+' rule change'+(hit.length>1?'s':'')+' in the last 90 days touched '+esc(q)+'</b> (HS '+esc(k.slice(0,6).join(', '))+(k.length>6?' …':'')+'):</p>'+hit.slice(0,8).map(n=>card(n,'')).join('');
 else h='<p>No rule change in the last 90 days touched <b>'+esc(q)+'</b> (HS '+esc(k.slice(0,6).join(', '))+'). That is normal: notices come irregularly.</p>';
 if(all.length)h+='<p class="m" style="margin-top:14px">Changes for all exporters:</p>'+all.map(n=>card(n,'all exporters')).join('');
 res.innerHTML=h;sign.hidden=false;window.slTrack&&window.slTrack('check_done');}};
document.getElementById('igf').onsubmit=async ev=>{{ev.preventDefault();const f=ev.target,m=document.getElementById('ig-msg');
if(f.website.value){{m.textContent='Thank you.';return;}}m.textContent='Saving…';
const body={{email:f.email.value.trim().toLowerCase(),products:prod.value.trim().slice(0,200),hs_prefixes:codesFor(prod.value),source:'ig'}};
try{{const r=await fetch(C.url+'/rest/v1/subscribers',{{method:'POST',headers:{{apikey:C.key,Authorization:'Bearer '+C.key,
'Content-Type':'application/json',Prefer:'return=minimal'}},body:JSON.stringify(body)}});
if(r.ok||r.status===409){{m.textContent='Done. Within 24 hours you get a welcome email with the recent notices for your product. (If this email was already subscribed, nothing changes.)';
f.reset();window.slTrack&&window.slTrack('signup');}}
else m.textContent='Something went wrong. Please try again or write to {mail}.';}}catch(_){{m.textContent='Network error. Please try again.';}}}};}})();</script>"""


def build(root: str | Path = "public", notices: list[dict] | None = None) -> list[str]:
    d = Path(root) / "ig"
    d.mkdir(parents=True, exist_ok=True)
    html = page("Which trade rule changes hit your product? | Sagarlekh", body(notices or []),
                "Plain-English alerts on trade rule changes for your product, with a Hindi line. Free.")
    html = html.replace('<meta name="description"', '<meta name="robots" content="noindex,nofollow"><meta name="description"', 1)
    (d / "index.html").write_text(html, encoding="utf-8")
    return ["ig/index.html"]
