"""Scenario probabilities for an auto ABS deal, by class of notes.

    python run_autoabs_scenarios.py <latest loan file> <cut-off loan file> [--deal sdart_2026_1] [--n 3000]
    python run_autoabs_scenarios.py <loan file> --deal eart_2026_5 --new-issue exeter

1. Set the deal's own levels from its servicer reports to date or, for a deal just issued, from its
   lender's earlier deals (run_autoabs_shelf.py).
2. Draw scenarios from today forward: unemployment, new-vehicle inventories and loan rates move as they
   did after a randomly chosen month since 1994 when unemployment stood about where it does now; borrower
   condition fades, persists or worsens; and how far the pool's own losses end up from projection is
   taken from the record of past deals at the same age (run_autoabs_learning.py).
3. Run each scenario's loan cash flows through the deal's waterfall from the notes' current balances.
4. Report the spread of lifetime losses on the pool and, for each class, the chance and size of a loss,
   when it is repaid, and how much pool loss it can absorb.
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

from autoabs import scenario, today

INK, INK2, GRID, AXIS, BLUE, ORANGE, GREY = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#257de0", "#f47230", "#b0b0b0"
RECESSION, SPIKE = 2.0, 6.0   # rise in the unemployment rate, in points, that marks a recession and a pandemic-size spike


def kind_of_path(rise: float) -> str:
    return "no recession" if rise < RECESSION else "recession" if rise < SPIKE else "unemployment spike over 6 points"


def chart(table: pd.DataFrame, breakeven: dict, to_date: float, deal_name: str, outstanding: list, path: Path, by_condition: bool = True) -> None:
    """The spread of lifetime pool losses with each class's limit marked; by borrower-condition path where that is what spreads them."""
    loss = table["lifetime_net_loss"]
    fig, ax = plt.subplots(figsize=(9.2, 4.4), dpi=200)
    bins = np.linspace(np.floor(loss.min()), np.ceil(loss.max()), 46)
    shown = sorted((n for n in outstanding if np.isfinite(breakeven[n]) and breakeven[n] <= loss.max() + 6), key=lambda n: breakeven[n])
    colours = {"fades": GREY, "persists": BLUE, "worsens": ORANGE}
    stacked = [table.loc[table["condition"] == k, "lifetime_net_loss"] for k in scenario.CONDITION_PATHS]
    if by_condition:
        ax.hist(stacked, bins=bins, stacked=True, color=[colours[k] for k in scenario.CONDITION_PATHS],
                label=[f"Borrower condition {k}" for k in scenario.CONDITION_PATHS], weights=[np.full(len(v), 100.0 / len(table)) for v in stacked])
    else:       # the spread comes mostly from how far past deals ended up from projection: one series
        ax.hist(loss, bins=bins, color=BLUE, rwidth=0.9, weights=np.full(len(table), 100.0 / len(table)))
    top = ax.get_ylim()[1]
    left = to_date - 0.6 if to_date > 0 else min([loss.min()] + [breakeven[n] for n in shown]) - 2.0
    right = max([loss.max()] + [breakeven[n] for n in shown]) + 2.2
    height, previous = 0.97, None
    for n in shown:
        # a label that would run into the one before it is set lower
        height = 0.80 if (previous is not None and breakeven[n] - previous < 0.07 * (right - left) and height == 0.97) else 0.97
        ax.axvline(breakeven[n], color=INK, linewidth=1, linestyle=(0, (3, 3)))
        ax.text(breakeven[n], top * height, f" Class {n}\n {breakeven[n]:.1f}%", fontsize=7.5, color=INK, va="top", ha="left")
        previous = breakeven[n]
    if to_date > 0:
        ax.axvline(to_date, color=INK2, linewidth=1)
        ax.text(to_date, top * 0.97, f" lost to date\n {to_date:.1f}%", fontsize=7.5, color=INK2, va="top")
    ax.set_xlim(left, right)
    ax.set_title(f"{deal_name}: share of scenarios, %, by lifetime net loss on the pool (% of the cut-off balance)",
                 loc="left", fontsize=9, color=INK, pad=6)
    ax.tick_params(colors=INK2, labelsize=8, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    # a seasoned deal has its loss to date marked at the far left; a new one has that corner free
    if by_condition:
        ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0.1, 0.9) if to_date > 0 else (0.0, 0.98))
    fig.suptitle(f"Lifetime pool losses across {len(table):,} scenarios, and the loss each class can take", x=0.01, ha="left", fontsize=11, color=INK)
    beyond = [n for n in outstanding if n not in shown]
    fig.text(0.01, 0.01, "Dashed lines: the pool loss at which a class first loses principal, if losses arrive on today's timing. "
             f"Classes {', '.join(beyond)} can take more than the chart shows.", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    fig.savefig(path)
    plt.close(fig)


def chart_record(record: pd.DataFrame, marks: dict, age: int, deal_name: str, path: Path) -> None:
    """How much more often past deals' loans went bad than projected at this deal's age, and the rate at which each class first loses."""
    rate = record["rate"].to_numpy()
    shown = sorted(((n, m) for n, m in marks.items() if np.isfinite(m) and m <= rate.max() + 0.9), key=lambda x: x[1])
    right = max([rate.max()] + [m for _, m in shown]) + 0.35
    fig, ax = plt.subplots(figsize=(9.2, 3.9), dpi=200)
    bins = np.arange(0.0, right + 0.125, 0.125)
    ax.hist(rate, bins=bins, color=BLUE, rwidth=0.88, weights=np.full(len(rate), 100.0 / len(rate)))
    top = ax.get_ylim()[1] * 1.32
    ax.set_ylim(0, top)
    ax.axvline(1.0, color=INK2, linewidth=1)
    ax.text(1.0, top * 0.97, " as projected", fontsize=7.5, color=INK2, va="top", ha="left")
    height, previous = 0.97, 1.0
    for n, m in shown:
        height = 0.80 if (m - previous < 0.085 * right and height == 0.97) else 0.97
        ax.axvline(m, color=INK, linewidth=1, linestyle=(0, (3, 3)))
        ax.text(m, top * height, f" Class {n}\n {m:.1f} times", fontsize=7.5, color=INK, va="top", ha="left")
        previous = m
    ax.set_xlim(0, right)
    ax.set_xlabel("How many times as often loans went bad " + ("after issue" if age < 6 else f"after month {age}") + " as had been projected", fontsize=8, color=INK2)
    ax.set_title("Share of deals, %", loc="left", fontsize=9, color=INK, pad=6)
    ax.tick_params(colors=INK2, labelsize=8, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    when = "when they were issued" if age < 6 else f"when they were {age} months old"
    fig.suptitle(f"How {len(record)} earlier subprime deals turned out against what could be projected {when}", x=0.01, ha="left", fontsize=11, color=INK)
    beyond = [n for n, m in marks.items() if (n, m) not in shown]
    short = deal_name.split(" Auto")[0]
    fig.text(0.01, 0.01, f"Deals issued {record['year'].min()} to {record['year'].max()} by five lenders. Dashed lines: how many times as often as projected this pool's loans would have to go bad\n"
             f"before a class of {short} lost principal." + (f" Classes {', '.join(beyond)} would take more than the chart shows." if beyond else ""), fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.08, 1, 0.93))
    fig.savefig(path)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("latest_tape", type=Path, nargs="?")
    parser.add_argument("cutoff_tape", type=Path, nargs="?")
    parser.add_argument("--deal", default="sdart_2026_1")
    parser.add_argument("--new-issue", metavar="LENDER", help="the deal has just been issued: take its levels from this lender's record; one loan file is enough")
    parser.add_argument("--config", default="condition")
    parser.add_argument("--n", type=int, default=3000)
    parser.add_argument("--weights", type=float, nargs=3, default=[1 / 3, 1 / 3, 1 / 3], metavar=("FADES", "PERSISTS", "WORSENS"),
                        help="probability that borrower condition fades, persists or worsens")
    parser.add_argument("--parameter-sets", type=int, default=12, help="draws of the national model's parameters to spread scenarios over")
    parser.add_argument("--level-sd", type=float,
                        help="uncertainty in the deal's rate of falling late (log sd); by default what projections of earlier deals missed by")
    parser.add_argument("--severity-sd", type=float, help="uncertainty in the loss share on charge-off")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", type=Path, default=Path("outputs/autoabs_scenarios"))
    parser.add_argument("--chart-only", action="store_true", help="redraw the chart from the saved results of an earlier run")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 230)
    if args.chart_only:
        from autoabs import deal as deals

        saved = json.loads((args.out / f"{args.deal}_summary.json").read_text())
        classes = pd.read_csv(args.out / f"{args.deal}_classes.csv").set_index("class")
        chart(pd.read_csv(args.out / f"{args.deal}_scenarios.csv"), classes["pool_loss_it_can_take_%"].to_dict(), saved["net_loss_to_date_pct"],
              deals.load(args.deal).name, list(classes.index), args.out / f"{args.deal}_loss_distribution.png", by_condition=saved.get("record") is None)
        return

    if args.new_issue:
        position = today.load_new(args.deal, args.latest_tape, args.new_issue, args.config)
    else:
        position = today.load(args.deal, args.latest_tape, args.cutoff_tape, args.config)
    deal, pool, balances, servicing, response = position.deal, position.pool, position.balances, position.servicing, position.response
    national, last, run = position.national, position.last, position.run
    names = [c.name for c in deal.all_classes]
    original = {c.name: c.balance for c in deal.all_classes}
    to_date = position.loss_to_date
    if args.new_issue:
        print(f"{deal.name}: issued {deal.closing_date.date()}, no reports yet; pool ${deal.pool_balance_cutoff:,.0f} at the cut-off date")
        print(f"Levels from the lender's latest deals: falling late {servicing.entry:.2f} x the lender's norm (its loans compare at {position.mix:.2f}), "
              f"loss share on charge-off {servicing.severity:+.3f}, prepayment {servicing.prepay:.2f} x, interest collected on late loans {servicing.interest_on_late:.2f}")
        print(f"Projecting each of the lender's earlier deals out of the deals before it missed by a typical {position.level_sd:.2f} in the level of falling late (log sd)")
    else:
        print(f"{deal.name}: {len(position.reports)} reports; pool ${last['pool_end']:,.0f} ({100 * last['pool_end'] / deal.pool_balance_cutoff:.1f}% of cut-off), "
              f"net loss to date {to_date:.2f}% of the cut-off pool")
        print(f"Deal levels from its reports: falling late {servicing.entry:.2f} x the tier norm, loss share on charge-off {servicing.severity:+.3f}, "
              f"prepayment {servicing.prepay:.2f} x, interest collected on late loans {servicing.interest_on_late:.2f}")
    print(f"Loans as of {pool.as_of}: ${pool.balance:,.0f}, of which {100 * pool.early.sum() / pool.balance:.1f}% are 30-89 days late and "
          f"{100 * pool.serious.sum() / pool.balance:.1f}% are 90+ days late. Notes ${sum(balances.values()):,.0f}; reserve ${last['reserve_balance']:,.0f}.")

    record = position.record if args.level_sd is None else None
    if record is not None:
        over = record["overshoot"]
        print(f"Record of {len(record)} subprime deals issued {record['year'].min()}-{record['year'].max()}, at {'issue' if position.age < 6 else f'{position.age} months'}: net loss at three years was "
              f"typically {100 * (np.exp(np.sqrt((over ** 2).mean())) - 1):.0f}% from projection; {100 * (over > np.log(1.4)).mean():.0f}% of deals overshot by more than 40%, "
              f"the largest by {100 * (np.exp(over.max()) - 1):.0f}%. Each scenario takes one of these, as how many times as often its loans went bad as projected "
              f"(median {record['rate'].median():.2f}, 95th percentile {record['rate'].quantile(0.95):.2f}, largest {record['rate'].max():.2f}).")

    # 2 and 3. scenarios
    weights = dict(zip(scenario.CONDITION_PATHS, args.weights))
    rows = []
    for s, flows, result in position.scenarios(args.n, args.seed, weights, args.level_sd, args.severity_sd, args.parameter_sets):
        summary = result.summary()
        row = {"condition": s.condition, "window_start": str(s.window_start), "unemployment_peak_rise": s.unemployment_peak_rise,
               "path": kind_of_path(s.unemployment_peak_rise),
               "level": s.entry_level, "lifetime_net_loss": position.lifetime_loss(flows),
               "to_certificates": 100 * result.periods["to_certificates"].sum() / deal.pool_balance_cutoff,
               "called": result.called is not None}
        for n in names:
            row[f"loss_{n}"] = float(summary.loc[n, "principal_loss"]) / original[n]
            paid = summary.loc[n, "paid_off"]
            row[f"months_to_repay_{n}"] = np.nan if pd.isna(paid) else (paid.year - last["payment_date"].year) * 12 + paid.month - last["payment_date"].month
        rows.append(row)
    table = pd.DataFrame(rows)
    table.to_csv(args.out / f"{args.deal}_scenarios.csv", index=False)

    # 4. results
    q = lambda v, p: float(np.percentile(v, p))
    loss = table["lifetime_net_loss"]
    print(f"\n{args.n} scenarios. Lifetime net loss on the pool, % of the cut-off balance: mean {loss.mean():.1f}, "
          f"5th percentile {q(loss, 5):.1f}, median {q(loss, 50):.1f}, 95th {q(loss, 95):.1f}, 99th {q(loss, 99):.1f}, highest {loss.max():.1f}")
    by = lambda column: table.groupby(column).agg(share=("lifetime_net_loss", lambda v: len(v) / len(table)), mean_loss=("lifetime_net_loss", "mean"),
                                                 p05=("lifetime_net_loss", lambda v: q(v, 5)), p95=("lifetime_net_loss", lambda v: q(v, 95)),
                                                 residual=("to_certificates", "mean"))
    print("\nBy what borrower condition does (share of scenarios; lifetime net loss; cash to the residual holder, % of cut-off pool):")
    print(by("condition").reindex(scenario.CONDITION_PATHS).round(2).to_string())
    print("\nBy what unemployment does:")
    print(by("path").round(2).to_string())

    # how much pool loss each class can take: raise the deal's level of falling late until the class first loses principal
    flat = position.continuing()
    base_flows, _ = run(flat)
    base_loss = to_date + 100 * base_flows["net_loss"].sum() / deal.pool_balance_cutoff
    breakeven, breakeven_level = {}, {}
    ceiling = to_date + 100 * run(flat, 12.0)[0]["net_loss"].sum() / deal.pool_balance_cutoff   # the most this test can produce
    for n in reversed(names):
        low, high = 1.0, 12.0
        if balances[n] <= 0.005 or run(flat, high)[1].summary().loc[n, "principal_loss"] <= 1.0:
            breakeven[n], breakeven_level[n] = np.nan, np.nan
            continue
        for _ in range(22):
            mid = 0.5 * (low + high)
            if run(flat, mid)[1].summary().loc[n, "principal_loss"] > 1.0:
                high = mid
            else:
                low = mid
        breakeven[n] = to_date + 100 * run(flat, high)[0]["net_loss"].sum() / deal.pool_balance_cutoff
        breakeven_level[n] = high

    rows = []
    for c in deal.all_classes:
        if balances[c.name] <= 0.005:
            continue   # already repaid
        lost = table[f"loss_{c.name}"]
        repay = table[f"months_to_repay_{c.name}"]
        behind = c is deal.residual_note   # paid from what is left over: nothing stands below it
        rows.append({"class": c.name, "balance_now_$m": balances[c.name] / 1e6, "coupon_%": 100 * c.coupon,
                     "support_below_%_of_pool": np.nan if behind else 100 * (pool.balance - sum(balances[m] for m in names[: names.index(c.name) + 1])) / pool.balance,
                     "chance_of_any_loss_%": 100 * float((lost > 1e-6).mean()), "average_loss_%": 100 * float(lost.mean()),
                     "average_loss_if_any_%": 100 * float(lost[lost > 1e-6].mean()) if (lost > 1e-6).any() else 0.0,
                     "months_to_repay_median": float(repay.median()), "months_to_repay_p05": q(repay.dropna(), 5) if repay.notna().any() else np.nan,
                     "months_to_repay_p95": q(repay.dropna(), 95) if repay.notna().any() else np.nan,
                     "pool_loss_it_can_take_%": breakeven[c.name], "multiple_of_expected": breakeven[c.name] / loss.mean(),
                     "overshoot_it_can_take_%": 100 * (breakeven[c.name] / base_loss - 1), "rate_it_can_take": breakeven_level[c.name],
                     "record_deals_beyond": int((record["rate"] > breakeven_level[c.name]).sum()) if record is not None and np.isfinite(breakeven[c.name]) else 0})
    classes = pd.DataFrame(rows)
    print(f"\nBy class ({args.n} scenarios; pool loss if today's conditions simply continued: {base_loss:.1f}%):")
    print(classes.round(2).to_string(index=False))
    print(f"Classes with no figure for the pool loss they can take lost nothing even at a pool loss of {ceiling:.0f}%, the most this test produces.")
    classes.to_csv(args.out / f"{args.deal}_classes.csv", index=False)
    summary = {"deal": deal.name, "scenarios": args.n, "weights": weights, "net_loss_to_date_pct": to_date,
               "lifetime_net_loss_pct": {"mean": float(loss.mean()), "p05": q(loss, 5), "median": q(loss, 50), "p95": q(loss, 95), "p99": q(loss, 99), "max": float(loss.max())},
               "deal_levels": {"entry": servicing.entry, "severity_added": servicing.severity, "prepay": servicing.prepay, "interest_on_late": servicing.interest_on_late},
               "lender_response": {"entry": response.entry, "exit": response.exit, "to_changes_from_today_only": response.from_today},
               "base_case_loss_pct": base_loss, "largest_pool_loss_tested_pct": ceiling, "new_issue": bool(args.new_issue),
               "pool_mix": position.mix, "level_sd": args.level_sd if args.level_sd is not None else (position.level_sd or 0.15),
               "record": None if record is None else {
                   "deals": int(len(record)), "age_months": int(position.age), "first_year": int(record["year"].min()), "last_year": int(record["year"].max()),
                   "lenders": int(record["group"].nunique()), "typical_error_log": float(np.sqrt((record["overshoot"] ** 2).mean())), "median_log": float(record["overshoot"].median()),
                   "share_lower_pct": 100 * float((record["overshoot"] < 0).mean()), "largest_multiple": float(np.exp(record["overshoot"].max())),
                   "largest_rate": float(record["rate"].max()), "rate_p95": float(record["rate"].quantile(0.95)),
                   "highest_loss_engine_pct": float(position.loss_by_level()[1].max()),
                   "share_above_pct": {str(k): 100 * float((record["overshoot"] > np.log(1 + k / 100)).mean()) for k in (20, 40, 60, 80, 110)}}}
    (args.out / f"{args.deal}_summary.json").write_text(json.dumps(summary, indent=1))

    chart(table, breakeven, to_date, deal.name, [n for n in names if balances[n] > 0.005], args.out / f"{args.deal}_loss_distribution.png", by_condition=record is None)
    if record is not None:
        record.to_csv(args.out / f"{args.deal}_record.csv", index=False)
        chart_record(record, {n: breakeven_level[n] for n in names if balances[n] > 0.005}, position.age, deal.name, args.out / f"{args.deal}_record.png")
    print(f"\nWrote results to {args.out}")


if __name__ == "__main__":
    main()
