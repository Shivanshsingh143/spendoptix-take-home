# Ad inventory data audit: making inventory data trustworthy for a media planner

**Author:** Shivansh Singh · **Date:** December 2026 · **Tools:** Python, Excel

This began as a product case study set by SpendOptix. It checks a 16-row ad inventory export against public sources, logs every issue by severity and ranks what to fix first.

The short write-up is in [`docs/SpendOptix_Take_Home_Submission.pdf`](docs/SpendOptix_Take_Home_Submission.pdf) (2 pages).
This README explains what is in the repo and how to reproduce every number.

## The answer in four lines

- Of 16 rows, **3 can't be bought at all** (facebook.com, whatsapp.com, Netflix in India) and **2 should be held for review** (Roblox, sarkariresult.com).
- **3 language labels are wrong** (bhaskar.com is Hindi, not Marathi; Zee News is Hindi, not Punjabi; ndtv.in is Hindi, not English).
- **Reach can't be trusted as given.** It has no stated unit, it is listed twice for some properties, and it overlaps across a publisher's rows. **9 of the 16 floors look like a ₹60 default.**
- **The tv9hindi.com audience split can't be used yet.** Income adds to 101%, it has no source or date, it only gives gender and age separately, and the site is missing from the export.

## Dashboard

![KPI dashboard: 69% of rows cleared, 56% with a verified seller, 56% with a placeholder floor, 40 issues logged](dashboard/dashboard.png)

The Excel file is [`dashboard/Ad_Inventory_KPI_Dashboard.xlsx`](dashboard/Ad_Inventory_KPI_Dashboard.xlsx). Its figures are formulas on the cleaned inventory and the issues log.

## Repo layout

| Path | What it is |
|---|---|
| `data/raw_inventory.csv` | The export exactly as given (untouched) |
| `data/audience_split_tv9hindi.csv` | The tv9hindi.com audience split as given |
| `data/cleaned_inventory.csv` | **Cleaned file**: one row per property × environment × format, reported values kept next to cleaned values, plus flags and evidence |
| `data/issues_log.csv` | Every issue found, one per line, with severity (1 = worst) |
| `reference/property_reference.csv` | Facts checked against public sources (store listings, ads.txt, news). Every correction in the cleaned file traces back to a line here. |
| `verification/adstxt_summary.csv` | Crawler output: ads.txt / app-ads.txt line counts, DIRECT vs RESELLER, and who owns the Google seller accounts per Google's sellers.json |
| `verification/raw/` | The ads.txt files as downloaded (12 Dec 2026) |
| `src/clean_inventory.py` | Cleans and dedupes the export and writes the issues log |
| `src/check_audience_split.py` | Validates an audience split (sums, base, units, joint vs marginal, provenance) |
| `src/verify_adstxt.py` | **Crawler**: fetches ads.txt/app-ads.txt and resolves Google seller IDs through sellers.json |
| `src/planner_search.py` | **Search**: answers a planner brief, ranked by confidence, grouped by publisher, with gaps shown |
| `dashboard/` | Excel KPI dashboard and a preview image |
| `tests/` | Small tests for the parsers and validators |

## How to run

Python 3.9+, standard library only (pytest is optional, for the tests).

```bash
python src/clean_inventory.py          # -> data/cleaned_inventory.csv, data/issues_log.csv
python src/check_audience_split.py     # prints audience-split findings
python src/verify_adstxt.py --google-sellers   # live crawl -> verification/
python src/planner_search.py --language Hindi --category News \
    --environments App,Web --max-floor 100 --gender Female --age 25-34 \
    --state "Uttar Pradesh"
python -m pytest -q
```

## Assumptions made in the cleaned file

1. **Nothing is deleted.** Rows that can't be bought stay in the file with `show_to_planner = no`, so the audit trail stays intact.
2. **One row per property × environment × format.** JioHotstar app and JioHotstar CTV are both legitimate rows. Way2News rows 12 and 13 are the same app (display and video formats), so they share one property ID.
3. **Reach from the same publisher is never added up.** Where one app showed two reach values (Way2News: 13.5M vs 10M), the lower one is used and flagged.
4. **Floors are not invented.** ₹60 appears on 9 of 16 very different rows, so it is marked `unverified_default` rather than replaced.
5. **Language comes from the publisher's own store listing or site**, not from the export.
6. **"Web/mWeb" is kept as Web** and flagged, because the share of mobile versus desktop is unknown.
7. **"OTT" describes content, not where the ad runs.** "Mobile OTT" / "App, OTT" becomes App.

## Sources

- facebook.com/ads.txt, whatsapp.com/ads.txt, bhaskar.com/ads.txt and app-ads.txt, ndtv.com and ndtv.in ads.txt, way2news.com/app-ads.txt, hotstar.com/app-ads.txt, dailyhunt.in, sarkariresult.com and tv9hindi.com ads.txt, all crawled 12 Dec 2026. Raw copies are in `verification/raw/`.
- Google sellers.json: https://storage.googleapis.com/adx-rtb-dictionaries/sellers.json
- App Store listings: [JioHotstar](https://apps.apple.com/in/app/jiohotstar/id934459219), [Hindi News by Dainik Bhaskar](https://apps.apple.com/app/id782321678), [Zee News Live](https://apps.apple.com/app/id1055277215), [Way2News](https://apps.apple.com/app/id1021537384)
- JioHotstar ~440M monthly users: [exchange4media, 30 Oct 2026](https://www.exchange4media.com/media-tv-news/jiostar-reports-10-revenue-growth-in-q2-jiohotstar-reaches-440-million-monthly-users-159688.html)
- India CTV: 207M viewers, 62–65M households (Ormax for WPP Media and The Trade Desk): [exchange4media, Aug 2026](https://www.exchange4media.com/digital-news/indias-ctv-audience-hits-207-million-as-rural-viewing-doubles-reshaping-tv-advertising-157474.html)
- Netflix ads not live in India: [exchange4media, 10 Sep 2026](https://www.exchange4media.com/digital-news/netflix-has-plans-to-roll-out-ads-in-india-but-with-the-right-model-monika-shergill-158107.html), [Inc42](https://inc42.com/buzz/netflix-to-launch-ad-supported-plan-in-12-markets-india-not-on-the-list)
- WhatsApp ads only in the Updates tab: [Engadget, Jun 2025](https://www.engadget.com/apps/whatsapp-has-ads-now-but-only-in-the-updates-tab-144829657.html)
- Roblox sells programmatically through Google Ad Manager: [AdExchanger, Apr 2025](https://www.adexchanger.com/gaming/roblox-courts-programmatic-demand-from-google-with-rewarded-video-and-in-game-ads/)

## Where AI was used

I used Claude, an AI assistant, to research public sources, write the scripts, draft the docs and build the Excel dashboard. Every number in the doc comes either from running the scripts in this repo (crawl on 12 Dec 2026) or from a source listed above.
