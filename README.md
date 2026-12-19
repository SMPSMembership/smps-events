# SMPS Chapter Events Aggregator

One page listing upcoming events from every SMPS chapter, refreshed automatically every morning.
Originally built by Dylan DeZeeuw; maintained by SMPS HQ.

## How it works

| Piece | What it does |
|---|---|
| `scrape_events.py` | Reads every chapter in `chapters.json` and writes `docs/events.json` + `docs/scrape-status.json`. |
| `.github/workflows/update-events.yml` | Runs the script on GitHub's servers every day (~4:17 AM Central) and saves the results. No one's computer needs to be on. |
| `docs/index.html` | The public page. It reads `docs/events.json` and shows search, chapter/state/region/month filters, and virtual vs in-person. |
| `chapters.json` | The chapter list: name, state, region, time zone, source type, public website, events page URL. The script also publishes a copy to `docs/chapters.json` for the page's chapter directory. |
| `featured_events.json` | **Hand-maintained by HQ.** SMPS national events and regional conferences without an events feed (Amplify A\|E\|C, Pinnacle, AEC.AI, CX Immersion, NERC, MVRC), plus "coming soon" cards for every regional. Shown in the *Conferences Across One SMPS* strip at the top of the page. |
| `CHAPTERS.md` | The December 2026 check of all 59 chapters' feeds, with follow-ups for smps.org. |

**Where the data comes from**

- **StarChapter chapters (57):** each chapter's events RSS feed (`https://<chapter domain>/rss_events.php`, the address StarChapter recommends) lists the upcoming events. Each event's calendar file (`/vcs/meeting<ID>.ics`) then adds the exact start and end time, venue and address. Times are shown in the chapter's own time zone.
- **SMPS Colorado** (MemberClicks) and **SMPS Wichita** (WordPress): their events pages are read as plain HTML.
- If a chapter can't be read on a given day, its saved upcoming events stay on the site until the next successful read.

No browser automation is involved. StarChapter's firewall rate-limits bursts of requests, so the script paces itself: 4–8 seconds between chapters and 2 seconds between event calendar files. A full run takes about 10–15 minutes.

**Regional conferences and SMPS national events**
- The five regionals on StarChapter (Heartland, Pacific, Southeast, Southern, Southwest) are listed in `chapters.json` with `"category": "Regional Conference"`. Their feeds are read daily, like the chapters'.
- Everything else is in `featured_events.json` (see *Updating conferences* below).
- Chapters often cross-post a conference on their own calendars. When a chapter's event falls on a conference's dates and its title names the conference (for example, "NERC 2027"), the chapter's copy is dropped so each conference appears once.

**What members see**
- Every event has a **Register with [chapter]** button. It opens that event's page on the chapter's own site, where the chapter's registration lives. There's also a **Visit [chapter]** link to the chapter's homepage.
- An **Explore the SMPS Network** directory lists all 59 chapters by region, with upcoming-event counts. Select a chapter to filter the events, or follow its website link.
- If Google Analytics is turned on, it records register clicks (`event_link_click`), chapter-site clicks (`chapter_site_click`) and directory selections (`directory_chapter_selected`). That shows how often members connect with chapters outside their own.

## Moving to the SMPS GitHub account (one-time setup)

1. **Create the repository.** Sign in to the SMPS GitHub account (membership@smps.org) → **New repository** → name it `smps-events` → Public → Create. Then **Add file → Upload files** and drag in everything from this folder, including the hidden `.github` folder. You can also push it with Git.
2. **Allow the daily job to save its results.** Go to **Settings → Actions → General → Workflow permissions**, choose **Read and write permissions**, and save.
3. **Turn on the website.** Go to **Settings → Pages → Build and deployment**. Set Source to *Deploy from a branch*, choose branch `main` and folder `/docs`, and save. After a minute or two the site is live at `https://<smps-account>.github.io/smps-events/`.
4. **Run it once by hand.** Go to **Actions → Update chapter events → Run workflow**. Leave the chapter box blank to refresh all chapters, or enter one (e.g. `SMPS Austin`) for a quick test. A green check means the site updated. The run log lists any chapter that couldn't be read.
5. **Put it on an SMPS address** (pick one):
   - **Subdomain (recommended):** ask whoever manages the smps.org DNS to add a `CNAME` record: `events` → `<smps-account>.github.io`. Then in **Settings → Pages → Custom domain** enter `events.smps.org`, save, and tick **Enforce HTTPS** once it's available.
   - **Embed on an existing smps.org page:**
     ```html
     <iframe src="https://events.smps.org/" title="SMPS Chapter Events"
             style="width:100%;height:1400px;border:0;" loading="lazy"></iframe>
     ```
6. **Retire the old copy.** Ask Dylan to archive his repository (**Settings → Archive**). The old `dadezeeuw.github.io/smps-events` address won't forward on its own. If people have it bookmarked, Dylan can replace his `docs/index.html` with a redirect page before archiving:
   ```html
   <meta http-equiv="refresh" content="0; url=https://events.smps.org/">
   ```

## Before going live

- **Analytics:** Dylan's Google Analytics ID has been removed. To track visits, put SMPS's GA4 measurement ID in `GA_MEASUREMENT_ID` near the top of `docs/index.html`. Left blank, analytics is off.
- **Feedback button:** now emails `membership@smps.org`. Change the `mailto:` in `docs/index.html` if needed.
- **Fonts:** `docs/fonts/` contains Gilroy and Gotham web-font files, and they'll be publicly downloadable from a public repository. Confirm SMPS's licenses cover web use, or switch to the site's hosted fonts.

## Day-to-day upkeep

- **Add, remove or fix a chapter:** edit `chapters.json`, for example:
  ```json
  { "chapter": "SMPS Example", "state": "Texas", "region": "Southwest",
    "timezone": "America/Chicago", "source": "starchapter",
    "website": "https://smpsexample.org/",
    "url": "https://smpsexample.starchapter.com/meetinginfo.php?cat=ALL" }
  ```
  Add `"website": "https://smpsexample.org/"` too, for the Visit link and the directory. `source` is `starchapter`, `memberclicks` (Colorado) or `wordpress` (Wichita).
- **Something looks wrong:** open the latest run under **Actions**. Each chapter shows how many events it found, or why it failed. `docs/scrape-status.json` holds the same detail. `python report_failed_chapters.py` lists failures.
- **Alerts:** if more than 10 chapters fail in one run, the run is marked failed and GitHub emails the account's owners. The site still updates, keeping saved events for those chapters.

## Updating conferences (`featured_events.json`)

Edit this file on GitHub (open it, then the pencil icon) whenever a conference announces dates:

- **Dates announced:** replace `"dates_text"` with `"start_date": "2027-09-29", "end_date": "2027-10-01"`. Add `"location"` and `"register_url"`.
- **Sold out or waitlist:** add `"status": "Sold out - waitlist open"`.
- **In the main event list too:** set `"in_list": true`. Leave it `false` for the five StarChapter regionals, whose feeds already add them.
- **Past events** disappear on their own the day after `end_date`.

The site picks up changes on the next daily run, or right away if you run the workflow by hand. Regional conference dates and locations follow [smps.org/regional-conferences](https://smps.org/regional-conferences/). Check that page when it changes. As of December 19, 2026: SRC, PRC, SERC and NERC are dated for 2027. SWRC (Scottsdale, AZ), MVRC (location TBD) and HRC (Cleveland, OH) are 2028 with dates TBD. AEC.AI and CX Immersion 2027 dates are still to come.

## If GitHub's servers ever get blocked

The script identifies itself politely and makes about 2 requests per event. If chapter sites (behind Cloudflare) start refusing GitHub's servers, the run log will show `blocked` or `throttled`. In that case, run the same workflow from an HQ computer by installing a **self-hosted runner** (**Settings → Actions → Runners → New self-hosted runner**). Then change `runs-on: ubuntu-latest` to `runs-on: self-hosted` in the workflow file. Nothing else changes.

## Running it on a computer

```bash
pip install -r requirements.txt
python scrape_events.py                                   # all chapters
SCRAPE_ONLY_CHAPTER="SMPS Austin" python scrape_events.py # one chapter (PowerShell: $env:SCRAPE_ONLY_CHAPTER="SMPS Austin")
python -m pytest tests -q                                 # offline tests using saved feed samples
```

Optional settings (environment variables): `SCRAPE_DELAY_MIN_SECONDS` / `SCRAPE_DELAY_MAX_SECONDS` (pause between chapters, default 4–8 s), `SCRAPE_ICS_DELAY_SECONDS` (pause between event calendar files, default 2 s), `SCRAPE_RETRY_WAIT_SECONDS` (back-off after a refusal, default 30 s), `SCRAPE_RETRIES`, `SCRAPE_TIMEOUT_SECONDS`.
