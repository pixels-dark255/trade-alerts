"""Orchestrator — runs every morning (GitHub Actions cron). Owner gets one ops report email."""
from __future__ import annotations

import os
import sys
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

import envfile
envfile.load()
envfile.clean()

import digest
import scrape
import sitegen
import summarize
from db import DB

IST = timezone(timedelta(hours=5, minutes=30))
DRY = os.getenv("DRY_RUN") == "1"
MAX_NEW = int(os.getenv("MAX_NEW_PER_RUN", "60"))     # cost guard for the AI step
MAX_TG = int(os.getenv("MAX_TELEGRAM_PER_RUN", "5"))
MAX_EMAILS = int(os.getenv("MAX_EMAILS_PER_DAY", "95"))  # Resend free tier = 100/day
# collect = scrape + AI (must run from an Indian IP: DGFT blocks GitHub's US servers)
# publish = Telegram + email + website (runs on GitHub)
STAGES = {x.strip() for x in os.getenv("STAGES", "collect,publish").split(",")}


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # Windows console safety
    except Exception:
        pass
    cfg = yaml.safe_load(Path(__file__).resolve().parents[1].joinpath("config/sources.yaml").read_text(encoding="utf-8"))
    sectors = cfg["sectors"]
    db, report, errors = DB(), [], []
    now = datetime.now(IST)

    new, sent = [], 0
    if "collect" in STAGES:
        new = collect(cfg, sectors, db, report, errors)
    if "publish" in STAGES:
        sent = publish(sectors, db, now, report, errors)
    return finish(report, errors, now, new, sent)


def collect(cfg, sectors, db, report, errors) -> list:
    # 1. Watch
    found = []
    for src in cfg["sources"]:
        try:
            rows = scrape.scrape_source(src)
            for bad in [r for r in rows if "_error" in r]:
                errors.append(f"{src['id']}: {bad['_error']}")
            rows = [r for r in rows if "_error" not in r]
            if src.get("type") != "egazette_customs":
                report.append(f"{src['id']}: {len(rows)} rows on page")
            if not rows and src.get("type") != "egazette_customs":   # e-Gazette rows are added in step 1b
                errors.append(f"{src['id']}: page parsed but 0 rows — layout may have changed")
            found += rows
        except Exception as ex:
            errors.append(f"{src['id']}: {ex!r}")
    # 1b. Customs cross-check: walk every new e-Gazette PDF; add any customs notification CBIC has not listed yet
    if any(s.get("type") == "egazette_customs" for s in cfg["sources"]):
        try:
            import customs
            known = {customs.norm_number(x) for x in db.numbers_for("CBIC")}
            known |= {customs.norm_number(n["number"]) for n in found if n.get("authority") == "CBIC"}
            last = db.get_state("egazette_last_id")
            extra, top, lines = customs.egazette_scan(scrape.get_text, scrape.pdf_url_text,
                                                      int(last) if last else None, known)
            report.extend(lines)
            found += extra
            if top and not DRY:
                db.set_state("egazette_last_id", str(top))
        except Exception as ex:
            errors.append(f"egazette_customs: {ex!r}")
    try:
        import customs
        stored = {customs.norm_number(x) for x in db.numbers_for("CBIC")}
        found = [n for n in found if n.get("authority") != "CBIC" or n.get("source") == "egazette_customs"
                 or customs.norm_number(n.get("number", "")) not in stored]
    except Exception as ex:
        errors.append(f"customs dedupe: {ex!r}")
    seen = db.existing_ids([n["id"] for n in found])
    new = [n for n in found if n["id"] not in seen][:MAX_NEW]
    report.append(f"new notices: {len(new)}")

    # 2. Analyse + store
    for n in new:
        try:
            pdf = scrape.fetch_pdf(n["url"]) if n.get("url") else None
            n["raw_text"] = scrape.pdf_text(pdf)
            routine = n.pop("_routine", False)
            if n.get("url") and not pdf:
                errors.append(f"NO PDF read for {n['authority']} {n.get('number') or ''} ({n['url']}): summary is from the title only")
            s = summarize.summarize(n, sectors, pdf=pdf)
            if routine:    # exchange rates / tariff values: on the site, never emailed one by one
                s.update(impact="low", hs_codes=[], sectors=[])
            n.update(summary=s, impact=s["impact"], hs_codes=s["hs_codes"], sectors=s["sectors"])
            for warn in summarize.suspicious_dates(s, n.get("notice_date")):
                errors.append(f"CHECK DATE in {n['authority']} {n.get('number') or ''}: {warn} "
                              f"(page {digest.SITE_URL}/n/{n['id']}.html; fix the summary in Supabase if wrong)")
            db.insert_notice(n)
        except Exception as ex:
            errors.append(f"summarise {n['id']} ({n['title'][:50]}): {ex!r}")
    return new


def publish(sectors, db, now, report, errors) -> int:
    # Health check: has the collector (your PC / Indian server) run recently?
    if not db.notices_since((now - timedelta(days=3)).isoformat()):
        errors.append("no new notices stored in 3 days — is the collector on your PC running?")

    # 3. Publish — Telegram (free channel = marketing)
    fresh = [n for n in db.notices_since((now - timedelta(days=2)).isoformat())
             if n.get("summary") and not n.get("posted_telegram") and n.get("impact") != "low"]
    if os.getenv("TELEGRAM_BOT_TOKEN") and not DRY:
        posted = []
        for n in digest.rank(fresh)[:MAX_TG]:
            try:
                digest.post_telegram(digest.telegram_text(n))
                posted.append(n["id"])
            except Exception as ex:
                errors.append(f"telegram: {ex!r}")
        db.mark_posted(posted)
        report.append(f"telegram posts: {len(posted)}")

    # 4a. Paid plans: renewal reminders (3 days before + on the day), back to free 3 days after
    try:
        renew_paid(db, now, report, errors)
    except Exception as ex:
        errors.append(f"renewals: {ex!r}")

    # 4b. Welcome email for new sign-ups: trial start + matching notices from the last 90 days
    sent = 0
    try:
        recent = [n for n in db.all_notices()
                  if n.get("summary") and str(n.get("notice_date") or "") >= (now - timedelta(days=90)).date().isoformat()]
        for sub in db.active_subscribers():
            if sub.get("welcome_sent_at") or sent >= MAX_EMAILS:
                continue
            if sub.get("hs_prefixes") or sub.get("sectors"):
                items = digest.rank([n for n in recent if digest.matches(n, sub)])
            else:
                items = digest.rank([n for n in recent if n.get("impact") in ("high", "medium")])[:5]
            subject, body = digest.render_welcome(sub, items)
            if not DRY:
                digest.send_email(sub["email"], subject, body,
                                  f"{digest.SITE_URL}/unsubscribe.html?t={sub['unsubscribe_token']}")
                db.mark_welcomed(sub["id"])
            sent += 1
        report.append(f"welcome emails: {sent}")
    except Exception as ex:
        errors.append(f"welcome emails: {ex!r}")

    # 4. Publish — email
    day = [n for n in db.notices_since((now - timedelta(hours=26)).isoformat()) if n.get("summary")]
    week = [n for n in db.notices_since((now - timedelta(days=7)).isoformat())
            if n.get("summary") and n.get("impact") in ("high", "medium")]
    subs = sorted(db.active_subscribers(), key=lambda s: s["plan"] == "free")  # paid first
    for sub in subs:
        if sent >= MAX_EMAILS:
            errors.append(f"daily email cap {MAX_EMAILS} reached — upgrade Resend or raise MAX_EMAILS_PER_DAY")
            break
        paid = sub["plan"] in ("pro", "firm")
        if paid:
            items = digest.rank([n for n in day if digest.matches(n, sub)])
        elif int(sub["id"].replace("-", ""), 16) % 7 == now.weekday():  # free digests spread over the week
            items = digest.rank(week)[:5]
        else:
            continue
        if not items:
            continue
        clients = []
        if sub["plan"] == "firm":
            try:
                r = db.c.get("/firm_clients", params={"select": "name,hs_prefixes", "subscriber_id": f"eq.{sub['id']}",
                                                      "order": "position"})
                clients = r.json() if r.status_code == 200 else []
            except Exception as ex:
                errors.append(f"firm clients {sub['id']}: {ex!r}")
        subject, body = digest.render_email(sub, items, weekly=not paid, clients=clients)
        if DRY:
            sent += 1
            continue
        try:
            digest.send_email(sub["email"], subject, body,
                              f"{digest.SITE_URL}/unsubscribe.html?t={sub['unsubscribe_token']}")
            db.log_delivery(sub["id"], [n["id"] for n in items])
            sent += 1
        except Exception as ex:
            errors.append(f"email {sub['email']}: {ex!r}")
    report.append(f"emails sent: {sent}{' (dry run)' if DRY else ''}")

    # 5. Rebuild SEO site
    try:
        since0 = (now - timedelta(hours=26)).isoformat()
        report.append(f"site pages: {sitegen.build(db.all_notices(), sectors)}")
        import pilots
        report.append(f"pilot pages: {len(pilots.build('public'))}")
        import extras
        report.append(f"extra pages: {len(extras.build('public'))}")
        import ig
        report.append(f"instagram page: {len(ig.build('public', db.all_notices()))}")
        import desk
        report.append(f"practice desk page: {len(desk.build('public'))}")
        r = db.c.get("/subscribers", params={"select": "email,products,hs_prefixes", "source": "eq.ig", "created_at": f"gte.{since0}"})
        if r.status_code == 200:
            for x in r.json():
                report.append(f"NEW SIGN-UP from Instagram: {x['email']} sells \"{x.get('products') or ''}\""
                              + ("" if x.get("hs_prefixes") else " (NO HS codes matched: add them by hand in Supabase)"))
        since = (now - timedelta(hours=26)).isoformat()
        r = db.c.get("/pilot_interest", params={"select": "offer,name,company,email,phone,details", "created_at": f"gte.{since}"})
        if r.status_code == 200:
            for x in r.json():
                if x["offer"] == "desk":
                    report.append(f"PILOT SIGN-UP (desk) FREE 90-DAY CHECK REQUEST, reply within 48 h: {x.get('email')} "
                                  f"- clients export: {x.get('details') or ''}")
                    continue
                report.append(f"PILOT SIGN-UP ({x['offer']}): {x.get('name')}, {x.get('company')}, {x.get('email')}, "
                              f"{x.get('phone') or ''} - {x.get('details') or ''}")
        r = db.c.get("/data_requests", params={"select": "kind,email,details,created_at", "done_at": "is.null"})
        if r.status_code == 200:
            for x in r.json():
                errors.append(f"DATA REQUEST to handle within 30 days ({x['kind']}): {x['email']} - {x.get('details') or ''} "
                              f"(received {str(x['created_at'])[:10]}; mark done_at in Supabase when finished)")
        try:
            report.extend(traffic_lines(db, now))
        except Exception as ex:
            errors.append(f"traffic report: {ex!r}")
        # retention (privacy policy): unsubscribed > 90 days, pilot interest and data requests > 12 months
        cut90 = (now - timedelta(days=90)).isoformat()
        cut365 = (now - timedelta(days=365)).isoformat()
        if not DRY:
            db.c.delete("/subscribers", params={"status": "eq.unsubscribed", "unsubscribed_at": f"lt.{cut90}"})
            db.c.delete("/pilot_interest", params={"created_at": f"lt.{cut365}"})
            db.c.delete("/data_requests", params={"created_at": f"lt.{cut365}"})
            db.c.delete("/site_visits", params={"created_at": f"lt.{cut90}"})
    except Exception as ex:
        errors.append(f"site build: {ex!r}")
    return sent


def traffic_lines(db, now) -> list[str]:
    """Website visits for yesterday and the last 7 days (IST), from the anonymous site_visits table (v23 + v24)."""
    from collections import Counter
    from datetime import timezone as _tz
    ist = now.astimezone(_tz(timedelta(hours=5, minutes=30)))
    y = (ist - timedelta(days=1)).date().isoformat()
    since = (ist - timedelta(days=7)).date().isoformat()
    r = db.c.get("/site_visits", params={"select": "day,visit,event,path,ref,utm,device,first,country",
                                          "day": f"gte.{since}", "limit": 50000})
    if r.status_code != 200:
        return [f"visits: not available ({r.status_code}; run the v23 SQL)"]
    rows = r.json()

    def summary(rs):
        visits = {}
        for x in rs:
            v = visits.setdefault((x["day"], x["visit"]), {"signup": False, "pay": False})
            v["signup"] |= x["event"] == "signup"
            v["pay"] |= x["event"] == "pay_click"
        n, s, p = len(visits), sum(v["signup"] for v in visits.values()), sum(v["pay"] for v in visits.values())
        return n, s, p, sum(x["event"] == "view" for x in rs)

    yr = [x for x in rows if x["day"] == y]
    n, s, p, views = summary(yr)
    n7, s7, p7, _ = summary([x for x in rows if x["day"] < ist.date().isoformat()])
    firsts = [x for x in yr if x.get("first")]
    src = Counter((x.get("utm") or x.get("ref") or "direct") for x in firsts).most_common(4)
    pages = Counter(x["path"] for x in yr if x["event"] == "view").most_common(4)
    dev = Counter(x.get("device") or "?" for x in firsts).most_common()
    out = [f"VISITS {y}: {n} visits, {views} page views, {s} signed up, {n - s} did NOT sign up, {p} clicked a pay button",
           f"visits last 7 days: {n7} visits, {s7} signed up ({(100 * s7 / n7) if n7 else 0:.1f}%), {n7 - s7} did not, {p7} pay clicks"]
    if src:
        out.append("  from: " + ", ".join(f"{k} {v}" for k, v in src))
    if pages:
        out.append("  top pages: " + ", ".join(f"{k} {v}" for k, v in pages))
    if dev:
        out.append("  devices: " + ", ".join(f"{k} {v}" for k, v in dev))
    out.extend(engagement_lines(rows, y, ist.date().isoformat()))
    return out


def engagement_lines(rows: list[dict], y: str, today: str) -> list[str]:
    """v24: funnel for yesterday + every tagged link (?ref=L055, ?ref=linkedin) clicked in the last 7 days."""
    from collections import Counter
    visits: dict = {}
    for x in rows:
        v = visits.setdefault((x["day"], x["visit"]), {"day": x["day"], "code": "", "ev": set(), "pages": 0,
                                                         "scroll": 0, "country": ""})
        ev = x["event"]
        v["ev"].add(ev)
        v["pages"] += ev == "view"
        if x.get("first") and x.get("utm"):
            v["code"] = x["utm"]
        if ev.startswith("scroll_"):
            v["scroll"] = max(v["scroll"], int(ev.split("_")[1]))
        v["country"] = v["country"] or (x.get("country") or "")
    yv = [v for v in visits.values() if v["day"] == y]
    c = lambda f: sum(1 for v in yv if f(v))
    out = []
    if yv:
        out.append(f"FUNNEL {y}: {len(yv)} visits > {c(lambda v: v['scroll'] >= 50)} scrolled half the page > "
                   f"{c(lambda v: 'saw_pricing' in v['ev'])} saw the plans > {c(lambda v: 'check_done' in v['ev'])} checked a product > "
                   f"{c(lambda v: 'form_start' in v['ev'])} started a form > "
                   f"{c(lambda v: 'signup' in v['ev'])} signed up")
        out.append(f"  saw plans but did NOT sign up: {c(lambda v: 'saw_pricing' in v['ev'] and 'signup' not in v['ev'])} · "
                   f"started form but did NOT finish: {c(lambda v: 'form_start' in v['ev'] and 'signup' not in v['ev'])} · "
                   f"left within 30 s: {c(lambda v: 'time_30s' not in v['ev'])}")
        ctry = Counter(v["country"] or "?" for v in yv).most_common(5)
        out.append("  countries: " + ", ".join(f"{k} {n}" for k, n in ctry))
    links: dict = {}
    for v in visits.values():
        if v["code"] and v["day"] < today:
            links.setdefault(v["code"], []).append(v)
    if links:
        out.append("LINK CLICKS last 7 days (code in the link > what they did):")
        for code, vs in sorted(links.items(), key=lambda kv: max(v["day"] for v in kv[1]), reverse=True)[:15]:
            ev = set().union(*(v["ev"] for v in vs))
            did = [f"{len(vs)} visit(s)", f"{sum(v['pages'] for v in vs)} page(s)", f"scrolled {max(v['scroll'] for v in vs)}%"]
            did += [t for k, t in (("saw_pricing", "saw plans"), ("check_done", "checked a product"), ("form_start", "started form"), ("faq_open", "opened FAQ"),
                                   ("pay_click", "clicked PAY")) if k in ev]
            did.append("SIGNED UP" if "signup" in ev else "no sign-up")
            did.append("2 min+" if "time_2m" in ev else "30 s+" if "time_30s" in ev else "under 30 s")
            out.append(f"  {code} (last {max(v['day'] for v in vs)}): " + ", ".join(did))
    return out


def renew_paid(db, now, report, errors) -> None:
    from datetime import date
    today = now.date()
    for sub in db.active_subscribers():
        if sub["plan"] not in ("pro", "firm"):
            continue
        if sub.get("trial"):                                  # automatic 14-day trial for every new sign-up
            if not sub.get("paid_until"):
                continue
            left = (date.fromisoformat(str(sub["paid_until"])[:10]) - today).days
            if left < 0:
                if not DRY:
                    db.downgrade(sub["id"])
                sub["plan"] = "free"
                report.append(f"trial ended, moved to free: {sub['email']}")
            elif left in (3, 0):
                report.append(f"trial ends in {left} day(s): {sub['email']}")
                if not DRY and os.getenv("RESEND_API_KEY"):
                    subject, body = digest.render_trial_end(sub, left)
                    digest.send_email(sub["email"], subject, body,
                                      f"{digest.SITE_URL}/unsubscribe.html?t={sub['unsubscribe_token']}")
            continue
        if not sub.get("paid_until"):
            errors.append(f"{sub['email']} is on {sub['plan']} with no paid_until date — set it in Supabase")
            continue
        left = (date.fromisoformat(str(sub["paid_until"])[:10]) - today).days
        if left < -3:
            if not DRY:
                db.downgrade(sub["id"])
            sub["plan"] = "free"
            report.append(f"moved to free (not renewed): {sub['email']}")
        elif left in (3, 0):
            report.append(f"renewal due in {left} day(s): {sub['email']} ({sub['plan']})")
            if not DRY and os.getenv("RESEND_API_KEY"):
                subject, body = digest.render_renewal(sub, left)
                digest.send_email(sub["email"], subject, body,
                                  f"{digest.SITE_URL}/unsubscribe.html?t={sub['unsubscribe_token']}")


def redact(text: str) -> str:
    import re
    text = re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "[email]", text)
    text = re.sub(r"(?<!\d)(\+?91[ -]?)?[6-9]\d{9}(?!\d)", "[phone]", text)
    text = re.sub(r"(sk-ant-|re_|eyJ)[A-Za-z0-9_.-]{8,}", "[secret]", text)
    return text


def finish(report, errors, now, new, sent) -> int:
    # 6. Owner ops report (your 2-minute daily check)
    text = "\n".join(report + (["", "ERRORS:"] + errors if errors else ["", "No errors."]))
    # GitHub Actions logs of a public repo are public: print no personal lines and no emails/phones/keys
    private = ("PILOT SIGN-UP", "DATA REQUEST", "renewal due", "moved to free", "email ", "no paid_until")
    print(redact("\n".join(l for l in text.split("\n") if not any(k in l for k in private))))
    owner = os.getenv("OWNER_EMAIL")
    if owner and not DRY and os.getenv("RESEND_API_KEY") and "publish" in STAGES:
        try:
            digest.send_email(owner, f"[ops] {'⚠ ' + str(len(errors)) + ' error(s)' if errors else 'OK'} — {now:%d %b}",
                              f"<pre>{text}</pre>", digest.SITE_URL)
        except Exception:
            traceback.print_exc()
    return 0  # problems are reported in the ops email; never block the website deploy


if __name__ == "__main__":
    sys.exit(main())
