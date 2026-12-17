# Day 1 data review

All 10 files load, and all 40 fund master codes exist in NAV history.
The issues below come from `consistency_checks.py` and affect later analysis.

## Resolve before analysis
1. **Performance returns disagree with NAV history.** Correlation between
   `07_scheme_performance` returns and returns computed from NAV is about 0.1
   (1yr and 3yr, using the last NAV date, 2026-05-29). Median gap: 7.4 points (1yr),
   8.7 points (3yr). Volatility does agree.
2. **AMFI codes are not the real registry codes** in at least the cases checked
   (e.g. 125497 is labelled HDFC Top 100; mfapi.in returns SBI Small Cap).
   Do not join live NAV to these files by code.
3. **Holding prices are inconsistent:** all 30 stocks show different prices across funds
   on the same date.

## Handle during cleaning
- NAV and benchmarks include weekday market holidays such as 26 January and 15 August.
- 880 SIP transactions are below the fund master minimum of 500.
- 9,231 of 32,778 transactions are dated on weekends.
- One city name appears under more than one state.
- SIP data: new accounts 46.0 lakh in 2025-04 (other months are far lower);
  SIP AUM jumps from 9.70 to 13.0 lakh crore in 2025-01.
- Benchmarks do not cover every benchmark named in the fund master
  (e.g. Large Midcap 250, Midcap 50, Short Term Bond).
- `sebi_category_code` is shared by different sub-categories (DC02, EC04, EI01).
- Sub-categories `Index` and `Index/ETF` should probably be merged.

## Coverage
- NAV: 2022-01-03 to 2026-05-29, 1,150 weekdays per scheme.
- Transactions: 2024-01-01 to 2025-05-30, 5,000 investors.
- Category inflows: 2024-04 to 2025-03 only.
- Folio counts: irregular intervals (quarterly, then monthly in places).
- Holdings: 34 of 40 funds; none for gilt, liquid or short duration funds.
