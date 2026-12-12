"""Crawl ads.txt / app-ads.txt and check who is authorised to sell a property.

Why: a row in the console is only trustworthy if the publisher itself says,
in a file on its own domain, which ad systems may sell its inventory.
  * ads.txt      -> https://<site>/ads.txt          (websites)
  * app-ads.txt  -> https://<developer site>/app-ads.txt  (apps; the developer
                    site is the one listed on the app store page)
  * sellers.json -> published by each exchange/SSP; maps the account ID in
                    ads.txt to a company name and says PUBLISHER or INTERMEDIARY

Each ads.txt line looks like:
    google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0
    <ad system>, <seller account id>, <DIRECT|RESELLER>, <optional cert id>

Run (needs normal internet, standard library only):
    python src/verify_adstxt.py                      # default list from the export
    python src/verify_adstxt.py ndtv.com bhaskar.com # any domains
    python src/verify_adstxt.py --google-sellers     # also resolve Google pub IDs

Output: verification/adstxt_summary.csv and verification/raw/<domain>_<file>.txt
"""
from __future__ import annotations

import csv
import json
import sys
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "verification"
GOOGLE_SELLERS_JSON = "https://storage.googleapis.com/adx-rtb-dictionaries/sellers.json"

# Websites from the export + developer sites taken from the app store listings.
DEFAULT_TARGETS = [
    ("facebook.com", "ads.txt"), ("whatsapp.com", "ads.txt"),
    ("bhaskar.com", "ads.txt"), ("bhaskar.com", "app-ads.txt"),
    ("ndtv.com", "ads.txt"), ("ndtv.in", "ads.txt"), ("ndtv.com", "app-ads.txt"),
    ("zeenews.india.com", "app-ads.txt"), ("way2news.com", "app-ads.txt"),
    ("hotstar.com", "app-ads.txt"), ("dailyhunt.in", "ads.txt"),
    ("sarkariresult.com", "ads.txt"), ("tv9hindi.com", "ads.txt"),
    ("india.com", "app-ads.txt"), ("zeenews.india.com", "ads.txt"),
]
# Name fragments we expect in sellers.json for the publisher's own (group) accounts.
EXPECTED_OWNER = {
    "bhaskar.com": ("d b corp",), "ndtv.com": ("ndtv",), "ndtv.in": ("ndtv",),
    "hotstar.com": ("jiostar", "jio platforms", "viacom 18"),
    "way2news.com": ("way2",), "dailyhunt.in": ("verse",),
    "tv9hindi.com": ("associated broadcasting",),
    "zeenews.india.com": ("zee",), "india.com": ("zee", "indiadotcom"),
}
UA = "Mozilla/5.0 (compatible; SpendOptix-takehome-adstxt-check/1.0)"


def fetch(url: str, timeout: int = 15) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:  # DNS, TLS, timeout
        return 0, f"ERROR: {e}"


def parse_ads_txt(text: str) -> dict:
    """Parse ads.txt content into records + variables. Tolerates junk lines."""
    records, variables, bad = [], {}, 0
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if "=" in line and "," not in line:
            k, v = line.split("=", 1)
            variables.setdefault(k.strip().upper(), []).append(v.strip())
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 3 or parts[2].upper() not in ("DIRECT", "RESELLER"):
            bad += 1
            continue
        records.append({"ad_system": parts[0].lower(), "account_id": parts[1],
                        "relationship": parts[2].upper(),
                        "cert_id": parts[3] if len(parts) > 3 else ""})
    return {"records": records, "variables": variables, "invalid_lines": bad}


def looks_like_html(text: str) -> bool:
    head = text.lstrip()[:200].lower()
    return head.startswith("<!doctype") or head.startswith("<html")


def check_domain(domain: str, filename: str) -> tuple[dict, str]:
    for host in (domain, f"www.{domain}"):
        status, body = fetch(f"https://{host}/{filename}")
        if status == 200 and body and not looks_like_html(body):
            return {"host": host, "status": status}, body
    return {"host": domain, "status": status if status else "unreachable"}, ""


def load_google_sellers() -> dict:
    status, body = fetch(GOOGLE_SELLERS_JSON, timeout=60)
    if status != 200:
        print(f"Could not load Google sellers.json (status {status})")
        return {}
    data = json.loads(body)
    return {s["seller_id"]: s for s in data.get("sellers", [])}


def main(argv: list[str]) -> None:
    use_google = "--google-sellers" in argv
    domains = [a for a in argv if not a.startswith("--")]
    targets = [(d, "ads.txt") for d in domains] if domains else DEFAULT_TARGETS
    google = load_google_sellers() if use_google else {}

    (OUT_DIR / "raw").mkdir(parents=True, exist_ok=True)
    rows = []
    for domain, filename in targets:
        meta, body = check_domain(domain, filename)
        parsed = parse_ads_txt(body) if body else {"records": [], "variables": {}, "invalid_lines": 0}
        recs = parsed["records"]
        if body:
            (OUT_DIR / "raw" / f"{domain}_{filename}").write_text(body, encoding="utf-8")
        rel = Counter(r["relationship"] for r in recs)
        systems = Counter(r["ad_system"] for r in recs)
        google_direct = [r["account_id"] for r in recs
                         if r["ad_system"] == "google.com" and r["relationship"] == "DIRECT"]
        google_names, own, other, unknown = [], 0, 0, 0
        expected = EXPECTED_OWNER.get(domain, ())
        for pid in google_direct:
            s = google.get(pid) or google.get(pid.replace("pub-", ""))
            if not s:
                unknown += 1
                continue
            name = s.get("name", "?")
            google_names.append(f"{pid}={name} ({s.get('seller_type', '?')})")
            if any(e in name.lower() for e in expected):
                own += 1
            elif name == "?":
                unknown += 1   # seller name hidden (confidential) in sellers.json
            else:
                other += 1
        rows.append({
            "domain": domain, "file": filename, "host_checked": meta["host"],
            "http_status": meta["status"], "found": "yes" if recs else "no",
            "lines": len(recs), "direct": rel.get("DIRECT", 0), "reseller": rel.get("RESELLER", 0),
            "invalid_lines": parsed["invalid_lines"],
            "ownerdomain": ";".join(parsed["variables"].get("OWNERDOMAIN", [])),
            "managerdomain": ";".join(parsed["variables"].get("MANAGERDOMAIN", [])),
            "top_ad_systems": "; ".join(f"{k}({v})" for k, v in systems.most_common(8)),
            "google_direct_ids": ";".join(google_direct),
            "google_direct_count": len(google_direct),
            "google_direct_owned_by_publisher": own if google else "",
            "google_direct_owned_by_others": other if google else "",
            "google_direct_not_in_sellers_json_or_confidential": unknown if google else "",
            "google_sellers_json": " | ".join(google_names),
        })
        print(f"{domain:22s} {filename:12s} status={meta['status']!s:12s} "
              f"lines={len(recs):4d} direct={rel.get('DIRECT', 0):3d} reseller={rel.get('RESELLER', 0):4d}")

    out = OUT_DIR / "adstxt_summary.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nSaved {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
