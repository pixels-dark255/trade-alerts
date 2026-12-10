"""Agent 2 — Analyst: turns a raw notice into a plain-language, tagged alert."""
from __future__ import annotations

import base64
import json
import os
import re

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-haiku-4-5")

PROMPT = """You are an Indian EXIM compliance analyst writing for small exporters/importers.
Read this {authority} {kind} and return ONLY a JSON object with these keys:
- "headline": max 12 words, plain English, what changed
- "summary": 2-3 short sentences, no jargon
- "who_is_affected": one sentence (products, HS chapters, importers/exporters)
- "action_required": one concrete sentence, or "No action needed"
- "deadline": "YYYY-MM-DD" = the last date by which the reader must DO something (apply, submit, comply, surrender), else null. An effective date or validity end is not a deadline - mention it in the summary instead
- "hs_codes": up to 15 HS codes/chapters mentioned, digits only (e.g. ["39","392310"]); if more than 15, list only the 2-digit chapters; [] if none
- "sectors": subset of {sectors}
- "impact": "high" (new ban/restriction/duty/deadline), "medium" (procedure change, allocation), or "low" (corrigendum, info)
- "headline_hi": the headline in simple Hindi
For a Customs (CBIC) notification: say which duty changes (basic customs duty, IGST, anti-dumping, countervailing,
safeguard, drawback, exchange rate, tariff value), for which goods and countries, from which date; take HS codes from the
tariff item / heading columns. For an amendment that only cites serial numbers of another notification, say so plainly.
Dates: an earlier notification, order or circular cannot be dated after this notice ({notice_date}). If the text shows
such a date it is a typo in the source: leave that date out rather than repeat it. Future dates are fine only for what
happens next (effective dates, validity end dates, deadlines).
Never invent facts not in the text. If the text is only a title, say so in the summary.

Number: {number}
Date: {notice_date}
Title: {title}
Text:
{text}"""


def _extract_json(raw: str) -> dict:
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        raise ValueError("no JSON in model output")
    return json.loads(m.group(0))


def normalise(data: dict, sectors: list[str]) -> dict:
    data["hs_codes"] = [re.sub(r"\D", "", str(h)) for h in data.get("hs_codes") or []]
    data["hs_codes"] = [h for h in data["hs_codes"] if 2 <= len(h) <= 8]
    data["sectors"] = [s for s in data.get("sectors") or [] if s in sectors]
    if data.get("impact") not in {"high", "medium", "low"}:
        data["impact"] = "medium"
    return data


def summarize(notice: dict, sectors: list[str], client=None, pdf: bytes | None = None) -> dict:
    if client is None:
        import anthropic
        client = anthropic.Anthropic()
    text = notice.get("raw_text") or ""
    if pdf and len(text) < 300:
        text = "(see the attached official PDF)"
    elif not text:
        text = "(PDF text unavailable)"
    content = [{"type": "text", "text": PROMPT.format(
        sectors=json.dumps(sectors), text=text,
        **{k: notice.get(k) or "" for k in ("authority", "kind", "number", "notice_date", "title")},
    )}]
    if pdf and len(notice.get("raw_text") or "") < 300:
        content.insert(0, {"type": "document", "source": {
            "type": "base64", "media_type": "application/pdf",
            "data": base64.standard_b64encode(pdf).decode()}})
    msg = client.messages.create(model=MODEL, max_tokens=1500,
                                 messages=[{"role": "user", "content": content}])
    data = normalise(_extract_json(msg.content[0].text), sectors)
    return drop_past_deadline(data, notice.get("notice_date"))


MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
PAST_CUE = re.compile(r"(?:notified|dated|issued|vide|earlier|previous(?:ly)?|originally|introduced|imposed)\b[^.]{0,60}?$", re.I)
DATE_PATTERNS = (
    re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*,?\s+(\d{4})", re.I),
    re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b"),
    re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"),
)


def _iso(m: re.Match, i: int) -> str | None:
    from datetime import date
    g = m.groups()
    try:
        if i == 0:
            return date(int(g[2]), MONTHS[g[1].lower()[:3]], int(g[0])).isoformat()
        if i == 1:
            return date(int(g[2]), int(g[1]), int(g[0])).isoformat()
        return date(int(g[0]), int(g[1]), int(g[2])).isoformat()
    except (ValueError, KeyError):
        return None


def suspicious_dates(data: dict, notice_date: str | None) -> list[str]:
    """Dates in the summary that refer to the past ("notified on", "dated", "earlier") but fall after the notice's
    own date: almost always a misread year or a typo in the source. Reported in the ops email for a human check."""
    if not notice_date:
        return []
    nd, out = str(notice_date)[:10], []
    for key in ("headline", "summary", "who_is_affected", "action_required"):
        text = str(data.get(key) or "")
        for i, pat in enumerate(DATE_PATTERNS):
            for m in pat.finditer(text):
                d = _iso(m, i)
                if d and d > nd and PAST_CUE.search(text[:m.start()]):
                    out.append(f"{key}: '{m.group(0)}' is after the notice date {nd}")
    return out


def drop_past_deadline(data: dict, notice_date: str | None) -> dict:
    """A 'deadline' on or before the notice date is really an effective date, not an action date."""
    d = data.get("deadline")
    if d and notice_date and str(d)[:10] <= str(notice_date)[:10]:
        data["deadline"] = None
    return data
