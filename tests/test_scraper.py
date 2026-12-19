"""Offline tests using real StarChapter feed/calendar samples (captured Dec 2026).

Run:  python -m pytest tests -q      (or: python tests/test_scraper.py)
"""
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIX = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(ROOT))

import scrape_events as se  # noqa: E402


class FakeResponse:
    def __init__(self, status, text):
        self.status_code, self.text = status, text


class FakeSession:
    """Serves fixture files by URL; anything unknown is a 404."""
    def __init__(self, routes):
        self.routes, self.headers, self.calls = routes, {}, []

    def get(self, url, timeout=None):
        self.calls.append(url)
        name = self.routes.get(url)
        return FakeResponse(200, (FIX / name).read_text()) if name else FakeResponse(404, "not found")


def setup_module(_):
    se.ICS_DELAY = 0
    se.RETRIES = 1
    se.today_local = lambda tz: date(2026, 12, 19)


PHILLY = {"chapter": "SMPS Philadelphia", "state": "Pennsylvania", "region": "Northeast",
          "timezone": "America/New_York", "source": "starchapter",
          "website": "https://smpsphiladelphia.org/",
          "url": "https://smpsphiladelphia.starchapter.com/meetinginfo.php?cat=ALL"}
AUSTIN = {"chapter": "SMPS Austin", "state": "Texas", "region": "Southwest",
          "timezone": "America/Chicago", "source": "starchapter",
          "url": "https://smpsaustin.starchapter.com/meetinginfo.php?cat=ALL"}


def test_philadelphia_feed_plus_calendar():
    s = FakeSession({
        "https://smpsphiladelphia.org/rss_events.php": "philly_rss.xml",
        "https://smpsphiladelphia.org/vcs/meeting286.ics": "meeting286.ics",
        "https://smpsphiladelphia.org/vcs/meeting280.ics": "meeting280.ics",
    })
    events, info = se.starchapter_events(s, PHILLY)
    by_title = {e["title"]: e for e in events}
    assert "Old Event" not in by_title          # past events are dropped
    assert info["skipped_past_events"] == 1
    awards = by_title["Awards Reception"]
    assert awards["date"] == "January 27, 2027"
    assert awards["sort_date"] == "2027-01-27"
    assert awards["time"] == "5:30 PM EST to 8:30 PM EST"
    assert awards["location"] == "City Winery, 990 Filbert Street, Philadelphia, PA 19107"
    assert awards["detail_url"] == "https://smpsphiladelphia.org/meetinginfo.php?id=286"
    assert awards["is_virtual"] is False
    assert awards["chapter_website"] == "https://smpsphiladelphia.org/"
    tech = by_title["MEMBERS ONLY Tech Tuesday - Take the Time Out of Timesheets"]
    assert tech["time"] == "12:00 PM EST to 1:00 PM EST"
    assert tech["is_virtual"] is True  # location "Zoom"


def test_austin_central_time_and_fallback():
    s = FakeSession({
        "https://smpsaustin.starchapter.com/rss_events.php": "austin_rss.xml",
        "https://smpsaustin.starchapter.com/vcs/meeting366.ics": "meeting366.ics",
        "https://smpsaustin.starchapter.com/vcs/meeting371.ics": "meeting371.ics",
        # meeting369.ics deliberately missing -> falls back to the feed's date/time
    })
    events, info = se.starchapter_events(s, AUSTIN)
    by_title = {e["title"]: e for e in events}
    lunch = by_title["February Programs Luncheon"]
    assert lunch["time"] == "11:30 AM CST to 1:00 PM CST"      # not EST, despite the feed's -0500
    assert lunch["location"] == "Renaissance Hotel Arboretum, 9721 Arboretum Blvd., Austin, TX 78759"
    brand = by_title["The Visibility Advantage: Brand Fundamentals for AEC Firms"]
    assert brand["location"] == "TBD"
    assert "**" not in brand["description"]
    mentor = by_title["Mentor Protégé Kick-Off Happy Hour 2027"]
    assert mentor["date"] == "February 16, 2027"
    assert mentor["time"] == "4:30 PM CST"
    assert mentor["location"] == "See event details"
    assert "1 without calendar details" in info["message"]


def test_san_antonio_daylight_saving_and_folded_lines():
    sa = dict(AUSTIN, chapter="SMPS San Antonio",
              url="https://sanantoniosmps.starchapter.com/meetinginfo.php?cat=ALL")
    s = FakeSession({
        "https://sanantoniosmps.starchapter.com/rss_events.php": "sa_rss.xml",
        "https://sanantoniosmps.starchapter.com/vcs/meeting275.ics": "meeting275.ics",
        "https://sanantoniosmps.starchapter.com/vcs/meeting276.ics": "meeting276.ics",
    })
    events, _ = se.starchapter_events(s, sa)
    feb, apr, jun = events
    assert feb["time"] == "11:30 AM CST to 1:00 PM CST"
    assert apr["time"] == "11:30 AM CDT to 1:00 PM CDT"
    assert feb["location"] == apr["location"] == \
        "The Witte Museum - Dawson Family Hall, 3801 Broadway, San Antonio, TX 78209"
    assert jun["time"] == "11:30 AM CDT" and jun["date"] == "June 8, 2027"   # no calendar file -> feed fallback


def test_empty_feed_is_success_with_zero_events():
    la = dict(PHILLY, chapter="SMPS Los Angeles", timezone="America/Los_Angeles", website="https://smps-la.org/",
              url="https://smpsla.starchapter.com/meetinginfo.php?cat=ALL")
    s = FakeSession({"https://smps-la.org/rss_events.php": "empty_rss.xml"})
    events, _ = se.starchapter_events(s, la)
    assert events == []


def test_blocked_feed_raises():
    s = FakeSession({})
    try:
        se.starchapter_events(s, PHILLY)
    except se.FetchError as e:
        assert e.status == "failed"
    else:
        raise AssertionError("expected FetchError")


def test_regional_conference_multi_day():
    prc = {"chapter": "SMPS Pacific Regional Conference", "category": "Regional Conference", "state": "",
           "region": "Pacific", "timezone": "America/Los_Angeles", "source": "starchapter",
           "website": "https://smps-prc.org/", "url": "https://smps-prc.starchapter.com/meetinginfo.php?cat=ALL"}
    s = FakeSession({
        "https://smps-prc.org/rss_events.php": "prc_rss.xml",
        "https://smps-prc.org/vcs/meeting45.ics": "meeting45.ics",
    })
    (conf,), _ = se.starchapter_events(s, prc)
    assert conf["time"] == "Mar 15, 3:00 PM PDT to Mar 17, 5:30 PM PDT"
    assert conf["location"] == "Hyatt Regency Irvine, 17900 Jamboree Rd, Irvine, CA 92614"
    assert conf["category"] == "Regional Conference"


def test_featured_events():
    cards, listed = se.load_featured(date(2026, 12, 19))
    titles = [c["title"] for c in cards]
    assert len(cards) == 11
    assert titles[0].startswith("SMPS Southern Regional Conference")        # earliest dated first
    amplify = next(c for c in cards if c["title"] == "Amplify A|E|C 2027")
    assert amplify["dates"] == "July 14\u201316, 2027"
    assert cards[-1]["sort_date"] == ""                                       # "coming soon" entries last
    assert {e["title"] for e in listed} == {"Amplify A|E|C 2027", "The Pinnacle Experience at Amplify A|E|C",
                                             "SMPS Northeast Regional Conference (NERC) 2027"}
    nerc = next(e for e in listed if "NERC" in e["title"])
    assert nerc["detail_url"] == "https://www.smpsnerc.com/register" and nerc["featured"] is True
    # after Amplify ends, it drops off automatically
    later, _ = se.load_featured(date(2027, 7, 17))
    assert "Amplify A|E|C 2027" not in [c["title"] for c in later]


def test_chapter_copies_of_conferences_are_dropped():
    cards, listed = se.load_featured(date(2026, 12, 19))
    chapter_copy = {"chapter": "SMPS Central Pennsylvania", "category": "Chapter", "title": "NERC 2027",
                    "sort_date": "2027-04-07"}
    other_same_day = {"chapter": "SMPS Austin", "category": "Chapter", "title": "April Programs Luncheon",
                      "sort_date": "2027-04-07"}
    out = se.drop_conference_duplicates([chapter_copy, other_same_day] + listed, cards)
    titles = [e["title"] for e in out]
    assert "NERC 2027" not in titles
    assert "April Programs Luncheon" in titles
    assert "SMPS Northeast Regional Conference (NERC) 2027" in titles


def test_blocked_chapters_stop_the_run_early(tmp_path, monkeypatch):
    class Blocked:
        status_code, text = 403, "blocked"
    calls = []
    monkeypatch.setattr(se.requests.Session, "get", lambda self, url, timeout=None: calls.append(url) or Blocked())
    monkeypatch.setattr(se, "CHAPTER_DELAY", (0, 0))
    for name in ("EVENTS_FILE", "STATUS_FILE", "DIRECTORY_FILE", "FEATURED_FILE"):
        monkeypatch.setattr(se, name, tmp_path / (name.lower() + ".json"))
    (tmp_path / "events_file.json").write_text(json.dumps([
        {"chapter": "SMPS Austin", "category": "Chapter", "title": "Saved", "sort_date": "2099-01-01"}]))
    se.main()
    status = json.loads((tmp_path / "status_file.json").read_text())
    assert len(calls) == se.MAX_CONSECUTIVE_BLOCKED            # no retries on 403, then stop
    assert sum(c["status"] == "skipped" for c in status["chapters"]) == 64 - se.MAX_CONSECUTIVE_BLOCKED
    saved = json.loads((tmp_path / "events_file.json").read_text())
    assert any(e["title"] == "Saved" for e in saved)            # saved events kept


def test_chapters_file_is_valid():
    chapters = json.loads((ROOT / "chapters.json").read_text())
    assert len([c for c in chapters if c["category"] == "Chapter"]) == 59
    assert len([c for c in chapters if c["category"] == "Regional Conference"]) == 5
    for c in chapters:
        assert c["source"] in se.READERS
        assert c["website"].startswith("https://")
        se.ZoneInfo(c["timezone"])


if __name__ == "__main__":
    setup_module(None)
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
