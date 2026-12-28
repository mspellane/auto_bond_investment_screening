"""Check the auto ABS waterfall against the prospectus.

    python run_autoabs_tieout.py [--deal sdart_2026_1]

The prospectus gives, for each class, the share of the original balance outstanding after every payment
date at six prepayment speeds, and the average life with and without the clean-up call, all under stated
assumptions (a handful of hypothetical pools, no defaults). The model is run under the same assumptions and
compared cell by cell.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from autoabs import collateral, deal as deals, waterfall


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--deal", default="sdart_2026_1")
    parser.add_argument("--out", type=Path, default=Path("outputs/autoabs_tieout"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 220)

    deal = deals.load(args.deal)
    assumed = deal.with_coupons(deal.prospectus_assumptions["coupons"])
    fees = deal.prospectus_assumptions["trustee_fees_monthly"]
    tables = json.loads((deals.DEALS / f"{args.deal}_abs_tables.json").read_text())

    print(f"{deal.name}: pool at cut-off ${deal.pool_balance_cutoff:,.2f}, notes ${deal.note_balance:,.0f}, "
          f"initial overcollateralisation {100 * (1 - deal.note_balance / deal.pool_balance_cutoff):.2f}%, reserve ${deal.reserve_required:,.2f}")
    cells, off, worst, life_rows = 0, 0, 0.0, []
    misses = []
    # the prospectus prints these shares to two decimals in some deals and to whole numbers in others
    whole = all(float(v).is_integer() for table in tables.values() for row in table["percent_outstanding"].values() for v in row)
    tolerance, precision = (0.5 + 1e-6, "the nearest whole point") if whole else (0.0051, "0.01 points")
    for name, table in tables.items():
        for j, speed in enumerate(table["abs_speeds_pct"]):
            cash = collateral.abs_speed(deal, speed / 100.0)
            to_call = waterfall.run(assumed, cash, exercise_call=True, trustee_fees_monthly=fees)
            to_maturity = waterfall.run(assumed, cash, exercise_call=False, trustee_fees_monthly=fees)
            original = next(c.balance for c in deal.classes if c.name == name)
            share = 100.0 * to_call.balance[name] / original
            for date, row in table["percent_outstanding"].items():
                if date == "Closing Date":
                    continue
                when = pd.Timestamp(date)
                ours = float(share.get(when, 0.0)) if when <= share.index[-1] else 0.0
                gap = ours - row[j]
                cells += 1
                worst = max(worst, abs(gap))
                if abs(gap) > tolerance:
                    off += 1
                    misses.append({"class": name, "speed": speed, "date": date, "prospectus": row[j], "model": round(ours, 2)})
            life_rows.append({"class": name, "speed_pct": speed,
                              "life_to_call": to_call.summary().loc[name, "average_life_years"], "prospectus_to_call": table["wal_to_call"][j],
                              "life_to_maturity": to_maturity.summary().loc[name, "average_life_years"], "prospectus_to_maturity": table["wal_to_maturity"][j]})
    lives = pd.DataFrame(life_rows)
    lives["call_gap"] = lives["life_to_call"].round(2) - lives["prospectus_to_call"]
    lives["maturity_gap"] = lives["life_to_maturity"].round(2) - lives["prospectus_to_maturity"]
    print(f"\nShare of original balance outstanding: {cells - off} of {cells} cells match the prospectus to {precision}; largest gap {worst:.3f} points")
    if misses:
        print(pd.DataFrame(misses).head(25).to_string(index=False))
    matched = int(((lives["call_gap"].abs() < 0.0051) & (lives["maturity_gap"].abs() < 0.0051)).sum())
    print(f"\nAverage lives: {matched} of {len(lives)} class-and-speed pairs match to 0.01 years on both bases")
    print(lives.round(3).to_string(index=False))
    lives.to_csv(args.out / f"{args.deal}_average_lives.csv", index=False)
    pd.DataFrame(misses).to_csv(args.out / f"{args.deal}_cells_off.csv", index=False)
    (args.out / f"{args.deal}_summary.json").write_text(json.dumps({"cells": cells, "cells_matching": cells - off, "largest_gap_points": worst, "precision": precision,
                                                                    "lives_matching": matched, "lives": len(lives)}, indent=1))


if __name__ == "__main__":
    main()
