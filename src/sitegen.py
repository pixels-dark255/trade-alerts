"""Agent 4 — SEO site builder: one public page per notice + landing/signup page.

Every notice page is indexable by Google, so the archive itself becomes the
free acquisition channel (people search for "DGFT notification 23/2025-26").

UI: Sagarlekh brand C1 'Shirorekha S' — navy #0f2a4a, blue #1f6feb. Logo files live in /assets.
"""
from __future__ import annotations

import html
import json
from urllib.parse import quote
import os
import shutil
from pathlib import Path

import legal
from digest import IMPACT_ORDER, SITE_NAME, SITE_URL, calendar_links, ics_text, rank

e = html.escape

# ---------- brand assets: logo + favicons are files in <repo>/assets, copied into the site on build ----------
ASSETS = Path(__file__).resolve().parents[1] / "assets"

WAVE = ('<svg class="wave" viewBox="0 0 600 40" preserveAspectRatio="none" fill="none" aria-hidden="true">'
        '<path d="M0 14' + "".join(" c12.5-10 25-10 37.5 0 s25 10 37.5 0" for _ in range(8)) + '" stroke="#1f6feb" stroke-width="2.5"/>'
        '<path d="M0 30h600" stroke="#0B2536" stroke-width="1.5"/></svg>')

ICON = {
    "doc": '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5"/><path d="M10 13h6M10 17h4"/>',
    "plain": '<path d="M4 6h16M4 12h10M4 18h13"/>',
    "send": '<path d="M21 4L3 11l6 2.5L19 6l-8 9v5l3.5-4 4.5 3z"/>',
    "hash": '<path d="M5 9h14M5 15h14M10 4L8 20M16 4l-2 16"/>',
    "ext": '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
}


def icon(name: str, size: int = 22, color: str = "currentColor") -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.75" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICON[name]}</svg>')


FONTS = (f'<link rel="stylesheet" href="{SITE_URL}/assets/fonts/fonts.css">'
         f'<link rel="stylesheet" href="{SITE_URL}/assets/site.css">')

CSS = """:root{--ink:#0f2a4a;--teal:#1a5fd0;--gold:#1a5fd0;--shallow:#E3EDFD;--paper:#F6F8FB;--line:#E3E8EF;--slate:#4F5F73;
--sans:'IBM Plex Sans','Helvetica Neue',Arial,sans-serif;--mono:'IBM Plex Mono',ui-monospace,Consolas,monospace;--deva:'Tiro Devanagari Hindi','Noto Sans Devanagari',serif}
*{box-sizing:border-box}html{scroll-padding-top:84px}body{margin:0;font-family:var(--sans);color:var(--ink);background:var(--paper);line-height:1.55;-webkit-font-smoothing:antialiased}
a{color:var(--teal)}a:hover{color:var(--ink)}
.w{max-width:1120px;margin:auto;padding:0 20px}
.nav{position:sticky;top:0;z-index:10;background:var(--ink);border-bottom:1px solid #1d3d63}
.nav .w{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;padding-top:12px;padding-bottom:12px}
.brand{display:flex;align-items:center}.brand img{display:block;height:40px;width:auto}
.nav nav{display:flex;flex-wrap:wrap;align-items:center;gap:20px;font-weight:500;font-size:15px}
.nav nav a{color:#fff;text-decoration:none}.nav nav a:hover{color:#8DB8FF}.nav .btn{background:var(--teal)}.nav .btn:hover{background:#fff;color:var(--ink)!important}
.btn{display:inline-block;background:var(--ink);color:#fff!important;text-decoration:none;font-weight:600;padding:11px 18px;border-radius:10px;border:0;cursor:pointer;font-family:inherit;font-size:15px}
.btn:hover{background:var(--teal)}.btn.ghost{background:transparent;color:var(--ink)!important;border:1.5px solid var(--ink)}.btn.ghost:hover{background:var(--shallow)}
.eyebrow{display:flex;align-items:center;gap:10px;font-family:var(--mono);font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--teal)}
.eyebrow i{width:8px;height:8px;border-radius:50%;background:var(--gold)}
.hero{display:flex;flex-wrap:wrap;gap:48px;align-items:flex-start;padding:56px 0 36px}
.hero>div{flex:1 1 440px;min-width:0}
.hero h1{margin:16px 0;font-size:clamp(36px,5.4vw,58px);line-height:1.04;font-weight:600;letter-spacing:-.035em}
.hero h1 span{color:var(--teal)}.hero p{font-size:19px;color:#33475B;max-width:540px;margin:0 0 18px}
.deva{font-family:var(--deva);color:var(--teal)}
.wave{display:block;width:100%;height:40px;margin:8px 0}
.trust{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:18px;padding:18px 0 8px}
.trust>div{display:flex;gap:12px;align-items:flex-start}.trust svg{flex-shrink:0;margin-top:2px}.trust b{display:block}.trust span{font-size:14px;color:var(--slate)}
h2{font-size:30px;font-weight:600;letter-spacing:-.02em;margin:48px 0 8px}
.card{background:#fff;border:1px solid var(--line);border-radius:16px;padding:22px;margin:14px 0}
.notice h3{margin:10px 0 6px;font-size:20px;font-weight:600;letter-spacing:-.01em;line-height:1.3}.notice h3 a{color:var(--ink);text-decoration:none}.notice h3 a:hover{color:var(--teal)}
.top{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px}
.chips{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.src{font-family:var(--mono);font-size:12px;font-weight:500;background:var(--ink);color:#fff;padding:5px 10px;border-radius:7px}
.b{font-size:12.5px;font-weight:600;padding:4px 11px;border-radius:999px}.high{background:#FBE3D2;color:#8A3B12}.medium{background:#FDEFD3;color:#7A4A06}.low{background:#ECEFEE;color:var(--slate)}
.m{color:var(--slate);font-size:13px}.num{font-family:var(--mono);font-size:12px;color:var(--slate)}
.rows{display:grid;grid-template-columns:130px minmax(0,1fr);gap:8px 14px;margin-top:12px;font-size:15px}
.rows>span:nth-child(odd){font-family:var(--mono);font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--slate);padding-top:3px}
.foot{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;border-top:1px dashed var(--line);margin-top:14px;padding-top:12px}
.hs{font-family:var(--mono);font-size:12px;background:var(--shallow);padding:4px 9px;border-radius:6px}
#signup{box-shadow:0 18px 40px -26px rgba(15,42,74,.4)}#signup h2{margin:0 0 4px;font-size:24px}
label.l{display:block;font-size:14px;font-weight:600;margin-top:10px}
input,select{font:inherit;font-size:15px;padding:12px 14px;border:1.5px solid #8796A8;border-radius:10px;width:100%;margin:5px 0;background:#fff;color:var(--ink)}
input:focus,select:focus{outline:2px solid var(--teal);outline-offset:1px;border-color:var(--teal)}
input[type=checkbox]{width:auto;margin:0 8px 0 0;accent-color:var(--teal)}.agree{display:flex;align-items:flex-start;margin:10px 0}
form button{width:100%;margin-top:6px;padding:14px;font-size:16px}#msg{margin-top:8px;min-height:1.2em}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:16px}.grid .card{margin:0;display:flex;flex-direction:column;gap:6px}
.plan{font-family:var(--mono);font-size:13px;letter-spacing:.12em;text-transform:uppercase;color:var(--teal)}
.price{font-size:38px;font-weight:600;letter-spacing:-.03em;line-height:1.1}.price .m{font-size:15px;letter-spacing:0}
.plans .btn{font-size:14px;padding:9px 14px;margin:6px 6px 0 0}
.page-h{padding:36px 0 4px}.page-h h1{font-size:clamp(28px,4vw,40px);letter-spacing:-.03em;line-height:1.15;margin:10px 0}
footer{background:var(--ink);color:#C9D6E6;margin-top:64px;padding:40px 0;font-size:14px}footer a{color:#fff}
footer .w{display:flex;flex-wrap:wrap;gap:28px;justify-content:space-between}footer p{max-width:520px;margin:12px 0 0}
.lead{font-size:17px;color:#33475B;max-width:720px}
.feats{list-style:none;padding:0;margin:8px 0 10px;font-size:14.5px;flex:1}.feats li{display:flex;gap:8px;margin:7px 0}
.feats .tick{color:var(--teal);font-weight:600;flex-shrink:0}.feats li.later{color:var(--slate)}.feats li.later .tick{color:#7A8899}
.soon{font-family:var(--mono);font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;background:var(--shallow);color:var(--slate);padding:2px 6px;border-radius:5px;margin-left:6px;white-space:nowrap}
.perks ul{margin:8px 0 0;padding-left:20px;font-size:15px}.perks li{margin:5px 0}
.tbl{overflow-x:auto;background:#fff;border:1px solid var(--line);border-radius:16px}
.cmp{width:100%;border-collapse:collapse;font-size:14.5px}.cmp th,.cmp td{text-align:left;padding:12px 14px;border-bottom:1px solid var(--line);vertical-align:top}
.cmp th{font-family:var(--mono);font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:var(--teal)}.cmp td:first-child{font-weight:600}.cmp tr:last-child td{border-bottom:0}
.faq{padding:16px 20px;margin:10px 0}.faq summary{cursor:pointer;font-weight:600;font-size:16px}.faq p{margin:10px 0 0;color:#33475B}
.cal{font-size:14px}
.filters{display:grid;grid-template-columns:minmax(0,1fr) 180px 160px;gap:10px;padding:14px}.filters input,.filters select{margin:0}
.sugg{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0}
.pill{font:inherit;font-size:13px;background:var(--shallow);color:var(--ink);border:1px solid #C9D9F5;border-radius:999px;padding:6px 11px;cursor:pointer}.pill:hover{background:#d6e4fb}
.grp{border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin:8px 0;background:#FBFCFE}
.grp-h{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:14px}
.grp .x{font:inherit;font-size:12px;background:none;border:0;color:var(--slate);cursor:pointer;text-decoration:underline}
.codes{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.code{font-family:var(--mono);font-size:12px;background:var(--shallow);padding:3px 4px 3px 9px;border-radius:6px;display:inline-flex;align-items:center;gap:2px}
.code button{font:inherit;border:0;background:none;color:var(--slate);cursor:pointer;padding:0 4px;font-size:14px;line-height:1}
form .pill,form .grp .x,form .code button{width:auto;margin:0}form .pill{padding:6px 11px;font-size:13px}form .grp .x{padding:0;font-size:12px}form .code button{padding:0 4px;font-size:14px}.code{white-space:nowrap}
@media(max-width:640px){.filters{grid-template-columns:1fr}}
.offer{background:#FFF6E0;border:1px solid #F2D58A;border-radius:12px;padding:12px 14px;margin:4px 0 6px;font-size:14px}
.offer b{display:block;font-size:15px;color:var(--ink)}.offer span{display:block;color:var(--slate);margin:2px 0 4px}.offer .btn{margin:6px 0 0}
@media(max-width:640px){.nav nav{gap:14px;font-size:14px}.nav .btn{padding:9px 14px}.rows{grid-template-columns:1fr}.hero{padding-top:32px}}
@media(max-width:560px){.nav nav a:not(.btn){display:none}.nav .w{flex-wrap:nowrap}}
.skip{position:absolute;left:-9999px;top:8px;z-index:100;background:#fff;color:var(--ink);padding:10px 14px;border-radius:8px;font-weight:600}.skip:focus{left:12px}
a:focus-visible,button:focus-visible,summary:focus-visible,select:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #0f2a4a;outline-offset:2px}
.nav a:focus-visible,footer a:focus-visible,.skip:focus-visible{outline-color:#F2B705}
.card>h1:first-child{margin-top:0}.card h2{font-size:22px;margin:26px 0 6px}#signup h2{margin:0 0 4px}
.hp{position:absolute!important;left:-10000px!important;width:1px;height:1px;overflow:hidden}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;transition:none!important}}"""


def brand_link(dark: bool = False) -> str:
    logo = "sagarlekh-lockup-on-navy.svg" if dark else "sagarlekh-lockup.svg"
    return (f'<a class="brand" href="{SITE_URL}/" aria-label="Sagarlekh home">'
            f'<img src="{SITE_URL}/assets/{logo}" alt="Sagarlekh by DharaLabs" width="165" height="40"></a>')


def _tg() -> str:
    return os.getenv("TELEGRAM_CHANNEL", "").strip().lstrip("@")


def page(title: str, body: str, desc: str = "") -> str:
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta http-equiv="Content-Security-Policy" content="{csp()}"><meta name="referrer" content="strict-origin-when-cross-origin">
<link rel="icon" href="{SITE_URL}/assets/favicon.svg" type="image/svg+xml"><link rel="icon" href="{SITE_URL}/assets/favicon.ico" sizes="any"><link rel="apple-touch-icon" href="{SITE_URL}/assets/apple-touch-icon.png">{FONTS}</head><body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav"><div class="w">{brand_link()}
<nav aria-label="Main"><a href="{SITE_URL}/alerts.html">Alerts</a><a href="{SITE_URL}/brief.html">Weekly brief</a><a href="{SITE_URL}/#pricing">Plans</a><a href="{SITE_URL}/desk/">For consultants</a>
<a class="btn" href="{SITE_URL}/#check">Check your product</a></nav></div></header>
<main class="w" id="main" tabindex="-1">{body}</main>{tracker()}
<footer><div class="w"><div>{brand_link()}
<p>Summaries are AI-generated from official notices for information only. Always verify with the official text. Not legal advice.</p>
<p>{business_line()}</p></div>
<div>{footer_links()}</div></div></footer></body></html>"""


def tracker() -> str:
    """Privacy-friendly visit counter (v23). No cookies, no IP, no fingerprint, nothing that follows a person across days.
    Sends: page path, referring site (domain only), utm_source / ?ref= code, device type, browser, OS, language, time zone,
    and (v24) how far the page was scrolled, which sections came into view (plans, sign-up form, FAQ), whether a form was
    started, an FAQ opened, and whether the visitor stayed 30 s / 2 min. Country is added by the database from its network.
    A random visit ID lives only in this tab's sessionStorage. Skipped for bots, Do Not Track, Global Privacy Control
    and anyone who opted out on the Cookie Policy page."""
    cfg = json.dumps({"url": os.getenv("SUPABASE_URL", ""), "key": os.getenv("SUPABASE_ANON_KEY", "")})
    return rf"""<script>(function(){{const C={cfg};const n=navigator,ua=n.userAgent||'';
let off=!C.url||!C.key||n.webdriver||n.doNotTrack==='1'||n.globalPrivacyControl===true||/bot|crawl|spider|slurp|headless|lighthouse|preview/i.test(ua);
try{{if(localStorage.getItem('sl_nocount')==='1')off=true;}}catch(_){{}}
let id,first=false;try{{id=sessionStorage.getItem('sl_v');if(!id){{id=Math.random().toString(36).slice(2,12)+Date.now().toString(36).slice(-4);sessionStorage.setItem('sl_v',id);first=true;}}}}catch(_){{id=Math.random().toString(36).slice(2,14);first=true;}}
const dev=/iPad|Tablet/i.test(ua)?'tablet':/Mobi|Android/i.test(ua)?'mobile':'desktop';
const br=/Edg\//.test(ua)?'Edge':/OPR\/|Opera/.test(ua)?'Opera':/SamsungBrowser/.test(ua)?'Samsung':/Firefox\//.test(ua)?'Firefox':/Chrome\//.test(ua)?'Chrome':/Safari\//.test(ua)?'Safari':'Other';
const os=/Windows/.test(ua)?'Windows':/Android/.test(ua)?'Android':/iPhone|iPad|iPod/.test(ua)?'iOS':/Mac OS X/.test(ua)?'macOS':/Linux/.test(ua)?'Linux':'Other';
let ref='';try{{if(document.referrer){{const h=new URL(document.referrer).hostname.replace(/^www\./,'');if(h!==location.hostname)ref=h.slice(0,100);}}}}catch(_){{}}
const q=new URLSearchParams(location.search),utm=(q.get('utm_source')||q.get('ref')||'').replace(/[^\w.-]/g,'').slice(0,60);
let tz='';try{{tz=Intl.DateTimeFormat().resolvedOptions().timeZone.slice(0,40);}}catch(_){{}}
function send(ev){{if(off)return;const b={{visit:id,event:ev,path:location.pathname.slice(0,200),ref:ref,utm:utm,device:dev,browser:br,os:os,
lang:(n.language||'').slice(0,10),tz:tz,first:ev==='view'&&first}};
try{{fetch(C.url+'/rest/v1/site_visits',{{method:'POST',keepalive:true,headers:{{apikey:C.key,Authorization:'Bearer '+C.key,'Content-Type':'application/json',Prefer:'return=minimal'}},body:JSON.stringify(b)}}).catch(()=>{{}});}}catch(_){{}}}}
window.slTrack=send;send('view');
document.addEventListener('click',e=>{{const a=e.target.closest&&e.target.closest('a[href]');if(a&&/rzp\.io|razorpay/.test(a.href))send('pay_click');}},true);
const seen=new Set();function mark(ev){{if(seen.has(ev))return;seen.add(ev);send(ev);}}
let tick=false;addEventListener('scroll',()=>{{if(tick)return;tick=true;requestAnimationFrame(()=>{{tick=false;const h=document.documentElement,
p=(scrollY+innerHeight)/Math.max(h.scrollHeight,1)*100;[25,50,75,100].forEach(t=>{{if(p>=t-1)mark('scroll_'+t);}});}});}},{{passive:true}});
if('IntersectionObserver' in window){{const io=new IntersectionObserver(es=>es.forEach(x=>{{if(x.isIntersecting){{mark('saw_'+x.target.id);io.unobserve(x.target);}}}}),{{threshold:0.3}});
['pricing','signup','faq'].forEach(i=>{{const el=document.getElementById(i);if(el)io.observe(el);}});}}
document.addEventListener('focusin',e=>{{if(e.target.closest&&e.target.closest('form'))mark('form_start');}});
document.addEventListener('toggle',e=>{{if(e.target.open&&e.target.matches&&e.target.matches('details.faq'))mark('faq_open');}},true);
setTimeout(()=>mark('time_30s'),30000);setTimeout(()=>mark('time_2m'),120000);}})();</script>"""


def csp() -> str:
    """Content-Security-Policy (GitHub Pages can't send headers, so it goes in a meta tag)."""
    sb = (os.getenv("SUPABASE_URL") or "").strip().rstrip("/")
    return ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; font-src 'self'; object-src 'none'; base-uri 'self'; "
            f"form-action 'self'; connect-src 'self' {sb}; upgrade-insecure-requests")


def business_line() -> str:
    c = legal.cfg()
    return (f"{e(c['company'])}, {e(c['address'] or c['city'])}<br>"
            f'<a href="mailto:{e(c["email"])}">{e(c["email"])}</a>')


def safe_url(u: str | None) -> str:
    """Only http(s) links from scraped data, never javascript: or data: URLs."""
    u = (u or "").strip()
    return u if u.lower().startswith(("https://", "http://")) else ""


def footer_links() -> str:
    tg = _tg()
    links = [f'<a href="{SITE_URL}/{f}">{t}</a>' for f, t in
             (("privacy.html", "Privacy"), ("terms.html", "Terms"), ("refund.html", "Refunds"), ("cookies.html", "Cookies"),
              ("contact.html", "Contact"), ("your-data.html", "Your data"), ("data-terms.html", "Data terms"),
              ("desk/", "Practice Desk"), ("alerts.html", "All alerts"), ("brief.html", "Weekly brief"))]
    if tg:
        links.append(f'<a href="https://t.me/{e(tg)}">Telegram</a>')
    company = e(os.getenv("LEGAL_NAME") or "DharaLabs")
    return ('<nav aria-label="Footer"><ul>' + "".join(f"<li>{x}</li>" for x in links) + "</ul></nav>"
            + f'<p class="m">© {company}</p>')


IMPACT_LABEL = {"high": "High impact", "medium": "Medium impact", "low": "Low impact"}


def notice_card(n: dict, link: bool = True) -> str:
    s = n.get("summary") or {}
    imp = n.get("impact") or "low"
    head = e(s.get("headline") or n["title"])
    url = f'{SITE_URL}/n/{n["id"]}.html'
    head = f'<a href="{url}">{head}</a>' if link else head
    meta = " · ".join(x for x in (e(n.get("number") or ""), e(n.get("notice_date") or "")) if x)
    action = e(s.get("action_required") or "—")
    more = f'<a href="{url}"><b>Read summary →</b></a>' if link else ""
    return f"""<article class="card notice"><div class="top"><div class="chips">
<span class="src">{e(n['authority'])} · {e(n['kind'])}</span><span class="b {e(imp)}">{IMPACT_LABEL.get(imp, e(imp.title()))}</span></div>
<span class="num">{meta}</span></div>
<h3>{head}</h3><div>{e(s.get('summary') or '')}</div>
<div class="rows"><span>Action</span><span>{action}</span></div>
{f'<div class="foot"><span></span>{more}</div>' if more else ''}</article>"""


def _product_groups() -> list[dict]:
    import yaml
    f = Path(__file__).resolve().parents[1] / "config" / "product_groups.yaml"
    return (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("groups", []) if f.exists() else []


def signup_form(sectors: list[str]) -> str:
    opts = "".join(f'<option>{e(s)}</option>' for s in sectors)
    cfg = json.dumps({"url": os.getenv("SUPABASE_URL", ""), "key": os.getenv("SUPABASE_ANON_KEY", "")})
    groups = json.dumps([{"n": g["name"], "k": [k.lower() for k in g.get("keywords", [])], "c": [str(c) for c in g["codes"]]}
                         for g in _product_groups()], ensure_ascii=False).replace("</", "<\\/")
    return f"""<div class="card" id="signup"><h2>Start your 14-day free trial</h2>
<div class="m">Same-day alerts for your products for 14 days, then a free weekly digest. No card. Nothing is ever charged automatically.</div>
<form id="f" autocomplete="on"><label class="l" for="f-email">Work email</label><input id="f-email" name="email" type="email" autocomplete="email" required maxlength="254" placeholder="you@yourfirm.in">
<label class="l" for="f-co">Company <span class="m">(optional)</span></label><input id="f-co" name="company" autocomplete="organization" maxlength="120" placeholder="Company name">
<label class="l" for="f-prod">What do you trade? <span class="m">(we pick the HS codes for you)</span></label>
<input id="f-prod" placeholder="Type a product, e.g. jewellery, rice, carpets, steel">
<div id="sugg" class="sugg"></div><div id="picked"></div>
<label class="l" for="f-hs">More HS codes <span class="m">(optional, comma separated)</span></label><input id="f-hs" name="hs" maxlength="200" placeholder="e.g. 3923, 7113">
<label class="l" for="f-sec">Main sector <span class="m">(optional)</span></label><select id="f-sec" name="sector"><option value="">Choose a sector</option>{opts}</select>
<label class="m agree"><input type="checkbox" required> <span>I am 18 or older and agree to receive alert emails. I can unsubscribe anytime. See the <a href="{SITE_URL}/privacy.html">Privacy Policy</a>.</span></label>
<div class="hp" aria-hidden="true"><label for="f-web">Leave empty</label><input id="f-web" name="website" tabindex="-1" autocomplete="off"></div>
<button class="btn">Start free trial</button><div id="msg" class="m" role="status" aria-live="polite"></div></form></div>
<script>const C={cfg},G={groups};
(function(){{const inp=document.getElementById('f-prod'),sg=document.getElementById('sugg'),pk=document.getElementById('picked');
const chosen=new Map();
function esc(t){{return String(t).replace(/[&<>"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}})[c]);}}
function render(){{pk.innerHTML='';chosen.forEach((codes,name)=>{{const box=document.createElement('div');box.className='grp';
box.innerHTML='<div class="grp-h"><b>'+esc(name)+'</b><button type="button" class="x" title="Remove group">Remove</button></div><div class="codes"></div>';
box.querySelector('.x').onclick=()=>{{chosen.delete(name);render();}};
const cw=box.querySelector('.codes');codes.forEach(c=>{{const ch=document.createElement('span');ch.className='code';ch.innerHTML='# '+esc(c)+' <button type="button" aria-label="Remove code '+esc(c)+'">×</button>';
ch.querySelector('button').onclick=()=>{{codes.delete(c);if(!codes.size)chosen.delete(name);render();}};cw.appendChild(ch);}});pk.appendChild(box);}});
if(chosen.size){{const n=document.createElement('div');n.className='m';n.textContent='These codes are suggestions. Remove any you do not trade, or add more below.';pk.appendChild(n);}}}}
function add(g){{chosen.set(g.n,new Set(g.c));inp.value='';sg.innerHTML='';render();}}
function find(q){{q=q.trim().toLowerCase();if(q.length<2)return[];return G.filter(g=>g.n.toLowerCase().includes(q)||g.k.some(k=>k.includes(q)||(k.length>=4&&q.includes(k)))).slice(0,6);}}
inp.addEventListener('input',()=>{{const r=find(inp.value);sg.innerHTML='';
if(!r.length&&inp.value.trim().length>=2){{sg.innerHTML='<span class="m">No group found. Type your HS codes below instead.</span>';return;}}
r.forEach(g=>{{const b=document.createElement('button');b.type='button';b.className='pill';b.textContent='+ '+g.n+' ('+g.c.length+' codes)';b.onclick=()=>add(g);sg.appendChild(b);}});}});
inp.addEventListener('keydown',ev=>{{if(ev.key==='Enter'){{ev.preventDefault();const r=find(inp.value);if(r.length)add(r[0]);}}}});
window.__pickedCodes=()=>{{const a=[];chosen.forEach(s=>s.forEach(c=>a.push(c)));return a;}};
window.__resetPicked=()=>{{chosen.clear();render();}};}})();
document.getElementById('f').onsubmit=async ev=>{{ev.preventDefault();
const d=new FormData(ev.target),m=document.getElementById('msg');if(d.get('website')){{m.textContent='Thank you.';return;}}m.textContent='Saving…';
const manual=(d.get('hs')||'').split(',').map(x=>x.replace(/\\D/g,'')).filter(x=>x.length>=2&&x.length<=8);
const body={{email:d.get('email').trim().toLowerCase(),company:(d.get('company')||'').slice(0,120)||null,
hs_prefixes:[...new Set([...window.__pickedCodes(),...manual])].slice(0,60),
sectors:d.get('sector')?[d.get('sector')]:[]}};
try{{const r=await fetch(C.url+'/rest/v1/subscribers',{{method:'POST',headers:{{apikey:C.key,Authorization:'Bearer '+C.key,
'Content-Type':'application/json',Prefer:'return=minimal'}},body:JSON.stringify(body)}});
m.textContent=(r.ok||r.status===409)?'Done. Your 14-day free trial has started. Within 24 hours you get a welcome email with the recent DGFT notices for your products. (If this email was already subscribed, nothing changes.)':'Something went wrong. Please try again.';
if(r.ok||r.status===409){{ev.target.reset();window.__resetPicked();window.slTrack&&window.slTrack('signup');}}}}catch(_){{m.textContent='Network error — try again.'}}}};</script>"""


def _inr(n: int) -> str:
    s = str(n)
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:]); head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts) + "," + tail


def _cfg_pricing() -> dict:
    import yaml
    f = Path(__file__).resolve().parents[1] / "config" / "pricing.yaml"
    return yaml.safe_load(f.read_text(encoding="utf-8")) if f.exists() else {"plans": []}


SOON = '<span class="soon">Coming soon</span>'


def pricing() -> str:
    cfg = _cfg_pricing()
    cards = []
    for p in cfg.get("plans", []):
        feats = "".join(
            f'<li class="{"later" if f.get("soon") else ""}"><span class="tick">{"○" if f.get("soon") else "✓"}</span>'
            f'<span>{e(f["text"])}{SOON if f.get("soon") else ""}</span></li>'
            for f in p.get("features", []))
        if p.get("monthly"):
            m, y = p["monthly"], p["yearly"]
            save = m["price"] * 12 - y["price"]
            price = f'₹{_inr(m["price"])}<span class="m">/month</span>'
            o = p.get("offer")
            offer = (f'<div class="offer"><b>{e(o["label"])}</b><span>{e(o.get("note", ""))}</span>'
                     f'<a class="btn" href="{e(o["url"])}">Start for ₹{_inr(o["price"])}</a></div>') if o else ""
            first = "btn ghost" if o else "btn"
            ctas = (offer + f'<div><a class="{first}" href="{e(m["url"])}">Monthly ₹{_inr(m["price"])}</a>'
                    f'<a class="btn ghost" href="{e(y["url"])}">Yearly ₹{_inr(y["price"])}</a></div>'
                    f'<div class="m">Yearly saves ₹{_inr(save)}. Pay with the email you use with us.</div>')
            if p.get("desk"):
                ctas = (f'<div><a class="btn" href="{SITE_URL}/desk/?ref=pricing">Get a free 90-day check</a></div>'
                        + ctas.replace('class="btn" href', 'class="btn ghost" href', 1)
                        + f'<div class="m"><a href="{SITE_URL}/data-terms.html">Data terms</a></div>')
        else:
            price = "₹0"
            ctas = '<div><a class="btn ghost" href="#signup">Subscribe free</a></div>'
        cards.append(f"""<div class="card"><span class="plan">{e(p['name'])}</span><div class="m">{e(p.get('for', ''))}</div>
<div class="price">{price}</div><ul class="feats">{feats}</ul>{ctas}</div>""")
    perks = "".join(f"<li>{e(x)}</li>" for x in cfg.get("perks", []))
    cmp = cfg.get("compare") or {}
    th = "".join(f"<th>{e(h)}</th>" for h in cmp.get("header", []))
    trs = "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in r) + "</tr>" for r in cmp.get("rows", []))
    faq = "".join(f'<details class="card faq"><summary>{e(x["q"])}</summary><p>{e(x["a"].replace("{scope}", scope_line()))}</p></details>'
                  for x in cfg.get("faq", []))
    return f"""<h2 id="pricing">Plans</h2><p class="lead">{e(cfg.get('intro', ''))}</p>
<div class="grid plans">{''.join(cards)}</div>
<div class="card perks"><b>For paid plans</b><ul>{perks}</ul></div>
<h2 id="compare" style="font-size:24px">Compare plans</h2><div class="tbl"><table class="cmp"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>
<h2 id="faq" style="font-size:24px">Questions</h2>{faq}
<p class="m">{e(cfg.get('disclaimer', ''))}</p>"""


HOME_FAQ = ("How accurate are the alerts?", "Is this legal or tax advice?", "When do alerts arrive?",
            "Which sources do you cover?", "Can I cancel or get a refund?")


COVERS = "DGFT"          # becomes "DGFT and Customs" once CBIC notices are in the data (set in build)


def covers(notices: list[dict]) -> str:
    global COVERS
    COVERS = "DGFT and Customs" if any(n.get("authority") == "CBIC" for n in notices) else "DGFT"
    return COVERS


def scope_line() -> str:
    return ("DGFT notifications, public notices and trade notices, plus all central CBIC customs notifications and circulars."
            if COVERS != "DGFT" else "DGFT notifications, public notices and trade notices. Customs notifications: coming.")


def home_page(notices: list[dict]) -> str:
    """Home (v28, Hallmark redesign, theme Coral): the product check is the hero; the three changes that matter now;
    a 2-field sign-up; the two plans with the price on the board; five questions."""
    import checker
    from datetime import date, timedelta
    import ig
    ok = [n for n in notices if n.get("summary")]
    newest = sorted(ok, key=lambda n: str(n.get("notice_date") or ""), reverse=True)
    cut = (date.today() - timedelta(days=45)).isoformat()
    recent = [n for n in newest if str(n.get("notice_date") or "") >= cut] or newest[:12]
    three = sorted(recent, key=lambda n: (IMPACT_ORDER.get(n.get("impact"), 1), -int(str(n.get("notice_date") or "0").replace("-", "") or 0)))[:3]
    hero_n = newest[0] if newest else None
    hero_sheet = checker.sheet(hero_n, "home-hero", level=2) if hero_n else ""
    cfg = _cfg_pricing()
    plans = {p.get("name"): p for p in cfg.get("plans", [])}
    free, desk = plans.get("Free") or {}, next((p for p in cfg.get("plans", []) if p.get("desk")), {})
    feats = lambda p: "".join(f'<li><span class="tick" aria-hidden="true">✓</span><span>{e(x["text"])}</span></li>' for x in p.get("features", []))
    desk_box = ""
    if desk.get("monthly"):
        m, y = desk["monthly"], desk["yearly"]
        desk_box = f"""<div class="board"><p class="plan">{e(desk['name'])}</p><p class="m">{e(desk.get('for', ''))}</p>
<p class="price">₹{_inr(m['price'])} <span class="m">a month</span></p><p class="m">or ₹{_inr(y['price'])} a year</p>
<ul class="feats">{feats(desk)}</ul>
<div class="ctas"><a class="btn ghost" href="{SITE_URL}/desk/?ref=home">Get a free 90-day check</a>
<a class="btn" href="{e(m['url'])}">Pay monthly</a><a class="btn" href="{e(y['url'])}">Pay yearly</a></div>
<p class="m">Plans never renew on their own. <a href="{SITE_URL}/data-terms.html">Data terms</a></p></div>"""
    faq = "".join(f'<details class="card faq"><summary>{e(x["q"])}</summary><p>{e(x["a"].replace("{scope}", scope_line()))}</p></details>'
                  for x in cfg.get("faq", []) if x["q"] in HOME_FAQ)
    return f"""<section class="hero desk" id="check" aria-labelledby="hero-h">
<div><h1 id="hero-h">See which trade rules hit your product</h1>
<p class="lead">{e(COVERS)} changes in plain English. Same day, free.</p>
<form id="check-form" class="check" role="search"><label class="visually-hidden" for="check-prod">What do you export?</label>
<input id="check-prod" name="products" required maxlength="200" autocomplete="off" placeholder="basmati rice, carpets, steel castings">
<button class="btn" type="submit">Check my product</button></form></div>
<div>{hero_sheet}</div></section>
<section class="results" id="results" hidden aria-live="polite"><h2 id="results-h">Results</h2><div class="stack" id="results-stack"></div>
<p class="also"><a href="#signup">Get the next one by email</a></p></section>
<section aria-labelledby="three-h"><div class="section-h"><h2 id="three-h">Three changes that matter now</h2>
<a href="{SITE_URL}/alerts.html?ref=home">All {len(ok)} alerts</a></div>
<div class="three">{''.join(checker.sheet(n, 'home-three') for n in three)}</div></section>
<section class="signup" id="signup" aria-labelledby="su-h"><div><h2 id="su-h">Get the next one by email</h2>
<p class="lead">The same day a new notice touches your product. Free for 14 days, then a free weekly digest.</p>
<p class="deva" lang="hi">आपके प्रोडक्ट पर कौन से नियम बदले, सरल भाषा में</p></div>
<form id="su-form" class="card" autocomplete="on"><label class="l" for="su-prod">What do you export?</label>
<input id="su-prod" name="products" maxlength="200" placeholder="basmati rice, carpets, steel castings">
<label class="l" for="su-email">Your email</label>
<input id="su-email" name="email" type="email" autocomplete="email" required maxlength="254" placeholder="you@yourfirm.in">
<label class="m agree"><input type="checkbox" required> <span>I am 18 or older and agree to receive alert emails. I can unsubscribe anytime. See the <a href="{SITE_URL}/privacy.html">Privacy Policy</a>.</span></label>
<div class="hp" aria-hidden="true"><label for="su-web">Leave empty</label><input id="su-web" name="website" tabindex="-1" autocomplete="off"></div>
<button class="btn" type="submit">Send me free alerts</button><p class="m">No card. Unsubscribe any time.</p>
<div id="su-msg" class="m" role="status" aria-live="polite"></div></form></section>
<section id="pricing" aria-labelledby="pr-h"><div class="section-h"><h2 id="pr-h">Free for exporters. One plan for firms.</h2></div>
<div class="plans"><div class="card"><p class="plan">{e(free.get('name', 'Free'))}</p><p class="m">{e(free.get('for', ''))}</p>
<p class="price">₹0</p><ul class="feats">{feats(free)}</ul><div class="ctas"><a class="btn ghost" href="#check">Check your product</a></div></div>
{desk_box}</div></section>
<section id="faq" class="qa" aria-labelledby="faq-h"><div><h2 id="faq-h">Questions</h2>
<p class="lead">Every alert links the official PDF. Anything else, write to <a href="mailto:{e(legal.cfg()['email'])}">{e(legal.cfg()['email'])}</a>.</p></div><div>{faq}</div></section>
{checker.script(ig.recent_index(notices), _product_groups(), "home")}"""


def trust() -> str:
    items = (("doc", "From official sources", "Government notices, checked daily; every alert links the official notice"),
             ("plain", "Written plainly", "What changed, who is affected, what to do"),
             ("hash", "Matched to your HS codes", "Only the changes that touch your products"),
             ("send", "Email or Telegram", "Wherever you read first"))
    return '<div class="trust">' + "".join(
        f'<div>{icon(i, 26)}<div><b>{t}</b><span>{d}</span></div></div>' for i, t, d in items) + "</div>"


def alerts_page(notices: list[dict]) -> str:
    """Separate page with every alert, newest first, plus instant search and filters (no server needed)."""
    kinds = sorted({n["kind"] for n in notices})
    cards = []
    for n in notices:
        s = n.get("summary") or {}
        hay = " ".join(str(x) for x in (s.get("headline"), s.get("summary"), n.get("title"), n.get("number"),
                                         " ".join(n.get("hs_codes") or []))).lower()
        cards.append(f'<div class="item" data-k="{e(n["kind"])}" data-i="{e(n.get("impact") or "low")}" '
                     f'data-t="{e(hay)}">{notice_card(n)}</div>')
    kopts = "".join(f'<option>{e(k)}</option>' for k in kinds)
    return f"""<div class="page-h"><div class="eyebrow"><i></i>Archive</div><h1>All alerts</h1>
<p class="m" style="font-size:15px">Every {e(COVERS)} notice we have summarised, newest first.
Want only the ones for your HS codes? <a href="{SITE_URL}/#signup">Subscribe free</a>.</p></div>
<div class="card filters"><input id="q" type="search" aria-label="Search alerts" placeholder="Search by word, notice number or HS code (e.g. 3923)">
<select id="fk" aria-label="Filter by notice type"><option value="">All types</option>{kopts}</select>
<select id="fi" aria-label="Filter by impact"><option value="">All impact</option><option value="high">High impact</option><option value="medium">Medium impact</option><option value="low">Low impact</option></select></div>
<div class="m" id="count">{len(notices)} alerts</div>
<div id="list">{''.join(cards)}</div>
<script>(function(){{var q=document.getElementById('q'),fk=document.getElementById('fk'),fi=document.getElementById('fi'),
c=document.getElementById('count'),items=[].slice.call(document.querySelectorAll('#list .item'));
function run(){{var t=q.value.trim().toLowerCase(),k=fk.value,i=fi.value,n=0;
items.forEach(function(el){{var ok=(!t||el.dataset.t.indexOf(t)>-1)&&(!k||el.dataset.k===k)&&(!i||el.dataset.i===i);
el.style.display=ok?'':'none';if(ok)n++;}});c.textContent=n+' alert'+(n===1?'':'s');}}
q.addEventListener('input',run);fk.addEventListener('change',run);fi.addEventListener('change',run);}})();</script>"""


def brief_text(notices: list[dict], since: str, title: str = "") -> str:
    title = title or f"{COVERS} changes this week"
    """WhatsApp / newsletter-ready plain text. *bold* works in WhatsApp; harmless elsewhere."""
    lines = [f"*{title}* (since {since})", ""]
    for i, n in enumerate(notices, 1):
        s = n.get("summary") or {}
        lines.append(f"{i}. *{s.get('headline') or n['title']}*")
        if s.get("action_required"):
            lines.append(f"   What to do: {s['action_required']}")
        if s.get("deadline"):
            lines.append(f"   Deadline: {s['deadline']}")
        lines.append(f"   {SITE_URL}/n/{n['id']}.html")
        lines.append("")
    lines.append(f"Plain-English {COVERS} alerts matched to your products, free: {SITE_URL}")
    return "\n".join(lines)


def brief_page(by_date: list[dict]) -> str:
    """Ready-to-forward weekly brief for associations, WhatsApp groups, CHAs and consultants."""
    from datetime import date, timedelta
    since = (date.today() - timedelta(days=7)).isoformat()
    week = [n for n in by_date if (n.get("notice_date") or "") >= since]
    head = f"{COVERS} changes this week"
    if not week:
        week, head = by_date[:5], f"Latest {COVERS} changes"
        since = week[-1].get("notice_date") or since if week else since
    week = rank(week)[:8]
    txt = brief_text(week, since, head)
    cards = "".join(notice_card(n) for n in week)
    return f"""<div class="page-h"><div class="eyebrow"><i></i>Weekly brief</div><h1>{head}</h1>
<p class="m" style="font-size:15px">Free to forward to your members, clients or WhatsApp groups. Updated every day; please keep the link to {e(SITE_NAME)}.</p></div>
<div class="card"><b>Copy and paste</b><textarea id="bt" aria-label="Weekly brief text to copy" readonly rows="14" style="width:100%;font:13px/1.5 var(--mono);margin-top:8px">{e(txt)}</textarea>
<div><button class="btn" id="cp" type="button">Copy text</button>
<a class="btn ghost" href="https://wa.me/?text={e(quote(txt))}" rel="noopener">Share on WhatsApp</a></div><div class="m" id="cpm"></div></div>
{cards}
<script>document.getElementById('cp').onclick=function(){{var t=document.getElementById('bt');t.select();
(navigator.clipboard?navigator.clipboard.writeText(t.value):Promise.reject()).then(function(){{document.getElementById('cpm').textContent='Copied.';}},
function(){{document.execCommand('copy');document.getElementById('cpm').textContent='Copied.';}});}};</script>"""


def build(notices: list[dict], sectors: list[str], out: str = "public") -> int:
    root = Path(out)
    (root / "n").mkdir(parents=True, exist_ok=True)
    if ASSETS.is_dir():
        shutil.copytree(ASSETS, root / "assets", dirs_exist_ok=True)
    covers(notices)
    ranked = rank([n for n in notices if n.get("summary")])
    for n in ranked:
        s = n["summary"]
        hs = ", ".join(n.get("hs_codes") or [])
        official = (f'<a class="btn" href="{e(safe_url(n.get("url")))}" rel="noopener">{icon("ext", 16, "#fff")} Read official document</a>'
                    if safe_url(n.get("url")) else "")
        cal = ('<br><span class="cal">' + calendar_links(n).lstrip(' ·') + '</span>') if s.get('deadline') else ''
        detail = f"""<div class="card"><div class="rows">
<span>Who is affected</span><span>{e(s.get('who_is_affected') or '—')}</span>
<span>Deadline</span><span>{e(s.get('deadline') or 'Not stated')}{cal}</span>
<span>HS codes</span><span>{f'<span class="hs"># {e(hs)}</span>' if hs else '—'}</span>
<span>हिंदी</span><span class="deva" style="font-size:18px">{e(s.get('headline_hi') or '')}</span>
<span>Original title</span><span>{e(n['title'])}</span></div>
{f'<div class="foot"><span class="m">Always verify with the official text.</span>{official}</div>' if official else ''}</div>"""
        body = (f'<div class="page-h"><a href="{SITE_URL}/alerts.html" class="m">← All alerts</a></div>'
                + notice_card(n, link=False) + detail + signup_form(sectors))
        if s.get("deadline"):
            (root / "n" / f"{n['id']}.ics").write_text(ics_text(n), encoding="utf-8")
        title = f"{n['authority']} {n['kind']} {n.get('number') or ''}: {s.get('headline') or n['title']}"
        (root / "n" / f"{n['id']}.html").write_text(page(title[:110], body, s.get("summary", "")[:155]), encoding="utf-8")
    by_date = sorted(ranked, key=lambda n: n.get("notice_date") or "", reverse=True)
    (root / "alerts.html").write_text(page(f"All {COVERS} alerts | {SITE_NAME}", alerts_page(by_date),
                                           f"Every {COVERS} notice, explained in plain English."),
                                      encoding="utf-8")
    (root / "brief.html").write_text(page(f"Weekly {COVERS} brief | {SITE_NAME}", brief_page(by_date),
                                          f"This week's {COVERS} changes in plain English, ready to forward."), encoding="utf-8")
    home = home_page(ranked)
    (root / "index.html").write_text(page(f"{SITE_NAME}: {COVERS} rule changes for your product", home,
                                          "Plain-English alerts on DGFT notifications, public notices and trade notices for Indian exporters, matched to your HS codes."), encoding="utf-8")
    cfg = json.dumps({"url": os.getenv("SUPABASE_URL", ""), "key": os.getenv("SUPABASE_ANON_KEY", "")})
    (root / "unsubscribe.html").write_text(page("Unsubscribe", f"""<div class="page-h"><h1 id="uh">Unsubscribe</h1></div>
<div class="card"><p id="u" role="status" aria-live="polite">Working…</p>
<div id="del" hidden><p>This deletes your email, products and plan from our database for good. Payment records required by tax law are kept.</p>
<button class="btn" id="delbtn" type="button">Yes, delete my data</button></div></div>
<script>const C={cfg};const q=new URLSearchParams(location.search),t=q.get('t'),u=document.getElementById('u');
const call=(fn)=>fetch(C.url+'/rest/v1/rpc/'+fn,{{method:'POST',headers:{{apikey:C.key,Authorization:'Bearer '+C.key,'Content-Type':'application/json'}},
body:JSON.stringify({{token:t}})}}).then(r=>r.ok?r.json():null).catch(()=>null);
if(!t){{u.textContent='This link is incomplete. Use the link in your email, or write to us.';}}
else if(q.get('delete')==='1'){{document.getElementById('uh').textContent='Delete my data';u.textContent='Please confirm.';
document.getElementById('del').hidden=false;document.getElementById('delbtn').onclick=async()=>{{u.textContent='Deleting…';
const ok=await call('delete_my_data');document.getElementById('del').hidden=true;
u.textContent=ok===true?'Done. Your data has been deleted and you will get no more emails.':'This link is invalid or the data was already deleted.';}};}}
else{{call('unsubscribe').then(ok=>u.textContent=ok===true?'You have been unsubscribed. You will get no more alert emails.':'This link is invalid or you were already unsubscribed.');}}</script>"""), encoding="utf-8")
    urls = [f"{SITE_URL}/", f"{SITE_URL}/alerts.html", f"{SITE_URL}/brief.html", f"{SITE_URL}/desk/"] + [f"{SITE_URL}/{f}" for f in legal.pages()] + [f"{SITE_URL}/n/{n['id']}.html" for n in ranked]
    (root / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                      + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>", encoding="utf-8")
    for fname, (title, body) in legal.pages().items():
        (root / fname).write_text(page(f"{title} — {SITE_NAME}", f'<div class="page-h"></div><div class="card">{body}</div>'), encoding="utf-8")
    (root / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    return len(ranked)
