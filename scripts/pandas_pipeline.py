# ============================================
# IMPORTS & PATH CONFIGURATION
# ============================================
from pathlib import Path
import pandas as pd

from config import RAW_CSV, CLEAN_CSV, EDUCATION_MAP, SALARY_THRESHOLD

# ============================================
# CONSTANTS & LOOKUP MAPPINGS
# ============================================
TEXT_COLS = ['Gender', 'Job Title']
INT_COLS = ['Age']

# ============================================
# LOAD
# ============================================
def load_raw_data(csv_path: Path) -> pd.DataFrame:
    """Loads the raw CSV (the file starts with a UTF-8 BOM)."""
    return pd.read_csv(csv_path, encoding='utf-8-sig')

# ============================================
# CLEAN FUNCTION
# ============================================
def clean_salary_data(df: pd.DataFrame, threshold: float = SALARY_THRESHOLD) -> tuple[pd.DataFrame, dict[str, int]]:
    """
    Sanitizes the raw DataFrame using vectorized pandas operations.

    Steps (in order):
      1. Normalize text columns and map Education Level to 4 canonical categories.
      2. Drop rows with any missing value (incl. unmapped/missing education).
      3. Drop salaries below `threshold` (data-entry anomalies).
      4. Drop exact duplicate records (after normalization, so that
         "Bachelor's Degree" and "Bachelor's" duplicates collapse).

    Returns the clean DataFrame and a report with the number of rows removed at each step.
    """
    df = df.copy()
    report = {'raw_rows': len(df)}

    # 1. Normalize text
    for col in TEXT_COLS:
        df[col] = df[col].str.strip().str.title()
    df['Education Level'] = df['Education Level'].str.strip().str.lower().map(EDUCATION_MAP)

    # 2. Missing values
    before = len(df)
    df = df.dropna()
    report['missing_removed'] = before - len(df)

    # 3. Salary anomalies
    before = len(df)
    df = df[df['Salary'] >= threshold]
    report['low_salary_removed'] = before - len(df)

    # 4. Duplicates
    before = len(df)
    df = df.drop_duplicates()
    report['duplicates_removed'] = before - len(df)

    # Tidy types
    df[INT_COLS] = df[INT_COLS].astype(int)
    report['clean_rows'] = len(df)
    return df.reset_index(drop=True), report

# ============================================
# EXPORT & MAIN FUNCTION
# ============================================
def export_data(df: pd.DataFrame, output_path: Path) -> None:
    """Exports sanitized DataFrame to CSV without index column."""
    df.to_csv(output_path, index=False)
    print(f"\n✅ Successfully exported {len(df):,} clean records to '{output_path}'.\n")

def print_cleaning_report(report: dict[str, int]) -> None:
    raw = report['raw_rows']
    print("\n=== Data Quality Report ===")
    print(f"Raw rows               : {raw:>6,}")
    for key, label in [('missing_removed', 'Missing values removed'),
                       ('low_salary_removed', 'Salary < threshold'),
                       ('duplicates_removed', 'Exact duplicates')]:
        print(f"{label:<23}: {report[key]:>6,} ({report[key] / raw:.1%})")
    print(f"Clean rows             : {report['clean_rows']:>6,}")

def main():
    raw_df = load_raw_data(RAW_CSV)
    clean_df, report = clean_salary_data(raw_df)
    print_cleaning_report(report)
    export_data(clean_df, CLEAN_CSV)

# ============================================
# MAIN EXECUTION
# ============================================
if __name__ == '__main__':
    main()
