"""Small tests for the parsing and validation logic. Run: python -m pytest -q"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from verify_adstxt import parse_ads_txt, looks_like_html  # noqa: E402
from check_audience_split import check  # noqa: E402

SAMPLE = """# sample ads.txt
OWNERDOMAIN=example-news.in
google.com, pub-1111222233334444, DIRECT, f08c47fec0942fa0
pubmatic.com, 156789, RESELLER, 5d62403b186f2ace
appnexus.com, 1234, direct
this line is junk
MANAGERDOMAIN=some-ssp.com
"""


def test_parse_counts_and_variables():
    p = parse_ads_txt(SAMPLE)
    assert len(p["records"]) == 3
    assert [r["relationship"] for r in p["records"]].count("DIRECT") == 2
    assert p["variables"]["OWNERDOMAIN"] == ["example-news.in"]
    assert p["variables"]["MANAGERDOMAIN"] == ["some-ssp.com"]
    assert p["invalid_lines"] == 1


def test_html_soft_404_is_not_ads_txt():
    assert looks_like_html("<!DOCTYPE html><html>Not found</html>")
    assert not looks_like_html(SAMPLE)


def test_audience_split_flags_income_sum():
    findings = check()
    assert any(f.startswith("SUM_ERROR: household_income adds to 101") for f in findings)
    assert any(f.startswith("ORPHAN") for f in findings)
    assert any(f.startswith("MARGINALS_ONLY") for f in findings)
