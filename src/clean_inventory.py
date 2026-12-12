"""Clean the SpendOptix 'Discover Inventory' export.

What it does, in order:
  1. Reads the raw export exactly as given (nothing is trusted).
  2. Normalises names, environments, media types and languages.
  3. Runs generic data-quality rules that need no outside knowledge
     (duplicates, placeholder floors, repeated reach values, malformed fields).
  4. Joins a small reference table of facts checked against public sources
     (reference/property_reference.csv) and flags every mismatch.
  5. Writes:
       data/cleaned_inventory.csv  - one row per inventory line, reported values
                                     kept next to cleaned values + flags
       data/issues_log.csv         - one row per issue found, with severity

Run:  python src/clean_inventory.py
"""
from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw_inventory.csv"
REF = ROOT / "reference" / "property_reference.csv"
OUT = ROOT / "data" / "cleaned_inventory.csv"
ISSUES = ROOT / "data" / "issues_log.csv"

# Outside benchmarks used for sanity checks (sources in README).
PUBLISHER_TOTAL_REACH_M = {"JioStar India": 440}   # JioHotstar monthly users, all screens
INDIA_CTV_PEOPLE_M = 207                           # Ormax / WPP Media / The Trade Desk, Aug 2026
INDIA_CTV_HOUSEHOLDS_M = 65

SEVERITY = {  # 1 = most damaging to a planner's trust or a campaign
    "NOT_SELLABLE": 1,
    "HOLD_REVIEW": 2,
    "REACH_EXCEEDS_PUBLISHER_TOTAL": 2,
    "REACH_UNIT_UNDEFINED": 2,
    "WRONG_LANGUAGE": 2,
    "DUPLICATE_PROPERTY": 2,
    "REACH_CONFLICT": 2,
    "PLACEHOLDER_FLOOR": 3,
    "VIDEO_FLOOR_NOT_ABOVE_DISPLAY": 3,
    "REPEATED_REACH_VALUE": 3,
    "MISCLASSIFIED_ENVIRONMENT": 3,
    "LANGUAGE_UNRESOLVED": 3,
    "MALFORMED_VALUE": 4,
    "MISSING_IDENTIFIER": 4,
    "SELLER_NOT_CONFIRMED": 3,
    "DEVICE_SPLIT_UNKNOWN": 4,
}


def norm_key(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip().lower())


def split_multi(value: str) -> list[str]:
    parts = re.split(r"[,|/]", value)
    return [p.replace("+", "").strip() for p in parts if p.replace("+", "").strip()]


def clean_environment(platform: str, environment: str) -> tuple[str, bool]:
    """Return (environment, was_misclassified).

    The export has two overlapping columns. 'OTT' describes the content, not
    where the ad runs, so 'Mobile OTT' / 'App, OTT' collapses to App.
    """
    tokens = {t.lower() for t in split_multi(platform) + split_multi(environment)}
    if "ctv" in tokens:
        return "CTV", False
    if "app" in tokens:
        return "App", ("ott" in tokens)
    if "web" in tokens or "mweb" in tokens:
        return "Web", False
    return "UNKNOWN", True


def main() -> None:
    raw = list(csv.DictReader(RAW.open(encoding="utf-8")))
    ref = {r["name_key"]: r for r in csv.DictReader(REF.open(encoding="utf-8"))}

    issues: list[dict] = []

    def flag(row_no, code, detail):
        issues.append({"row": row_no, "issue_code": code,
                       "severity": SEVERITY[code], "detail": detail})

    # ---------- generic rules (no outside knowledge needed) ----------
    floors = Counter(r["floor_cpm_inr"] for r in raw)
    common_floor, common_count = floors.most_common(1)[0]
    placeholder_floor = common_floor if common_count / len(raw) >= 0.4 else None

    reach_counts = Counter(r["reach_m"] for r in raw)

    out_rows = []
    by_property = defaultdict(list)

    for r in raw:
        row_no = int(r["row"])
        key = norm_key(r["site_or_app"])
        info = ref.get(key)
        notes, codes_before = [], len(issues)

        env, misclassified = clean_environment(r["platform"], r["environment"])
        if misclassified:
            flag(row_no, "MISCLASSIFIED_ENVIRONMENT",
                 f"platform '{r['platform']}' / environment '{r['environment']}' -> App "
                 "(OTT is a content type, not an ad environment)")
            notes.append("environment set to App")
        if env == "Web":
            flag(row_no, "DEVICE_SPLIT_UNKNOWN",
                 "'Web/mWeb' mixes desktop and mobile web; mobile share unknown")

        reported_langs = split_multi(r["language"])
        if "+" in r["language"]:
            flag(row_no, "MALFORMED_VALUE", f"language value '{r['language']}' is malformed")

        reach = float(r["reach_m"])
        floor = float(r["floor_cpm_inr"])

        if placeholder_floor and r["floor_cpm_inr"] == placeholder_floor:
            flag(row_no, "PLACEHOLDER_FLOOR",
                 f"floor Rs {placeholder_floor} is shared by {common_count}/{len(raw)} rows "
                 "across very different inventory - looks like a default, not a real floor")
        if r["media_type"].strip().lower() == "video" and placeholder_floor and \
                floor <= float(placeholder_floor):
            flag(row_no, "VIDEO_FLOOR_NOT_ABOVE_DISPLAY",
                 f"video floor Rs {floor:g} is not above the display floor - unlikely")
        if reach_counts[r["reach_m"]] > 1:
            others = [x["row"] for x in raw if x["reach_m"] == r["reach_m"] and x["row"] != r["row"]]
            flag(row_no, "REPEATED_REACH_VALUE",
                 f"reach {reach:g}M also appears on row(s) {', '.join(others)} - possible copy/paste")

        # ---------- reference checks ----------
        if info is None:
            flag(row_no, "MISSING_IDENTIFIER", "property not in reference table")
            info = {"property_id": f"UNK{row_no}", "publisher": "Unknown",
                    "canonical_name": r["site_or_app"], "property_type": "",
                    "identifier": "", "content_category": "", "verified_languages": "",
                    "sellability": "hold_review", "evidence": "", "adstxt_finding": ""}

        verified = [l for l in info["verified_languages"].split("|") if l]
        if verified == ["UNRESOLVED"] or any(l.lower() == "multilingual" for l in reported_langs):
            flag(row_no, "LANGUAGE_UNRESOLVED",
                 f"'{r['language']}' cannot be filtered - need explicit languages")
            clean_langs = "UNRESOLVED"
        else:
            wrong = [l for l in reported_langs if l not in verified]
            missing = [l for l in verified if l not in reported_langs]
            if wrong:
                flag(row_no, "WRONG_LANGUAGE",
                     f"reported {', '.join(wrong)} but property is {'/'.join(verified)}")
                notes.append(f"language corrected from '{r['language']}'")
            elif missing:
                notes.append("added languages found on store listing")
            clean_langs = "|".join(verified)

        if info["sellability"] == "sellable_needs_check":
            flag(row_no, "SELLER_NOT_CONFIRMED", info.get("adstxt_finding", ""))
        if "needs" in info["identifier"]:
            flag(row_no, "MISSING_IDENTIFIER", "brand name only - need app store / bundle ID")

        if info["sellability"] == "not_sellable":
            flag(row_no, "NOT_SELLABLE", info["evidence"])
        elif info["sellability"] == "hold_review":
            flag(row_no, "HOLD_REVIEW", info["evidence"])

        if env == "CTV" and reach > INDIA_CTV_HOUSEHOLDS_M:
            flag(row_no, "REACH_UNIT_UNDEFINED",
                 f"{reach:g}M CTV reach is above India's ~{INDIA_CTV_HOUSEHOLDS_M}M CTV households "
                 f"(~{INDIA_CTV_PEOPLE_M}M viewers); only possible if 'reach' means people - unit not stated")

        rec = {
            "source_row": row_no,
            "property_id": info["property_id"],
            "publisher": info["publisher"],
            "property_name": info["canonical_name"],
            "property_type": info["property_type"],
            "identifier": info["identifier"],
            "environment": env,
            "media_type": r["media_type"].strip(),
            "content_category": info["content_category"],
            "languages": clean_langs,
            "reach_m_reported": reach,
            "reach_m_clean": reach,
            "floor_cpm_inr_reported": floor,
            "floor_status": "unverified_default" if placeholder_floor and r["floor_cpm_inr"] == placeholder_floor else "reported",
            "sellability": info["sellability"],
            "show_to_planner": "yes" if info["sellability"].startswith("sellable") else "no",
            "changes_made": "; ".join(notes),
            "adstxt_finding": info.get("adstxt_finding", ""),
            "evidence": info["evidence"],
        }
        out_rows.append(rec)
        by_property[info["property_id"]].append(rec)

    # ---------- cross-row rules ----------
    for pid, recs in by_property.items():
        # Same property in the same environment listed more than once = duplicate.
        # (Same property in different environments, e.g. JioHotstar app vs CTV, is
        # legitimate - those are handled by the publisher-overlap rule below.)
        if len(recs) > 1:
            names = {x["property_name"] for x in recs}
            rows = [x["source_row"] for x in recs]
            reaches = {x["reach_m_reported"] for x in recs}
            if len({x["environment"] for x in recs}) == 1:
                flag(rows[0], "DUPLICATE_PROPERTY",
                     f"rows {rows} are the same property ({'; '.join(sorted(names))}) listed twice")
                if len(reaches) > 1:
                    low = min(reaches)
                    flag(rows[0], "REACH_CONFLICT",
                         f"same app shows reach {sorted(reaches)}M - using {low:g}M (conservative)")
                    for x in recs:
                        x["reach_m_clean"] = low
                        x["changes_made"] = "; ".join(filter(None, [x["changes_made"],
                                                         f"reach set to {low:g}M (conservative)"]))

    pub_totals = defaultdict(float)
    pub_rows = defaultdict(list)
    for x in out_rows:
        pub_totals[x["publisher"]] += x["reach_m_reported"]
        pub_rows[x["publisher"]].append(x["source_row"])
    for pub, total in pub_totals.items():
        cap = PUBLISHER_TOTAL_REACH_M.get(pub)
        if cap and total > cap:
            flag(pub_rows[pub][0], "REACH_EXCEEDS_PUBLISHER_TOTAL",
                 f"rows {pub_rows[pub]} add to {total:g}M but {pub} reports ~{cap}M users in total - "
                 "rows overlap and must never be summed")
        if len(set(pub_rows[pub])) > 1:
            for x in out_rows:
                if x["publisher"] == pub:
                    x["changes_made"] = "; ".join(filter(None, [x["changes_made"],
                        f"same publisher as rows {pub_rows[pub]}: reach overlaps, do not add"]))

    # ---------- write ----------
    issue_rows = sorted(issues, key=lambda i: (i["severity"], i["row"]))
    for x in out_rows:
        codes = sorted({i["issue_code"] for i in issues if i["row"] == x["source_row"]})
        x["issue_codes"] = "|".join(codes)

    fields = list(out_rows[0].keys())
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out_rows)
    with ISSUES.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["row", "issue_code", "severity", "detail"])
        w.writeheader()
        w.writerows(issue_rows)

    print(f"{len(out_rows)} rows cleaned, {len(issues)} issues logged")
    for code, n in Counter(i["issue_code"] for i in issues).most_common():
        print(f"  {code:32s} {n}")
    print(f"Shown to planner: {sum(x['show_to_planner'] == 'yes' for x in out_rows)} of {len(out_rows)}")


if __name__ == "__main__":
    main()
