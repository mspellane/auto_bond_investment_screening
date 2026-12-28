"""Measure the borrower block from loan-level data and re-test stability.

    SEC_USER_AGENT="<contact>" python -m autoloop.loan_level <panel folder>   # download step, about 30 minutes
    python run_autoloop_loan_level.py <panel folder> [--out outputs/autoloop_loan_level]

Reads the reduced monthly loan files for the four deals in autoloop.loan_level.DEALS,
measures entry, cure, default, prepayment, severity and repossession, relates them
to used-vehicle prices over time, and re-runs the stability analysis with measured values.
"""
import argparse
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from autoloop import calibrate as cal
from autoloop import data
from autoloop import loan_transitions as lt
from autoloop import stability as st
from autoloop.loan_level import DEALS
from autoloop.model import Model, Params

MAX_AGE = 60        # seasoning is fitted on loans up to this age
MIN_LOANS = 500     # per age or month, for a rate to count


def fit_seasoning(by_age: pd.DataFrame) -> tuple[float, int]:
    """Peak monthly entry rate and its age, for the model's rise-then-decay seasoning shape."""
    use = by_age[(by_age.index <= MAX_AGE) & (by_age["loans_current"] >= MIN_LOANS)]
    ages, rate, weight = use.index.to_numpy(float), use["entry"].to_numpy(), use["loans_current"].to_numpy(float)
    best = (np.inf, 0.0, 12)
    for peak in range(4, 49):
        shape = (np.maximum(ages, 0.5) / peak) * np.exp(1.0 - np.maximum(ages, 0.5) / peak)
        level = (weight * shape * rate).sum() / (weight * shape * shape).sum()
        error = (weight * (rate - level * shape) ** 2).sum()
        if error < best[0]:
            best = (error, float(level), peak)
    return best[1], best[2]


def ols(y: np.ndarray, columns: dict[str, np.ndarray]) -> pd.DataFrame:
    x = np.column_stack([np.ones(len(y))] + list(columns.values()))
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    resid = y - x @ beta
    cov = np.linalg.inv(x.T @ x) * resid.var(ddof=x.shape[1])
    return pd.DataFrame({"coefficient": beta, "std_error": np.sqrt(np.diag(cov))}, index=["intercept"] + list(columns))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("panel", type=Path)
    parser.add_argument("--out", type=Path, default=Path("outputs/autoloop_loan_level"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 220)

    drivers = data.monthly_drivers()
    price_gap = data._detrend(drivers["log_used_vs_new"], fit_until="2019-12")
    price_gap = price_gap - price_gap.loc[:"2019-12"].mean()

    summaries, age_tables, month_tables, losses = [], {}, [], []
    for label, (_, tier) in DEALS.items():
        folder = args.panel / label.replace(" ", "_")
        panel = lt.load_deal(folder)
        moves = lt.transitions(panel)
        summaries.append(lt.summarise_deal(label, panel))
        age_tables[label] = lt.rates_by(moves, "age")
        monthly = lt.rates_by(moves, "month").assign(deal=label, tier=tier)
        month_tables.append(monthly.reset_index())
        off = lt.charge_offs(panel).assign(deal=label, tier=tier)
        losses.append(off)
        print(f"{label}: {panel['assetNumber'].nunique():,} loans, {panel['month'].nunique()} months", flush=True)
    summary = pd.DataFrame(summaries).set_index("deal")
    months = pd.concat(month_tables, ignore_index=True)
    losses = pd.concat(losses)
    print("\nBy deal:")
    print(summary.T.to_string())

    # --- borrower parameters by tier
    tiers = {}
    for tier in ("prime", "subprime"):
        labels = [l for l, (_, t) in DEALS.items() if t == tier]
        pooled = pd.concat([age_tables[l] for l in labels])
        weight = pooled["loans_current"]
        by_age = pd.DataFrame({"loans_current": weight.groupby(level=0).sum(),
                               "entry": (pooled["entry"] * weight).groupby(level=0).sum() / weight.groupby(level=0).sum()})
        peak_rate, peak_age = fit_seasoning(by_age)
        rows = summary[summary["tier"] == tier]
        off = lt.seasoned_losses(losses[losses["tier"] == tier])
        lag = (off["months_delinquent_to_proceeds"] - off["months_delinquent_to_charge_off"]).dropna()
        tiers[tier] = {
            "entry_peak": peak_rate,
            "seasoning_peak": peak_age,
            "cure": float(rows["cure_monthly"].mean()),
            "default_rate": float(rows["default_monthly_from_delinquent"].mean()),
            "prepay": float(rows["prepay_monthly"].mean()),
            "lgd0": float(off["net_loss"].sum() / off["balance_before"].sum()),
            "repossessed_share_of_charge_offs": float(rows["repossessed_share_of_charge_offs"].mean()),
            "median_months_charge_off_to_proceeds": float(lag.median()),
            "share_proceeds_within_0_1_2_3_months": [float((lag == k).mean()) for k in range(4)],
        }
    table = pd.DataFrame(tiers)
    guess = Params()
    table["earlier_guess"] = [guess.entry_peak, guess.seasoning_peak, guess.cure, guess.default_rate, guess.prepay, guess.lgd0, np.nan, np.nan, None]
    print("\nMeasured borrower parameters (monthly rates):")
    print(table.to_string())

    # --- do prices show up in default, cure or severity over time?
    monthly = months[(months["loans_delinquent"] >= MIN_LOANS)].copy()
    monthly["price_gap"] = price_gap.reindex(pd.PeriodIndex(monthly["month"], freq="M")).to_numpy()
    monthly["unemployment_gap"] = drivers["unemployment_gap"].reindex(pd.PeriodIndex(monthly["month"], freq="M")).to_numpy()
    monthly["support"] = drivers["support"].reindex(pd.PeriodIndex(monthly["month"], freq="M")).to_numpy()
    monthly = monthly.dropna(subset=["price_gap", "unemployment_gap"])
    deal_dummies = {f"deal: {d}": (monthly["deal"] == d).to_numpy(float) for d in list(DEALS)[1:]}
    regressions = {}
    for outcome in ("default", "cure", "entry", "prepay"):
        y = np.log(monthly[outcome].clip(lower=1e-5).to_numpy())
        regressions[outcome] = ols(y, {"price_gap": monthly["price_gap"].to_numpy(), "unemployment_gap": monthly["unemployment_gap"].to_numpy(),
                                       "pandemic_support": monthly["support"].to_numpy(), **deal_dummies})
    print("\nLog monthly rate on the used-price gap, unemployment gap and pandemic support, with deal effects "
          f"({len(monthly)} deal-months):")
    effects = pd.DataFrame({name: reg.loc[["price_gap", "unemployment_gap", "pandemic_support"], "coefficient"] for name, reg in regressions.items()})
    errors = pd.DataFrame({name: reg.loc[["price_gap", "unemployment_gap", "pandemic_support"], "std_error"] for name, reg in regressions.items()})
    print(effects.round(3).to_string())
    print("standard errors (not adjusted for persistence, so too small):")
    print(errors.round(3).to_string())

    losses = lt.seasoned_losses(losses).copy()
    losses["quarter"] = losses["charge_off_month"].dt.asfreq("Q")
    by_quarter = losses.groupby(["deal", "quarter"]).agg(loans=("net_loss", "size"), net_loss=("net_loss", "sum"), balance=("balance_before", "sum")).reset_index()
    by_quarter = by_quarter[by_quarter["loans"] >= 100]
    by_quarter["severity"] = by_quarter["net_loss"] / by_quarter["balance"]
    gap_q = price_gap.groupby(price_gap.index.asfreq("Q")).mean()
    by_quarter["price_gap"] = gap_q.reindex(pd.PeriodIndex(by_quarter["quarter"], freq="Q")).to_numpy()
    by_quarter = by_quarter.dropna()
    sev = ols(by_quarter["severity"].to_numpy(), {"price_gap": by_quarter["price_gap"].to_numpy(),
                                                   **{f"deal: {d}": (by_quarter["deal"] == d).to_numpy(float) for d in list(DEALS)[1:]}})
    slope = float(sev.loc["price_gap", "coefficient"])
    print(f"\nSeverity on the used-price gap ({len(by_quarter)} deal-quarters): {slope:.3f} per unit of log price "
          f"(standard error {sev.loc['price_gap', 'std_error']:.3f}). "
          "The model's structural form implies about -(1 - severity); the Fed's coefficient on yearly price change is -0.21.")

    # --- stability with measured borrower parameters
    best = json.loads(Path("outputs/autoloop_calibration/best_fit.json").read_text())["full_sample"]
    fitted = {name: best[name] for name in cal.MODEL_FIELDS}
    omega_hat = max(0.0, -float(effects.loc["price_gap", "default"]))
    kappa_hat = max(0.0, float(effects.loc["price_gap", "cure"]))
    rows = []
    for label, borrower in [("earlier guesses", {}), ("prime, measured", tiers["prime"]), ("subprime, measured", tiers["subprime"])]:
        fields = {k: borrower[k] for k in ("entry_peak", "seasoning_peak", "cure", "default_rate", "prepay", "lgd0") if k in borrower}
        if "seasoning_peak" in fields:
            fields["seasoning_peak"] = int(fields["seasoning_peak"])
        for links, extra in [("links off", {}), ("with measured price links", {"omega": omega_hat, "kappa": kappa_hat})]:
            params = replace(Params(), **fitted, **fields, **extra)
            model = Model(params)
            result = st.analyse(model)
            limit = st.threshold(params, "theta1", 0.0, 500.0)
            rows.append({"borrower block": label, "price links": links, "annual loss rate": model.loss_bar,
                         "regime": result.regime, "half-life, months": result.half_life_months,
                         "cycle, years": result.period_months / 12 if result.oscillates else np.nan,
                         "lender reaction / threshold": fitted["theta1"] / limit if limit else np.nan})
    regime = pd.DataFrame(rows)
    print(f"\nStability with the calibrated loop parameters (measured price links: default {omega_hat:.2f}, cure {kappa_hat:.2f}):")
    print(regime.round(3).to_string(index=False))

    summary.to_csv(args.out / "by_deal.csv")
    table.to_csv(args.out / "borrower_parameters.csv")
    pd.concat({k: v for k, v in age_tables.items()}).to_csv(args.out / "rates_by_age.csv")
    months.to_csv(args.out / "rates_by_month.csv", index=False)
    by_quarter.to_csv(args.out / "severity_by_quarter.csv", index=False)
    pd.concat(regressions).to_csv(args.out / "price_regressions.csv")
    regime.to_csv(args.out / "stability_with_measured_parameters.csv", index=False)
    (args.out / "measured.json").write_text(json.dumps({"tiers": tiers, "omega": omega_hat, "kappa": kappa_hat, "severity_slope": slope}, indent=1))
    print(f"\nWrote results to {args.out}")


if __name__ == "__main__":
    main()
