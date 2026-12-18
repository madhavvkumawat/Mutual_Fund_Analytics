
"""Fetch and validate NAV history from mfapi.in."""

import sys
import time
from pathlib import Path

import pandas as pd
import requests

BASE_URL = "https://api.mfapi.in"
OUT = Path(__file__).resolve().parent / "data" / "raw" / "live_nav"

# These are the six schemes we want to fetch.
# A scheme is saved only when its returned name matches the expected name.
SCHEMES = {
    125497: "HDFC Top 100",
    119551: "SBI Bluechip",
    120503: "ICICI Bluechip",
    118632: "Nippon India Large Cap",
    119092: "Axis Bluechip",
    120841: "Kotak Bluechip",
}

# Search terms used to find possible correct scheme codes.
SEARCH_TERMS = {
    "HDFC Top 100": "HDFC Top 100",
    "SBI Bluechip": "SBI Bluechip",
    "ICICI Bluechip": "ICICI Prudential Bluechip",
    "Axis Bluechip": "Axis Bluechip",
    "Kotak Bluechip": "Kotak Bluechip",
}


def api_get(session, url, params=None, retries=4):
    """Make an API request with retry handling for rate limits."""

    for attempt in range(retries):
        try:
            response = session.get(
                url,
                params=params,
                timeout=30
            )

            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After")

                try:
                    wait_time = int(retry_after) if retry_after else 15 * (attempt + 1)
                except ValueError:
                    wait_time = 15 * (attempt + 1)

                if attempt == retries - 1:
                    raise requests.HTTPError(
                        "Rate limit persisted after retries"
                    )

                print(f"  Rate limited. Waiting {wait_time} seconds...")
                time.sleep(wait_time)
                continue

            response.raise_for_status()
            return response.json()

        except requests.RequestException:
            if attempt == retries - 1:
                raise

            wait_time = 5 * (attempt + 1)
            print(f"  Request failed. Retrying in {wait_time} seconds...")
            time.sleep(wait_time)

    raise requests.RequestException("API request failed")


def search_scheme_codes(session, expected_name):
    """Search MFAPI and display possible matching scheme codes."""

    query = SEARCH_TERMS.get(expected_name, expected_name)

    try:
        results = api_get(
            session,
            f"{BASE_URL}/mf/search",
            params={"q": query}
        )

        print(f"\n  Possible matches for '{expected_name}':")

        if not results:
            print("  No search results returned.")
            return

        # Display the most relevant matches first.
        keywords = expected_name.lower().replace("bluechip", "blue chip")

        for item in results[:15]:
            name = item.get("schemeName", "")
            code = item.get("schemeCode")

            print(f"    Code: {code} | Name: {name}")

    except (requests.RequestException, ValueError, TypeError) as exc:
        print(f"  Could not search for scheme: {exc}")


def fetch_nav_history(session, code, expected_name):
    """Fetch NAV history and save only after validating scheme identity."""

    print(f"\nChecking {code}: {expected_name}")

    try:
        payload = api_get(
            session,
            f"{BASE_URL}/mf/{code}"
        )

        meta = payload.get("meta", {})
        data = payload.get("data", [])

        if not data:
            raise ValueError("API returned no NAV records")

        actual_name = meta.get("scheme_name", "")
        actual_code = meta.get("scheme_code")

        # Validate the returned scheme code.
        if actual_code is not None and str(actual_code) != str(code):
            raise ValueError(
                f"Code mismatch: requested {code}, "
                f"API returned {actual_code}"
            )

        # Validate the returned scheme name.
        if expected_name.lower() not in actual_name.lower():
            print(f"  MISMATCH: API returned '{actual_name}'")
            search_scheme_codes(session, expected_name)
            return False

        # Convert NAV data to a DataFrame.
        df = pd.DataFrame(data)

        df["scheme_code"] = code
        df["scheme_name"] = actual_name

        # Convert NAV values to numeric.
        df["nav"] = pd.to_numeric(df["nav"], errors="coerce")

        # Remove invalid NAV records.
        df = df.dropna(subset=["date", "nav"])

        if df.empty:
            raise ValueError("No valid NAV records after cleaning")

        # Save one CSV per scheme.
        OUT.mkdir(parents=True, exist_ok=True)

        output_file = OUT / f"nav_{code}.csv"
        df.to_csv(output_file, index=False)

        print(f"  SUCCESS: {len(df)} NAV records saved")
        print(f"  Scheme: {actual_name}")
        print(f"  File: {output_file}")

        return True

    except (requests.RequestException, ValueError, KeyError) as exc:
        print(f"  FAILED: {exc}")
        return False


def main():
    """Fetch and validate all configured schemes."""

    OUT.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    session.headers.update({
        "User-Agent": "MutualFundAnalytics/1.0"
    })

    successful = []
    failed = []

    print("========== MUTUAL FUND NAV FETCH ==========")

    for code, expected_name in SCHEMES.items():

        success = fetch_nav_history(
            session,
            code,
            expected_name
        )

        if success:
            successful.append(code)
        else:
            failed.append(code)

        # Avoid sending requests too quickly.
        time.sleep(3)

    print("\n========== FINAL SUMMARY ==========")
    print(f"Total schemes checked: {len(SCHEMES)}")
    print(f"Successful schemes: {len(successful)}")
    print(f"Failed/mismatched schemes: {len(failed)}")

    if successful:
        print("\nSuccessful scheme codes:", successful)

    if failed:
        print("\nFailed scheme codes:", failed)
        print("Check the possible matches and update SCHEMES.")
        return 1

    print("\nAll six schemes validated and saved.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
