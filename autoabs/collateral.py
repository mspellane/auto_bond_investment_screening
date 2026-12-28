"""Collateral cash flows under the prospectus's own assumptions: level-pay loans, a constant
prepayment speed and no defaults. Used to check the waterfall against the prospectus tables.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .deal import Deal


def abs_speed(deal: Deal, speed: float, months: int = 120) -> pd.DataFrame:
    """Monthly collections and pool balance for the prospectus's hypothetical pools at one "ABS" speed.

    ABS (absolute prepayment speed) is the share of the loans originally in a pool that prepay in full
    each month. As a share of the loans still outstanding in month M of a loan's life it is
    speed / (1 - speed x (M - 1)).
    Each month every loan pays its level payment; the prepaying loans then pay off their balance.

    A pool with "early_payments": n makes n payments before the month in which the first collection
    period ends; they fall into the first period along with that month's (a first period longer than a month).
    """
    collections = np.zeros(months)
    balance_end = np.zeros(months)
    for pool in deal.prospectus_assumptions["pools"]:
        rate = pool["rate"] / 12.0
        n, age = int(pool["remaining_term"]), int(pool["original_term"]) - int(pool["remaining_term"])
        balance = float(pool["balance"])
        payment = balance * rate / (1.0 - (1.0 + rate) ** -n)
        surviving = 1.0   # share of the pool's loans not yet prepaid
        early = int(pool.get("early_payments", 0))
        for t in range(min(months + early, n)):
            k = max(0, t - early)          # the collection period this payment falls in
            interest = balance * rate
            scheduled = min(balance, surviving * payment - interest)
            balance -= scheduled
            month_of_life = age + t + 1
            prepay_share = min(1.0, speed / max(1e-12, 1.0 - speed * (month_of_life - 1)))
            prepaid = balance * prepay_share
            balance -= prepaid
            surviving *= 1.0 - prepay_share
            collections[k] += interest + scheduled + prepaid
            if t >= early:
                balance_end[k] += balance
    start = np.concatenate([[deal.pool_balance_cutoff], balance_end[:-1]])
    frame = pd.DataFrame({"collections": collections, "pool_start": start, "pool_end": balance_end})
    return frame[frame["pool_start"] > 0.005].reset_index(drop=True)
