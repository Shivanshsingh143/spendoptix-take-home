# Ad inventory explorer

Take-home assignment 2 for SpendOptix. Candidate: Shivansh Singh.

A planner sets filters, sees matching Indian OTT, connected TV, app and web properties, and can open any of them to see how each value was worked out.

## Run it

```bash
python3 -m http.server 8000 --directory inventory-explorer
```

Run this from the repo root, then open http://localhost:8000. No install, no login, no internet needed (only the fonts load from the web). Opening `inventory-explorer/index.html` directly also works.

## Try the test brief

Click **Try the test brief**. It fills in: Women, 25–34, Top 8 metros, Hindi or English, Video, premium video only, CPM up to ₹250. You can set the same filters by hand.

**Result: 9 of 24 properties, average CPM ₹185.** The top four by fit:

| Property | CPM | Why it belongs |
|---|---|---|
| JioHotstar | ₹155 | Far more matching people than anything else (about 5.4M est.) |
| ZEE5 | ₹180 | Second-largest matching reach, led by serials and films |
| Aaj Tak live TV app | ₹110 | Cheapest premium video that qualifies, but male-leaning |
| Jio Set-Top Box | ₹165 | Big-screen viewing in higher-income homes |

Samsung TV Plus just misses on price (₹330). Sun NXT misses on language. Viki is held back as non-Indian. The page lists these under **Just missed**.

## What was wrong in the file

30 rows became 26 properties: 24 shown, 2 held back.

- **Merged:** JioHotstar (2 rows), ZEE5 (2), JioTV+ (2), Aaj Tak app and aajtak.in (2). Each keeps its separate buying options and prices.
- **Price flagged:** Samsung TV Plus ₹330, Plex ₹265, Sun NXT ₹245 (1.5× the median for their type or more).
- **Non-Indian, held back:** Rakuten Viki and Plex. One switch brings them back.
- **Doubtful user counts:** JioTV+, MovieArk, NewsBytes and several small apps.
- **Verified:** Moneycontrol's 44.86M matches Comscore for March 2026.

The **Data checks** tab has the full list.

## How the estimates work

- Only name, type, CPM and monthly users come from the file. Everything else is estimated and says so.
- Gender starts from a baseline (Ormax for OTT and CTV, FICCI-EY for short drama, our assumption for web) plus named adjustments. Each property shows its own steps.
- Age, income, metro share and affinities rest on our own planning assumptions. They are marked **Low confidence**.
- Reach in filters = monthly users × place × language × gender × age × income × affinity. This assumes they are independent, so use it to compare properties, not to forecast delivery.
- Floor CPM is a rule (70% OTT, 75% CTV, 60% web, adjusted for size), never above the CPM.

The **Method** tab explains every rule and lists the sources.

## Assumptions about the brief

- "Premium video" means professional long-form or live TV. Short vertical dramas, websites and TV browsers do not count.
- "Under ₹250 CPM" uses the listed CPM. Floor CPM has its own filter.
- By default, a property matches an audience filter if its share is at least 80% of the average. You can change this next to Apply.

## Files

| Path | What it is |
|---|---|
| `index.html` | The finished page, with data built in |
| `data/input.csv` | The 30 rows as given |
| `data/inventory_clean.csv` | Cleaned data, one row per buying option |
| `data/inventory.json` | The same data with methods and sources |
| `src/build_data.py` | All rules and judgements. Rebuilds everything above |
| `src/template.html` | The page before data is added |
| `tests/` | `test_data.py` checks the data rules, `test_ui.py` clicks through the page |

Rebuild with `python3 inventory-explorer/src/build_data.py`.

## Where AI was used

Claude, an AI assistant, read the brief, researched the public sources, wrote the code and text, and ran the tests. The audience splits are modelled estimates, not measured data.
