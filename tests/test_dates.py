import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import summarize  # noqa: E402


def test_flags_past_reference_after_notice_date():
    s = {"summary": "This is a continuation of the previous policy notified on 18 December 2026."}
    assert summarize.suspicious_dates(s, "2026-11-30")


def test_allows_future_validity_and_old_references():
    s = {"summary": "MIP extended until 31 January 2027. Earlier set by Notification 50/2025-26 dated 17.12.2025.",
         "action_required": "Comply from 2026-12-01."}
    assert summarize.suspicious_dates(s, "2026-11-30") == []


def test_no_false_alarm_on_future_validity_after_earlier_mention():
    s = {"summary": "The earlier notification is amended and the scheme is extended until 31.07.2027."}
    assert summarize.suspicious_dates(s, "2026-12-12") == []
