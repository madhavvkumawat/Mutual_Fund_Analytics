"""Fetch NAV history from mfapi.in and save one raw CSV per scheme.

Each response's scheme name is checked against the fund that was intended,
because several codes in the original brief belong to other funds.

Usage: python live_nav_fetch.py
"""
import sys
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

API = "https://api.mfapi.in/mf/{code}"
OUT_DIR = Path(__file__).resolve().parent / "data" / "raw" / "live_nav"

# (fund intended, AMC word, accepted names, code in brief, code for intended fund)
SCHEMES = [
    ("HDFC Top 100", "hdfc", ("top 100", "large cap"), 125497, 119018),
    ("SBI Bluechip", "sbi", ("bluechip", "blue chip", "large cap"), 119551, 119598),
    ("ICICI Bluechip", "icici", ("bluechip", "large cap"), 120503, 120586),
    ("Nippon Large Cap", "nippon", ("large cap",), 118632, 118632),
    ("Axis Bluechip", "axis", ("bluechip", "large cap"), 119092, 120465),
    ("Kotak Bluechip", "kotak", ("bluechip", "large cap"), 120841, 120152),
]


def make_session():
    session = requests.Session()
    retry = Retry(total=3, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504))
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def fetch(session, code):
    response = session.get(API.format(code=code), timeout=30)
    response.raise_for_status()
    payload = response.json()
    meta, data = payload.get("meta") or {}, payload.get("data") or []
    if not data:
        raise ValueError("response has no NAV data")
    df = pd.DataFrame(data)  # date (dd-mm-yyyy) and nav kept as received
    for key in ("scheme_code", "scheme_name", "fund_house", "scheme_category"):
        df[key] = meta.get(key)
    return df


def matches(scheme_name, amc, names):
    n = str(scheme_name).lower()
    return amc in n and any(x in n for x in names) and "direct" in n and "growth" in n


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    session, problems, done = make_session(), [], {}
    for intended, amc, names, given, correct in SCHEMES:
        for code in dict.fromkeys((given, correct)):
            try:
                df = fetch(session, code)
            except (requests.RequestException, ValueError) as exc:
                print(f"[ERROR]    {code} ({intended}): {exc}")
                if code == correct:
                    problems.append(code)
                continue
            path = OUT_DIR / f"nav_{code}.csv"
            df.to_csv(path, index=False)
            name = df["scheme_name"].iloc[0]
            ok = matches(name, amc, names)
            print(f"[{'OK' if ok else 'MISMATCH'}] {code} wanted '{intended}', got "
                  f"'{name}' ({len(df)} rows, latest {df['date'].iloc[0]}) -> {path.name}")
            done[code] = ok
        if not done.get(correct) and correct not in problems:
            problems.append(correct)
    if problems:
        print(f"\nNot confirmed for codes: {problems}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
