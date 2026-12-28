"""Price a class of notes from its cash flows.

Auto ABS are quoted the way their pricing term sheets show: a yield equal to the Treasury curve read at
the class's average life plus a spread, with the price being the cash flows discounted at that yield.
The yield is a bond-equivalent (twice-yearly) yield applied to monthly cash flows on a 30/360 calendar.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data" / "autoabs_public"
TENORS = {"DGS1MO": 1 / 12, "DGS3MO": 0.25, "DGS6MO": 0.5, "DGS1": 1.0, "DGS2": 2.0, "DGS3": 3.0, "DGS5": 5.0, "DGS7": 7.0}


def treasury_curve(as_of: str | pd.Timestamp) -> tuple[pd.Timestamp, dict[float, float]]:
    """Treasury constant-maturity yields (as decimals) by tenor in years, on the last day published up to `as_of`."""
    as_of = pd.Timestamp(as_of)
    curve, dates = {}, []
    for series, tenor in TENORS.items():
        frame = pd.read_csv(DATA / "treasury" / f"{series}.csv", parse_dates=["observation_date"])
        values = pd.to_numeric(frame[series], errors="coerce")
        seen = frame.loc[(frame["observation_date"] <= as_of) & values.notna()]
        curve[tenor] = float(values[seen.index[-1]]) / 100.0
        dates.append(seen["observation_date"].iloc[-1])
    return max(dates), curve


def benchmark(curve: dict[float, float], years: float) -> float:
    """The curve read at an average life, straight-line between tenors and flat beyond the ends."""
    tenors = sorted(curve)
    return float(np.interp(years, tenors, [curve[t] for t in tenors]))


def _months(settlement: pd.Timestamp, dates: pd.DatetimeIndex) -> np.ndarray:
    """Months from settlement to each date on a 30/360 calendar."""
    return np.array([((d.year - settlement.year) * 360 + (d.month - settlement.month) * 30 + (d.day - settlement.day)) / 30.0 for d in dates])


def present_value(cash: pd.Series, settlement: pd.Timestamp, yield_: float) -> float:
    """Value at settlement of cash flows indexed by payment date, at a bond-equivalent yield."""
    monthly = (1.0 + yield_ / 2.0) ** (1.0 / 6.0) - 1.0
    return float((cash.to_numpy() / (1.0 + monthly) ** _months(settlement, cash.index)).sum())


def accrued_interest(balance: float, coupon: float, last_payment: pd.Timestamp, settlement: pd.Timestamp, day_count: str = "30/360") -> float:
    days = (settlement - last_payment).days if day_count == "actual/360" else _months(last_payment, pd.DatetimeIndex([settlement]))[0] * 30.0
    return balance * coupon * days / 360.0


def clean_price(cash: pd.Series, settlement: pd.Timestamp, yield_: float, balance: float, accrued: float = 0.0) -> float:
    """Price per 100 of balance, excluding interest accrued to settlement."""
    return 100.0 * (present_value(cash, settlement, yield_) - accrued) / balance


def yield_at_price(cash: pd.Series, settlement: pd.Timestamp, price: float, balance: float, accrued: float = 0.0) -> float:
    from scipy.optimize import brentq

    return float(brentq(lambda y: clean_price(cash, settlement, y, balance, accrued) - price, -0.5, 2.0, xtol=1e-10))


def average_life(principal: pd.Series, settlement: pd.Timestamp) -> float:
    """Years to the average dollar of principal, on a 30/360 calendar."""
    total = principal.sum()
    return float((principal.to_numpy() * _months(settlement, principal.index)).sum() / total / 12.0) if total > 0 else float("nan")


def new_issue_spreads(deal: str | None = None, shelf: str | None = None) -> pd.DataFrame:
    """Spreads at which new deals priced, read from their term sheets (data/autoabs_public/new_issue_spreads.csv)."""
    table = pd.read_csv(DATA / "new_issue_spreads.csv", parse_dates=["term_sheet_filed"])
    if deal:
        table = table[table["deal"] == deal]
    if shelf:
        table = table[table["shelf"] == shelf]
    return table
