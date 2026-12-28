"""Public history used to calibrate the closed-loop model.

Monthly drivers come from FRED; quarterly auto credit outcomes come from the
New York Fed's Household Debt and Credit workbook. See data/autoloop_public/SOURCE.txt.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "autoloop_public"
SUPPORT_START, SUPPORT_END = "2020-04", "2021-09"  # pandemic income support and forbearance


SLOW_EXITS_START = "2022-01"   # loan-level data show slower cures and charge-offs in deals issued from 2022


def used_supply() -> pd.Series:
    """Log of the stock of one- to five-year-old vehicles: average new-vehicle sales 12 to 60 months earlier.

    This supply was fixed by past sales, so it moves used-vehicle prices for
    reasons that have nothing to do with current demand.
    """
    sales = fred("TOTALSA")
    sales = sales.reindex(pd.period_range(sales.index.min(), sales.index.max(), freq="M")).interpolate()
    return np.log(sum(sales.shift(k) for k in range(12, 61)) / 49.0).dropna()


def fred(series: str) -> pd.Series:
    frame = pd.read_csv(DATA / "fred" / f"{series}.csv", parse_dates=["observation_date"])
    values = pd.to_numeric(frame[series], errors="coerce")
    return pd.Series(values.to_numpy(), index=pd.PeriodIndex(frame["observation_date"], freq="M"), name=series).dropna()


def _sheet(page: int, header_marker: str) -> pd.DataFrame:
    raw = pd.read_excel(DATA / "nyfed" / "HHD_C_Report_2026Q3.xlsx", sheet_name=f"Page {page} Data", header=None)
    header_row = next(i for i in range(len(raw)) if header_marker in [str(c).strip() for c in raw.iloc[i].tolist()])
    frame = raw.iloc[header_row + 1:].copy()
    frame.columns = ["quarter"] + [str(c).strip() for c in raw.iloc[header_row].tolist()[1:]]
    frame = frame[frame["quarter"].astype(str).str.match(r"^\d\d:Q[1-4]$")]

    def to_period(label: str) -> pd.Period:
        year = int(label[:2])
        return pd.Period(f"{1900 + year if year > 80 else 2000 + year}Q{label[-1]}", freq="Q")

    frame.index = pd.PeriodIndex([to_period(q) for q in frame["quarter"]], freq="Q")
    return frame.drop(columns="quarter").apply(pd.to_numeric, errors="coerce")


def quarterly_outcomes() -> pd.DataFrame:
    """Auto credit outcomes by quarter, from the New York Fed workbook."""
    balance = _sheet(3, "Auto Loan")["Auto Loan"] * 1000.0          # $ billions
    volume = _sheet(8, "<620")
    new_30 = _sheet(13, "AUTO")["AUTO"]                               # % of balance, annualised
    new_90 = _sheet(14, "AUTO")["AUTO"]
    stock_90 = _sheet(12, "AUTO")["AUTO"]                             # % of balance 90+ days delinquent
    return pd.DataFrame(
        {
            "auto_balance": balance,
            "originations": volume["TOTAL"],                          # $ billions per quarter
            "subprime_share": volume["<620"] / volume["TOTAL"],
            "new_delinquent_30": new_30,
            "new_delinquent_90": new_90,
            "delinquent_stock_90": stock_90,
        }
    ).dropna(how="all")


def borrower_condition() -> pd.Series:
    """Log of the borrower-condition index: delinquency relative to the 2017-2019 norm for the same
    lender, deal age, credit-score mix and season, from loan-level filings of six lender programmes.

    Built by run_autoloop_vintage_check.py; it starts in mid-2017, when the filings begin.
    """
    frame = pd.read_csv(ROOT / "data" / "autoloop_public" / "derived" / "borrower_condition.csv")
    return pd.Series(frame["log_index"].to_numpy(), index=pd.PeriodIndex(frame["month"], freq="M"), name="borrower_condition")


def monthly_drivers(start: str = "1994-01", end: str = "2026-09") -> pd.DataFrame:
    """Monthly inputs the model takes as given."""
    index = pd.period_range(start, end, freq="M")
    condition = borrower_condition().reindex(index)
    unemployment = fred("UNRATE").reindex(index).interpolate()  # one month was never published
    natural = fred("NROU").resample("M").ffill().reindex(index).ffill().bfill()
    inventory = fred("AISRSA").reindex(index).ffill().bfill()
    rate = fred("TERMCBAUTO48NS").reindex(index).interpolate().ffill().bfill()
    used, new, prices = fred("CUSR0000SETA02").reindex(index), fred("CUSR0000SETA01").reindex(index), fred("CPIAUCSL").reindex(index)
    support = ((index >= pd.Period(SUPPORT_START, "M")) & (index <= pd.Period(SUPPORT_END, "M"))).astype(float)
    slow_exits = (index >= pd.Period(SLOW_EXITS_START, "M")).astype(float)
    supply = used_supply().reindex(index)
    return pd.DataFrame(
        {
            "unemployment": unemployment,
            "unemployment_gap": unemployment - natural,
            "log_inventory": np.log(inventory / inventory.loc[:"2019-12"].median()),
            "real_rate_gap": (rate - 100 * np.log(prices / prices.shift(12))).pipe(lambda s: s - s.loc[:"2019-12"].mean()).bfill(),
            "support": support,
            "slow_exits": slow_exits,
            "log_used_supply": _detrend(supply, fit_until="2019-12").reindex(index).pipe(lambda g: g - g.loc[:"2019-12"].mean()),
            "log_used_vs_new": np.log(used / new),
            "cpi": prices,
            # zero (the norm) before the loan-level filings begin; `condition_observed` marks where it is measured
            "borrower_condition": condition.fillna(0.0),
            "condition_observed": condition.notna().astype(float),
        },
        index=index,
    )


def _detrend(series: pd.Series, fit_until: str | None = None) -> pd.Series:
    """Remove a straight-line trend, fitted on data up to `fit_until` if given."""
    clean = series.dropna()
    t = np.arange(len(clean), dtype=float)
    mask = np.ones(len(clean), bool) if fit_until is None else np.asarray(clean.index <= pd.Period(fit_until, clean.index.freq))
    slope, intercept = np.polyfit(t[mask], clean.to_numpy()[mask], 1)
    return pd.Series(clean.to_numpy() - (intercept + slope * t), index=clean.index)


def targets(start: str = "2004Q1", end: str = "2026Q3") -> pd.DataFrame:
    """What the model is fitted to, by quarter, each as a deviation the model can produce.

    price_gap        log used-vehicle CPI relative to new-vehicle CPI, less its pre-2020 straight-line trend
    entry            log of new 30+ day delinquent auto balances (annualised %), less its mean
    default          log of new 90+ day delinquent auto balances (annualised %), less its mean
    originations     log of real auto originations, less a straight-line trend
    subprime_share   log share of originations to scores below 620, less a straight-line trend
    loan_size        log real average amount financed on new car loans at finance companies, less its
                     pre-2020 straight-line trend (from 2008; missing before)
    delinquent_stock log share of auto balances 90+ days delinquent, less its mean
    """
    drivers = monthly_drivers()
    outcomes = quarterly_outcomes()
    cpi_q = drivers["cpi"].groupby(drivers.index.asfreq("Q")).mean()
    financed = fred("DTCTLVENANM")
    financed_q = financed.groupby(financed.index.asfreq("Q")).mean()
    price_q = drivers["log_used_vs_new"].groupby(drivers.index.asfreq("Q")).mean()
    frame = pd.DataFrame(
        {
            "price_gap": _detrend(price_q.loc["1994Q1":], fit_until="2019Q4"),
            "entry": np.log(outcomes["new_delinquent_30"]),
            "default": np.log(outcomes["new_delinquent_90"]),
            "originations": _detrend(np.log(outcomes["originations"] / cpi_q).dropna()),
            "subprime_share": _detrend(np.log(outcomes["subprime_share"]).dropna()),
            "loan_size": _detrend(np.log(financed_q / cpi_q).dropna(), fit_until="2019Q4"),
            "delinquent_stock": np.log(outcomes["delinquent_stock_90"]),
        }
    ).loc[start:end]
    for column in ("entry", "default", "delinquent_stock"):
        frame[column] -= frame[column].mean()
    frame["price_gap"] -= frame["price_gap"].loc[:"2019Q4"].mean()
    return frame
