"""Fetch live NAV from mfapi.in and save one raw CSV per fund.

Funds are found by NAME, not by the scheme codes in the brief (five of those codes
belong to different funds). For each fund the script searches mfapi.in, keeps the
Direct Growth plan whose name matches, fetches its NAV history and saves it to
data/raw/live_nav/nav_<code>.csv. Several funds have been renamed (Bluechip and
Top 100 became "Large Cap"), so both names are searched.

Usage: python live_nav_fetch.py
"""
import sys
import time
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://api.mfapi.in"
OUT = Path(__file__).resolve().parent / "data" / "raw" / "live_nav"

# A plan is kept only if its name has the AMC word, one of the fund-name words,
# "direct" and "growth", and none of the excluded words.
EXCLUDE = ("idcw", "dividend", "bonus", "regular", "etf", "index", "nifty", "mid",
           "small", "flexi", "multi", "focus", "equity savings", "hybrid", "next",
           "debt", "liquid", "fof", " us ", "global", "international", "overseas",
           "emerging", "innovation")
LARGE_CAP = ("large cap", "bluechip", "blue chip")

FUNDS = [
    # label, code in the brief, AMC word, accepted fund-name words, search terms
    ("HDFC Top 100 (Direct)", 125497, "hdfc", ("top 100", "large cap"),
     ["HDFC Top 100 Direct Growth", "HDFC Large Cap Direct Growth"]),
    ("SBI Bluechip", 119551, "sbi", LARGE_CAP,
     ["SBI Bluechip Direct Growth", "SBI Large Cap Direct Growth"]),
    ("ICICI Bluechip", 120503, "icici", LARGE_CAP,
     ["ICICI Prudential Bluechip Direct Growth", "ICICI Prudential Large Cap Direct Growth"]),
    ("Nippon Large Cap", 118632, "nippon", ("large cap",),
     ["Nippon India Large Cap Direct Growth"]),
    ("Axis Bluechip", 119092, "axis", LARGE_CAP,
     ["Axis Bluechip Direct Growth", "Axis Large Cap Direct Growth"]),
    ("Kotak Bluechip", 120841, "kotak", LARGE_CAP,
     ["Kotak Bluechip Direct Growth", "Kotak Large Cap Direct Growth"]),
]


def make_session():
    session = requests.Session()
    retry = Retry(total=4, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504))
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = "MutualFundAnalytics/1.0"
    return session


def get_json(session, path, **params):
    response = session.get(f"{BASE_URL}{path}", params=params or None, timeout=30)
    response.raise_for_status()
    return response.json()


def is_match(name, amc, words):
    n = name.lower()
    return (amc in n and any(w in n for w in words) and "direct" in n and "growth" in n
            and not any(x in n for x in EXCLUDE))


def find_scheme(session, amc, words, queries):
    """Return (code, name, other_matches) for the best match, or None."""
    found = {}
    for query in queries:
        for item in get_json(session, "/mf/search", q=query) or []:
            name = str(item.get("schemeName", ""))
            if is_match(name, amc, words):
                found[int(item["schemeCode"])] = name
        time.sleep(1)
    if not found:
        return None
    # prefer names with "large cap" (the current name), then the shortest name
    ranked = sorted(found.items(),
                    key=lambda kv: ("large cap" not in kv[1].lower(), len(kv[1]), kv[0]))
    return ranked[0][0], ranked[0][1], ranked[1:]


def fetch_nav(session, code, label):
    payload = get_json(session, f"/mf/{code}")
    data = payload.get("data") or []
    if not data:
        raise ValueError("API returned no NAV records")
    meta = payload.get("meta") or {}
    df = pd.DataFrame(data)  # date (dd-mm-yyyy) and nav kept as received
    df["scheme_code"] = code
    df["scheme_name"] = meta.get("scheme_name")
    df["fund_requested"] = label
    return df


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    session, failed = make_session(), []
    print("========== MUTUAL FUND NAV FETCH (by fund name) ==========")
    for label, brief_code, amc, words, queries in FUNDS:
        print(f"\n{label}")
        try:
            match = find_scheme(session, amc, words, queries)
            if match is None:
                raise ValueError("no Direct Growth plan with this name found in mfapi.in search")
            code, name, others = match
            df = fetch_nav(session, code, label)
            df.to_csv(OUT / f"nav_{code}.csv", index=False)
            print(f"  Found: {name} (code {code})")
            print(f"  Saved {len(df)} rows, latest {df['date'].iloc[0]} -> nav_{code}.csv")
            if code != brief_code:
                print(f"  Note: the brief's code {brief_code} is a different fund; used {code}")
            for other_code, other_name in others:
                print(f"  Also matched (not used): {other_code} {other_name}")
        except (requests.RequestException, ValueError, KeyError) as exc:
            print(f"  FAILED: {exc}")
            failed.append(label)
        time.sleep(1)

    print("\n========== SUMMARY ==========")
    print(f"Saved {len(FUNDS) - len(failed)} of {len(FUNDS)} funds to {OUT}")
    if failed:
        print("Failed:", ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
