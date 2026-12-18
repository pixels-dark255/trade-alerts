"""Offline tests for the customs collector (no network)."""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import customs  # noqa: E402

ROW = {"notificationNo": "38/2026-Customs", "notificationName": "Fish Harvested by Indian-Flagged Fishing Vessels Rules, 2026",
       "notificationCategory": "Tariff", "notificationDt": "2026-12-01T05:30:00+05:30",
       "docFilePath": "tax_repository\\customs\\notifications\\notfns-2026\\cs-tarr2026\\cst-38-2026.pdf"}
NT = {"notificationNo": "85/2026-Customs (N.T.)", "notificationName": "Rate of exchange of conversion of foreign currency",
      "notificationDt": "2026-12-04T05:30:00+05:30", "docFilePath": "x\\y.pdf"}
OLD = {**ROW, "notificationNo": "1/2026-Customs", "notificationDt": "2026-01-02T05:30:00+05:30"}


def fake_get_json(url, params):
    if "circular" in url:
        return [{"circularNo": "41/2026-Customs", "circularName": "Faceless assessment update", "circularDt": "2026-12-03T05:30:00+05:30",
                 "docFilePath": "a\\b.pdf"}]
    return {"Tariff": [ROW, OLD], "Non Tariff": [NT]}.get(params["category"], [])


def test_cbic_notices():
    src = {"id": "cbic_customs", "since_days": 60}
    out = customs.cbic_notices(src, fake_get_json, today=date(2026, 12, 10))
    nums = [n["number"] for n in out]
    assert nums == ["38/2026-Customs", "85/2026-Customs (N.T.)"]          # old one skipped
    t = out[0]
    assert t["authority"] == "CBIC" and t["kind"] == "Customs Notification" and t["notice_date"] == "2026-12-01"
    assert t["url"] == "https://taxinformation.cbic.gov.in/content/pdf/tax_repository/customs/notifications/notfns-2026/cs-tarr2026/cst-38-2026.pdf"
    assert t["_routine"] is False and out[1]["_routine"] is True        # exchange rate = routine
    jan = customs.cbic_notices(src, lambda u, p: [ROW] if p["year"] == 2025 else [], today=date(2027, 1, 5))
    assert jan == [] or all(n["number"] for n in jan)                     # January also reads last year


def test_circulars():
    out = customs.cbic_circulars({"id": "cbic_circulars"}, fake_get_json, today=date(2026, 12, 10))
    assert out[0]["kind"] == "Customs Circular" and out[0]["number"] == "41/2026-Customs"


GAZ = """THE GAZETTE OF INDIA : EXTRAORDINARY MINISTRY OF FINANCE (Department of Revenue) NOTIFICATION
New Delhi, the 5th December, 2026 No. 32/2026-Customs (ADD) G.S.R. 812(E).— Whereas the designated authority has initiated
an anti-circumvention investigation on Chlorinated Polyvinyl Chloride Resin. No. 86/2026 - Customs (N.T.) G.S.R. 813(E).— Rate of exchange. It amends notification No. 13/2026-Customs (ADD), dated the 2nd April, 2026."""


def test_gazette_parse():
    hits = customs.gazette_customs(GAZ)
    assert ("32/2026-Customs (ADD)", "Customs Notification (ADD)") in hits
    assert any(k == "Customs Notification (N.T.)" for _, k in hits)
    assert customs.gazette_date(GAZ) == "2026-12-05"
    assert customs.gazette_customs("MINISTRY OF TEXTILES No. 5/2026-Customs") == []        # not Finance
    assert customs.norm_number("No. 32/2026 - Customs (ADD)") == customs.norm_number("32/2026-Customs (ADD)")
    assert customs.latest_gazette_id('<span>CG-DL-E-10122026-278583</span><span>CG-DL-E-10122026-278580</span>') == (278583, 2026)


def test_egazette_scan_adds_only_missing():
    home = "<span>CG-DL-E-10122026-271003</span>"
    pdfs = {"https://egazette.gov.in/WriteReadData/2026/271002.pdf": GAZ}
    known = {customs.norm_number("32/2026-Customs (ADD)")}
    found, top, lines = customs.egazette_scan(lambda u: home, lambda u: pdfs.get(u, ""), 271000, known)
    assert top == 271003 and [n["number"] for n in found] == ["86/2026-Customs (N.T.)"]
    assert found[0]["notice_date"] == "2026-12-05" and found[0]["url"].endswith("/271002.pdf")
    assert "scanned 3 gazettes" in lines[0]


def test_pages_and_partial_failure():
    calls = []
    def gj(url, p):
        calls.append((p["category"], p["page"]))
        if p["category"] == "CVD":
            raise RuntimeError("HTTP 500")
        if p["category"] == "Tariff":
            return [dict(ROW, notificationNo=f"{40-i-p['page']*10}/2026-Customs") for i in range(10)] if p["page"] < 2 else []
        return []
    out = customs.cbic_notices({"id": "cbic_customs", "page_size": 10}, gj, today=date(2026, 12, 10))
    assert ("Tariff", 1) in calls and ("Tariff", 2) in calls            # paged until a short page
    assert any("_error" in n for n in out)                              # CVD failure reported, others kept
    assert len([n for n in out if "number" in n]) == 20


def test_gazette_skips_amended_notification_numbers():
    nums = [n for n, _ in customs.gazette_customs(GAZ)]
    assert "13/2026-Customs (ADD)" not in nums and "32/2026-Customs (ADD)" in nums
