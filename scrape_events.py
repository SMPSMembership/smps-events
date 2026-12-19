"""
SMPS Chapter Events Aggregator - data updater.

Builds docs/events.json (read by docs/index.html) from every chapter in chapters.json.

How each chapter is read
------------------------
StarChapter chapters (57 of 59), read from each chapter's own domain (per StarChapter, Dec 2026):
  1. The chapter's events RSS feed:  https://<chapter domain>/rss_events.php
     -> which upcoming events exist (title, short description, link, event id).
  2. Each event's calendar file:      https://<chapter domain>/vcs/meeting<ID>.ics
     -> true start time, length (end time), venue and address.
  If a calendar file can't be read, the feed's own date/time is used instead.

SMPS Colorado (MemberClicks) and SMPS Wichita (WordPress):
  Their events pages are read as plain HTML, using the same parsing rules Dylan wrote.

No browser automation is needed, so this runs on GitHub's servers (see
.github/workflows/update-events.yml) or on any computer with Python 3.9+.

If a chapter can't be read on a given day, its previously saved upcoming events are kept,
so a temporary outage never wipes a chapter off the site.
"""

from __future__ import annotations

import html
import json
import os
import random
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
CHAPTERS_FILE = ROOT / "chapters.json"
DIRECTORY_FILE = ROOT / "docs" / "chapters.json"   # public chapter directory read by the page
FEATURED_SOURCE = ROOT / "featured_events.json"     # hand-maintained SMPS national + regional conference list
FEATURED_FILE = ROOT / "docs" / "featured.json"     # what the page's conference strip reads
EVENTS_FILE = ROOT / "docs" / "events.json"
STATUS_FILE = ROOT / "docs" / "scrape-status.json"

USER_AGENT = os.getenv(
    "SCRAPE_USER_AGENT",
    "SMPS-HQ-Events-Aggregator/2.0 (+https://www.smps.org; membership@smps.org)",
)
REQUEST_TIMEOUT = int(os.getenv("SCRAPE_TIMEOUT_SECONDS", "30"))
RETRIES = max(1, int(os.getenv("SCRAPE_RETRIES", "3")))
RETRY_WAIT = int(os.getenv("SCRAPE_RETRY_WAIT_SECONDS", "30"))
# StarChapter's firewall answers "Too Many Requests" to bursts of requests, so pace politely.
CHAPTER_DELAY = (float(os.getenv("SCRAPE_DELAY_MIN_SECONDS", "4")),
                 float(os.getenv("SCRAPE_DELAY_MAX_SECONDS", "8")))
ICS_DELAY = float(os.getenv("SCRAPE_ICS_DELAY_SECONDS", "2"))
ONLY_CHAPTER = os.getenv("SCRAPE_ONLY_CHAPTER", "").strip().lower()  # e.g. "SMPS Austin" for a test run
# Stop early if this many chapters in a row are blocked: the site is refusing this server, and
# waiting on the rest would only burn the run's time. Saved events are kept either way.
MAX_CONSECUTIVE_BLOCKED = int(os.getenv("SCRAPE_MAX_CONSECUTIVE_BLOCKED", "6"))

VIRTUAL_PATTERN = re.compile(
    r"\b(virtual|online|webinar|zoom|remote|microsoft\s+teams|ms\s+teams)\b", re.IGNORECASE
)


class FetchError(Exception):
    def __init__(self, status: str, message: str):
        super().__init__(message)
        self.status = status  # "failed" | "throttled" | "blocked"


# --------------------------------------------------------------------------- helpers

def today_local(tz: ZoneInfo) -> date:
    return datetime.now(tz).date()


def fmt_date(d: date) -> str:
    return f"{d:%B} {d.day}, {d.year}"          # "January 27, 2027"


def fmt_time(dt: datetime) -> str:
    return dt.strftime("%I:%M %p").lstrip("0")  # "5:30 PM"


def clean_text(text: str) -> str:
    text = html.unescape(text or "")
    text = text.replace("\u00a0", " ").replace("**", "")
    return " ".join(text.split())


def is_virtual(*parts: str) -> bool:
    return bool(VIRTUAL_PATTERN.search(" ".join(p or "" for p in parts)))


def fetch(session: requests.Session, url: str) -> str:
    """GET with retries. Raises FetchError with a status the site can show."""
    last = None
    for attempt in range(1, RETRIES + 1):
        try:
            r = session.get(url, timeout=REQUEST_TIMEOUT)
            body = r.text
            if r.status_code == 429 or "Too Many Requests" in body[:2000]:
                last = FetchError("throttled", f"HTTP {r.status_code}: Too Many Requests")
            elif r.status_code == 403 or "Just a moment..." in body[:5000] or "cf-chl" in body[:5000]:
                raise FetchError("blocked", f"HTTP {r.status_code}: blocked by site protection")  # retrying won't help
            elif r.status_code >= 400:
                last = FetchError("failed", f"HTTP {r.status_code}")
            else:
                return body
        except requests.RequestException as e:
            last = FetchError("failed", f"{type(e).__name__}: {e}")
        if attempt < RETRIES:
            time.sleep(RETRY_WAIT * attempt)
    raise last


# --------------------------------------------------------------------------- StarChapter

def parse_rss(xml_text: str) -> list[dict]:
    """Return [{title, description, link, event_id, pub_wallclock}] from a StarChapter events feed."""
    root = ET.fromstring(xml_text.strip().encode("utf-8"))
    items = []
    for item in root.iter("item"):
        link = (item.findtext("link") or "").strip()
        m = re.search(r"[?&]id=(\d+)", link)
        pub = (item.findtext("pubDate") or "").strip()
        wall = None
        if pub:
            try:
                # StarChapter stamps every feed with the server's Eastern offset even for
                # chapters in other time zones; the clock time itself is the chapter's local
                # time. So keep the wall-clock and drop the offset.
                wall = parsedate_to_datetime(pub).replace(tzinfo=None)
            except (TypeError, ValueError):
                wall = None
        items.append({
            "title": clean_text(item.findtext("title")),
            "description": clean_text(item.findtext("description")),
            "link": link,
            "event_id": m.group(1) if m else None,
            "pub_wallclock": wall,
        })
    return items


def _unfold_ics(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.replace("\r\n", "\n").split("\n"):
        if raw.startswith((" ", "\t")) and lines:
            lines[-1] += raw[1:]
        else:
            lines.append(raw)
    return lines


def _ics_unescape(value: str) -> str:
    return (value.replace("\\n", "\n").replace("\\N", "\n")
                 .replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\"))


_DURATION = re.compile(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?")


def _parse_ics_dt(params: str, value: str) -> datetime | None:
    value = value.strip()
    try:
        if value.endswith("Z"):
            return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        dt = datetime.strptime(value, "%Y%m%dT%H%M%S")
    except ValueError:
        return None
    m = re.search(r"TZID=([^;:]+)", params)
    tzid = m.group(1) if m else "UTC"
    try:
        return dt.replace(tzinfo=timezone.utc if tzid.upper() == "UTC" else ZoneInfo(tzid))
    except Exception:
        return dt.replace(tzinfo=timezone.utc)


def parse_ics(text: str) -> dict:
    """Return {start, end, venue, address} from a StarChapter meeting .ics file."""
    fields: dict[str, tuple[str, str]] = {}
    in_event = False
    for line in _unfold_ics(text):
        if line == "BEGIN:VEVENT":
            in_event = True
            continue
        if line == "END:VEVENT":
            break
        if not in_event or ":" not in line:
            continue
        key_part, value = line.split(":", 1)
        name, _, params = key_part.partition(";")
        fields.setdefault(name.upper(), (params, value))

    start = _parse_ics_dt(*fields["DTSTART"]) if "DTSTART" in fields else None
    end = _parse_ics_dt(*fields["DTEND"]) if "DTEND" in fields else None
    if start and not end and "DURATION" in fields:
        m = _DURATION.fullmatch(fields["DURATION"][1].strip())
        if m:
            d, h, mi, s = (int(x or 0) for x in m.groups())
            end = start + timedelta(days=d, hours=h, minutes=mi, seconds=s)

    venue = clean_text(_ics_unescape(fields.get("LOCATION", ("", ""))[1]))
    address = ""
    desc = _ics_unescape(fields.get("DESCRIPTION", ("", ""))[1]).strip()
    # StarChapter appends "\n\n<venue>\n<street>\n<city, ST zip>" to the description.
    if venue and desc:
        blocks = [b.strip() for b in desc.split("\n\n") if b.strip()]
        if blocks and blocks[-1].split("\n")[0].strip() == venue:
            address = ", ".join(clean_text(x) for x in blocks[-1].split("\n")[1:] if x.strip())
    return {"start": start, "end": end, "venue": venue, "address": address}


def build_location(venue: str, address: str) -> str:
    parts = [p for p in (venue, address) if p]
    loc = re.sub(r"\s+,", ",", ", ".join(parts))
    return loc if loc else "TBD"


def starchapter_events(session: requests.Session, chapter: dict) -> tuple[list[dict], dict]:
    tz = ZoneInfo(chapter["timezone"])
    # StarChapter's recommended feed address is on the chapter's own domain (e.g. sanantoniosmps.org).
    base = "https://" + urlparse(chapter.get("website") or chapter["url"]).netloc
    items = parse_rss(fetch(session, f"{base}/rss_events.php"))
    events, ics_failures, skipped_past = [], 0, 0

    for it in items:
        info = None
        if it["event_id"]:
            try:
                time.sleep(ICS_DELAY)
                info = parse_ics(fetch(session, f"{base}/vcs/meeting{it['event_id']}.ics"))
                if not info["start"]:
                    info = None
            except FetchError:
                info = None
        if info is None:
            ics_failures += 1

        if info:
            start = info["start"].astimezone(tz)
            end = info["end"].astimezone(tz) if info["end"] else None
            zone = start.tzname()
            if end and end.date() > start.date():   # multi-day, e.g. a regional conference
                time_text = (f"{start:%b} {start.day}, {fmt_time(start)} {zone} to "
                             f"{end:%b} {end.day}, {fmt_time(end)} {end.tzname()}")
            elif end and end > start:
                time_text = f"{fmt_time(start)} {zone} to {fmt_time(end)} {end.tzname()}"
            else:
                time_text = f"{fmt_time(start)} {zone}"
            location = build_location(info["venue"], info["address"])
        elif it["pub_wallclock"]:
            start = it["pub_wallclock"].replace(tzinfo=tz)
            end = None
            time_text = f"{fmt_time(start)} {start.tzname()}"
            location = "See event details"
        else:
            continue

        last_day = (end or start).date()
        if last_day < today_local(tz):
            skipped_past += 1
            continue

        events.append({
            "chapter": chapter["chapter"],
            "state": chapter.get("state", ""),
            "region": chapter.get("region", ""),
            "title": it["title"],
            "date": fmt_date(start.date()),
            "sort_date": start.date().isoformat(),
            "time": time_text,
            "location": location,
            "description": it["description"],
            "is_virtual": is_virtual(it["title"], location, it["description"]),
            "detail_url": it["link"] or chapter["url"],          # event page with the chapter's Register button
            "chapter_website": chapter.get("website", ""),
            "category": chapter.get("category", "Chapter"),
        })

    note = f"{len(items)} feed items"
    if ics_failures:
        note += f"; {ics_failures} without calendar details (used feed date/time)"
    return events, {"message": f"Read RSS feed + event calendar files ({note}).",
                    "skipped_past_events": skipped_past}


# --------------------------------------------------------------------------- Colorado (MemberClicks)

def _page_lines(soup: BeautifulSoup) -> list[str]:
    text = soup.get_text("\n", strip=True)
    out = []
    for line in text.split("\n"):
        line = line.replace("\u00a0", " ").replace("Â", "").strip()
        if line:
            out.append(line)
    return out


def colorado_events(session: requests.Session, chapter: dict) -> tuple[list[dict], dict]:
    tz = ZoneInfo(chapter["timezone"])
    today = today_local(tz)
    soup = BeautifulSoup(fetch(session, chapter["url"]), "lxml")
    lines = _page_lines(soup)
    time_re = re.compile(r"^\d{1,2}:\d{2}\s?[AP]M\s?-\s?\d{1,2}:\d{2}\s?[AP]M(?:\s?[A-Z]{2,4})?$", re.I)
    found: dict[str, dict] = {}

    for a in soup.find_all("a", href=True):
        href, title = a["href"], a.get_text(" ", strip=True)
        if "task=icalrepeat.detail" not in href or "evid=" not in href:
            continue
        if not title or title.lower().startswith("export event"):
            continue
        url = urljoin(chapter["url"], href)
        q = parse_qs(urlparse(url).query)
        try:
            d = date(int(q["year"][0]), int(q["month"][0]), int(q["day"][0]))
        except (KeyError, ValueError, IndexError):
            continue
        if d < today:
            continue
        if url in found and len(found[url]["title"]) >= len(title):
            continue

        detail_label = f"{d:%A}, {d:%B} {d:%d}, {d.year}"
        time_text = ""
        for i, line in enumerate(lines):
            if line == detail_label and i + 1 < len(lines) and time_re.match(lines[i + 1]):
                time_text = lines[i + 1].replace(" - ", " to ")
                break
        category = ""
        for i, line in enumerate(lines):
            if title in line:
                for nxt in lines[i + 1:i + 4]:
                    if nxt.startswith("Category:"):
                        category = nxt.replace("Category:", "", 1).strip()
                        break
                break
        description = f"Category: {category}" if category else ""
        found[url] = {
            "chapter": chapter["chapter"], "state": chapter.get("state", ""),
            "region": chapter.get("region", ""), "title": title,
            "date": fmt_date(d), "sort_date": d.isoformat(), "time": time_text or "TBD",
            "location": "See event details", "description": description,
            "is_virtual": is_virtual(title, description), "detail_url": url,
            "chapter_website": chapter.get("website", ""),
            "category": chapter.get("category", "Chapter"),
        }
    return list(found.values()), {"message": "Read events page (MemberClicks parser).",
                                  "skipped_past_events": 0}


# --------------------------------------------------------------------------- Wichita (WordPress)

def wichita_events(session: requests.Session, chapter: dict) -> tuple[list[dict], dict]:
    tz = ZoneInfo(chapter["timezone"])
    today = today_local(tz)
    soup = BeautifulSoup(fetch(session, chapter["url"]), "lxml")
    lines = _page_lines(soup)
    links = {a.get_text(" ", strip=True): urljoin(chapter["url"], a["href"])
             for a in soup.find_all("a", href=True) if "/event/" in a["href"]}
    pattern = re.compile(r"^([A-Z][a-z]+)\s+(\d{1,2})\s+@\s+(.+)$")
    events = []
    for i, title in enumerate(lines[:-1]):
        m = pattern.match(lines[i + 1])
        if not m:
            continue
        month, day, time_text = m.groups()
        try:
            d = datetime.strptime(f"{month} {day} {today.year}", "%B %d %Y").date()
        except ValueError:
            continue
        if d < today - timedelta(days=1):
            d = d.replace(year=today.year + 1)   # "January 12" seen in December = next year
        description = lines[i + 2] if i + 2 < len(lines) and lines[i + 2] != "View Details" else ""
        events.append({
            "chapter": chapter["chapter"], "state": chapter.get("state", ""),
            "region": chapter.get("region", ""), "title": title,
            "date": fmt_date(d), "sort_date": d.isoformat(),
            "time": time_text.replace(" - ", " to "), "location": "See event details",
            "description": description, "is_virtual": is_virtual(title, description),
            "detail_url": links.get(title, chapter["url"]),
            "chapter_website": chapter.get("website", ""),
            "category": chapter.get("category", "Chapter"),
        })
    return events, {"message": "Read events page (WordPress parser).", "skipped_past_events": 0}


READERS = {"starchapter": starchapter_events, "memberclicks": colorado_events, "wordpress": wichita_events}


# --------------------------------------------------------------------------- main

def write_directory() -> None:
    """Publish the chapter list (name, state, region, website) for the page's chapter directory."""
    chapters = json.loads(CHAPTERS_FILE.read_text(encoding="utf-8"))
    directory = [{k: c.get(k, "") for k in ("chapter", "state", "region", "website")}
                 for c in chapters if c.get("category", "Chapter") == "Chapter"]
    DIRECTORY_FILE.write_text(json.dumps(directory, indent=2, ensure_ascii=False), encoding="utf-8")


def date_range_text(start: date, end: date | None) -> str:
    if not end or end == start:
        return fmt_date(start)
    if (start.year, start.month) == (end.year, end.month):
        return f"{start:%B} {start.day}\u2013{end.day}, {start.year}"
    if start.year == end.year:
        return f"{start:%B} {start.day} \u2013 {end:%B} {end.day}, {start.year}"
    return f"{fmt_date(start)} \u2013 {fmt_date(end)}"


def load_featured(today: date) -> tuple[list[dict], list[dict]]:
    """Read featured_events.json -> (cards for the conference strip, events to add to the main list)."""
    if not FEATURED_SOURCE.exists():
        return [], []
    items = json.loads(FEATURED_SOURCE.read_text(encoding="utf-8")).get("events", [])
    cards, list_events = [], []
    for it in items:
        title = (it.get("title") or "").strip()
        if not title or not it.get("url"):
            print(f"  ! featured event skipped (needs title and url): {it}")
            continue
        start = end = None
        try:
            if it.get("start_date"):
                start = date.fromisoformat(it["start_date"])
                end = date.fromisoformat(it["end_date"]) if it.get("end_date") else start
        except ValueError:
            print(f"  ! featured event {title!r}: bad date, use YYYY-MM-DD")
            continue
        if start and end < today:
            continue                                      # already happened
        card = {
            "title": title,
            "category": it.get("category", "SMPS National"),
            "organizer": it.get("organizer", "SMPS"),
            "region": it.get("region", ""),
            "dates": date_range_text(start, end) if start else (it.get("dates_text") or "Dates coming soon"),
            "sort_date": start.isoformat() if start else "",
            "location": it.get("location", ""),
            "status": it.get("status", ""),
            "description": it.get("description", ""),
            "url": it["url"],
            "register_url": it.get("register_url", ""),
        }
        cards.append(card)
        if start and it.get("in_list"):
            national = card["category"] == "SMPS National"
            description = " ".join(x for x in (card["status"] + "." if card["status"] else "", card["description"]) if x)
            list_events.append({
                "chapter": "SMPS HQ" if national else card["organizer"],
                "state": "",
                "region": "National" if national else card["region"],
                "title": title,
                "date": fmt_date(start),
                "sort_date": start.isoformat(),
                "time": f"{card['dates']} (multi-day)" if end != start else "See event website",
                "location": card["location"] or "See event website",
                "description": description,
                "is_virtual": is_virtual(title, card["location"]),
                "detail_url": card["register_url"] or card["url"],
                "chapter_website": card["url"],
                "category": card["category"],
                "featured": True,
            })
    cards.sort(key=lambda c: (c["sort_date"] == "", c["sort_date"], c["title"]))
    return cards, list_events


CONFERENCE_WORDS = re.compile(
    r"regional conference|\b(NERC|SERC|PRC|SRC|MVRC|SWRC|HRC)\b|amplify|pinnacle", re.IGNORECASE)


def drop_conference_duplicates(events: list[dict], cards: list[dict]) -> list[dict]:
    """Chapters often cross-post regional/national conferences on their own calendars.
    Drop a chapter's copy when it falls on a conference's dates and its title names a conference,
    so each conference appears once (from the conference's own feed or featured_events.json)."""
    conference_days = {e["sort_date"] for e in events if e.get("category") in ("Regional Conference", "SMPS National")}
    conference_days |= {c["sort_date"] for c in cards if c.get("sort_date")}
    kept = []
    for e in events:
        if (e.get("category", "Chapter") == "Chapter" and e.get("sort_date") in conference_days
                and CONFERENCE_WORDS.search(e.get("title", ""))):
            print(f"  - skipped chapter copy of a conference: {e['chapter']}: {e['title']}")
            continue
        kept.append(e)
    return kept


def main() -> int:
    chapters = json.loads(CHAPTERS_FILE.read_text(encoding="utf-8"))
    if ONLY_CHAPTER:
        chapters = [c for c in chapters if c["chapter"].lower() == ONLY_CHAPTER]
        if not chapters:
            print(f"No chapter named {ONLY_CHAPTER!r} in chapters.json")
            return 1
    try:
        existing = json.loads(EVENTS_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        existing = []

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT,
                            "Accept": "application/rss+xml, text/calendar, text/html;q=0.9, */*;q=0.8"})

    new_events, refreshed, statuses = [], set(), []
    blocked_in_a_row = 0
    for idx, chapter in enumerate(chapters):
        if blocked_in_a_row >= MAX_CONSECUTIVE_BLOCKED:
            statuses.append({**{k: chapter.get(k, "") for k in ("chapter", "state", "region", "url")},
                             "status": "skipped", "events_found": 0, "skipped_past_events": 0,
                             "message": "Not tried: earlier chapters were blocked - kept previously saved events."})
            continue
        print(f"[{idx + 1}/{len(chapters)}] {chapter['chapter']} ...", end=" ", flush=True)
        reader = READERS.get(chapter.get("source", "starchapter"), starchapter_events)
        entry = {k: chapter.get(k, "") for k in ("chapter", "state", "region", "url")}
        try:
            events, info = reader(session, chapter)
            new_events.extend(events)
            refreshed.add(chapter["chapter"])
            entry.update(status="success", events_found=len(events), **info)
            blocked_in_a_row = 0
            print(f"{len(events)} events")
        except (FetchError, ET.ParseError) as e:
            status = e.status if isinstance(e, FetchError) else "failed"
            entry.update(status=status, events_found=0, message=f"{e} - kept previously saved events.",
                         skipped_past_events=0)
            blocked_in_a_row = blocked_in_a_row + 1 if status in ("blocked", "throttled") else 0
            print(f"{status.upper()}: {e}")
            if blocked_in_a_row == MAX_CONSECUTIVE_BLOCKED:
                print(f"Stopping: {MAX_CONSECUTIVE_BLOCKED} chapters in a row were blocked. Saved events are kept.")
        statuses.append(entry)
        if idx < len(chapters) - 1:
            time.sleep(random.uniform(*CHAPTER_DELAY))

    # Keep saved events for chapters we couldn't read today (dropping any that have passed).
    today_iso = date.today().isoformat()
    kept = [e for e in existing
            if not e.get("featured")
            and e.get("chapter") not in refreshed and e.get("sort_date", "") >= today_iso]
    featured_cards, featured_events = load_featured(date.today())
    for e in kept:
        e.setdefault("category", "Chapter")
    all_events = sorted(drop_conference_duplicates(kept + new_events + featured_events, featured_cards),
                        key=lambda e: (e.get("sort_date", ""), e.get("chapter", "")))

    failed = [s for s in statuses if s["status"] != "success"]
    status_doc = {
        "last_updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "total_events": len(all_events),
        "chapters_total": len(statuses),
        "chapters_failed": len(failed),
        "chapters": statuses,
    }

    if not all_events:
        print("ERROR: no events found at all - leaving events.json unchanged.")
        STATUS_FILE.write_text(json.dumps(status_doc, indent=2), encoding="utf-8")
        return 1

    EVENTS_FILE.write_text(json.dumps(all_events, indent=2, ensure_ascii=False), encoding="utf-8")
    write_directory()
    FEATURED_FILE.write_text(json.dumps(featured_cards, indent=2, ensure_ascii=False), encoding="utf-8")
    STATUS_FILE.write_text(json.dumps(status_doc, indent=2), encoding="utf-8")
    print(f"\nSaved {len(all_events)} events. {len(statuses) - len(failed)}/{len(statuses)} chapters read today.")
    for s in failed:
        print(f"  - {s['chapter']}: {s['status']} ({s['message']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
