"""Validate an audience split before a planner sees it.

Checks:
  * each dimension sums to 100% (+/- tolerance)
  * the site exists in the inventory export (can it be joined at all?)
  * expected age bands are present (13-17 missing means the base is unclear)
  * whether the split is joint (age x gender) or only marginals
  * whether income bands say what period they cover
  * whether source / date / method fields exist

Run:  python src/check_audience_split.py
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPLIT = ROOT / "data" / "audience_split_tv9hindi.csv"
INVENTORY = ROOT / "data" / "raw_inventory.csv"
TOLERANCE = 0.5  # percentage points


def check(split_path: Path = SPLIT, inventory_path: Path = INVENTORY) -> list[str]:
    rows = list(csv.DictReader(split_path.open(encoding="utf-8")))
    inventory_names = {r["site_or_app"].strip().lower()
                       for r in csv.DictReader(inventory_path.open(encoding="utf-8"))}
    findings: list[str] = []
    site = rows[0]["site"]
    reach = float(rows[0]["reach_m"])

    totals = defaultdict(float)
    segments = defaultdict(list)
    for r in rows:
        totals[r["dimension"]] += float(r["share_pct"])
        segments[r["dimension"]].append(r["segment"])

    for dim, total in totals.items():
        if abs(total - 100) > TOLERANCE:
            findings.append(f"SUM_ERROR: {dim} adds to {total:g}%, not 100%")
        else:
            findings.append(f"OK: {dim} adds to {total:g}%")

    if site.lower() not in inventory_names:
        findings.append(f"ORPHAN: {site} is not in the inventory export, so this split "
                        "cannot be attached to any row a planner can buy")

    same_reach = [r["site_or_app"] for r in csv.DictReader(inventory_path.open(encoding="utf-8"))
                  if float(r["reach_m"]) == reach]
    if same_reach:
        findings.append(f"CHECK: reach {reach:g}M equals {', '.join(same_reach)} - confirm it is not copied")

    if "age" in segments and not any(s.startswith("13") for s in segments["age"]):
        findings.append("BASE_UNCLEAR: no 13-17 band. Either under-18s are excluded (then the "
                        "18M reach should be the 18+ figure) or they are missing")

    if not any("x" in d or "_by_" in d for d in segments):
        findings.append("MARGINALS_ONLY: gender and age are separate splits; 'women 25-34' "
                        "cannot be read off - only estimated by assuming independence")
        if {"gender", "age"} <= set(segments):
            female = next(float(r["share_pct"]) for r in rows if r["segment"] == "Female")
            a2534 = next(float(r["share_pct"]) for r in rows if r["segment"] == "25-34")
            est = reach * female / 100 * a2534 / 100
            findings.append(f"  naive estimate women 25-34 = {reach:g}M x {female:g}% x {a2534:g}% "
                            f"= {est:.2f}M (low confidence)")

    if "household_income" in segments and not any(
            w in " ".join(segments["household_income"]).lower() for w in ("month", "annual", "year")):
        findings.append("UNIT_MISSING: income bands do not say monthly or annual "
                        "(Rs 1,00,000 'Premium' only makes sense per month)")

    header = rows[0].keys()
    if not {"source", "as_of_date", "method"} & set(header):
        findings.append("NO_PROVENANCE: no source, date or method - planner cannot judge "
                        "if this is measured (panel / logged-in) or modelled")
    if "geo" not in segments and "state" not in segments:
        findings.append("NO_GEO: no state split, so a UP-targeted plan cannot be sized")
    return findings


if __name__ == "__main__":
    for line in check():
        print(line)
