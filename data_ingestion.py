"""Day 1 ingestion: load every CSV in data/raw, profile it, explore the fund
master, validate AMFI codes against NAV history and write a quality summary.

Usage: python data_ingestion.py [--raw data/raw] [--reports reports]
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd

EXPECTED_DATASETS = 10


def norm(name):
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def find_column(df, *candidates):
    """Return the first column whose normalised name matches a candidate."""
    lookup = {norm(c): c for c in df.columns}
    for cand in candidates:
        if cand in lookup:
            return lookup[cand]
    return None


def find_code_column(df):
    return find_column(df, "amficode", "amfischemecode", "schemecode", "code")


def clean_codes(series):
    """AMFI codes as digit strings, so 119551, '119551 ' and 119551.0 match."""
    s = series.dropna().astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
    return s[s != ""]


def parse_dates(series):
    """Parse ISO or day-first (Indian style) dates; unparseable values become NaT."""
    s = series.astype("string").str.strip()
    iso = s.str.match(r"^\d{4}-\d{2}-\d{2}").fillna(False).astype(bool)
    out = pd.to_datetime(s.where(iso), errors="coerce", format="ISO8601")
    rest = pd.to_datetime(s.where(~iso), errors="coerce", format="mixed", dayfirst=True)
    return out.fillna(rest)


def anomalies(df):
    notes = []
    if df.empty:
        return ["file has no data rows"]
    if n := int(df.duplicated().sum()):
        notes.append(f"{n} fully duplicated rows")
    for col in df.columns:
        s = df[col]
        if n := int(s.isna().sum()):
            notes.append(f"'{col}': {n} missing ({n / len(df):.1%})")
        if len(df) > 1 and s.nunique(dropna=False) == 1:
            notes.append(f"'{col}': same value in every row")
        if str(col).startswith("Unnamed"):
            notes.append(f"'{col}': unnamed column, possibly a saved index")
        is_text = pd.api.types.is_string_dtype(s) or s.dtype == object
        values = s.dropna().astype(str)
        if is_text and not values.empty:
            if n := int((values != values.str.strip()).sum()):
                notes.append(f"'{col}': {n} values with leading/trailing spaces")
            numeric = pd.to_numeric(values.str.replace(",", ""), errors="coerce")
            share = numeric.notna().mean()
            if share > 0.9:
                notes.append(f"'{col}': numbers stored as text ({1 - share:.1%} not numeric)")
        if "date" in norm(col) and not values.empty:
            dates = parse_dates(values)
            if n := int(dates.isna().sum()):
                notes.append(f"'{col}': {n} unparseable dates")
            if n := int((dates > pd.Timestamp.today()).sum()):
                notes.append(f"'{col}': {n} dates in the future")
            if is_text:
                notes.append(f"'{col}': dates stored as text")
        if norm(col) in ("nav", "netassetvalue"):
            if n := int((pd.to_numeric(s, errors="coerce") <= 0).sum()):
                notes.append(f"'{col}': {n} zero or negative NAV values")
    return notes


def load_all(raw_dir):
    frames, failed = {}, {}
    for path in sorted(raw_dir.glob("*.csv")):
        try:
            try:
                frames[path.stem] = pd.read_csv(path, low_memory=False)
            except UnicodeDecodeError:
                frames[path.stem] = pd.read_csv(path, low_memory=False, encoding="latin-1")
        except Exception as exc:  # keep going so every bad file is reported
            failed[path.name] = str(exc)
    return frames, failed


def pick(frames, *keywords):
    for name, df in frames.items():
        if all(k in norm(name) for k in keywords):
            return name, df
    return None, None


def explore_fund_master(master):
    fields = {
        "fund houses": ("fundhouse", "amcname", "amc"),
        "categories": ("category", "schemecategory"),
        "sub-categories": ("subcategory", "schemesubcategory"),
        "risk grades": ("riskgrade", "riskcategory", "riskometer", "risklevel", "risk"),
    }
    lines = []
    for label, candidates in fields.items():
        col = find_column(master, *candidates)
        if col is None:
            lines.append(f"- {label}: no matching column found")
            continue
        values = sorted(master[col].dropna().astype(str).str.strip().unique())
        print(f"\nUnique {label} ({len(values)}), column '{col}':")
        for v in values:
            print("  ", v)
        lines.append(f"- {label}: {len(values)} unique (column `{col}`)")

    col = find_code_column(master)
    if col:
        codes = clean_codes(master[col])
        lengths = codes.str.len().value_counts().sort_index().to_dict()
        bad = int((~codes.str.fullmatch(r"\d+")).sum())
        dup = int(codes.duplicated().sum())
        print("\nAMFI scheme code: a numeric ID given to each scheme plan/option, so Direct,"
              "\nRegular, Growth and IDCW variants of one fund have different codes.")
        print(f"Range {codes.min()} to {codes.max()}, digit lengths {lengths}")
        lines.append(f"- AMFI codes: digit lengths {lengths}, {bad} non-numeric, {dup} duplicated")
    return lines


def validate_codes(master, history):
    m_col, h_col = find_code_column(master), find_code_column(history)
    if not m_col or not h_col:
        return ["- FAILED: no AMFI code column found in fund master or NAV history"], None
    master_codes = set(clean_codes(master[m_col]))
    hist_codes = set(clean_codes(history[h_col]))
    missing = sorted(master_codes - hist_codes)
    extra = sorted(hist_codes - master_codes)
    lines = [
        f"- Codes in fund master: {len(master_codes)}",
        f"- Codes in NAV history: {len(hist_codes)}",
        f"- Fund master codes missing from NAV history: {len(missing)} {missing or ''}",
        f"- NAV history codes not in fund master: {len(extra)} {extra or ''}",
        f"- Result: {'PASS' if master_codes and not missing else 'FAIL'}",
    ]
    d_col = find_column(history, "date", "navdate")
    if d_col:
        keys = pd.DataFrame({"code": history[h_col], "date": parse_dates(history[d_col])})
        lines.append(f"- Duplicate (code, date) rows in NAV history: {int(keys.duplicated().sum())}")
        ordered = keys.dropna().drop_duplicates().sort_values(["code", "date"])
        gaps = ordered.groupby("code")["date"].diff().dt.days
        lines.append(f"- Gaps over 7 days within a scheme's history: {int((gaps > 7).sum())}")
    return lines, missing


def main():
    root = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", type=Path, default=root / "data" / "raw")
    ap.add_argument("--reports", type=Path, default=root / "reports")
    args = ap.parse_args()

    frames, failed = load_all(args.raw)
    if not frames:
        print(f"No CSV files could be loaded from {args.raw}. {failed or ''}")
        return 1

    report = ["# Day 1 data quality summary", "",
              f"Loaded {len(frames)} of {EXPECTED_DATASETS} expected datasets.", ""]
    report += [f"- FAILED to load {f}: {e}" for f, e in failed.items()]
    report += ["## Datasets", ""]

    for name, df in frames.items():
        print(f"\n{'=' * 70}\n{name}\n{'=' * 70}")
        print("shape:", df.shape)
        print("\ndtypes:")
        print(df.dtypes.to_string())
        print("\nhead():")
        print(df.head().to_string())
        notes = anomalies(df)
        print("\nanomalies:", "; ".join(notes) or "none detected")
        report.append(f"### {name} ({df.shape[0]} rows, {df.shape[1]} columns)")
        report += [f"- {n}" for n in notes] or ["- no anomalies detected"]
        report.append("")

    _, master = pick(frames, "fund", "master")
    _, history = pick(frames, "nav", "history")
    status = 0 if len(frames) == EXPECTED_DATASETS and not failed else 1

    report += ["## Fund master", ""]
    report += explore_fund_master(master) if master is not None else ["- fund_master CSV not found"]
    report += ["", "## AMFI code validation", ""]
    if master is not None and history is not None:
        lines, missing = validate_codes(master, history)
        report += lines
        print("\n" + "\n".join(lines))
        if missing is None or missing:
            status = 1
    else:
        report.append("- NOT RUN: need both fund_master and nav_history CSVs")
        status = 1

    args.reports.mkdir(parents=True, exist_ok=True)
    out = args.reports / "data_quality_summary.md"
    out.write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"\nSummary written to {out}")
    return status


if __name__ == "__main__":
    sys.exit(main())
