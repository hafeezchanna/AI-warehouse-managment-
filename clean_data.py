"""
Data cleaning module for the AI Warehouse Assistant.
Parses the raw, messy "Daily Stock Report" export (merged category headers,
day-by-day columns, #DIV/0! errors, comma-formatted numbers) into a tidy,
analysis-ready DataFrame.
"""

import pandas as pd
import numpy as np
import re
import os

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_PATH = os.path.join(_SCRIPT_DIR, "STOCK_REPORT_JUL_26.csv")
CLEAN_CSV_PATH = os.path.join(_SCRIPT_DIR, "clean_stock_data.csv")

DAY_COLS = [str(i) for i in range(1, 32)]

BASE_COLS = [
    "S_No", "Product_Name", "Packing", "Opening_Balance", "Receiving",
    "Total"
] + DAY_COLS + [
    "Dispatch", "Available_Balance", "Return", "Closing_Balance", "Value"
]


def _to_number(val):
    """Convert messy numeric strings (commas, #DIV/0!, blanks) to float or NaN."""
    if pd.isna(val):
        return np.nan
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    if s == "" or "DIV/0" in s or "#" in s:
        return np.nan
    s = s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return np.nan


def load_and_clean(raw_path: str = RAW_PATH) -> pd.DataFrame:
    raw = pd.read_csv(raw_path, header=None)

    # Header row is row index 3 (0-indexed) based on inspection of the raw export
    header_row_idx = None
    for i in range(min(10, len(raw))):
        if str(raw.iloc[i, 0]).strip() == "S.No":
            header_row_idx = i
            break
    if header_row_idx is None:
        header_row_idx = 3

    data = raw.iloc[header_row_idx + 1:].reset_index(drop=True)
    data = data.iloc[:, :42]  # first 42 columns hold real report data
    data.columns = BASE_COLS

    # Category header rows come in two forms in this export:
    #  1) Product_Name filled, numeric columns genuinely blank (e.g. "Pesticides")
    #  2) S_No literally contains the repeated text "S.No" and Product_Name
    #     holds the category (e.g. "Micronutrient", "Fertilizer", "HERBICIDES / WEDICIDES")
    is_category_row = (
        data["Product_Name"].notna()
        & data["Opening_Balance"].isna()
        & data["Total"].isna()
    ) | (data["S_No"].astype(str).str.strip() == "S.No")

    data["Category"] = np.where(is_category_row, data["Product_Name"], np.nan)
    data["Category"] = data["Category"].ffill()
    data["Category"] = data["Category"].fillna("Uncategorized").str.strip()

    # Drop category header rows and fully blank separator rows
    clean = data[~is_category_row].copy()
    clean = clean[clean["Product_Name"].notna()].copy()

    # Drop rows that are actually the summary/footer block (no product name text,
    # or product name is just "S.No" repeated as a stray header)
    clean = clean[clean["Product_Name"].astype(str).str.strip() != "S.No"]
    clean = clean[clean["Product_Name"].astype(str).str.strip() != ""]

    # Clean numeric columns
    numeric_cols = ["Opening_Balance", "Receiving", "Total"] + DAY_COLS + [
        "Dispatch", "Available_Balance", "Return", "Closing_Balance", "Value"
    ]
    for col in numeric_cols:
        clean[col] = clean[col].apply(_to_number)

    # Clean text columns
    clean["Product_Name"] = clean["Product_Name"].astype(str).str.strip()
    clean["Packing"] = clean["Packing"].astype(str).str.strip().replace("nan", np.nan)
    clean["Category"] = clean["Category"].astype(str).str.strip()

    # S_No is informational only, not reliable (has gaps/dupes in source) - drop it
    clean = clean.drop(columns=["S_No"])

    # Fill remaining NaNs in numeric fields with 0 (true absence of movement)
    fill_zero_cols = ["Opening_Balance", "Receiving", "Total", "Dispatch",
                       "Available_Balance", "Return", "Closing_Balance", "Value"] + DAY_COLS
    clean[fill_zero_cols] = clean[fill_zero_cols].fillna(0)

    # Drop rows that ended up with no product name at all after cleaning (safety net)
    clean = clean[clean["Product_Name"] != "nan"]

    # Derived / helper columns
    clean["Total_Monthly_Movement"] = clean[DAY_COLS].sum(axis=1)
    clean["Is_Low_Stock"] = clean["Closing_Balance"] <= 5
    clean["Is_Out_of_Stock"] = clean["Closing_Balance"] <= 0
    clean["Is_Negative_Stock"] = clean["Closing_Balance"] < 0

    clean = clean.reset_index(drop=True)

    # Reorder columns sensibly
    ordered = ["Category", "Product_Name", "Packing", "Opening_Balance",
               "Receiving", "Total"] + DAY_COLS + [
               "Dispatch", "Available_Balance", "Return", "Closing_Balance",
               "Value", "Total_Monthly_Movement", "Is_Low_Stock",
               "Is_Out_of_Stock", "Is_Negative_Stock"]
    clean = clean[ordered]

    return clean


if __name__ == "__main__":
    df = load_and_clean()
    df.to_csv(CLEAN_CSV_PATH, index=False)
    print(f"Cleaned {len(df)} product rows across {df['Category'].nunique()} categories.")
    print(f"Saved to {CLEAN_CSV_PATH}")
    print(df.head(10).to_string())
