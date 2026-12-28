"""Test the repossession-to-price equation against history.

    python run_autoloop_repo_test.py [--out outputs/autoloop_repo_test] [--quick]

1. Hold the repossession share of auction supply at a range of values, refit
   every other parameter each time, and see which share the data prefer.
2. Regress quarterly changes in used-vehicle prices on a repossession proxy
   directly, outside the model.
3. Compare the proxy's growth with the two published annual repossession counts.
"""
import os

# several runs at once otherwise fight over the linear-algebra library's threads
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

from autoloop import calibrate as cal
from autoloop import data, presets

SHARES = (0.0125, 0.125, 0.25, 0.35, 0.5, 0.75, 0.95)  # of forced supply; forced supply is 40% of auction units
_SETTINGS = {}


def _fit_at(frac: float) -> dict:
    if _SETTINGS.get("config"):
        settings = presets.configuration(_SETTINGS["config"])
        base = settings.pop("base")
        settings["fixed"] = {k: v for k, v in settings["fixed"].items() if k != "repo_frac"}
        fitter = cal.Fitter.build(base, **settings)
    else:
        fitter = cal.Fitter.build(presets.blended())
    mode, value = cal.find_mode(fitter, starts=_SETTINGS["starts"], maxiter=_SETTINGS["iters"], fixed={"repo_frac": frac})
    fit = fitter.fit_table(mode)
    held = set(fitter.fixed) | {"repo_frac"}
    z = cal.to_free({**mode, **{name: cal.FITTED[name][0] for name in held}})
    return {
        "repo_share_of_auction_units": frac * fitter.base.forced_share,
        "log_posterior": value,
        "log_likelihood": value - cal.log_prior(z, skip=held, priors=fitter.priors),
        "price_r2": fit.loc["price_gap", "r_squared"],
        "default_r2": fit.loc["default", "r_squared"],
        "c_u": mode["c_u"], "c_a": mode["c_a"], "c_n": mode["c_n"], "eps": mode["eps"], "theta1": mode["theta1"],
        "price_elasticity_to_repos": -frac * fitter.base.forced_share / (mode["eps"] + (1 - fitter.base.forced_share) * fitter.base.eta),
    }


def _init(settings):
    _SETTINGS.update(settings)


def ols(y, columns):
    x = np.column_stack([np.ones(len(y))] + list(columns.values()))
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    resid = y - x @ beta
    cov = np.linalg.inv(x.T @ x) * resid.var(ddof=x.shape[1])
    table = pd.DataFrame({"coefficient": beta, "std_error": np.sqrt(np.diag(cov))}, index=["intercept"] + list(columns))
    table.attrs["r_squared"] = 1 - resid.var() / y.var()
    return table


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=Path("outputs/autoloop_repo_test"))
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--config", choices=presets.CONFIGURATIONS, help="a named configuration from autoloop.presets")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 220)
    settings = {"starts": 1, "iters": 200} if args.quick else {"starts": 2, "iters": 3500}
    settings["config"] = args.config

    # 1. which repossession share do the data prefer?
    with Pool(args.workers, initializer=_init, initargs=(settings,)) as pool:
        profile = pd.DataFrame(pool.map(_fit_at, SHARES))
    profile["log_likelihood_vs_best"] = profile["log_likelihood"] - profile["log_likelihood"].max()
    print("Repossession share held fixed, everything else refitted:")
    print(profile.round(3).to_string(index=False))

    # 2. direct regression, outside the model
    drivers = data.monthly_drivers()
    outcomes = data.quarterly_outcomes()
    quarter = drivers.index.asfreq("Q")
    cpi = drivers["cpi"].groupby(quarter).mean()
    price = data.targets()["price_gap"]
    # dollars newly 90+ days late, in constant prices: a stand-in for vehicles heading to repossession
    proxy = np.log(outcomes["new_delinquent_90"] / 100 * outcomes["auto_balance"] / cpi)
    frame = pd.DataFrame(
        {
            "d_price": price.diff(),
            "d_repos": proxy.diff(),
            "d_repos_lag1": proxy.diff().shift(1),
            "d_repos_lag2": proxy.diff().shift(2),
            "d_inventory": drivers["log_inventory"].groupby(quarter).mean().diff(),
            "d_unemployment": drivers["unemployment_gap"].groupby(quarter).mean().diff(),
            "support": drivers["support"].groupby(quarter).mean(),
        }
    ).dropna()
    columns = ["d_repos", "d_repos_lag1", "d_repos_lag2", "d_inventory", "d_unemployment", "support"]
    full = ols(frame["d_price"].to_numpy(), {c: frame[c].to_numpy() for c in columns})
    before = frame.loc[:"2019Q4"]
    early = ols(before["d_price"].to_numpy(), {c: before[c].to_numpy() for c in columns[:-1]})
    total = full.loc[["d_repos", "d_repos_lag1", "d_repos_lag2"], "coefficient"].sum()
    total_early = early.loc[["d_repos", "d_repos_lag1", "d_repos_lag2"], "coefficient"].sum()
    print(f"\nQuarterly change in the used-price gap on changes in the repossession proxy ({len(frame)} quarters, R2 {full.attrs['r_squared']:.2f}):")
    print(full.round(4).to_string())
    print(f"Sum of the three repossession coefficients: {total:.3f} (2004-2019 only: {total_early:.3f}, R2 {early.attrs['r_squared']:.2f}).")
    print("A negative sum means more repossessions go with lower prices. Standard errors ignore persistence.")

    # 3. the proxy against the two published counts (Cox Automotive estimates, from press reports)
    annual = (outcomes["new_delinquent_90"] / 100 * outcomes["auto_balance"] / cpi).groupby(lambda p: p.year).mean()
    print(f"\nRepossession proxy growth: 2022 to 2023 {100 * (annual[2023] / annual[2022] - 1):.0f}%, "
          f"2022 to 2024 {100 * (annual[2024] / annual[2022] - 1):.0f}%. "
          "Published estimates of repossession counts: +23% and +43% (derived from +16% for 2023-24 and +43% for 2022-24).")

    profile.to_csv(args.out / "repo_share_profile.csv", index=False)
    full.to_csv(args.out / "direct_regression.csv")
    early.to_csv(args.out / "direct_regression_to_2019.csv")
    print(f"\nWrote results to {args.out}")


if __name__ == "__main__":
    main()
