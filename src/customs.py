"""Customs (CBIC) collector (v29, 10 Dec 2026). Scope chosen by Naman: every central customs notification
(Tariff, Non-Tariff, Anti-dumping, Countervailing, Safeguard) plus CBIC customs circulars, read from two sources
so nothing is missed:

1. CBIC tax portal (taxinformation.cbic.gov.in): the public JSON lists its own Notifications and Circulars pages load.
2. e-Gazette (egazette.gov.in): every extraordinary gazette PDF in number order since the last run; any customs
   notification found there that the CBIC list does not have yet is added from the gazette PDF.

Exchange-rate and tariff-value notifications are "routine": stored and shown on the site, but never emailed one by
one (impact low, no HS codes). See claude/customs-research.md for the sources and decisions."""
from __future__ import annotations

import re
from datetime import date, timedelta

from scrape import notice_id

CBIC = "https://taxinformation.cbic.gov.in"
CUSTOMS_TAX_ID = 1000002
CATEGORIES = {                       # CBIC category -> our "kind"
    "Tariff": "Customs Notification",
    "Non Tariff": "Customs Notification (N.T.)",
    "Anti Dumping Duty": "Customs Notification (ADD)",
    "CVD": "Customs Notification (CVD)",
    "Safeguards": "Customs Notification (Safeguard)",
}
ROUTINE = re.compile(r"exchange\s*rate|rate\s*of\s*exchange|tariff\s*value", re.I)
JSON_HEADERS = {"Accept": "application/json", "Referer": f"{CBIC}/content-page/explore-notification"}


def _first(row: dict, *keys: str) -> str:
    for k in keys:
        v = row.get(k)
        if v not in (None, ""):
            return str(v).strip()
    return ""


def pdf_url(path: str) -> str | None:
    path = (path or "").strip().replace("\\", "/").lstrip("/")
    return f"{CBIC}/content/pdf/{path}" if path else None


def norm_number(n: str) -> str:
    """'38/2026-Customs (N.T.)' and 'No. 38/2026 - Customs (NT)' compare equal."""
    n = re.sub(r"^\s*no\.?\s*", "", (n or "").lower())
    return re.sub(r"[^0-9a-z/]", "", n)


def rows_to_notices(rows: list[dict], source: dict, kind: str, since: str) -> list[dict]:
    out = []
    for r in rows or []:
        number = _first(r, "notificationNo", "circularNo", "instructionNo", "number")
        title = _first(r, "notificationName", "circularName", "circularSubject", "subject", "name") or number
        day = _first(r, "notificationDt", "circularDt", "issueDt", "createdDt")[:10]
        if not number or not day or day < since:
            continue
        out.append({
            "id": notice_id(source["id"], number, day, title),
            "source": source["id"], "authority": "CBIC", "kind": kind, "number": number,
            "title": title, "notice_date": day, "url": pdf_url(_first(r, "docFilePath")),
            "_routine": kind.endswith("(N.T.)") and bool(ROUTINE.search(title)),
        })
    return out


def _years(today: date) -> list[int]:
    return [today.year, today.year - 1] if today.month == 1 else [today.year]


def cbic_notices(source: dict, get_json, today: date | None = None) -> list[dict]:
    """All customs notifications (every category) dated within `since_days`, from the CBIC portal lists."""
    today = today or date.today()
    since = (today - timedelta(days=int(source.get("since_days", 60)))).isoformat()
    size = int(source.get("page_size", 10))       # the portal's own pages ask for 10; size 50 returned HTTP 500
    out, failed = [], []
    for cat, kind in CATEGORIES.items():
        for y in _years(today):
            for page in range(int(source.get("max_pages", 8))):
                try:
                    rows = get_json(f"{CBIC}/api/cbic-notification-msts/fetchNotificationByYearAndCategory",
                                    {"year": y, "page": page, "size": size, "taxId": CUSTOMS_TAX_ID, "category": cat})
                except Exception as ex:          # one category failing must not hide the others
                    failed.append(f"{cat} {y} p{page}: {ex!r}"[:160])
                    break
                rows = rows if isinstance(rows, list) else []
                out += rows_to_notices(rows, source, kind, since)
                oldest = min((str(r.get("notificationDt") or "")[:10] for r in rows), default="")
                if len(rows) < size or (oldest and oldest < since):
                    break                         # last page, or already past the 60-day window
    if failed and not out:
        raise RuntimeError("; ".join(failed))
    for f in failed:
        out.append({"_error": f})
    return out


def cbic_circulars(source: dict, get_json, today: date | None = None) -> list[dict]:
    today = today or date.today()
    since = (today - timedelta(days=int(source.get("since_days", 60)))).isoformat()
    out = []
    for y in _years(today):
        rows = get_json(f"{CBIC}/api/cbic-circular-msts/fetchCircularByYearCategory",
                        {"year": y, "page": 0, "size": int(source.get("page_size", 50)), "taxId": CUSTOMS_TAX_ID})
        out += rows_to_notices(rows, source, "Customs Circular", since)
    return out


# ---------------- e-Gazette cross-check ----------------
GAZ_HOME = "https://egazette.gov.in/"
GAZ_ID = re.compile(r"CG-[A-Z]{2}-E-(\d{2})(\d{2})(\d{4})-(\d{5,7})")
GAZ_NUM = re.compile(r"No\.?\s*(\d{1,3}\s*/\s*\d{4}\s*[-–]\s*Customs(?:\s*\(\s*(?:N\.?\s*T\.?|ADD|CVD|SG|Safeguard)\s*\))?)", re.I)


def latest_gazette_id(home_html: str) -> tuple[int, int] | None:
    """(number, year) of the newest extraordinary gazette listed on the e-Gazette home page."""
    best = None
    for m in GAZ_ID.finditer(home_html or ""):
        n, y = int(m.group(4)), int(m.group(3))
        if not best or n > best[0]:
            best = (n, y)
    return best


def gazette_customs(text: str) -> list[tuple[str, str]]:
    """(number, kind) of customs notifications printed in one gazette PDF (first pages' text)."""
    if not re.search(r"Department\s+of\s+Revenue|Ministry\s+of\s+Finance", text or "", re.I):
        return []
    out = []
    for m in GAZ_NUM.finditer(text):
        # Only the notification's own number: in the Gazette it is followed by "G.S.R. ...(E)" within a few words.
        # Numbers of earlier notifications it amends ("notification No. 13/2026-Customs (ADD), dated ...") are skipped.
        if not re.match(r"[\s,.:;—–-]{0,12}(?:dated\s+[^.]{0,40}?)?G\.?\s*S\.?\s*R\.?", text[m.end():m.end() + 80], re.I):
            continue
        num = re.sub(r"\s+", " ", m.group(1)).replace(" / ", "/").replace(" -", "-").replace("- ", "-").replace("–", "-")
        low = num.lower()
        kind = ("Customs Notification (N.T.)" if "n.t" in low or "(nt" in low else
                "Customs Notification (ADD)" if "add" in low else
                "Customs Notification (CVD)" if "cvd" in low else
                "Customs Notification (Safeguard)" if "sg" in low or "safeguard" in low else "Customs Notification")
        if (num, kind) not in out:
            out.append((num, kind))
    return out


def title_from_gazette(text: str, number: str) -> str:
    """A short title from the line after 'G.S.R. ...' near the notification number (falls back to the number)."""
    i = (text or "").find(number.split("-")[0])
    snippet = " ".join((text or "")[i:i + 600].split()) if i >= 0 else ""
    m = re.search(r"(?:G\.S\.R\.\s*\d+\s*\(E\)\.?\s*[—-]?\s*)(.{20,220}?)(?:\.\s|$)", snippet)
    return (m.group(1).strip() if m else f"Customs notification {number} (from the Gazette of India)")[:220]


MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}


def gazette_date(text: str) -> str | None:
    """'New Delhi, the 5th December, 2026' -> '2026-12-05'."""
    m = re.search(r"the\s+(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+),?\s+(\d{4})", text or "")
    if not m or m.group(2).lower() not in MONTHS:
        return None
    try:
        return date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    except ValueError:
        return None


def egazette_scan(get_text, get_pdf_text, last_seen: int | None, known_numbers: set[str],
                  max_scan: int = 200) -> tuple[list[dict], int | None, list[str]]:
    """Walk gazette PDFs after `last_seen` up to the newest on the home page.
    Returns (customs notices not already known, new last_seen, report lines)."""
    report = []
    latest = latest_gazette_id(get_text(GAZ_HOME))
    if not latest:
        return [], last_seen, ["e-Gazette: home page listed no gazette IDs (layout may have changed)"]
    top, year = latest
    start = (last_seen + 1) if last_seen else top - 30
    start = max(start, top - max_scan + 1)
    found, scanned, customs_pdfs = [], 0, 0
    for gid in range(start, top + 1):
        url = f"https://egazette.gov.in/WriteReadData/{year}/{gid}.pdf"
        text = get_pdf_text(url)
        scanned += 1
        hits = gazette_customs(text or "")
        if hits:
            customs_pdfs += 1
        for num, kind in hits:
            if norm_number(num) in known_numbers:
                continue
            day = gazette_date(text) or date.today().isoformat()
            found.append({"id": notice_id("egazette_customs", num, day, num), "source": "egazette_customs",
                          "authority": "CBIC", "kind": kind, "number": num,
                          "title": title_from_gazette(text, num), "notice_date": day, "url": url,
                          "_routine": kind.endswith("(N.T.)") and bool(ROUTINE.search(text[:3000]))})
            known_numbers.add(norm_number(num))
    report.append(f"e-Gazette: scanned {scanned} gazettes ({start} to {top}), {customs_pdfs} with customs notifications, "
                  f"{len(found)} not yet on the CBIC portal")
    return found, top, report
