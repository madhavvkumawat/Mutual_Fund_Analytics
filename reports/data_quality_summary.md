# Day 1 data quality summary

Loaded 10 datasets from `data/raw`.

## Anomalies by dataset

- **08_investor_transactions.csv** (32778 rows x 13 columns): 'transaction_date': dates loaded as text
- **09_portfolio_holdings.csv** (322 rows x 8 columns): 'portfolio_date': dates loaded as text; 'portfolio_date': same value in every row
- **10_benchmark_indices.csv** (8050 rows x 3 columns): 'date': dates loaded as text
- **01_fund_master.csv** (40 rows x 15 columns): 'launch_date': dates loaded as text; 'min_sip_amount': same value in every row
- **02_nav_history.csv** (46000 rows x 3 columns): 'date': dates loaded as text
- **03_aum_by_fund_house.csv** (90 rows x 5 columns): 'date': dates loaded as text
- **04_monthly_sip_inflows.csv** (48 rows x 6 columns): 'yoy_growth_pct': 12 missing values
- **05_category_inflows.csv** (144 rows x 3 columns): no anomalies detected
- **06_industry_folio_count.csv** (21 rows x 6 columns): no anomalies detected
- **07_scheme_performance.csv** (40 rows x 19 columns): no anomalies detected

## Fund master

- Fund houses: 10
- Categories: 2
- Sub-categories: 12
- Risk categories: 5
- Risk grades (scheme performance): 5
- Unique AMFI codes: 40

## AMFI code validation

- Codes in fund_master: 40; in nav_history: 40
- Missing from nav_history: none
- In nav_history but not fund_master: none
- Invalid codes: 0 in fund_master, 0 in nav_history
- **Result: PASS**
