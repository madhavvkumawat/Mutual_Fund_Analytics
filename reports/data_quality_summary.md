# Day 1 data quality summary

Loaded 10 of 10 expected datasets.

## Datasets

### 01_fund_master (40 rows, 15 columns)
- 'launch_date': dates stored as text
- 'min_sip_amount': same value in every row

### 02_nav_history (46000 rows, 3 columns)
- 'date': dates stored as text

### 03_aum_by_fund_house (90 rows, 5 columns)
- 'date': dates stored as text

### 04_monthly_sip_inflows (48 rows, 6 columns)
- 'yoy_growth_pct': 12 missing (25.0%)

### 05_category_inflows (144 rows, 3 columns)
- no anomalies detected

### 06_industry_folio_count (21 rows, 6 columns)
- no anomalies detected

### 07_scheme_performance (40 rows, 19 columns)
- no anomalies detected

### 08_investor_transactions (32778 rows, 13 columns)
- 'transaction_date': dates stored as text

### 09_portfolio_holdings (322 rows, 8 columns)
- 'portfolio_date': same value in every row
- 'portfolio_date': dates stored as text

### 10_benchmark_indices (8050 rows, 3 columns)
- 'date': dates stored as text

## Fund master

- fund houses: 10 unique (column `fund_house`)
- categories: 2 unique (column `category`)
- sub-categories: 12 unique (column `sub_category`)
- risk grades: 5 unique (column `risk_category`)
- AMFI codes: digit lengths {6: 40}, 0 non-numeric, 0 duplicated

## AMFI code validation

- Codes in fund master: 40
- Codes in NAV history: 40
- Fund master codes missing from NAV history: 0 
- NAV history codes not in fund master: 0 
- Result: PASS
- Duplicate (code, date) rows in NAV history: 0
- Gaps over 7 days within a scheme's history: 0
