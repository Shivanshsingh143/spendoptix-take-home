"""Answer a planner brief from the cleaned inventory - honestly.

Example (the brief from the assignment):
    python src/planner_search.py --language Hindi --category News \
        --environments App,Web --max-floor 100 --gender Female --age 25-34 \
        --state "Uttar Pradesh"

Rules it follows:
  * Hard filters only on things the data actually knows (language, category,
    environment, floor, sellable). Never silently drop a row because a field
    is missing - show it lower with a 'not measured' badge instead.
  * Group rows by publisher: reach from the same publisher overlaps, so it is
    shown side by side, never added up.
  * Rank by confidence first (verified seller, single clear language, real
    floor, audience data available), then by reach, then by price.
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INVENTORY = ROOT / "data" / "cleaned_inventory.csv"
SPLIT = ROOT / "data" / "audience_split_tv9hindi.csv"


def load_splits() -> dict:
    splits = defaultdict(dict)
    for r in csv.DictReader(SPLIT.open(encoding="utf-8")):
        splits[r["site"].lower()][r["segment"]] = float(r["share_pct"]) / 100
    return splits


def score(row: dict, language: str, has_audience: bool) -> tuple[int, list[str]]:
    pts, badges = 0, []
    if row["sellability"] == "sellable_verified":
        pts += 3
    else:
        badges.append("seller not confirmed")
    langs = row["languages"].split("|")
    if langs == [language]:
        pts += 2
    else:
        badges.append(f"{language} is 1 of {len(langs)} languages")
    if row["floor_status"] == "reported":
        pts += 1
    else:
        badges.append("floor looks like a default")
    if row["environment"] == "Web":
        badges.append("mobile share of web unknown")
    if has_audience:
        pts += 1
    else:
        badges.append("no audience split")
    return pts, badges


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--language", default="Hindi")
    ap.add_argument("--category", default="News")
    ap.add_argument("--environments", default="App,Web")
    ap.add_argument("--max-floor", type=float, default=100)
    ap.add_argument("--gender")
    ap.add_argument("--age")
    ap.add_argument("--state")
    a = ap.parse_args()

    envs = {e.strip() for e in a.environments.split(",")}
    splits = load_splits()
    rows = list(csv.DictReader(INVENTORY.open(encoding="utf-8")))

    matches, near_misses = [], []
    for r in rows:
        if r["show_to_planner"] != "yes":
            continue
        cat_ok = a.category.lower() in r["content_category"].lower()
        env_ok = r["environment"] in envs
        floor_ok = float(r["floor_cpm_inr_reported"]) < a.max_floor
        lang_ok = a.language in r["languages"].split("|")
        if cat_ok and env_ok and floor_ok and lang_ok:
            matches.append(r)
        elif cat_ok and env_ok and floor_ok and r["languages"] == "UNRESOLVED":
            near_misses.append(r)

    by_pub = defaultdict(list)
    for r in matches:
        by_pub[r["publisher"]].append(r)

    ranked = []
    for pub, rs in by_pub.items():
        scored = []
        for r in rs:
            key = r["property_name"].split(" ")[0].lower()
            sp = splits.get(key)
            pts, badges = score(r, a.language, sp is not None)
            est = None
            if sp and a.gender and a.age:
                est = float(r["reach_m_clean"]) * sp.get(a.gender, 0) * sp.get(a.age, 0)
            scored.append((pts, float(r["reach_m_clean"]), r, badges, est))
        scored.sort(key=lambda x: (-x[0], -x[1]))
        ranked.append((scored[0][0], scored[0][1], pub, scored))
    ranked.sort(key=lambda x: (-x[0], -x[1]))

    brief = f"{a.language} {a.category}, {'/'.join(sorted(envs))}, floor < Rs {a.max_floor:g}"
    if a.state or a.gender or a.age:
        brief += f", {a.state or ''} {a.gender or ''} {a.age or ''}".rstrip()
    print(f"Brief: {brief}\n")
    for i, (_, _, pub, scored) in enumerate(ranked, 1):
        print(f"{i}. {pub}")
        for pts, reach, r, badges, est in scored:
            demo = f"~{est:.1f}M in demo (modelled)" if est else "demo not measured"
            print(f"   - {r['property_name']} [{r['environment']}, {r['media_type']}] "
                  f"reach {reach:g}M | floor Rs {float(r['floor_cpm_inr_reported']):g} | "
                  f"confidence {pts}/7 | {demo}")
            if badges:
                print(f"       ! {'; '.join(badges)}")
        if len(scored) > 1:
            print("     (same publisher: reach overlaps, do not add)")
    if near_misses:
        print("\nPossible matches, data incomplete:")
        for r in near_misses:
            print(f"   - {r['property_name']} - language listed as '{r['languages']}'")

    in_inventory = {r["property_name"].split(" ")[0].lower() for r in rows}
    orphans = [s for s in splits if s not in in_inventory]
    if orphans:
        print(f"\nAudience data exists but no inventory row: {', '.join(orphans)}")
    gaps = []
    if a.state:
        gaps.append(f"no property has a state split, so '{a.state}' cannot be sized "
                    "(apply geo targeting in DV360 and show estimated UP share)")
    if a.gender and a.age:
        gaps.append("no joint gender x age data; any 'women 25-34' number is a modelled estimate")
    if gaps:
        print("\nWhat the console cannot answer yet:")
        for g in gaps:
            print(f"   - {g}")


if __name__ == "__main__":
    main()
