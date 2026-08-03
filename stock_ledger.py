"""
Stock ledger module for the AI Warehouse Assistant.

Lets the user record new stock transactions (Receiving, Dispatch, Return)
against existing products, persists them to a CSV ledger, and recomputes
running balances on top of the cleaned base dataset.
"""

import os
import numpy as np
import pandas as pd
from datetime import datetime

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LEDGER_PATH = os.path.join(_SCRIPT_DIR, "stock_transactions_log.csv")

LEDGER_COLUMNS = ["Timestamp", "Date", "Category", "Product_Name", "Packing",
                  "Transaction_Type", "Quantity", "Notes"]


def load_ledger() -> pd.DataFrame:
    if os.path.exists(LEDGER_PATH):
        return pd.read_csv(LEDGER_PATH)
    return pd.DataFrame(columns=LEDGER_COLUMNS)


def add_transaction(category, product_name, packing, txn_type, quantity, txn_date=None, notes=""):
    """
    Append a new transaction to the ledger.
    txn_type must be one of: 'Receiving', 'Dispatch', 'Return'
    """
    if txn_type not in ("Receiving", "Dispatch", "Return"):
        raise ValueError("Transaction_Type must be Receiving, Dispatch, or Return")
    if quantity is None or quantity <= 0:
        raise ValueError("Quantity must be a positive number")

    ledger = load_ledger()
    new_row = {
        "Timestamp": datetime.now().isoformat(timespec="seconds"),
        "Date": str(txn_date) if txn_date else datetime.now().date().isoformat(),
        "Category": category,
        "Product_Name": product_name,
        "Packing": packing,
        "Transaction_Type": txn_type,
        "Quantity": float(quantity),
        "Notes": notes,
    }
    ledger = pd.concat([ledger, pd.DataFrame([new_row])], ignore_index=True)
    ledger.to_csv(LEDGER_PATH, index=False)
    return ledger


def delete_last_transaction():
    ledger = load_ledger()
    if len(ledger):
        ledger = ledger.iloc[:-1]
        ledger.to_csv(LEDGER_PATH, index=False)
    return ledger


def clear_ledger():
    ledger = pd.DataFrame(columns=LEDGER_COLUMNS)
    ledger.to_csv(LEDGER_PATH, index=False)
    return ledger


def apply_ledger(base_df: pd.DataFrame) -> pd.DataFrame:
    """
    Merge ledger transactions into the base cleaned dataset, producing an
    updated view with adjusted Dispatch / Receiving / Return / Closing_Balance
    and Value figures. Matching is done on (Product_Name, Packing).
    """
    ledger = load_ledger()
    df = base_df.copy()

    if len(ledger) == 0:
        return df

    df["_key"] = df["Product_Name"].str.strip() + "||" + df["Packing"].astype(str).str.strip()
    ledger["_key"] = ledger["Product_Name"].str.strip() + "||" + ledger["Packing"].astype(str).str.strip()

    deltas = ledger.groupby(["_key", "Transaction_Type"])["Quantity"].sum().unstack(fill_value=0)
    for col in ["Receiving", "Dispatch", "Return"]:
        if col not in deltas.columns:
            deltas[col] = 0.0

    df = df.merge(deltas[["Receiving", "Dispatch", "Return"]].rename(
        columns={"Receiving": "_add_recv", "Dispatch": "_add_disp", "Return": "_add_ret"}),
        left_on="_key", right_index=True, how="left")

    for c in ["_add_recv", "_add_disp", "_add_ret"]:
        df[c] = df[c].fillna(0)

    df["Receiving"] = df["Receiving"] + df["_add_recv"]
    df["Dispatch"] = df["Dispatch"] + df["_add_disp"]
    df["Return"] = df["Return"] + df["_add_ret"]

    # Recompute balances: Closing = Opening + Receiving + Return - Dispatch
    df["Closing_Balance"] = (
        df["Opening_Balance"] + df["Receiving"] + df["Return"] - df["Dispatch"]
    )
    df["Available_Balance"] = df["Closing_Balance"]

    # Recompute derived unit value rate from the original data (value / original closing),
    # then reapply to the new closing balance where a rate can be inferred
    with pd.option_context("mode.chained_assignment", None):
        base_rate = (base_df["Value"] / base_df["Closing_Balance"].replace(0, np.nan))
        df["_unit_rate"] = base_rate.fillna(0).astype(float).values
    df["Value"] = (df["_unit_rate"] * df["Closing_Balance"]).astype(float).clip(lower=0)

    df["Is_Low_Stock"] = df["Closing_Balance"] <= 5
    df["Is_Out_of_Stock"] = df["Closing_Balance"] <= 0
    df["Is_Negative_Stock"] = df["Closing_Balance"] < 0

    df = df.drop(columns=["_key", "_add_recv", "_add_disp", "_add_ret", "_unit_rate"])
    return df
