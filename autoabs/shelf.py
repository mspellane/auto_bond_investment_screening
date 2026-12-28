"""A lender's earlier deals as the basis for reviewing a new one.

A new deal has no reports of its own. What its loans will do is judged from the lender's earlier pools:
how their loans compared with this one's when each deal was issued, and how they went on to perform.

    start_file        the earliest loan-level file that sits on a deal's reported history
    load_deal         an earlier deal: its loans at the start, and its history from the lender's static pool tables
    fit_mix           how the chance of falling late varies with a loan's terms and its borrower's score
    mix_index         a pool's chance of falling late relative to the lender's average loan
    interest_paid     the share of contract interest collected from loans that are late, and from the rest
    calibrate         a deal's own levels, from its history
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import pool as pl
from . import scenario

AGE_BANDS = (3, 6, 12, 24, 36)          # loan age in months: the chance of falling late changes over a loan's life
FEATURES = ("score", "no_score", "rate", "loan_to_value", "payment_to_income", "term", "new_vehicle", "amount")


def start_file(folder: Path, history: pd.DataFrame, search: int = 6) -> tuple[Path, int] | None:
    """The earliest loan-level file that sits on a deal's reported history, and the month of its life it shows.

    A lender files one or two files of a preliminary pool before a deal closes, so the first files do not
    describe the deal. A file is taken to be the deal's when its balance, as a share of the cut-off pool,
    and the share of it 31 or more days late both match the lender's static pool tables at some month.

    history: the deal's rows of those tables, indexed by months seasoned.
    """
    reported_late = history["late_31_60"] + history["late_61_90"] + history["late_91_plus"]
    for path in sorted(folder.glob("*.parquet"))[:search]:
        t = pd.read_parquet(path, columns=["reportingPeriodActualEndBalanceAmount", "zeroBalanceCode", "currentDelinquencyStatus"])
        balance = t["reportingPeriodActualEndBalanceAmount"].fillna(0.0)
        open_ = t["zeroBalanceCode"].isna() & (balance > 0)
        share = 100.0 * float(balance[open_].sum()) / float(history["pool_balance"].iloc[0])
        late = 100.0 * float(balance[open_ & (t["currentDelinquencyStatus"].fillna(0) >= 31)].sum()) / float(balance[open_].sum())
        month = int((history["pool_factor"] - share).abs().idxmin())
        if abs(history.loc[month, "pool_factor"] - share) < 0.05 and abs(reported_late.loc[month] - late) < 0.15:
            return path, month
    return None


def loan_features(tape: pd.DataFrame) -> pd.DataFrame:
    """What is known about each loan when it is made, scaled so that zero is a typical loan of this kind."""
    score = pd.to_numeric(tape["obligorCreditScore"], errors="coerce")
    value = tape["vehicleValueAmount"].where(tape["vehicleValueAmount"] > 0)
    return pd.DataFrame({
        "score": ((score.fillna(580.0) - 580.0) / 50.0).clip(-3, 3),
        "no_score": score.isna().astype(float),
        "rate": ((tape["originalInterestRatePercentage"].fillna(0.21) - 0.21) / 0.04).clip(-3, 3),
        "loan_to_value": (((tape["originalLoanAmount"] / value).fillna(1.15) - 1.15) / 0.2).clip(-3, 3),
        "payment_to_income": ((tape["paymentToIncomePercentage"].fillna(0.11) - 0.11) / 0.04).clip(-3, 3),
        "term": ((tape["originalLoanTerm"].fillna(72.0) - 72.0) / 6.0).clip(-4, 3),
        "new_vehicle": (tape["vehicleNewUsedCode"].astype(str) == "1").astype(float),
        "amount": np.log(tape["originalLoanAmount"].clip(3000.0, 90000.0) / 22000.0),
    }, index=tape.index)


def _logistic(x: np.ndarray, y: np.ndarray, steps: int = 30) -> np.ndarray:
    """Coefficients of a logistic regression, by Newton's method."""
    beta = np.zeros(x.shape[1])
    beta[0] = np.log(y.mean() / (1.0 - y.mean()))
    for _ in range(steps):
        p = 1.0 / (1.0 + np.exp(-(x @ beta)))
        w = p * (1.0 - p)
        step = np.linalg.solve((x * w[:, None]).T @ x + 1e-8 * np.eye(x.shape[1]), x.T @ (y - p))
        beta += step
        if np.abs(step).max() < 1e-7:
            break
    return beta


def fit_mix(panels: dict[str, Path], sample: int = 250_000, seed: int = 5) -> dict:
    """How the monthly chance of a paying loan falling 30 days late varies with the loan's own terms.

    Fitted on loan-months from several deals with an effect for each deal and each year, and for loan
    age, so the coefficients compare loans within the same deal at the same time and age.
    """
    from autoloop import loan_transitions as lt

    rng = np.random.default_rng(seed)
    parts = []
    for name, folder in panels.items():
        panel = lt.load_deal(folder)
        nxt = panel.groupby("assetNumber")[["condition", "month"]].shift(-1)
        consecutive = (nxt["month"] - panel["month"]).apply(lambda d: getattr(d, "n", np.nan)) == 1
        rows = panel[(panel["condition"] == lt.CURRENT) & consecutive & (panel["age"] >= 0)]
        late = (nxt.loc[rows.index, "condition"] == lt.DELINQUENT).astype(float)
        take = rng.choice(len(rows), min(sample, len(rows)), replace=False)
        rows, late = rows.iloc[take], late.iloc[take]
        x = loan_features(rows)
        x["fell_late"], x["deal"], x["year"], x["age"] = late.to_numpy(), name, rows["month"].dt.year.to_numpy(), rows["age"].to_numpy()
        parts.append(x)
        del panel
    data = pd.concat(parts, ignore_index=True)
    design = [np.ones(len(data))] + [data[f].to_numpy(float) for f in FEATURES]
    names = ["constant", *FEATURES]
    for k, edge in enumerate(AGE_BANDS):
        design.append((data["age"] > edge).to_numpy(float))
        names.append(f"age_over_{edge}")
    for deal in sorted(data["deal"].unique())[1:]:
        design.append((data["deal"] == deal).to_numpy(float))
        names.append(f"deal_{deal}")
    for year in sorted(data["year"].unique())[1:]:
        design.append((data["year"] == year).to_numpy(float))
        names.append(f"year_{year}")
    beta = _logistic(np.column_stack(design), data["fell_late"].to_numpy())
    fitted = dict(zip(names, (float(b) for b in beta)))
    return {"coefficients": {f: fitted[f] for f in FEATURES}, "loan_months": int(len(data)), "monthly_rate": float(data["fell_late"].mean()),
            "all": fitted}


def mix_index(tape: pd.DataFrame, mix: dict) -> float:
    """A pool's chance of falling late relative to a pool of typical loans, weighted by balance."""
    balance = tape["reportingPeriodActualEndBalanceAmount"].fillna(0.0).to_numpy()
    features = loan_features(tape)
    relative = np.exp(sum(mix["coefficients"][f] * features[f].to_numpy() for f in FEATURES))
    return float((balance * relative).sum() / balance.sum()) / mix.get("reference", 1.0)


@dataclass
class ShelfDeal:
    name: str
    pool: pl.Pool                 # the loans in the start file
    actual: pd.DataFrame          # by month after the start file, as shares of the start pool
    months_before: int            # months of the deal's life already past at the start file
    mix: float                    # chance of falling late relative to the lender's average pool
    restricted: bool              # the lender's selection that leaves out its strongest borrowers
    score: float


def load_deal(name: str, folder: Path, static: pd.DataFrame, national: scenario.National, mix: dict | None = None) -> ShelfDeal | None:
    """An earlier deal: its loans in the earliest file that sits on its history, and that history afterwards.

    static: the lender's static pool tables, one row per deal and month seasoned, in percent of the
    cut-off pool (cumulative gross and net loss, pool factor) or of the pool then outstanding (lateness).
    Returns None if no file of the deal can be placed on its history.
    """
    history = static[static["deal"] == name].sort_values("month").set_index("month")
    found = start_file(folder, history)
    if found is None:
        return None
    path, before = found
    tape = pd.read_parquet(path)
    pool = pl.from_tape(tape, exposure=national.exposure)
    base, later = history.loc[before], history.loc[before + 1:]
    actual = pd.DataFrame({
        "pool_factor": (later["pool_factor"] / base["pool_factor"]).to_numpy(),
        "cum_default": ((later["cum_gross_loss"] - base["cum_gross_loss"]) / base["pool_factor"]).to_numpy(),
        "cum_net_loss": ((later["cum_net_loss"] - base["cum_net_loss"]) / base["pool_factor"]).to_numpy(),
        "late_share": ((later["late_31_60"] + later["late_61_90"] + later["late_91_plus"]) / 100.0).to_numpy(),
    }, index=pd.period_range(pool.as_of + 1, periods=len(later), freq="M"))
    score = pd.to_numeric(tape["obligorCreditScore"], errors="coerce")
    weight = tape["reportingPeriodActualEndBalanceAmount"].fillna(0.0)
    return ShelfDeal(name=name, pool=pool, actual=actual, months_before=before, mix=1.0 if mix is None else mix_index(tape, mix),
                     restricted=bool(history["restricted_selection"].iloc[0]), score=float((score * weight)[score.notna()].sum() / weight[score.notna()].sum()))


def interest_paid(folder: Path, every: int = 3, skip: int = 3) -> dict:
    """Interest collected as a share of contract interest, by whether the loan was 30 or more days late at the start of the month.

    Read from pairs of consecutive monthly files. The engine takes loans under 30 days late to pay all
    their interest, so the figure it needs for late loans is the one that gives the right total:
    `engine_share` = the share collected from late loans, less the shortfall on the others spread over the late ones.
    """
    files = sorted(folder.glob("*.parquet"))
    totals = np.zeros(4)   # contract and collected interest: loans not late, then loans late
    for k in range(skip + 1, len(files), every):      # the first files are of a preliminary pool
        before = pd.read_parquet(files[k - 1], columns=["assetNumber", "currentDelinquencyStatus", "reportingPeriodEndingDate"])
        now = pd.read_parquet(files[k], columns=["assetNumber", "reportingPeriodBeginningLoanBalanceAmount", "originalInterestRatePercentage",
                                                 "actualInterestCollectedAmount", "reportingPeriodEndingDate"])
        month = lambda t: pd.to_datetime(t["reportingPeriodEndingDate"].iloc[0], format="%m-%d-%Y").to_period("M")
        if (month(now) - month(before)).n != 1:
            continue
        status = before.drop_duplicates("assetNumber").set_index("assetNumber")["currentDelinquencyStatus"]
        late = (now["assetNumber"].map(status).fillna(0) >= 30).to_numpy()
        contract = (now["reportingPeriodBeginningLoanBalanceAmount"].fillna(0.0) * now["originalInterestRatePercentage"].fillna(0.0) / 12.0).to_numpy()
        collected = now["actualInterestCollectedAmount"].fillna(0.0).to_numpy()
        totals += [contract[~late].sum(), collected[~late].sum(), contract[late].sum(), collected[late].sum()]
    on_time, late_share = totals[1] / totals[0], totals[3] / totals[2]
    return {"on_time": float(on_time), "late": float(late_share), "engine_share": float(late_share - (1.0 - on_time) * totals[0] / totals[2]),
            "late_share_of_contract_interest": float(totals[2] / (totals[0] + totals[2]))}


def calibrate(deal: ShelfDeal, rates: pl.Rates, paths: pl.Paths, months: int | None = None, start: pl.Servicing = pl.Servicing()) -> pl.Servicing | None:
    """A deal's own levels from its first `months` months of history (all of it if not given).

    Falling late, prepayment and the loss share on charge-off are set from the deal's history; the share of
    interest paid by late loans is kept as given. Returns None where the history is too short to pin them down.
    """
    months = len(deal.actual) if months is None else months
    short = pl.Paths(paths.price_gap[:months], paths.unemployment_change[:months], paths.entry_shift[:months], paths.cure_shift[:months],
                     None if paths.exit_shift is None else paths.exit_shift[:months])
    servicing = start
    try:
        for _ in range(2):    # interest collected depends a little on the other levels, so settle them together
            assumed = deal.actual.iloc[:months].assign(interest=pl.project(deal.pool, rates, short, servicing)["interest"].to_numpy())
            servicing = scenario.calibrate_deal(deal.pool, rates, paths, assumed, months, start=servicing).with_(interest_on_late=start.interest_on_late)
    except ValueError:
        return None
    return servicing


def project(deal: ShelfDeal, rates: pl.Rates, paths: pl.Paths, servicing: pl.Servicing) -> pd.DataFrame:
    """The deal's history as the engine reproduces it, in the same form as `deal.actual`."""
    flows = pl.project(deal.pool, rates, paths, servicing)
    cut = deal.pool.balance
    return pd.DataFrame({"pool_factor": flows["pool_end"] / cut, "cum_default": flows["defaults"].cumsum() / cut,
                         "cum_net_loss": flows["net_loss"].cumsum() / cut, "late_share": flows["late_balance"] / flows["pool_end"],
                         "interest": flows["interest"]}).set_axis(deal.actual.index[: len(flows)])
