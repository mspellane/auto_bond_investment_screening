"""The monthly payment waterfall of a sequential-pay auto loan ABS deal.

Each month the collections on the loans are paid out in a fixed order:

    1. trustee fees (up to a yearly cap)        2. servicing and administration fees
    3. Class A interest                         4. principal, if Class A exceeds the pool
    5. Class B interest                         6. principal, if A + B exceed the pool
    ... and so on down the classes ...
    13. top up the reserve account              14. principal, to build overcollateralisation to its target
    15. trustee fees above the cap              16. whatever is left, to the certificate holders

If collections do not cover items 1 to 12, the reserve account makes up the difference. All principal
goes to the classes in order: A-1 until it is repaid, then A-2, and so on. Because item 4 comes before
Class B interest, a pool that has shrunk below the senior notes diverts junior interest to repay them.

Some deals add a note paid from item 16 (Exeter's Class N): its interest, then its own reserve account,
then all that is left as principal until it is repaid. Nothing above it depends on it.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .deal import Deal


@dataclass
class Result:
    periods: pd.DataFrame          # one row per payment date: fees, reserve, overcollateralisation, residual
    interest: pd.DataFrame         # interest paid, by class
    principal: pd.DataFrame        # principal paid, by class
    balance: pd.DataFrame          # balance after each payment date, by class
    shortfall: pd.DataFrame        # interest due and not paid on each date, by class
    called: pd.Timestamp | None    # payment date on which the clean-up call redeemed the notes, if it did
    deal: Deal

    def summary(self) -> pd.DataFrame:
        """By class: average life in years, principal not repaid, and interest not paid."""
        years = np.array([(d - self.deal.closing_date).days for d in self.principal.index]) / 365.0
        rows = {}
        for c in self.deal.all_classes:
            paid = self.principal[c.name].to_numpy()
            repaid = paid.sum()
            rows[c.name] = {
                "original_balance": c.balance,
                "average_life_years": float((paid * self._life_years()).sum() / repaid) if repaid > 0 else np.nan,
                "principal_loss": float(self.balance[c.name].iloc[-1]),
                "principal_loss_pct": float(self.balance[c.name].iloc[-1] / c.balance),
                "interest_shortfall": float(self.shortfall[c.name].iloc[-1]),
                "paid_off": self.balance.index[(self.balance[c.name] <= 0.005).to_numpy()].min() if (self.balance[c.name] <= 0.005).any() else pd.NaT,
            }
        return pd.DataFrame(rows).T

    def _life_years(self) -> np.ndarray:
        """Years from closing to each payment date, counting each month as thirty days (the prospectus convention)."""
        closing = self.deal.closing_date
        return np.array([((d.year - closing.year) * 360 + (d.month - closing.month) * 30 + (d.day - closing.day)) / 360.0
                         for d in self.principal.index])

    def cash_flows(self, name: str) -> pd.Series:
        return self.interest[name] + self.principal[name]


def _next_business_day(date: pd.Timestamp) -> pd.Timestamp:
    """Weekends roll to Monday. Public holidays are not modelled."""
    return date + pd.Timedelta(days={5: 2, 6: 1}.get(date.weekday(), 0))


def _days_30_360(start: pd.Timestamp, end: pd.Timestamp) -> int:
    return (end.year - start.year) * 360 + (end.month - start.month) * 30 + (end.day - start.day)


def run(deal: Deal, collateral: pd.DataFrame, exercise_call: bool = True, trustee_fees_monthly: float | None = None,
        reserve_start: float | None = None, note_balances: dict[str, float] | None = None,
        first_payment_date: pd.Timestamp | None = None, previous_payment_date: pd.Timestamp | None = None,
        business_days: bool = False, residual_reserve_start: float | None = None) -> Result:
    """Run the waterfall over monthly collateral cash flows.

    collateral: one row per collection period, in order, with columns
        collections   all cash collected on the loans in the period (interest, principal, prepayments,
                      proceeds from repossessed vehicles)
        pool_start    pool balance at the start of the period, excluding defaulted loans
        pool_end      pool balance at the end of the period, excluding defaulted loans
    The row's payment date is the 15th of the following month, starting at the deal's first payment date.

        trustee_fees  optional: trustee fees billed in the period, in place of the monthly assumption
    The row's payment date is the 15th of the following month, starting at the deal's first payment date.

    business_days: payments falling on a weekend are made the next Monday, which changes the day count
    for classes that accrue on actual days (the prospectus tables assume the 15th regardless).

    To start part-way through a deal's life, pass the current note balances and reserve balance, the
    date of the next payment and the date of the last one.
    """
    names = [c.name for c in deal.classes]
    bal = np.array([c.balance for c in deal.classes], float) if note_balances is None else np.array([note_balances[n] for n in names], float)
    coupons = np.array([c.coupon for c in deal.classes])
    actual = np.array([c.day_count == "actual/360" for c in deal.classes])
    final = [pd.Period(c.final_payment, "M") for c in deal.classes]
    reserve = deal.reserve_required if reserve_start is None else reserve_start
    fee_monthly = deal.trustee_fees_annual / 12.0 if trustee_fees_monthly is None else trustee_fees_monthly
    fee_cap_left = deal.trustee_fee_cap_annual
    extra = deal.residual_note             # a note paid from what would otherwise go to the certificate holders
    extra_bal = 0.0 if extra is None else (extra.balance if note_balances is None else float(note_balances.get(extra.name, 0.0)))
    extra_reserve = 0.0 if extra is None else (deal.residual_note_reserve if residual_reserve_start is None else residual_reserve_start)
    extra_owed = 0.0
    extra_rows = []
    from_start = note_balances is None     # the first period of a new deal can be longer than a month
    unpaid_fees = 0.0                      # servicing and administration fees carried forward
    unpaid_trustee = 0.0
    interest_owed = np.zeros(len(names))   # interest due on earlier dates and not paid

    first = deal.first_payment_date if first_payment_date is None else first_payment_date
    dates = pd.DatetimeIndex([first + pd.DateOffset(months=k) for k in range(len(collateral))])
    last = deal.closing_date if previous_payment_date is None else previous_payment_date
    last_paid = last                       # the day cash last changed hands, for classes accruing on actual days
    has_fees = "trustee_fees" in collateral.columns
    rows, paid_interest, paid_principal, balances, shortfalls = [], [], [], [], []
    called = None
    for k, (date, period) in enumerate(zip(dates, collateral.itertuples(index=False))):
        paid_on = _next_business_day(date) if business_days else date
        if date.month == deal.first_payment_date.month and k > 0:
            fee_cap_left = deal.trustee_fee_cap_annual   # the cap is per year
        pool_end = float(period.pool_end)
        available = float(period.collections)
        start_balances = bal.copy()

        # interest due this period, plus anything unpaid from before with interest on it
        fraction = np.where(actual, (paid_on - last_paid).days / 360.0, _days_30_360(last, date) / 360.0)
        due = bal * coupons * fraction + interest_owed * (1.0 + coupons * fraction)

        # what each step asks for
        trustee_due = (float(period.trustee_fees) if has_fees else fee_monthly) + unpaid_trustee
        trustee_capped = min(trustee_due, fee_cap_left)
        fee_months = deal.first_collection_days / 30.0 if (from_start and k == 0) else 1.0
        servicing_due = (deal.servicing_fee + deal.administration_fee) / 12.0 * fee_months * float(period.pool_start) + unpaid_fees
        groups = _interest_groups(names)   # Class A classes share one step; the rest have a step each
        senior = np.cumsum([bal[g].sum() for g in groups])   # notes outstanding down to each group
        on_or_after_final = np.array([pd.Period(date, "M") >= f for f in final])

        # steps 1 to 12, paid from collections and then from the reserve
        cash = available
        draw_capacity = reserve
        pay_interest = np.zeros(len(names))
        allocations = []
        need_total = 0.0

        def take(amount: float) -> float:
            nonlocal cash, draw_capacity, need_total
            need_total += amount
            from_cash = min(cash, amount)
            cash -= from_cash
            from_reserve = min(draw_capacity, amount - from_cash)
            draw_capacity -= from_reserve
            return from_cash + from_reserve

        trustee_paid = take(trustee_capped)
        servicing_paid = take(servicing_due)
        allocated = 0.0
        for g, notes_through in zip(groups, senior):
            got = take(due[g].sum())
            pay_interest[g] = got * due[g] / due[g].sum() if due[g].sum() > 0 else 0.0
            want = max(0.0, notes_through - pool_end) - allocated
            # on or after a class's final scheduled payment date it must be repaid in full
            must = bal[: g[-1] + 1][on_or_after_final[: g[-1] + 1]].sum() if on_or_after_final[g].any() else 0.0
            want = max(want, must - allocated, 0.0)
            got = take(want)
            allocations.append(got)
            allocated += got
        reserve_draw = reserve - draw_capacity
        reserve = draw_capacity

        outstanding = bal.sum() - allocated
        if 0.0 < outstanding <= reserve + cash:
            # the reserve and what is left of collections would repay every note: the notes are redeemed
            top_up = 0.0
            regular = outstanding
            from_reserve = max(0.0, regular - cash)
            cash -= regular - from_reserve
            reserve -= from_reserve
            reserve_draw += from_reserve
        else:
            # step 13: top up the reserve; step 14: principal to reach the overcollateralisation target
            top_up = min(cash, max(0.0, deal.reserve_required - reserve))
            cash -= top_up
            reserve += top_up
            regular_want = max(0.0, bal.sum() - (pool_end - deal.target_oc(pool_end))) - allocated
            regular = min(cash, max(0.0, min(regular_want, outstanding)))
            cash -= regular
        principal_total = allocated + regular

        # principal goes down the classes in order
        pay_principal = np.zeros(len(names))
        left = principal_total
        for i in range(len(names)):
            pay_principal[i] = min(left, bal[i])
            left -= pay_principal[i]
        cash += left   # more principal than notes outstanding
        bal = bal - pay_principal

        # The servicer may buy the pool once it is small. It pays at least what the notes are owed, so it is
        # only worth doing, and only modelled, when the pool and reserve cover the notes.
        can_call = (pool_end <= deal.cleanup_call_pct * deal.pool_balance_cutoff
                    and pool_end + reserve + cash + extra_reserve >= bal.sum() + extra_bal)
        if exercise_call and called is None and bal.sum() > 0 and can_call:
            pay_principal += bal
            cash += pool_end + reserve - bal.sum()
            reserve = 0.0
            bal = np.zeros(len(names))
            called = date

        trustee_extra = min(cash, trustee_due - trustee_paid)
        cash -= trustee_extra
        unpaid_trustee = trustee_due - trustee_paid - trustee_extra
        fee_cap_left -= trustee_paid
        unpaid_fees = servicing_due - servicing_paid
        interest_owed = due - pay_interest
        if bal.sum() <= 0.005 and reserve > 0:   # nothing left to protect: the reserve goes to the certificate holders
            cash += reserve
            reserve = 0.0

        # the residual note: interest, then its reserve, then everything left as principal
        extra_interest = extra_principal = 0.0
        if extra is not None and (extra_bal > 0.005 or extra_reserve > 0.0):
            fraction_x = (paid_on - last_paid).days / 360.0 if extra.day_count == "actual/360" else _days_30_360(last, date) / 360.0
            extra_due = extra_bal * extra.coupon * fraction_x + extra_owed * (1.0 + extra.coupon * fraction_x)
            retire = extra_bal > 0.005 and cash + extra_reserve >= extra_bal + extra_due
            if retire or extra_bal <= 0.005:           # enough to repay it, or already repaid: its reserve is released
                cash += extra_reserve
                extra_reserve = 0.0
            from_cash = min(cash, extra_due)
            cash -= from_cash
            from_its_reserve = min(extra_reserve, extra_due - from_cash)
            extra_reserve -= from_its_reserve
            extra_interest = from_cash + from_its_reserve
            extra_owed = extra_due - extra_interest
            if extra_bal > 0.005:
                if not retire:
                    top = min(cash, max(0.0, deal.residual_note_reserve - extra_reserve))
                    cash -= top
                    extra_reserve += top
                extra_principal = min(cash, extra_bal)
                cash -= extra_principal
                extra_bal -= extra_principal
        extra_rows.append((extra_interest, extra_principal, extra_bal, extra_owed, extra_reserve))

        rows.append({"collections": available, "pool_end": pool_end, "trustee_fees": trustee_paid + trustee_extra, "servicing_fees": servicing_paid,
                     "reserve_draw": reserve_draw, "reserve_deposit": top_up, "reserve_balance": reserve,
                     "priority_principal": allocated, "regular_principal": regular, "notes_end": bal.sum(),
                     "overcollateralisation": pool_end - bal.sum(), "target_overcollateralisation": deal.target_oc(pool_end),
                     "to_certificates": cash, "notes_start": start_balances.sum()})
        paid_interest.append(pay_interest)
        paid_principal.append(pay_principal)
        balances.append(bal.copy())
        shortfalls.append(interest_owed.copy())
        last, last_paid = date, paid_on
        if called is not None:
            dates = dates[: k + 1]
            break

    frame = lambda data: pd.DataFrame(np.array(data), index=dates[: len(data)], columns=names)
    periods = pd.DataFrame(rows, index=dates[: len(rows)])
    tables = [frame(paid_interest), frame(paid_principal), frame(balances), frame(shortfalls)]
    if extra is not None:
        columns = np.array(extra_rows)
        for table, k in zip(tables, range(4)):
            table[extra.name] = columns[:, k]
        periods["residual_note_reserve"] = columns[:, 4]
    return Result(periods, *tables, called, deal)


def _interest_groups(names: list[str]) -> list[list[int]]:
    """Classes whose names share a letter (A-1, A-2, A-3) are paid interest together, pro rata."""
    groups: dict[str, list[int]] = {}
    for i, name in enumerate(names):
        groups.setdefault(name.split("-")[0], []).append(i)
    return list(groups.values())
