# Chapter roster and feed check

Checked **December 19, 2026** in a browser, one chapter at a time, against each chapter's StarChapter events feed (`rss.php?type=events`, now read as `rss_events.php` on each chapter's own domain per StarChapter) and one event calendar file (`/vcs/meetingID.ics`). The roster was also compared with smps.org's Find a Chapter page.

**Summary**
- 59 chapters: 57 on StarChapter, plus SMPS Colorado (MemberClicks) and SMPS Wichita (WordPress).
- All 57 StarChapter feeds respond. Every chapter with upcoming events also served a working calendar file.
- 18 chapters have no upcoming events posted. Their feeds work and will pick up events as soon as the chapter posts them.
- The feeds never listed fewer events than the old page scraper found, and they listed 9 more across 6 chapters.
- **smps.org follow-ups:** SMPS San Antonio and SMPS Greater Cincinnati are missing from the Find a Chapter page. Chicago and Houston are listed there under different domains than StarChapter uses.
- **Rate limits:** StarChapter's Cloudflare firewall answers "Too Many Requests" to quick bursts. The script paces itself (4–8 s between chapters, 2 s between calendar files) and keeps a chapter's saved events if it's throttled.

| Chapter | Region | Website (used for "Visit" links) | Events feed | Calendar file | Notes |
|---|---|---|---|---|---|
| SMPS Alabama | Southeast | https://smpsalabama.org/ | ✅ live, 0 upcoming | n/a (no events) |  |
| SMPS Alaska | Pacific | https://smpsalaska.org/ | ✅ 3 upcoming | n/a (no events) |  |
| SMPS Arizona | Southwest | https://smpsarizona.org/ | ✅ 3 upcoming | n/a (no events) |  |
| SMPS Ozarks | Missouri Valley | https://smpsozarks.org/ | ✅ live, 0 upcoming | n/a (no events) |  |
| SMPS Inland Empire | Pacific | https://smpsie.org/ | ✅ live, 0 upcoming | n/a (no events) |  |
| SMPS Los Angeles | Pacific | https://smps-la.org/ | ✅ live, 0 upcoming | n/a (no events) |  |
| SMPS Orange County | Pacific | https://smps-oc.org/ | ✅ 2 upcoming | n/a (no events) |  |
| SMPS Sacramento | Pacific | https://smps-sac.org/ | ✅ 2 upcoming | n/a (no events) |  |
| SMPS San Diego | Pacific | https://smpssd.org/ | ✅ 2 upcoming | n/a (no events) |  |
| SMPS San Francisco | Pacific | https://smpssf.org/ | ✅ 1 upcoming | n/a (no events) |  |
| SMPS Colorado | Southwest | https://www.smpscolorado.org/ | Events page (MemberClicks) | n/a |  |
| SMPS Connecticut | Northeast | https://smpsct.org/ | ✅ 6 upcoming | n/a (no events) |  |
| SMPS Washington, DC | Northeast | https://smpsdc.org/ | ✅ 5 upcoming | n/a (no events) |  |
| SMPS Central Florida | Southeast | https://smpscentralflorida.org/ | ✅ 1 upcoming | n/a (no events) |  |
| SMPS North Florida | Southeast | https://smpsnorthflorida.org/ | ✅ live, 0 upcoming | n/a (no events) |  |
| SMPS South Florida | Southeast | https://smpssouthflorida.com/ | ✅ 10 upcoming | ✅ |  |
| SMPS Tampa Bay | Southeast | https://smpstampabay.com/ | ✅ 5 upcoming | ✅ |  |
| SMPS Atlanta | Southeast | https://smpsatl.org/ | ✅ live, 0 upcoming | n/a (no events) |  |
| SMPS Hawaii | Pacific | https://smpshawaii.org/ | ✅ 3 upcoming | ✅ |  |
| SMPS Idaho | Pacific | https://smpsidaho.org/ | ✅ live, 0 upcoming | n/a (no events) |  |
| SMPS Chicago | Heartland | https://smpschicago.org/ | ✅ 1 upcoming | ✅ | smps.org lists smps-chi.org |
| SMPS Indiana | Heartland | https://smpsindiana.org/ | ✅ 2 upcoming | ✅ |  |
| SMPS Wichita | Missouri Valley | https://www.smpswichita.org/ | Events page (WordPress), 0 upcoming | n/a |  |
| SMPS Kentucky | Heartland | https://smpskentucky.org/ | ✅ live, 0 upcoming | n/a (no events) |  |
| SMPS Southeast Louisiana | Southern | https://smpssela.com/ | ✅ 2 upcoming | ✅ |  |
| SMPS Northern New England | Northeast | https://smpsnne.org/ | ✅ 1 upcoming | ✅ |  |
| SMPS Maryland | Northeast | https://smps-maryland.org/ | ✅ 1 upcoming | ✅ |  |
| SMPS Boston | Northeast | https://smpsboston.org/ | ✅ 5 upcoming | ✅ |  |
| SMPS Southeast Michigan | Heartland | https://smps-southeastmichigan.org/ | ✅ 2 upcoming | ✅ |  |
| SMPS West Michigan | Heartland | https://smpswm.org/ | ✅ 1 upcoming | ✅ |  |
| SMPS Twin Cities | Heartland | https://smps-tc.org/ | ✅ 1 upcoming | ✅ |  |
| SMPS Kansas City | Missouri Valley | https://smpskc.org/ | ✅ 2 upcoming | ✅ |  |
| SMPS St. Louis | Missouri Valley | https://smps-stl.org/ | ✅ live, 0 upcoming | n/a (no events) |  |
| SMPS Nebraska | Missouri Valley | https://smpsnebraska.org/ | ✅ 2 upcoming | ✅ |  |
| SMPS New Mexico | Southwest | https://smpsnewmexico.org/ | ✅ live, 0 upcoming | n/a (no events) |  |
| SMPS Las Vegas | Pacific | https://smpslasvegas.com/ | ✅ 1 upcoming | ✅ |  |
| SMPS New York | Northeast | https://smpsny.org/ | ✅ 2 upcoming | ✅ |  |
| SMPS Upstate New York | Northeast | https://smpsupstateny.org/ | ✅ 2 upcoming | ✅ |  |
| SMPS Charlotte | Southeast | https://smpscharlotte.org/ | ✅ 1 upcoming | ✅ |  |
| SMPS Research Triangle | Southeast | https://smpstriangle.org/ | ✅ live, 0 upcoming | n/a (no events) |  |
| SMPS Columbus | Heartland | https://smpscolumbus.org/ | ✅ 1 upcoming | ✅ |  |
| SMPS Greater Cincinnati | Heartland | https://greatercincinnatismps.org/ | ✅ 2 upcoming | ✅ | Missing from smps.org Find a Chapter page |
| SMPS Northeast Ohio | Heartland | https://smpsneo.org/ | ✅ live, 0 upcoming | n/a (no events) |  |
| SMPS Oklahoma | Southern | https://smpsoklahoma.org/ | ✅ 1 upcoming | ✅ |  |
| SMPS Oregon | Pacific | https://smpsoregon.org/ | ✅ 4 upcoming | ✅ |  |
| SMPS Central Pennsylvania | Northeast | https://smpscentralpa.org/ | ✅ 4 upcoming | ✅ |  |
| SMPS Philadelphia | Northeast | https://smpsphiladelphia.org/ | ✅ 5 upcoming | ✅ |  |
| SMPS Pittsburgh | Northeast | https://smpspittsburgh.org/ | ✅ 5 upcoming | ✅ |  |
| SMPS Palmetto | Southeast | https://smpspalmetto.org/ | ✅ 1 upcoming | ✅ |  |
| SMPS Nashville | Southeast | https://smpsnashville.org/ | ✅ live, 0 upcoming | n/a (no events) |  |
| SMPS Austin | Southern | https://smpsaustin.org/ | ✅ 7 upcoming | ✅ |  |
| SMPS Houston | Southern | https://smpshouston.org/ | ✅ 4 upcoming | ✅ | smps.org lists smpshouston.com |
| SMPS North Texas | Southern | https://smpsntx.org/ | ✅ 4 upcoming | ✅ |  |
| SMPS San Antonio | Southern | https://sanantoniosmps.org/ | ✅ 5 upcoming | ✅ | Missing from smps.org Find a Chapter page |
| SMPS Utah | Southwest | https://smpsutah.org/ | ✅ 1 upcoming | ✅ |  |
| SMPS Virginia | Southeast | https://smpsva.org/ | ✅ 2 upcoming | ✅ |  |
| SMPS Wisconsin | Heartland | https://smpswisconsin.org/ | ✅ live, 0 upcoming | n/a (no events) |  |
| SMPS Seattle | Pacific | https://smpsseattle.org/ | ✅ 5 upcoming | ✅ |  |
| SMPS Ontario | Northeast | https://smpsontario.com/ | ✅ 2 upcoming | ✅ |  |

## Regional conferences and SMPS national events (checked December 19, 2026; regional dates match smps.org/regional-conferences)

| Event | Site | Platform | How it's included | Next dates on site |
|---|---|---|---|---|
| Heartland (HRC) | smpsheartland.org | StarChapter | Daily feed + featured card | 2028, Cleveland, OH, dates TBD |
| Missouri Valley (MVRC) | smpsmvrc.com | WordPress, no events feed | Featured card | 2028, location and dates TBD |
| Northeast (NERC) | smpsnerc.com | Wix, no feed | Featured card + main list | April 7–9, 2027, Portland, ME (full, waitlist) |
| Pacific (PRC) | smps-prc.org | StarChapter | Daily feed + featured card | March 15–17, 2027, Hyatt Regency Irvine, Orange County, CA (sold out, waitlist) |
| Southeast (SERC) | smps-serc.org | StarChapter | Daily feed + featured card | March 22–24, 2027, Ponte Vedra Beach, FL |
| Southern (SRC) | smps-src.org | StarChapter | Daily feed + featured card | February 10–12, 2027, Fort Worth, TX |
| Southwest (SWRC) | smpsswrc.com | StarChapter | Daily feed + featured card | 2028, Scottsdale, AZ, dates TBD |
| Amplify A\|E\|C | amplifyaec.org | WordPress | Featured card + main list | July 14–16, 2027, Hyatt Regency Chicago |
| The Pinnacle Experience | amplifyaec.org/pinnacle | WordPress | Featured card + main list | July 13–16, 2027, with Amplify |
| AEC.AI Summit | aecaisummit.org | WordPress | Featured card | 2027 TBA |
| CX Immersion | smps.org/cx-immersion | smps.org | Featured card | 2027 TBA |
