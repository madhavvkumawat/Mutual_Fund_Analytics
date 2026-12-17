"""Load every CSV in data/raw, print its shape, dtypes and head, and note anomalies."""
from pathlib import Path

import pandas as pd

RAW = Path(__file__).resolve().parent / "data" / "raw"


def anomalies(df):
    notes = []
    if n := int(df.duplicated().sum()):
        notes.append(f"{n} duplicated rows")
    for col in df.columns:
        if n := int(df[col].isna().sum()):
            notes.append(f"'{col}': {n} missing values")
        if "date" in col.lower():
            if not pd.api.types.is_datetime64_any_dtype(df[col]):
                notes.append(f"'{col}': dates loaded as text")
        if len(df) > 1 and df[col].nunique(dropna=False) == 1:
            notes.append(f"'{col}': same value in every row")
    return notes


def main():
    files = sorted(RAW.glob("*.csv"))
    print(f"Found {len(files)} CSV files in {RAW} (expected 10)")
    for path in files:
        df = pd.read_csv(path)
        print(f"\n{'=' * 70}\n{path.name}\n{'=' * 70}")
        print("shape:", df.shape)
        print("\ndtypes:")
        print(df.dtypes.to_string())
        print("\nhead():")
        print(df.head().to_string())
        print("\nanomalies:", "; ".join(anomalies(df)) or "none detected")


if __name__ == "__main__":
    main()
