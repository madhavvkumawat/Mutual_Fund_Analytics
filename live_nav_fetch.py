"""Fetch NAV history from mfapi.in and save one raw CSV per scheme."""
import sys
from pathlib import Path

import pandas as pd
import requests

OUT = Path(__file__).resolve().parent / "data" / "raw" / "live_nav"

SCHEMES = {
    125497: "HDFC Top 100 Direct",
    119551: "SBI Bluechip",
    120503: "ICICI Bluechip",
    118632: "Nippon Large Cap",
    119092: "Axis Bluechip",
    120841: "Kotak Bluechip",
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    failed = []
    for code, expected in SCHEMES.items():
        try:
            response = requests.get(f"https://api.mfapi.in/mf/{code}", timeout=30)
            response.raise_for_status()
            payload = response.json()
            if not payload.get("data"):
                raise ValueError("response has no NAV data")
        except (requests.RequestException, ValueError) as exc:
            print(f"{code} ({expected}): FAILED - {exc}")
            failed.append(code)
            continue
        name = payload.get("meta", {}).get("scheme_name")
        df = pd.DataFrame(payload["data"])
        df["scheme_code"] = code
        df["scheme_name"] = name
        df.to_csv(OUT / f"nav_{code}.csv", index=False)
        print(f"{code}: expected '{expected}', API returned '{name}', {len(df)} rows saved")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
