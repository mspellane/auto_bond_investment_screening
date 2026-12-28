"""Backtest the loan-pool engine on four Santander Drive deals, against their monthly servicer reports.

    python run_autoabs_backtest.py <first-month folder> [--config condition] [--out outputs/autoabs_backtest]

1. Each deal's loans at its cut-off date run forward at the tier's normal rates, with nothing fitted.
2. The lender's response to the borrower-condition index, measured on the reports: fitted to all four
   deals, and as a holdout fitted to the two older deals and scored on the two newer.
3. The forward-projection test: set a deal's own levels from its first ten months of reports, project
   the rest of its life on the realised path, and compare with what happened.
4. With --snapshots: the same test started from a loan file 6, 12, 18 or 24 months into the deal.
"""
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from autoabs import pool as pl
from autoabs import scenario, today

INK, INK2, GRID, AXIS, BLUE, ORANGE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#257de0", "#f47230"
DEALS = (2022, 2024, 2025, 2026)
CALIBRATE_MONTHS = 10


def actual(year: int) -> pd.DataFrame:
    reports = pd.read_csv(f"data/autoabs_public/sdart_{year}_1_servicer_reports.csv", parse_dates=["payment_date", "period_end"])
    return today.performance(reports)


def tidy(flows: pd.DataFrame, cut: float) -> pd.DataFrame:
    return pd.DataFrame({"pool_factor": flows["pool_end"] / cut, "cum_default": flows["defaults"].cumsum() / cut,
                         "cum_net_loss": flows["net_loss"].cumsum() / cut, "late_share": flows["late_balance"] / flows["pool_end"],
                         "interest": flows["interest"], "collections": flows["collections"]})


def score(model: pd.DataFrame, a: pd.DataFrame, skip: int = 8) -> dict:
    keep = np.arange(len(a)) >= skip
    out = {}
    for column in ("late_share", "cum_default", "cum_net_loss"):
        gap = np.log(model[column].to_numpy()[keep] / a[column].to_numpy()[keep])
        out[column + "_typical_gap"] = float(np.sqrt(np.mean(gap ** 2)))
    out["final_default_ratio"] = float(model["cum_default"].iloc[-1] / a["cum_default"].iloc[-1])
    out["final_net_loss_ratio"] = float(model["cum_net_loss"].iloc[-1] / a["cum_net_loss"].iloc[-1])
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("first_months", type=Path)
    parser.add_argument("--config", default="condition")
    parser.add_argument("--snapshots", type=Path, help="folder of later loan files by deal, for the test that starts part-way through a deal's life")
    parser.add_argument("--out", type=Path, default=Path("outputs/autoabs_backtest"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 230)

    national = scenario.National.load(args.config)
    rates = national.rates("subprime")
    pools, actuals = {}, {}
    for year in DEALS:
        tape = pd.read_parquet(args.first_months / f"Santander_Drive_Auto_Receivables_Trust_{year}-1.parquet")
        pools[year] = pl.from_tape(tape, exposure=national.exposure)
        actuals[year] = actual(year)

    def run(year: int, response: scenario.Response, servicing: pl.Servicing = pl.Servicing()) -> pd.DataFrame:
        pool, a = pools[year], actuals[year]
        flows = pl.project(pool, rates, national.deal_paths(pool.as_of + 1, len(a), response), servicing)
        return tidy(flows, pool.balance).set_axis(a.index)

    # 1 and 2: nothing fitted, then the lender's response to borrower condition
    none = scenario.Response()
    fitted = scenario.fit_response(national, rates, pools, actuals)
    older = scenario.fit_response(national, rates, {y: pools[y] for y in (2022, 2024)}, {y: actuals[y] for y in (2022, 2024)})
    print(f"Lender response to the borrower-condition index: entry {fitted.entry:.2f}, exit slowdown {fitted.exit:.2f} (all four deals); "
          f"entry {older.entry:.2f}, exit slowdown {older.exit:.2f} (2022 and 2024 deals only)")
    rows = []
    for year in DEALS:
        for label, response in (("normal rates, nothing fitted", none), ("with lender response, all four deals", fitted),
                                ("with lender response, fitted on 2022 and 2024", older)):
            rows.append({"deal": f"{year}-1", "months": len(actuals[year]), "version": label, **score(run(year, response), actuals[year])})
    unfitted = pd.DataFrame(rows)
    print("\n1 and 2. From the cut-off date with no deal-specific fitting (typical gap is in log points, from month 9 on):")
    print(unfitted.round(3).to_string(index=False))

    # 3: calibrate on the first ten months, project the rest
    rows, paths = [], {}
    for year in DEALS:
        pool, a = pools[year], actuals[year]
        if len(a) <= CALIBRATE_MONTHS:
            continue
        deal_paths = national.deal_paths(pool.as_of + 1, len(a), older if year in (2025, 2026) else fitted)
        servicing = scenario.calibrate_deal(pool, rates, deal_paths, a, CALIBRATE_MONTHS)
        m = tidy(pl.project(pool, rates, deal_paths, servicing), pool.balance).set_axis(a.index)
        paths[year] = (a, m, run(year, none))
        for at in sorted({18, 24, 30, 36, len(a)}):
            if at <= len(a):
                rows.append({"deal": f"{year}-1", "month": at, "pool_factor": a["pool_factor"].iloc[at - 1], "pool_factor_projected": m["pool_factor"].iloc[at - 1],
                             "cum_default": 100 * a["cum_default"].iloc[at - 1], "cum_default_projected": 100 * m["cum_default"].iloc[at - 1],
                             "cum_net_loss": 100 * a["cum_net_loss"].iloc[at - 1], "cum_net_loss_projected": 100 * m["cum_net_loss"].iloc[at - 1],
                             "entry_level": servicing.entry, "severity_added": servicing.severity, "prepay_level": servicing.prepay,
                             "interest_on_late": servicing.interest_on_late})
    projected = pd.DataFrame(rows)
    projected["net_loss_ratio"] = projected["cum_net_loss_projected"] / projected["cum_net_loss"]
    print(f"\n3. Levels set from each deal's first {CALIBRATE_MONTHS} months, then projected on the realised path (cumulative figures are % of the cut-off pool):")
    print(projected.round(3).to_string(index=False))

    # 4: start part-way through a deal's life, as a projection made today must
    if args.snapshots:
        rows = []
        for year in DEALS:
            name = f"Santander_Drive_Auto_Receivables_Trust_{year}-1"
            a = actuals[year]
            reports = pd.read_csv(f"data/autoabs_public/sdart_{year}_1_servicer_reports.csv", parse_dates=["period_end"])
            reports.index = pd.PeriodIndex(reports["period_end"], freq="M")
            for path in sorted((args.snapshots / name).glob("*.parquet")):
                snap = pl.from_tape(pd.read_parquet(path), exposure=national.exposure)
                if snap.as_of not in a.index or snap.as_of >= a.index[-1]:
                    continue
                upto = list(a.index).index(snap.as_of) + 1
                if upto not in (6, 12, 18, 24):
                    continue
                history_paths = national.deal_paths(pools[year].as_of + 1, len(a), fitted)
                servicing = scenario.calibrate_deal(pools[year], rates, history_paths, a, upto)
                after = reports.loc[snap.as_of + 1:]
                recent = reports.loc[:snap.as_of, "defaults_in_period"].fillna(0).to_numpy()[::-1]
                flows = pl.project(snap, rates, national.deal_paths(snap.as_of + 1, len(after), fitted), servicing, recent_defaults=recent)
                cut = pools[year].balance
                rows.append({"deal": f"{year}-1", "from_month": upto, "months_ahead": len(after),
                             "defaults_projected": 100 * flows["defaults"].sum() / cut, "defaults_actual": 100 * after["defaults_in_period"].sum() / cut,
                             "net_loss_projected": 100 * flows["net_loss"].sum() / cut, "net_loss_actual": 100 * after["net_loss_in_period"].sum() / cut,
                             "pool_left_projected": flows["pool_end"].iloc[-1] / cut, "pool_left_actual": after["pool_end"].iloc[-1] / cut})
        midlife = pd.DataFrame(rows)
        midlife["net_loss_ratio"] = midlife["net_loss_projected"] / midlife["net_loss_actual"]
        print("\n4. Started from a later loan file with levels set from reports up to then (figures are % of the cut-off pool, over the months ahead):")
        print(midlife.round(3).to_string(index=False))
        print(f"   Projected over actual net loss: {midlife['net_loss_ratio'].min():.2f} to {midlife['net_loss_ratio'].max():.2f}; "
              f"typical miss {np.sqrt(np.mean(np.log(midlife['net_loss_ratio']) ** 2)):.2f} in log points")
        midlife.to_csv(args.out / "midlife_test.csv", index=False)

    fig, axes = plt.subplots(1, len(paths), figsize=(11.5, 3.9), dpi=200, sharey=True)
    for ax, (year, (a, m, n)) in zip(np.atleast_1d(axes), paths.items()):
        months = np.arange(1, len(a) + 1)
        ax.plot(months, 100 * a["cum_net_loss"], color=INK, linewidth=1.6, label="Servicer reports")
        ax.plot(months, 100 * m["cum_net_loss"], color=BLUE, linewidth=2, label=f"Projected from the first {CALIBRATE_MONTHS} months")
        ax.plot(months, 100 * n["cum_net_loss"], color=ORANGE, linewidth=1.4, label="Normal rates, nothing fitted")
        ax.axvline(CALIBRATE_MONTHS, color=INK2, linewidth=1, linestyle=(0, (3, 3)))
        ax.set_title(f"Santander Drive {year}-1", loc="left", fontsize=9, color=INK, pad=6)
        ax.tick_params(colors=INK2, labelsize=8, length=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(AXIS)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.set_xlabel("Months since cut-off", fontsize=8, color=INK2)
    np.atleast_1d(axes)[0].set_ylabel("Cumulative net loss, % of cut-off pool", fontsize=8, color=INK2)
    np.atleast_1d(axes)[0].legend(frameon=False, fontsize=7.5, loc="lower right")
    fig.suptitle("Projected losses against what happened, with each deal's levels set from its first ten months",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.text(0.01, 0.01, "Everything right of the dashed line is a projection on the realised path of unemployment, used-vehicle prices and borrower condition.",
             fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    fig.savefig(args.out / "projection_test.png")
    plt.close(fig)

    unfitted.to_csv(args.out / "from_cutoff.csv", index=False)
    projected.to_csv(args.out / "projection_test.csv", index=False)
    (args.out / "lender_response.json").write_text(json.dumps({"lender": "Santander Drive", "config": args.config,
                                                               "entry": fitted.entry, "exit": fitted.exit,
                                                               "entry_older_deals_only": older.entry, "exit_older_deals_only": older.exit}, indent=1))
    print(f"\nWrote results to {args.out}")


if __name__ == "__main__":
    main()
