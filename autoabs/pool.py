"""Cash flows from a pool of auto loans, month by month.

The pool is held as groups of loans that share an age and a remaining term. A loan is paying on time,
30 to 89 days late, or 90 or more days late. Each month:

    on time      falls late (by age), prepays (by age), or makes its payment
    30-89 late   catches up, stays, or slips to 90+
    90+ late     catches up, improves to 30-89, stays, or is charged off

The normal rates are measured from loan-level filings (run_autoabs_roll_rates.py). The national credit
model moves them: its period shift scales falling late, its cure shift scales catching up, and the
used-vehicle price gap sets how much of a charged-off balance is recovered:

    loss on charge-off = 1 - (1 - normal loss share at that age) x exp(price gap - exposure)
                         + lgd_u_yoy x yearly change in unemployment

where exposure is what the loan's cohort owed against its vehicle, relative to normal, when it was made.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

ROLL_RATES = Path(__file__).resolve().parent.parent / "outputs" / "autoabs_roll_rates" / "roll_rates.json"
LAST_PREPAY_AGE = 54   # beyond this the measured "prepayments" are loans reaching maturity, which the schedule already covers


@dataclass(frozen=True)
class Rates:
    """Normal monthly rates for one credit tier, and how losses respond to prices and unemployment."""
    entry_by_age: np.ndarray       # on time -> 30-89 days late, by loan age in months
    prepay_by_age: np.ndarray      # on time -> paid off early
    early_cure_by_age: np.ndarray  # 30-89 late -> on time or paid; older late loans catch up less often
    early_to_serious_by_age: np.ndarray  # 30-89 late -> 90+ late; young late loans slip most often
    early_charge_off: float
    serious_cure: float            # 90+ late -> on time or paid
    serious_to_early: float
    serious_charge_off: float
    severity_by_age: np.ndarray    # share of a charged-off balance lost at normal prices, by loan age at charge-off
    recovery_lags: np.ndarray      # share of a charge-off's recovery received 0, 1, 2 ... months later
    lgd_u_yoy: float = 0.0168      # added loss share per point of yearly rise in unemployment (Federal Reserve estimate)
    kappa: float = 0.0             # response of prepayment and catching up to the price gap
    omega: float = 0.0             # response of slipping to 90+ to the price gap

    @classmethod
    def load(cls, tier: str, **sensitivities) -> "Rates":
        raw = json.loads(ROLL_RATES.read_text())[tier]
        prepay = np.array(raw["prepay_by_age"], float)
        prepay[LAST_PREPAY_AGE:] = prepay[LAST_PREPAY_AGE]
        return cls(entry_by_age=np.array(raw["entry_by_age"], float), prepay_by_age=prepay,
                   early_cure_by_age=np.array(raw["early_cure_by_age"], float), early_to_serious_by_age=np.array(raw["early_to_serious_by_age"], float),
                   **{k: raw[k] for k in ("early_charge_off", "serious_cure", "serious_to_early", "serious_charge_off")},
                   severity_by_age=np.array(raw["severity_by_age"], float), recovery_lags=np.array(raw["recovery_lags"], float), **sensitivities)


@dataclass
class Pool:
    age: np.ndarray         # months since origination
    remaining: np.ndarray   # months to maturity
    rate: np.ndarray        # contract rate per year
    current: np.ndarray     # balance of loans under 30 days late
    early: np.ndarray       # balance 30 to 89 days late
    serious: np.ndarray     # balance 90 or more days late
    quality: np.ndarray     # propensity to fall late relative to a normal loan of its tier (1 = normal)
    exposure: np.ndarray    # log of what is owed against the vehicle at trend prices, relative to normal (0 = normal)
    as_of: pd.Period        # the month whose end the balances describe

    @property
    def balance(self) -> float:
        return float(self.current.sum() + self.early.sum() + self.serious.sum())

    @property
    def late(self) -> float:
        return float(self.early.sum() + self.serious.sum())


def from_tape(tape: pd.DataFrame, as_of: pd.Period | None = None, quality=None, exposure=None) -> Pool:
    """Group a loan-level file (SEC Form ABS-EE fields) into the cells the projection uses.

    quality, exposure: optional functions of the origination month (a pandas Period) giving each
    cohort's delinquency propensity and log exposure; both default to normal.
    """
    period = pd.to_datetime(tape["reportingPeriodEndingDate"].iloc[0], format="%m-%d-%Y").to_period("M") if as_of is None else as_of
    code = tape["zeroBalanceCode"].astype("string")
    balance = tape["reportingPeriodActualEndBalanceAmount"].fillna(0.0)
    open_ = (code.isna() & (balance > 0)).to_numpy()
    loans = tape[open_]
    origin = pd.to_datetime(loans["originationDate"], format="%m/%Y", errors="coerce").dt.to_period("M")
    age = ((period.year - origin.dt.year) * 12 + (period.month - origin.dt.month)).clip(lower=0).fillna(12).astype(int)
    remaining = loans["remainingTermToMaturityNumber"].fillna(1).clip(lower=1).round().astype(int)
    days = loans["currentDelinquencyStatus"].fillna(0).to_numpy()
    amount = balance[open_].to_numpy()
    frame = pd.DataFrame({"age": age.to_numpy(), "remaining": remaining.to_numpy(), "current": np.where(days < 30, amount, 0.0),
                          "early": np.where((days >= 30) & (days < 90), amount, 0.0), "serious": np.where(days >= 90, amount, 0.0),
                          "interest": amount * loans["originalInterestRatePercentage"].fillna(0.0).to_numpy(), "amount": amount})
    cells = frame.groupby(["age", "remaining"], as_index=False).sum()
    made = [period - int(a) for a in cells["age"]]
    return Pool(
        age=cells["age"].to_numpy(int), remaining=cells["remaining"].to_numpy(int), rate=(cells["interest"] / cells["amount"]).to_numpy(),
        current=cells["current"].to_numpy(), early=cells["early"].to_numpy(), serious=cells["serious"].to_numpy(),
        quality=np.array([1.0 if quality is None else quality(m) for m in made]),
        exposure=np.array([0.0 if exposure is None else exposure(m) for m in made]),
        as_of=period,
    )


@dataclass
class Paths:
    """Monthly inputs for the months being projected, the first being the month after the pool's date."""
    price_gap: np.ndarray            # log used-vehicle price gap
    unemployment_change: np.ndarray  # change in the unemployment rate over the past year, in points
    entry_shift: np.ndarray          # log shift to falling late that is common to all loans (unemployment, borrower condition)
    cure_shift: np.ndarray           # log shift to the rate of catching up
    exit_shift: np.ndarray | None = None  # log shift to moves out of the 30-89 stage, both catching up and slipping to 90+

    def __len__(self) -> int:
        return len(self.price_gap)

    @staticmethod
    def flat(months: int) -> "Paths":
        zero = np.zeros(months)
        return Paths(zero, zero, zero, zero)


@dataclass(frozen=True)
class Servicing:
    """How one lender's and one deal's cash arrives, measured from monthly servicer reports."""
    # Share of contract interest, and of scheduled principal on loans under 90 days late, collected from
    # late loans. Santander Drive reports show interest collected at 88% to 95% of the contract rate on the pool.
    interest_on_late: float = 0.55
    entry: float = 1.0               # this deal's rate of falling late relative to the tier's norm
    default: float = 1.0             # this deal's rate of slipping to 90+ and being charged off, relative to the norm
    severity: float = 0.0            # added to the loss share on charge-off
    prepay: float = 1.0              # this deal's prepayment rate relative to the norm

    def with_(self, **changes) -> "Servicing":
        return replace(self, **changes)


def project(pool: Pool, rates: Rates, paths: Paths, servicing: Servicing = Servicing(), recent_defaults=None,
            first_period: float = 1.0) -> pd.DataFrame:
    """Monthly cash flows and balances for each month in `paths`.

    first_period: length of the first period in months, where a new deal's first collection period is
    longer than a month. Payments, prepayments and the chance of falling late in it are scaled up.

    recent_defaults: balances charged off in the months before the pool's date, newest first. Recoveries
    on them are still arriving and are added to the months ahead. Leave out for a pool at its cut-off date.

    Returns one row per month with collections, pool_start and pool_end (the waterfall's inputs) and
    their parts: interest, scheduled principal, prepayments, recoveries, defaults, net loss and the
    balances late.
    """
    r, s = rates, servicing
    age, remaining = pool.age.astype(int).copy(), pool.remaining.astype(float).copy()
    monthly = pool.rate / 12.0
    current, early, serious = pool.current.astype(float).copy(), pool.early.astype(float).copy(), pool.serious.astype(float).copy()
    lags = r.recovery_lags
    queue = np.zeros(len(lags))   # recoveries still to come, by months ahead
    if recent_defaults is not None:
        a0 = np.minimum(age, len(r.severity_by_age) - 1)
        weight = current + early + serious
        recovery_share = float((weight * (1.0 - r.severity_by_age[a0]) * np.exp(paths.price_gap[0] - pool.exposure)).sum() / weight.sum()) - s.severity
        for k, amount in enumerate(np.asarray(recent_defaults, float)[: len(lags) - 1], start=1):   # charged off k months ago
            queue[: len(lags) - k] += lags[k:] * amount * recovery_share
    exit_shift = np.zeros(len(paths)) if paths.exit_shift is None else paths.exit_shift
    last_age = len(r.entry_by_age) - 1
    rows = []
    for t in range(len(paths)):
        start = current.sum() + early.sum() + serious.sum()
        x = paths.price_gap[t]
        a = np.minimum(age, last_age)
        longer = first_period if t == 0 else 1.0
        entry = np.clip(longer * s.entry * r.entry_by_age[a] * pool.quality * np.exp(paths.entry_shift[t]), 0.0, 0.9)
        prepay = np.clip(longer * s.prepay * r.prepay_by_age[a] * np.exp(r.kappa * x), 0.0, 0.9)
        # A slowdown in exits keeps loans in the 30-89 stage longer, in both directions: fewer catch up and
        # fewer slip. Once a loan is 90+ days late the servicer's charge-off timetable applies as normal.
        cure_factor = np.exp(r.kappa * x + paths.cure_shift[t])
        slip_factor = s.default * np.exp(-r.omega * x + exit_shift[t])
        e_cure, e_slip = r.early_cure_by_age[a] * cure_factor * np.exp(exit_shift[t]), r.early_to_serious_by_age[a] * slip_factor
        e_off = r.early_charge_off * slip_factor
        e_scale = np.maximum(1.0, e_cure + e_slip + e_off)
        e_cure, e_slip, e_off = e_cure / e_scale, e_slip / e_scale, e_off / e_scale
        s_cure, s_back, s_off = r.serious_cure * cure_factor, r.serious_to_early * cure_factor, r.serious_charge_off
        s_scale = max(1.0, s_cure + s_back + s_off)
        s_cure, s_back, s_off = s_cure / s_scale, s_back / s_scale, s_off / s_scale
        severity = np.clip(1.0 - (1.0 - r.severity_by_age[a]) * np.exp(x - pool.exposure) + r.lgd_u_yoy * paths.unemployment_change[t] + s.severity, 0.0, 1.0)

        interest = longer * float((current * monthly).sum() + s.interest_on_late * ((early + serious) * monthly).sum())
        newly_late = current * entry
        staying = current - newly_late
        prepaid = staying * prepay
        staying = staying - prepaid
        # level payment: the principal part of this month's payment, as a share of the balance
        with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
            share = np.where(remaining > 1, np.where(monthly > 0, monthly / ((1.0 + monthly) ** remaining - 1.0), 1.0 / remaining), 1.0)
        share = np.clip(longer * share, 0.0, 1.0)
        scheduled = staying * share
        defaulted = early * e_off + serious * s_off
        cured = early * e_cure + serious * s_cure
        # loans under 90 days late that stay there are mostly a payment or two behind and still paying
        early_staying = early * (1.0 - e_cure - e_slip - e_off)
        late_principal = s.interest_on_late * early_staying * share
        current = staying - scheduled + cured
        early, serious = (early_staying - late_principal + newly_late + serious * s_back,
                          serious * (1.0 - s_cure - s_back - s_off) + early * e_slip)
        scheduled = scheduled + late_principal

        queue += lags * float((defaulted * (1.0 - severity)).sum())
        recovered = queue[0]
        queue = np.append(queue[1:], 0.0)

        age += 1
        remaining = np.maximum(remaining - 1.0, 1.0)
        end = current.sum() + early.sum() + serious.sum()
        rows.append({"collections": interest + float(scheduled.sum()) + float(prepaid.sum()) + recovered, "pool_start": start, "pool_end": end,
                     "interest": interest, "scheduled_principal": float(scheduled.sum()), "prepayments": float(prepaid.sum()),
                     "recoveries": recovered, "defaults": float(defaulted.sum()), "net_loss": float(defaulted.sum()) - recovered,
                     "late_balance": float(early.sum() + serious.sum()), "serious_balance": float(serious.sum()),
                     "severity": float((defaulted * severity).sum() / defaulted.sum()) if defaulted.sum() > 0 else float(np.mean(severity))})
    index = pd.period_range(pool.as_of + 1, periods=len(paths), freq="M")
    return pd.DataFrame(rows, index=index)
