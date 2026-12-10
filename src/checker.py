"""Product check used on the home page (v28, Hallmark redesign): type a product, see the DGFT changes from the
last 90 days that touched it as cotton notice sheets, the match pressed in. Then a 2-field email sign-up.
Saves to Supabase `subscribers` exactly like /ig (source = the page's ref, e.g. 'home')."""
from __future__ import annotations

import html
import json
import os

e = html.escape


def sheet(n: dict, link_ref: str, press: str = "", level: int = 3) -> str:
    """One notice as a cotton sheet (server-rendered; the JS builds the same markup)."""
    s = n.get("summary") or {}
    no = " ".join(x for x in (n.get("authority"), n.get("kind"), n.get("number")) if x)
    rows = [("What to do", s.get("action_required")), ("Deadline", s.get("deadline"))]
    hs = ", ".join((n.get("hs_codes") or [])[:4])
    if hs:
        rows.append(("HS codes", hs))
    cls = {"HS codes": ' class="hs"'}
    dl = "".join(f"<dt>{k}</dt><dd{cls.get(k, '')}>{e(v)}</dd>" for k, v in rows if v)
    stamp = f'<span class="press" aria-hidden="true">{e(press)}</span>' if press else ""
    return (f'<article class="sheet stock">{stamp}<p class="no">{e(no)}, {e(n.get("notice_date") or "")}</p>'
            f'<h{level}>{e(s.get("headline") or n.get("title") or "")}</h{level}>'
            f'<dl>{dl}</dl><a class="read" href="/n/{e(n["id"])}.html?ref={e(link_ref)}">Read the alert</a></article>')


def script(index: list[dict], groups: list[dict], source: str) -> str:
    cfg = json.dumps({"url": os.getenv("SUPABASE_URL", ""), "key": os.getenv("SUPABASE_ANON_KEY", "")})
    idx = json.dumps(index, ensure_ascii=False).replace("</", "<\\/")
    grp = json.dumps([{"n": g["name"], "k": [k.lower() for k in g.get("keywords", [])], "c": [str(c) for c in g["codes"]]}
                      for g in groups], ensure_ascii=False).replace("</", "<\\/")
    src = json.dumps(source)
    return r"""<script>(function(){const C=%s,G=%s,N=%s,SRC=%s;
function esc(t){return String(t||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[c]);}
function codesFor(t){const out=new Set();(t||'').toLowerCase().split(/[,;\n]+/).map(s=>s.trim()).filter(Boolean).forEach(q=>{
 const d=q.replace(/\s/g,'');if(/^[0-9]{2,8}$/.test(d)){out.add(d);return;}
 G.forEach(g=>{if(g.n.toLowerCase().includes(q)||g.k.some(k=>k.length>2&&(q.includes(k)||(q.length>=4&&k.includes(q)))))g.c.forEach(c=>out.add(c));});});
 return [...out].slice(0,60);}
function sheet(n,press){const rows=[['What to do',n.a],['Deadline',n.dl]];if(n.c.length)rows.push(['HS codes',n.c.slice(0,4).join(', ')]);
 return '<article class="sheet stock in">'+(press?'<span class="press" aria-hidden="true">'+esc(press)+'</span>':'')+
 '<p class="no">'+esc(n.k)+', '+esc(n.d)+'</p><h3>'+esc(n.h)+'</h3><dl>'+
 rows.filter(r=>r[1]).map(r=>'<dt>'+r[0]+'</dt><dd'+(r[0]==='HS codes'?' class="hs"':'')+'>'+esc(r[1])+'</dd>').join('')+'</dl>'+
 '<a class="read" href="/n/'+esc(n.i)+'.html?ref='+esc(SRC)+'-check">Read the alert</a></article>';}
const f=document.getElementById('check-form'),prod=document.getElementById('check-prod'),out=document.getElementById('results'),
 head=document.getElementById('results-h'),stack=document.getElementById('results-stack'),sp=document.getElementById('su-prod');
if(f)f.onsubmit=ev=>{ev.preventDefault();const q=prod.value.trim();if(!q)return;const k=codesFor(q);
 const hit=N.filter(n=>k.length&&n.c.some(a=>k.some(b=>a.startsWith(b)||b.startsWith(a))));
 const all=N.filter(n=>n.all&&!hit.includes(n)).slice(0,2);
 head.textContent=!k.length?('We could not match "'+q+'" yet. Try a simpler word (rice, carpets, steel) or an HS code like 1006.')
  :hit.length?(hit.length+' rule change'+(hit.length>1?'s':'')+' in the last 90 days touched '+q+'.')
  :('No rule change in the last 90 days touched '+q+'. That is normal: notices come irregularly.');
 stack.innerHTML=hit.slice(0,6).map(n=>sheet(n,'Your product')).join('')+all.map(n=>sheet(n,'')).join('');
 out.hidden=false;if(sp&&!sp.value)sp.value=q;out.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});
 window.slTrack&&window.slTrack('check_done');};
const sf=document.getElementById('su-form');
if(sf)sf.onsubmit=async ev=>{ev.preventDefault();const m=document.getElementById('su-msg');if(sf.website.value){m.textContent='Thank you.';return;}
 m.textContent='Saving…';const p=(sp.value||'').trim();
 const body={email:sf.email.value.trim().toLowerCase(),products:p.slice(0,200)||null,hs_prefixes:codesFor(p),source:SRC};
 try{const r=await fetch(C.url+'/rest/v1/subscribers',{method:'POST',headers:{apikey:C.key,Authorization:'Bearer '+C.key,'Content-Type':'application/json',Prefer:'return=minimal'},body:JSON.stringify(body)});
 if(r.ok||r.status===409){m.textContent='Done. Within 24 hours you get a welcome email with the recent notices for your product. (If this email was already subscribed, nothing changes.)';sf.reset();window.slTrack&&window.slTrack('signup');}
 else m.textContent='Something went wrong. Please try again.';}catch(_){m.textContent='Network error. Please try again.';}};
})();</script>""" % (cfg, grp, idx, src)
