"""Replay a deal's monthly servicer reports through the waterfall.

    python run_autoabs_replay.py [--deal sdart_2026_1]

Each month the report's collections and pool balances go in; the fees, interest by class, principal,
note balances, reserve account, overcollateralisation and residual that come out are compared with
what the report says was paid. The reports are read from data/autoabs_public/<deal>_servicer_reports.csv
(written by autoabs.servicer_report from the trust's Form 10-D filings).
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from autoabs import deal as deals, waterfall


def replay(deal, reports: pd.DataFrame) -> tuple[waterfall.Result, pd.DataFrame]:
    collateral = pd.DataFrame(
        {
            "collections": reports["available_funds"] - reports["reserve_draw"] - reports["reserve_excess"],
            "pool_start": reports["pool_start"], "pool_end": reports["pool_end"], "trustee_fees": reports["trustee_fees"],
        }
    )
    result = waterfall.run(deal, collateral, business_days=True)
    names = [c.name for c in deal.classes]
    ours = pd.DataFrame(
        {
            "fees": result.periods["servicing_fees"].to_numpy() + result.periods["trustee_fees"].to_numpy(),
            "principal": result.principal.sum(axis=1).to_numpy(),
            "reserve_balance": result.periods["reserve_balance"].to_numpy(),
            "overcollateralisation": result.periods["overcollateralisation"].to_numpy(),
            "to_certificates": result.periods["to_certificates"].to_numpy(),
            **{f"interest_{n}": result.interest[n].to_numpy() for n in names},
            **{f"balance_end_{n}": result.balance[n].to_numpy() for n in names},
        }
    )
    theirs = pd.DataFrame(
        {
            "fees": reports["servicing_fee"] + reports["administration_fee"] + reports["trustee_fees"],
            "principal": reports["priority_principal"] + reports["regular_principal"],
            "reserve_balance": reports["reserve_balance"], "overcollateralisation": reports["overcollateralisation"],
            "to_certificates": reports["to_certificates"],
            **{f"interest_{n}": reports[f"interest_{n}"] for n in names},
            **{f"balance_end_{n}": reports[f"balance_end_{n}"] for n in names},
        }
    ).reset_index(drop=True)
    gap = (ours - theirs).set_index(pd.DatetimeIndex(reports["payment_date"]))
    return result, gap


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--deal", default="sdart_2026_1")
    parser.add_argument("--out", type=Path, default=Path("outputs/autoabs_tieout"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 220)

    deal = deals.load(args.deal)
    reports = pd.read_csv(f"data/autoabs_public/{args.deal}_servicer_reports.csv", parse_dates=["payment_date", "previous_payment_date"])
    result, gap = replay(deal, reports)
    worst = gap.abs().max()
    print(f"{deal.name}: {len(reports)} monthly reports, payment dates {reports['payment_date'].iloc[0].date()} to {reports['payment_date'].iloc[-1].date()}")
    print("\nLargest difference from the reports over all months, in dollars:")
    print(worst.round(2).to_string())
    print(f"\nFigures compared: {gap.size}. Largest difference: ${worst.max():.2f}.")
    last = reports.iloc[-1]
    print(f"\nPosition after the {last['payment_date'].date()} payment: pool ${last['pool_end']:,.0f} ({100 * last['pool_end'] / deal.pool_balance_cutoff:.1f}% of the cut-off pool), "
          f"notes ${result.periods['notes_end'].iloc[-1]:,.0f}, overcollateralisation ${last['overcollateralisation']:,.0f}, "
          f"cumulative net loss {100 * last['cumulative_net_loss'] / deal.pool_balance_cutoff:.2f}% of the cut-off pool")
    gap.round(2).to_csv(args.out / f"{args.deal}_replay_differences.csv")


if __name__ == "__main__":
    main()
