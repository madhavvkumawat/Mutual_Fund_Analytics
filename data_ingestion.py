
"""Day 1: Mutual Fund Analytics - Data Ingestion and Validation"""

import re
from pathlib import Path
import pandas as pd

# --------------------------------------------------
# PATH CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
RAW = BASE_DIR / "data" / "raw"
REPORTS = BASE_DIR / "reports"


# --------------------------------------------------
# 1. ANOMALY DETECTION
# --------------------------------------------------

def anomalies(df):

    notes = []

    # Duplicate rows
    duplicate_count = int(df.duplicated().sum())

    if duplicate_count:
        notes.append(f"{duplicate_count} duplicated rows")

    # Missing values
    for col in df.columns:

        missing_count = int(df[col].isna().sum())

        if missing_count:
            notes.append(
                f"'{col}': {missing_count} missing values"
            )

        # Date columns loaded as text
        if "date" in col.lower():

            if not pd.api.types.is_datetime64_any_dtype(df[col]):
                notes.append(
                    f"'{col}': dates loaded as text"
                )

        # Constant columns
        if len(df) > 1 and df[col].nunique(dropna=False) == 1:

            notes.append(
                f"'{col}': same value in every row"
            )

    return notes


# --------------------------------------------------
# 2. LOAD AND INSPECT ALL 10 DATASETS
# --------------------------------------------------

def load_datasets():

    files = sorted(RAW.glob("*.csv"))

    print("\n========== DATA INGESTION ==========")

    print(f"\nData folder: {RAW}")
    print(f"CSV files found: {len(files)}")

    if len(files) != 10:
        print("WARNING: Expected 10 original CSV files.")

    datasets = {}

    for path in files:

        try:

            df = pd.read_csv(path)

            datasets[path.name] = df

            print("\n" + "=" * 70)
            print(path.name)
            print("=" * 70)

            print("\nShape:")
            print(df.shape)

            print("\nData Types:")
            print(df.dtypes.to_string())

            print("\nFirst 5 Rows:")
            print(df.head().to_string())

            print("\nAnomalies:")

            detected = anomalies(df)

            if detected:
                for note in detected:
                    print("-", note)
            else:
                print("No anomalies detected.")

        except Exception as e:

            print(f"Error loading {path.name}: {e}")

    return datasets


# --------------------------------------------------
# 3. FIND DATASETS BY THEIR FILE NAME
# --------------------------------------------------

def get_dataset(datasets, keyword):

    matches = [
        df for name, df in datasets.items()
        if keyword.lower() in name.lower()
    ]

    if not matches:
        raise FileNotFoundError(
            f"Dataset containing '{keyword}' not found in {RAW}"
        )

    if len(matches) > 1:
        raise ValueError(
            f"Multiple datasets found for '{keyword}'"
        )

    return matches[0]


# --------------------------------------------------
# 4. FUND MASTER EXPLORATION
# --------------------------------------------------

def explore_fund_master(fund_master, performance):

    print("\n" + "=" * 70)
    print("FUND MASTER EXPLORATION")
    print("=" * 70)

    print("\nUnique Fund Houses:")
    print(fund_master["fund_house"].dropna().unique())

    print("\nUnique Categories:")
    print(fund_master["category"].dropna().unique())

    print("\nUnique Sub-Categories:")
    print(fund_master["sub_category"].dropna().unique())

    print("\nUnique Risk Categories:")
    print(fund_master["risk_category"].dropna().unique())

    print("\nUnique Risk Grades:")
    print(performance["risk_grade"].dropna().unique())

    print("\nTotal Unique Schemes:")
    print(fund_master["amfi_code"].nunique())


# --------------------------------------------------
# 5. AMFI SCHEME CODE VALIDATION
# --------------------------------------------------

def validate_amfi_codes(fund_master, nav_history):

    print("\n" + "=" * 70)
    print("AMFI CODE VALIDATION")
    print("=" * 70)

    # Convert codes to numeric, preserving invalid values for reporting
    fund_codes_numeric = pd.to_numeric(
        fund_master["amfi_code"], errors="coerce"
    )

    nav_codes_numeric = pd.to_numeric(
        nav_history["amfi_code"], errors="coerce"
    )

    invalid_fund = int(fund_codes_numeric.isna().sum())
    invalid_nav = int(nav_codes_numeric.isna().sum())

    fund_codes = set(
        fund_codes_numeric.dropna().astype(int)
    )

    nav_codes = set(
        nav_codes_numeric.dropna().astype(int)
    )

    missing_codes = fund_codes - nav_codes
    extra_codes = nav_codes - fund_codes

    print("\nFund Master Unique Codes:", len(fund_codes))
    print("NAV History Unique Codes:", len(nav_codes))

    print("\nCodes missing from NAV History:")
    print(missing_codes)

    print("\nExtra Codes in NAV History:")
    print(extra_codes)

    print("\nInvalid or missing Fund Master codes:", invalid_fund)
    print("Invalid or missing NAV History codes:", invalid_nav)

    passed = (
        not missing_codes
        and not extra_codes
        and invalid_fund == 0
        and invalid_nav == 0
    )

    if passed:

        print("\nSUCCESS: AMFI code validation passed!")

    else:

        print("\nWARNING: Data quality issues found in AMFI codes.")

    return {
        "fund_codes": len(fund_codes),
        "nav_codes": len(nav_codes),
        "missing": sorted(missing_codes),
        "extra": sorted(extra_codes),
        "invalid_fund": invalid_fund,
        "invalid_nav": invalid_nav,
        "passed": passed,
    }


# --------------------------------------------------
# 6. DATA QUALITY SUMMARY
# --------------------------------------------------

def data_quality_summary(datasets):

    print("\n" + "=" * 70)
    print("DATA QUALITY SUMMARY")
    print("=" * 70)

    total_rows = 0
    total_columns = 0

    for name, df in datasets.items():

        total_rows += len(df)
        total_columns += len(df.columns)

        print(f"\nDataset: {name}")
        print("Rows:", len(df))
        print("Columns:", len(df.columns))
        print("Missing values:", int(df.isna().sum().sum()))
        print("Duplicate rows:", int(df.duplicated().sum()))

    print("\n" + "-" * 50)
    print("TOTAL DATASETS:", len(datasets))
    print("TOTAL ROWS:", total_rows)
    print("TOTAL COLUMNS:", total_columns)


# --------------------------------------------------
# 7. WRITE THE SUMMARY TO reports/data_quality_summary.md
# --------------------------------------------------

def write_report(datasets, fund_master, performance, validation):

    lines = [
        "# Day 1 data quality summary",
        "",
        f"Loaded {len(datasets)} datasets from `data/raw`.",
        "",
        "## Anomalies by dataset",
        "",
    ]

    for name, df in datasets.items():
        notes = anomalies(df)
        short = re.sub(r"^\d{10,}-([0-9a-f]{8}-)?", "", name)
        lines.append(
            f"- **{short}** ({df.shape[0]} rows x {df.shape[1]} columns): "
            + ("; ".join(notes) if notes else "no anomalies detected")
        )

    lines += [
        "",
        "## Fund master",
        "",
        f"- Fund houses: {fund_master['fund_house'].nunique()}",
        f"- Categories: {fund_master['category'].nunique()}",
        f"- Sub-categories: {fund_master['sub_category'].nunique()}",
        f"- Risk categories: {fund_master['risk_category'].nunique()}",
        f"- Risk grades (scheme performance): {performance['risk_grade'].nunique()}",
        f"- Unique AMFI codes: {fund_master['amfi_code'].nunique()}",
        "",
        "## AMFI code validation",
        "",
        f"- Codes in fund_master: {validation['fund_codes']}; "
        f"in nav_history: {validation['nav_codes']}",
        f"- Missing from nav_history: {validation['missing'] or 'none'}",
        f"- In nav_history but not fund_master: {validation['extra'] or 'none'}",
        f"- Invalid codes: {validation['invalid_fund']} in fund_master, "
        f"{validation['invalid_nav']} in nav_history",
        f"- **Result: {'PASS' if validation['passed'] else 'FAIL'}**",
        "",
    ]

    REPORTS.mkdir(exist_ok=True)
    out = REPORTS / "data_quality_summary.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nSummary saved to {out}")


# --------------------------------------------------
# 8. MAIN EXECUTION
# --------------------------------------------------

def main():

    # Load and inspect all original CSV files
    datasets = load_datasets()

    # Retrieve the required datasets
    fund_master = get_dataset(datasets, "01_fund_master")
    nav_history = get_dataset(datasets, "02_nav_history")
    performance = get_dataset(datasets, "07_scheme_performance")

    # Explore fund master
    explore_fund_master(
        fund_master,
        performance
    )

    # Validate AMFI scheme codes
    validation = validate_amfi_codes(
        fund_master,
        nav_history
    )

    # Print overall quality summary
    data_quality_summary(datasets)

    # Save the summary so it can be shared
    write_report(datasets, fund_master, performance, validation)

    print("\n========== DATA INGESTION COMPLETED ==========")


if __name__ == "__main__":
    main()
