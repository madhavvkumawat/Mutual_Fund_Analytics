# Mutual Fund Analytics

## Setup
    python -m venv .venv
    source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt

## Day 1
1. Copy the 10 provided CSVs into `data/raw/`. The fund master and NAV history
   file names must contain "fund master" / "nav history" (any case or separator).
2. `python live_nav_fetch.py` saves raw CSVs to `data/raw/live_nav/`.
3. `python data_ingestion.py` prints the profile and writes
   `reports/data_quality_summary.md`.

## Scheme codes
Five codes in the brief return a different fund. The script fetches both.

| Intended fund | Code in brief | That code is actually | Code for intended fund |
|---|---|---|---|
| HDFC Top 100 (now HDFC Large Cap) | 125497 | SBI Small Cap | 119018 |
| SBI Bluechip (now SBI Large Cap) | 119551 | Aditya Birla SL Banking & PSU Debt | 119598 |
| ICICI Bluechip (now ICICI Pru Large Cap) | 120503 | Axis ELSS Tax Saver | 120586 |
| Nippon Large Cap | 118632 | correct | 118632 |
| Axis Bluechip (now Axis Large Cap) | 119092 | HDFC Money Market | 120465 |
| Kotak Bluechip (now Kotak Large Cap) | 120841 | quant Mid Cap | 120152 |

## Push to GitHub
Create an empty repository on GitHub, then:

    git remote add origin https://github.com/<you>/mutual-fund-analytics.git
    git push -u origin main
