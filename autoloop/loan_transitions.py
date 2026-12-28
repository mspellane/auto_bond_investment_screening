"""Borrower-block rates measured from loan-level data.

Each loan is followed month to month through four conditions: current
(under 30 days past due), delinquent (30 or more), charged off, and paid off.
Counting the moves between them by loan age gives the entry, cure, default
and prepayment rates the model needs; charged-off loans give severity and the
repossession share and timing.

Loans only appear once a deal is issued, so the first months of many loans'
lives are missing. Rates by age are computed from loans observed at that age.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .loan_level import DEALS

CURRENT, DELINQUENT, CHARGED_OFF, PAID, OTHER = "current", "delinquent", "charged_off", "paid", "other"


def load_deal(folder: Path) -> pd.DataFrame:
    """All monthly files of one deal as a loan-month panel with condition and loan age."""
    frames = [pd.read_parquet(path) for path in sorted(folder.glob("*.parquet"))]
    panel = pd.concat(frames, ignore_index=True)
    panel["month"] = pd.to_datetime(panel["reportingPeriodEndingDate"], format="%m-%d-%Y").dt.to_period("M")
    panel = panel.drop_duplicates(["assetNumber", "month"], keep="last")
    origin = pd.to_datetime(panel["originationDate"], format="%m/%Y", errors="coerce").dt.to_period("M")
    panel["age"] = (panel["month"].dt.year - origin.dt.year) * 12 + (panel["month"].dt.month - origin.dt.month)
    code = panel["zeroBalanceCode"].astype("string")
    days = panel["currentDelinquencyStatus"].fillna(0)
    condition = np.where(days >= 30, DELINQUENT, CURRENT).astype(object)
    condition[(code == "1").to_numpy(dtype=bool, na_value=False)] = PAID
    condition[(code == "4").to_numpy(dtype=bool, na_value=False)] = CHARGED_OFF
    condition[code.isin(["2", "3", "5", "99"]).to_numpy(dtype=bool, na_value=False)] = OTHER
    panel["condition"] = condition
    return panel.sort_values(["assetNumber", "month"]).reset_index(drop=True)


def transitions(panel: pd.DataFrame) -> pd.DataFrame:
    """One row per loan-month in which the loan was still open, with where it was a month later."""
    nxt = panel.groupby("assetNumber")[["condition", "month"]].shift(-1)
    moves = panel.assign(next_condition=nxt["condition"], next_month=nxt["month"])
    consecutive = (moves["next_month"] - moves["month"]).apply(lambda d: getattr(d, "n", np.nan)) == 1
    open_now = moves["condition"].isin([CURRENT, DELINQUENT])
    return moves[open_now & consecutive]


def rates_by(moves: pd.DataFrame, key: str) -> pd.DataFrame:
    """Monthly rates of each move, by `key` (loan age or calendar month)."""
    current = moves[moves["condition"] == CURRENT]
    late = moves[moves["condition"] == DELINQUENT]
    out = pd.DataFrame(
        {
            "loans_current": current.groupby(key).size(),
            "entry": current.groupby(key)["next_condition"].apply(lambda s: (s == DELINQUENT).mean()),
            "prepay": current.groupby(key)["next_condition"].apply(lambda s: (s == PAID).mean()),
            "loans_delinquent": late.groupby(key).size(),
            "cure": late.groupby(key)["next_condition"].apply(lambda s: (s == CURRENT).mean()),
            "default": late.groupby(key)["next_condition"].apply(lambda s: (s == CHARGED_OFF).mean()),
            "paid_from_delinquent": late.groupby(key)["next_condition"].apply(lambda s: (s == PAID).mean()),
        }
    )
    out["default_direct"] = current.groupby(key)["next_condition"].apply(lambda s: (s == CHARGED_OFF).mean())
    return out


def charge_offs(panel: pd.DataFrame) -> pd.DataFrame:
    """One row per charged-off loan: balance lost, recoveries, repossession and timing."""
    grouped = panel.groupby("assetNumber")
    ever = grouped["condition"].apply(lambda s: (s == CHARGED_OFF).any())
    ids = ever[ever].index
    sub = panel[panel["assetNumber"].isin(ids)]
    g = sub.groupby("assetNumber")
    first_off = sub[sub["condition"] == CHARGED_OFF].groupby("assetNumber")["month"].min()
    first_late = sub[sub["condition"] == DELINQUENT].groupby("assetNumber")["month"].min()
    repo = sub[sub["repossessedIndicator"].astype(str).str.lower() == "true"].groupby("assetNumber")["month"].min()
    proceeds_month = sub[sub["repossessedProceedsAmount"].fillna(0) > 0].groupby("assetNumber")["month"].min()
    last_open = sub[sub["condition"].isin([CURRENT, DELINQUENT])].groupby("assetNumber")["reportingPeriodActualEndBalanceAmount"].last()
    table = pd.DataFrame(
        {
            "charge_off_month": first_off,
            "first_delinquent_month": first_late,
            "repossession_month": repo,
            "proceeds_month": proceeds_month,
            "balance_before": last_open,
            "charged_off": g["chargedoffPrincipalAmount"].sum(),
            "recovered": g["recoveredAmount"].sum(),
            "repossession_proceeds": g["repossessedProceedsAmount"].sum(),
            "original_amount": g["originalLoanAmount"].first(),
            "vehicle_value": g["vehicleValueAmount"].first(),
        }
    )
    table["repossessed"] = table["repossession_month"].notna()
    # Loss is measured against the balance outstanding just before charge-off.
    # The reported charge-off amount is not used: some loans report it more than once.
    table["net_loss"] = table["balance_before"] - table["recovered"].clip(lower=0.0, upper=1.5 * table["balance_before"])
    last = panel["month"].max()
    table["months_of_recovery_observed"] = [(last.year - m.year) * 12 + last.month - m.month for m in table["charge_off_month"]]

    def months_between(later: pd.Series, earlier: pd.Series) -> pd.Series:
        both = later.notna() & earlier.notna()
        out = pd.Series(np.nan, index=later.index)
        out[both] = [(a.year - b.year) * 12 + a.month - b.month for a, b in zip(later[both], earlier[both])]
        return out

    table["months_delinquent_to_charge_off"] = months_between(table["charge_off_month"], table["first_delinquent_month"])
    table["months_delinquent_to_proceeds"] = months_between(table["proceeds_month"], table["first_delinquent_month"])
    return table


def seasoned_losses(off: pd.DataFrame, months: int = 12) -> pd.DataFrame:
    """Charge-offs with a positive balance and at least `months` of later reports.

    Recoveries arrive over many months, so recent charge-offs would overstate severity.
    """
    return off[(off["balance_before"] > 0) & (off["months_of_recovery_observed"] >= months)]


def summarise_deal(label: str, panel: pd.DataFrame) -> dict:
    moves = transitions(panel)
    off = charge_offs(panel)
    by_age = rates_by(moves, "age")
    seasoned = by_age[by_age["loans_current"] >= 500]
    loans = panel["assetNumber"].nunique()
    known = seasoned_losses(off)
    return {
        "deal": label,
        "tier": DEALS[label][1],
        "loans": loans,
        "months": panel["month"].nunique(),
        "first_month": str(panel["month"].min()),
        "last_month": str(panel["month"].max()),
        "median_age_at_first_report": float(panel.groupby("assetNumber")["age"].first().median()),
        "entry_monthly": float((moves["condition"].eq(CURRENT) & moves["next_condition"].eq(DELINQUENT)).sum() / moves["condition"].eq(CURRENT).sum()),
        "entry_peak_monthly": float(seasoned["entry"].max()),
        "entry_peak_age": int(seasoned["entry"].idxmax()),
        "prepay_monthly": float((moves["condition"].eq(CURRENT) & moves["next_condition"].eq(PAID)).sum() / moves["condition"].eq(CURRENT).sum()),
        "cure_monthly": float((moves["condition"].eq(DELINQUENT) & moves["next_condition"].eq(CURRENT)).sum() / moves["condition"].eq(DELINQUENT).sum()),
        "default_monthly_from_delinquent": float((moves["condition"].eq(DELINQUENT) & moves["next_condition"].eq(CHARGED_OFF)).sum() / moves["condition"].eq(DELINQUENT).sum()),
        "charged_off_share_of_loans": len(off) / loans,
        "repossessed_share_of_charge_offs": float(off["repossessed"].mean()),
        "severity_on_balance": float(known["net_loss"].sum() / known["balance_before"].sum()),
        "recovery_share_of_balance": float(1.0 - known["net_loss"].sum() / known["balance_before"].sum()),
        "median_months_delinquent_to_charge_off": float(off["months_delinquent_to_charge_off"].median()),
        "median_months_delinquent_to_proceeds": float(off["months_delinquent_to_proceeds"].median()),
    }
