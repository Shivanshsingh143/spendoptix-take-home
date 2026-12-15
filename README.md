# India inventory explorer

**Candidate:** Shivansh Singh
**Assignment:** SpendOptix Product Owner take-home (assignment 2)

A tool that helps a media planner find the right OTT, CTV, app and web properties in India. It also shows which numbers are facts and which are estimates.

## Try it

1. Download this branch and open `index.html` in a browser. Nothing needs to be installed.
2. Click **Set filters from brief**. This loads the test brief from the assignment.
3. Click any property name to see how each number was worked out.

You can also run it with one command, then open http://localhost:8000

    python3 -m http.server 8000

## The problem, in simple words

A planner gets a short brief, like "women 25–34 in metros, under ₹250 CPM". The data is thin and messy. If a number is wrong, the client's money goes to the wrong place. So this project puts trust in the data first.

## What I found in the CSV

The 30 rows are really 26 properties.

| Problem | Where | What I did |
|---|---|---|
| Listed twice | JioHotstar, ZEE5, JioTV+ | Merged, and kept both prices |
| Different name | Aaj Tak app and aajtak.in | Merged |
| High price | Sun NXT, Plex, Samsung TV Plus | Kept the price and flagged it |
| Default-looking price | 8 of 10 websites are exactly ₹70 | Kept the price and flagged it |
| Global apps | Viki, Plex, DramaBox and 5 others | Kept, because the users are in India, and flagged |
| Overlap | Jio Set-Top Box and JioTV+ | Counted once in combined reach |
| Young users | LearnCBSE | Flagged, as many users are likely under 18 |

## How I estimated the missing numbers

1. Start with a base number for OTT, CTV or web.
2. Adjust it for what the property is. For example, news readers are older.
3. If a published number was found, use that instead.

Example, women on Xiaomi TV+: start at 44% for CTV, add 2 points for live family TV, then set aside 10% as unknown. The result is 41%.

Every number in the tool shows **Known** or **Estimated**, the method, and High, Medium or Low confidence.

## Assumptions

- All users in the CSV are in India.
- For merged rows, total users is the larger row, not the sum.
- "Premium video" means full-length professional video on OTT and CTV.
- "Under ₹250 CPM" means the listed price, not only the estimated floor.
- City, gender, age and income are treated as separate from each other.

## What is not perfect

- Most audience numbers are estimates based on rules, not measured data.
- Income is the weakest part. No public income data was found for single properties.
- Some languages and platforms come from general knowledge and were not checked on a live store page. The tool says which ones.

With real audience data, I would replace the income and age estimates first.

## Files

| File | What it does |
|---|---|
| `index.html` | The finished tool |
| `data/raw.csv` | The 30 rows as given |
| `data/properties_clean.csv` | The 26 cleaned properties |
| `build_data.py` | All cleaning and estimate rules |
| `template.html`, `build_site.py` | The screen design, and the script that joins it with the data |
| `tests/check_data.py` | Checks the data. Run `python3 tests/check_data.py` |

To change a rule, edit `build_data.py`, then run `python3 build_data.py` and `python3 build_site.py`.

## How AI was used

I used Claude for research, the data rules, the code and testing.
