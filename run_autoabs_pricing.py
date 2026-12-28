"""Price each class of an auto ABS deal from its scenario cash flows.

    python run_autoabs_pricing.py <latest loan file> <cut-off loan file> [--deal sdart_2026_1] [--n 3000]
    python run_autoabs_pricing.py <loan file> --deal eart_2026_5 --new-issue exeter --reference own

1. Check the pricing convention: the deal's own term-sheet yields should give its term-sheet prices.
2. The market reference: Treasury yields today, and the spreads at which recent subprime deals priced.
3. Price every class in every scenario at Treasuries plus the reference spread for its rating.
4. Value the residual at a range of discount rates.
5. With --stress, repeat the scenarios with losses raised by one and two of the engine's typical misses. The
   scenarios already spread each pool's losses as past deals' were spread around projection, so this is an extra.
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

from autoabs import collateral, deal as deals, pricing, scenario, today, waterfall

INK, INK2, GRID, AXIS, BLUE, ORANGE, GREY = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#257de0", "#f47230", "#b0b0b0"
CHARTED = ("A-2", "A-3", "B", "C", "D", "E")
RESIDUAL_RATES = (0.10, 0.15, 0.18, 0.25)


def issuance_check(deal, short_name: str) -> pd.DataFrame:
    sheet = pricing.new_issue_spreads(deal=short_name).set_index("class")
    sheet = sheet[sheet["price"].notna() & sheet["yield_pct"].notna()]
    cash = collateral.abs_speed(deal, 0.015)   # the term sheet's pricing speed, to the clean-up call
    result = waterfall.run(deal, cash, exercise_call=True, trustee_fees_monthly=deal.prospectus_assumptions["trustee_fees_monthly"])
    rows = []
    for c in deal.classes:                     # a note paid from leftover cash is priced on a loss assumption the term sheet does not give
        if c.name in sheet.index:
            s = sheet.loc[c.name]
            flows = result.cash_flows(c.name)
            rows.append({"class": c.name, "average_life": pricing.average_life(result.principal[c.name], deal.closing_date),
                         "term_sheet_life": s["average_life_years"], "term_sheet_yield": s["yield_pct"], "term_sheet_price": s["price"],
                         "price_at_that_yield": pricing.clean_price(flows, deal.closing_date, s["yield_pct"] / 100.0, c.balance),
                         "yield_at_that_price": 100.0 * pricing.yield_at_price(flows, deal.closing_date, s["price"], c.balance)})
    return pd.DataFrame(rows)


def chart_spreads(spreads: pd.DataFrame, path: Path) -> None:
    fig, axes = plt.subplots(1, 5, figsize=(12, 3.4), dpi=200)
    for ax, (label, rating) in zip(axes, (("A-3", "AAA, longer"), ("B", "AA"), ("C", "A"), ("D", "BBB"), ("E", "BB"))):
        d = spreads[spreads["class"] == label].sort_values("term_sheet_filed")
        for shelf in sorted(set(d["shelf"]) - {"Santander Drive", "Exeter"}):
            g = d[d["shelf"] == shelf]
            ax.plot(g["term_sheet_filed"], g["spread_bp"], color=GREY, linewidth=1.2, marker="o", markersize=3, label="Other subprime lenders" if shelf == sorted(set(d["shelf"]) - {"Santander Drive", "Exeter"})[0] else None)
        for shelf, colour in (("Exeter", BLUE), ("Santander Drive", ORANGE)):
            g = d[d["shelf"] == shelf]
            if len(g):
                ax.plot(g["term_sheet_filed"], g["spread_bp"], color=colour, linewidth=2, marker="o", markersize=3.5, label=shelf)
        ax.set_title(f"Class {label[0]} ({rating})", loc="left", fontsize=9, color=INK, pad=6)
        ax.tick_params(colors=INK2, labelsize=7, length=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(AXIS)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.set_xticks([pd.Timestamp("2025-01-01"), pd.Timestamp("2026-01-01"), pd.Timestamp("2027-01-01")])
        ax.set_xticklabels(["2025", "2026", "2027"])
    axes[0].set_ylabel("Spread over Treasuries, basis points", fontsize=8, color=INK2)
    from matplotlib.lines import Line2D

    handles = [Line2D([], [], color=colour, linewidth=width, marker="o", markersize=3.5, label=label)
               for label, colour, width in (("Santander Drive", ORANGE, 2), ("Exeter", BLUE, 2), ("Other subprime lenders", GREY, 1.2))]
    axes[4].legend(handles=handles, frameon=False, fontsize=7, loc="center left")   # nothing was sold in this class in 2025, so the left is free
    fig.suptitle("New-issue spreads on subprime auto ABS, by class", x=0.01, ha="left", fontsize=11, color=INK)
    fig.text(0.01, 0.01, "From each deal's pricing term sheet filed with the SEC. Santander Drive did not sell its Class E publicly and has not issued since February 2026.",
             fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.05, 1, 0.93))
    fig.savefig(path)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("latest_tape", type=Path)
    parser.add_argument("cutoff_tape", type=Path, nargs="?")
    parser.add_argument("--deal", default="sdart_2026_1")
    parser.add_argument("--new-issue", metavar="LENDER", help="the deal has just been issued: take its levels from this lender's record")
    parser.add_argument("--config", default="condition")
    parser.add_argument("--n", type=int, default=3000)
    parser.add_argument("--settle", default="2026-12-28", help="settlement date for the prices")
    parser.add_argument("--reference", default="EART 2026-5", help="the recent new issue whose spreads are used, by class; 'own' for the deal's own term sheet")
    parser.add_argument("--level-sd", type=float)
    parser.add_argument("--stress", action="store_true", help="also rerun the scenarios with every loan falling late more often")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", type=Path, default=Path("outputs/autoabs_pricing"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 230)

    if args.new_issue:
        position = today.load_new(args.deal, args.latest_tape, args.new_issue, args.config)
    else:
        position = today.load(args.deal, args.latest_tape, args.cutoff_tape, args.config)
    deal, balances = position.deal, position.balances
    notes = json.loads((deals.DEALS / f"{args.deal}_review.json").read_text())
    short_name = notes["short_name"]
    reference_name = short_name if args.reference == "own" else args.reference
    settle = pd.Timestamp(args.settle)

    # 1. the convention
    check = issuance_check(deal, short_name)
    print("1. Convention check against the deal's own issuance (pricing speed 1.5% ABS to the clean-up call):")
    print(check.round(4).to_string(index=False))

    # 2. the market reference
    spreads = pricing.new_issue_spreads()
    curve_date, curve = pricing.treasury_curve(settle)
    issue_date, issue_curve = pricing.treasury_curve(deal.closing_date - pd.Timedelta(days=7))
    print(f"\n2. Treasury yields, % ({issue_date.date()} when the deal priced, and {curve_date.date()}):")
    print(pd.DataFrame({"at pricing": issue_curve, "now": curve}).mul(100).round(2).T.rename(columns=lambda t: f"{t:g}y" if t >= 1 else f"{round(t * 12)}m").to_string())
    wide = spreads[spreads["class"].isin(CHARTED)].pivot_table(index=["shelf", "deal", "term_sheet_filed"], columns="class", values="spread_bp")
    print("\n   New-issue spreads over Treasuries, basis points, from pricing term sheets:")
    print(wide.sort_index(level="term_sheet_filed").to_string(na_rep=""))
    reference = spreads[spreads["deal"] == reference_name].set_index("class")
    own = spreads[spreads["deal"] == short_name].set_index("class")
    names = [c.name for c in deal.all_classes if balances[c.name] > 0.005 and c.name in reference.index]
    use = {name: float(reference.loc[name, "spread_bp"]) for name in names}
    print(f"\n   Reference spreads ({reference_name}, term sheet of {reference['term_sheet_filed'].iloc[0].date()}): "
          + ", ".join(f"{n} +{use[n]:.0f}" for n in names))

    # 3. price every class in every scenario
    coupons = {c.name: c.coupon for c in deal.all_classes}
    count = {c.name: c.day_count for c in deal.all_classes}
    original = {c.name: c.balance for c in deal.all_classes}
    _, base = position.run(position.continuing())
    life = {n: pricing.average_life(base.principal[n], settle) for n in names}
    yields = {n: pricing.benchmark(curve, life[n]) + use[n] / 1e4 for n in names}
    accrued = {n: pricing.accrued_interest(balances[n], coupons[n], position.last_payment, settle, count[n]) for n in names}
    prices = {n: [] for n in names}
    residual = {r: [] for r in RESIDUAL_RATES}
    paid = {n: pd.Series(dtype=float) for n in names}       # each class's payments, summed over scenarios
    for s, flows, result in position.scenarios(args.n, args.seed, level_sd=args.level_sd):
        for n in names:
            cash = result.cash_flows(n)
            paid[n] = paid[n].add(cash, fill_value=0.0)
            prices[n].append(pricing.clean_price(cash, settle, yields[n], balances[n], accrued[n]))
        for r in RESIDUAL_RATES:
            residual[r].append(pricing.present_value(result.periods["to_certificates"], settle, r))
    rows = []
    for n in names:
        p = np.array(prices[n])
        base_flows = base.cash_flows(n)
        at = lambda y: pricing.clean_price(base_flows, settle, y, balances[n], accrued[n])
        issue_spread = float(own.loc[n, "spread_bp"]) if n in own.index else np.nan
        rows.append({"class": n, "rating_at_issue": notes["ratings_at_issue"].get(n, ""), "balance_$m": balances[n] / 1e6, "coupon_%": 100 * coupons[n], "average_life_years": life[n],
                     "treasury_%": 100 * pricing.benchmark(curve, life[n]), "spread_bp": use[n], "yield_%": 100 * yields[n],
                     "price": float(p.mean()), "price_p05": float(np.percentile(p, 5)), "price_p95": float(np.percentile(p, 95)), "price_lowest": float(p.min()),
                     "price_if_spread_50bp_wider": at(yields[n] + 0.005), "price_if_spread_50bp_tighter": at(yields[n] - 0.005),
                     "issue_spread_bp": issue_spread,
                     "price_at_issue_spread": at(pricing.benchmark(curve, life[n]) + issue_spread / 1e4) if np.isfinite(issue_spread) else np.nan,
                     "price_at_issue_yield_curve": at(pricing.benchmark(issue_curve, life[n]) + use[n] / 1e4)})
    table = pd.DataFrame(rows)
    print(f"\n3. Prices per 100 of balance for settlement {settle.date()}, across {args.n} scenarios (clean, excluding accrued interest):")
    print(table[["class", "rating_at_issue", "balance_$m", "coupon_%", "average_life_years", "treasury_%", "spread_bp", "yield_%", "price", "price_p05", "price_p95", "price_lowest"]].round(2).to_string(index=False))
    print("\n   What moves the price (reference case):")
    print(table[["class", "price_if_spread_50bp_wider", "price_if_spread_50bp_tighter", "issue_spread_bp", "price_at_issue_spread", "price_at_issue_yield_curve"]].round(2).to_string(index=False))
    print(f"   price_at_issue_yield_curve: the same cash flows and spread on the Treasury curve of {issue_date.date()}, to show how much of any discount is the move in rates.")

    # 4. the residual
    cut = deal.pool_balance_cutoff
    rows = []
    for r in RESIDUAL_RATES:
        v = np.array(residual[r])
        rows.append({"discount_rate_%": 100 * r, "value_$m": v.mean() / 1e6, "p05_$m": np.percentile(v, 5) / 1e6, "p95_$m": np.percentile(v, 95) / 1e6,
                     "lowest_$m": v.min() / 1e6, "value_%_of_original_pool": 100 * v.mean() / cut})
    res = pd.DataFrame(rows)
    print(f"\n4. The residual (what is left each month after the notes, plus the overcollateralisation and reserve released at the end):")
    print(res.round(2).to_string(index=False))

    pd.DataFrame({n: paid[n] / args.n for n in names}).rename_axis("date").to_csv(args.out / f"{args.deal}_average_payments.csv")

    # 5. if the engine is too optimistic: every scenario's rate of falling late raised by one and two typical misses
    rows = []
    cases = [("as modelled", 1.0)] + [(f"loans fall late {round(100 * (shift - 1))}% more often", shift) for shift in position.stress]
    for label, shift in cases if args.stress else []:
        lost = {n: [] for n in names}
        value = {n: [] for n in names}
        pool_loss = []
        for s, flows, result in position.scenarios(args.n, args.seed, level_sd=args.level_sd, level_shift=shift):
            pool_loss.append(position.lifetime_loss(flows))
            summary = result.summary()
            for n in names:
                lost[n].append(float(summary.loc[n, "principal_loss"]) / balances[n])
                value[n].append(pricing.clean_price(result.cash_flows(n), settle, yields[n], balances[n], accrued[n]))
        row = {"case": label, "mean_pool_loss_%": float(np.mean(pool_loss)), "p99_pool_loss_%": float(np.percentile(pool_loss, 99))}
        for n in names:
            if not n.startswith("A"):
                share = np.array(lost[n])
                row[f"{n}_scenarios_with_loss_%"] = 100 * float((share > 1e-6).mean())
                row[f"{n}_average_loss_%"] = 100 * float(share.mean())
                row[f"{n}_price"] = float(np.mean(value[n]))
                row[f"{n}_price_p01"] = float(np.percentile(value[n], 1))
        rows.append(row)
    if args.stress:
        stress = pd.DataFrame(rows)
        print(f"\n5. If the loan-pool engine is too optimistic (its typical miss on earlier deals was {round(100 * (position.stress[0] - 1))}% of losses):")
        print(stress.round(2).T.to_string())
        stress.to_csv(args.out / f"{args.deal}_optimism_test.csv", index=False)

    chart_spreads(spreads[spreads["class"].isin(CHARTED)], args.out / "new_issue_spreads.png")
    table.to_csv(args.out / f"{args.deal}_prices.csv", index=False)
    res.to_csv(args.out / f"{args.deal}_residual.csv", index=False)
    check.to_csv(args.out / f"{args.deal}_issuance_check.csv", index=False)
    (args.out / f"{args.deal}_summary.json").write_text(json.dumps({
        "deal": deal.name, "settlement": str(settle.date()), "treasury_curve_date": str(curve_date.date()), "treasury_curve": {f"{k:g}": v for k, v in curve.items()},
        "reference_deal": reference_name, "reference_spreads_bp": use, "scenarios": args.n, "new_issue": bool(args.new_issue),
        "stress_cases": [label for label, _ in cases], "stress_shifts": [shift for _, shift in cases]}, indent=1))
    print(f"\nWrote results to {args.out}")


if __name__ == "__main__":
    main()
