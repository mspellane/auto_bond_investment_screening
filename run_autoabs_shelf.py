"""Calibrate the loan engine to a lender's whole shelf, so that a new deal of that lender can be reviewed.

    python run_autoabs_shelf.py <folder of loan-level files by deal> [--lender exeter]

A new deal has no history. This reads every earlier deal of the lender: its loans at the start (loan-level
files) and what happened to it (the static pool tables in the lender's latest prospectus).

1. How the chance of falling late varies with a loan's terms, and so how each deal's pool compares; and
   how much of their interest late loans pay.
2. The lender's response to the borrower-condition index, and each deal's own levels.
3. The test that matters for a new deal: set each earlier deal's levels only from deals issued before it,
   project its life on the realised path, and compare with what happened.
4. The levels, and their uncertainty, to use for the lender's next deal.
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
from autoabs import scenario, shelf

INK, INK2, GRID, AXIS, BLUE, ORANGE, GREY = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#257de0", "#f47230", "#b0b0b0"
RECENT = (1, 2, 4)    # candidates for how many of the latest earlier deals set a new deal's levels
MIN_MONTHS = 8        # a deal needs this much history before its levels mean anything
SCALE = {"score": "50 points higher credit score", "no_score": "no credit score", "rate": "4 points higher contract rate",
         "loan_to_value": "20 points higher loan-to-value", "payment_to_income": "4 points higher payment-to-income",
         "term": "6 months longer term", "new_vehicle": "new vehicle", "amount": "loan 2.7 times larger"}


def chart(paths: pd.DataFrame, lender: str, recent: int, path: Path) -> None:
    """The new-deal test for the eight latest deals with a year of history."""
    from matplotlib.ticker import MaxNLocator

    lengths = paths.groupby("deal")["month"].max()
    show = list(lengths[lengths >= 12].index)[-8:]
    fig, axes = plt.subplots(2, 4, figsize=(11.5, 5.4), dpi=200, sharey=True)
    for ax, n in zip(axes.ravel(), show):
        g = paths[paths["deal"] == n]
        ax.plot(g["month"], g["actual"], color=INK, linewidth=1.6, label="What happened")
        ax.plot(g["month"], g["projected"], color=BLUE, linewidth=2, label="Projected from the deal before it")
        ax.set_title(f"{lender.capitalize()} {n}", loc="left", fontsize=9, color=INK, pad=5)
        ax.tick_params(colors=INK2, labelsize=7.5, length=0)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=6, integer=True))
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(AXIS)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
    for ax in axes[1]:
        ax.set_xlabel("Months since the start", fontsize=8, color=INK2)
    for ax in axes[:, 0]:
        ax.set_ylabel("Cumulative net loss, %", fontsize=8, color=INK2)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0.005, 0.935), ncol=2)
    fig.suptitle("A new deal projected only from the lender's earlier deals, against what happened", x=0.01, ha="left", fontsize=11, color=INK)
    basis = "the deal" if recent == 1 else f"the {recent} deals"
    fig.text(0.01, 0.01, f"Each deal's levels are set from {basis} issued just before it, as known at its issue. The path of unemployment, "
             "used-vehicle prices and borrower condition is as realised.", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.90))
    fig.savefig(path)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("panel", type=Path)
    parser.add_argument("--lender", default="exeter")
    parser.add_argument("--config", default="condition")
    parser.add_argument("--out", type=Path, default=Path("outputs/autoabs_shelf"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 250)

    national = scenario.National.load(args.config)
    rates = national.rates(args.lender)
    static = pd.read_csv(f"data/autoabs_public/{args.lender}_static_pools.csv", dtype={"deal": str})
    folders = {f.name.split("_", 1)[1]: f for f in sorted(args.panel.iterdir()) if f.is_dir() and f.name.split("_", 1)[1] in set(static["deal"])}
    whole = {name: f for name, f in folders.items() if len(list(f.glob("*.parquet"))) > 8}      # deals with every monthly file

    # 1. loans compared, and what late loans pay
    mix = shelf.fit_mix(whole)
    print(f"1. Chance of a paying loan falling 30 days late in a month, from {mix['loan_months']:,} loan-months of {len(whole)} deals "
          f"(average {100 * mix['monthly_rate']:.2f}%). Effect of each loan term, as a multiple of the odds:")
    print(pd.Series({SCALE[f]: np.exp(mix["coefficients"][f]) for f in shelf.FEATURES}).round(3).to_string())
    deals = {name: shelf.load_deal(name, folder, static, national, mix) for name, folder in folders.items()}
    unplaced = [name for name, d in deals.items() if d is None]
    deals = {name: d for name, d in deals.items() if d is not None and len(d.actual) >= 2}
    print(f"\n   {len(deals)} deals placed on their reported history" + (f"; no file could be placed for {', '.join(unplaced)}" if unplaced else "")
          + ". Months of each deal's life before its first usable file: "
          + ", ".join(f"{n}: {d.months_before}" for n, d in deals.items() if d.months_before > 1) + "; the rest 0 or 1.")
    reference = float(np.mean([d.mix for d in deals.values()]))
    mix["reference"] = reference
    for d in deals.values():
        d.mix /= reference
    usable = [n for n in sorted(deals) if len(deals[n].actual) >= MIN_MONTHS]
    paid = pd.DataFrame({name: shelf.interest_paid(folder) for name, folder in whole.items()}).T
    late_share = float(paid["engine_share"].median())
    print("\n   Interest collected as a share of contract interest, by whether the loan was 30 or more days late at the start of the month:")
    print(paid.round(3).to_string())
    print(f"   The engine takes loans that are not late to pay all their interest, so late loans are given {late_share:.2f} to match the total.")

    def paths(name: str, response: scenario.Response, months: int | None = None) -> pl.Paths:
        d = deals[name]
        return national.deal_paths(d.pool.as_of + 1, len(d.actual) if months is None else months, response)

    def first_guess(name: str) -> pl.Servicing:
        return pl.Servicing(entry=deals[name].mix, interest_on_late=late_share)

    def settle(response: scenario.Response) -> dict:
        """Each deal's levels from its whole history, given the lender's response."""
        found = {n: shelf.calibrate(deals[n], rates, paths(n, response), start=first_guess(n)) for n in usable}
        return {n: s for n, s in found.items() if s is not None}

    def earlier_levels(response: scenario.Response, servicing: dict) -> dict:
        """For each deal, the levels of the latest deals issued before it, as they stood at its start."""
        out = {}
        for n in servicing:
            start = deals[n].pool.as_of
            found = []
            for e in sorted((e for e in servicing if e < n), reverse=True):
                known = int((deals[e].actual.index <= start).sum())            # months of e's history seen by then
                if known < MIN_MONTHS:
                    continue
                s = shelf.calibrate(deals[e], rates, paths(e, response, known), months=known, start=first_guess(e))
                if s is not None:
                    found.append({"deal": e, "beyond_mix": s.entry / deals[e].mix, "prepay": s.prepay, "severity": s.severity})
                if len(found) == max(RECENT):
                    break
            out[n] = pd.DataFrame(found)          # latest first
        return out

    def new_deal_test(response: scenario.Response, servicing: dict, priors: dict, recent: int) -> tuple[pd.DataFrame, dict]:
        """Each deal projected with levels taken only from the `recent` latest deals issued before it."""
        rows, curves = [], {}
        for n in servicing:
            d = deals[n]
            prior = priors[n].head(recent)
            if len(priors[n]) < 2 or len(d.actual) < 9:
                continue
            guess = pl.Servicing(entry=d.mix * float(prior["beyond_mix"].median()), prepay=float(prior["prepay"].median()),
                                 severity=float(prior["severity"].median()), interest_on_late=late_share)
            m = shelf.project(d, rates, paths(n, response), guess)
            curves[n] = (d.actual, m)
            row = {"deal": n, "months": len(d.actual), "from": ", ".join(sorted(prior["deal"])), "entry_predicted": guess.entry, "entry_actual": servicing[n].entry,
                   "severity_predicted": guess.severity, "severity_actual": servicing[n].severity, "prepay_predicted": guess.prepay, "prepay_actual": servicing[n].prepay}
            for at in (12, 24, len(d.actual)):
                if at <= len(d.actual):
                    label = "latest" if at == len(d.actual) else f"{at}m"
                    row[f"net_loss_{label}_actual"] = 100 * d.actual["cum_net_loss"].iloc[at - 1]
                    row[f"net_loss_{label}_projected"] = 100 * m["cum_net_loss"].iloc[at - 1]
            rows.append(row)
        test = pd.DataFrame(rows).set_index("deal")
        test["net_loss_ratio"] = test["net_loss_latest_projected"] / test["net_loss_latest_actual"]
        test["entry_ratio"] = test["entry_predicted"] / test["entry_actual"]
        return test, curves

    def miss(test: pd.DataFrame, since: str = "0") -> float:
        seasoned = test[(test["months"] >= 12) & (test.index >= since)]
        return float(np.sqrt(np.mean(np.log(seasoned["net_loss_ratio"]) ** 2)))

    # 2. the response to the borrower-condition index: measured on this lender, or taken from the lender it was first measured on
    fit_on = [n for n in usable if len(deals[n].actual) >= 18]
    measured = scenario.Response(entry=0.5, exit=0.8)
    for _ in range(3):
        servicing = settle(measured)
        measured = scenario.fit_response(national, rates, {n: deals[n].pool for n in fit_on}, {n: deals[n].actual for n in fit_on},
                                         servicing={n: servicing[n] for n in fit_on})
    other = json.loads(Path("outputs/autoabs_backtest/lender_response.json").read_text())
    candidates = {"none": scenario.Response(), f"fitted on {args.lender}": measured,
                  f"as measured on {other['lender']}": scenario.Response(entry=other["entry"], exit=other["exit"])}
    print(f"\n2. Response to the borrower-condition index. Fitted on {len(fit_on)} deals of this lender: entry {measured.entry:.2f}, exit slowdown {measured.exit:.2f}.")
    print("   Each candidate is judged by the new-deal test below (typical miss in net loss to date, log points):")
    results = {}
    for label, response in candidates.items():
        servicing = settle(response)
        priors = earlier_levels(response, servicing)
        test, _ = new_deal_test(response, servicing, priors, max(RECENT))
        results[label] = (response, servicing, priors, test)
        print(f"     {label:36s} entry {response.entry:.2f}, exit {response.exit:.2f}: all deals {miss(test):.3f}; deals from 2024 on {miss(test, '2024'):.3f}; "
              f"from 2025 on {miss(test, '2025'):.3f}")
    chosen = min(results, key=lambda k: miss(results[k][3], "2024"))
    response, servicing, priors, _ = results[chosen]
    print(f"   Used: {chosen}")
    print("   How many of the latest earlier deals should set a new deal's levels (same test):")
    by_count = {}
    for count in RECENT:
        by_count[count] = new_deal_test(response, servicing, priors, count)
        t = by_count[count][0]
        print(f"     latest {count}: all deals {miss(t):.3f}; deals from 2024 on {miss(t, '2024'):.3f}; from 2025 on {miss(t, '2025'):.3f}; "
              f"median projected over actual {t.loc[t['months'] >= 12, 'net_loss_ratio'].median():.2f}")
    recent = min(by_count, key=lambda k: miss(by_count[k][0]))
    test, curves = by_count[recent]
    print(f"   Used: latest {recent}")
    rows = []
    for n, s in servicing.items():
        d = deals[n]
        m = shelf.project(d, rates, paths(n, response), s)
        keep = np.arange(len(d.actual)) >= min(8, len(d.actual) - 1)
        gap = lambda column: float(np.sqrt(np.mean(np.log(m[column].to_numpy()[keep] / d.actual[column].to_numpy()[keep]) ** 2)))
        rows.append({"deal": n, "months": len(d.actual), "score": d.score, "restricted": d.restricted, "pool_mix": d.mix, "entry_level": s.entry,
                     "level_beyond_mix": s.entry / d.mix, "prepay_level": s.prepay, "severity_added": s.severity,
                     "net_loss_%": 100 * d.actual["cum_net_loss"].iloc[-1], "late_gap": gap("late_share"), "default_gap": gap("cum_default"), "net_loss_gap": gap("cum_net_loss")})
    levels = pd.DataFrame(rows).set_index("deal")
    print("\n   Each deal's levels from its whole history (gaps are typical log misses along the path, from month 9):")
    print(levels.round(3).to_string())

    # 3. the new-deal test
    print(f"\n3. New-deal test: each deal's levels set from the {recent} latest issued before it, as they stood then; projected on the realised path")
    print(test[["months", "from", "entry_predicted", "entry_actual", "severity_predicted", "severity_actual", "net_loss_latest_actual", "net_loss_latest_projected",
                "net_loss_ratio"]].round(3).to_string())
    seasoned = test[test["months"] >= 12]
    level_sd = float(np.sqrt(np.mean(np.log(seasoned["entry_ratio"]) ** 2)))
    severity_sd = float(np.sqrt(np.mean((seasoned["severity_predicted"] - seasoned["severity_actual"]) ** 2)))
    loss_miss = miss(test)
    print(f"   Deals with a year or more of history ({len(seasoned)}): projected over actual net loss {seasoned['net_loss_ratio'].min():.2f} to "
          f"{seasoned['net_loss_ratio'].max():.2f}, median {seasoned['net_loss_ratio'].median():.2f}; typical miss {loss_miss:.2f} in log points.")
    print(f"   Typical error in the level of falling late {level_sd:.2f} (log points), in the loss share on charge-off {severity_sd:.3f}")

    # 4. the levels for the lender's next deal
    latest = levels[levels["months"] >= MIN_MONTHS].tail(recent)
    new = {"lender": args.lender, "config": args.config, "response": {"entry": response.entry, "exit": response.exit}, "response_basis": chosen,
           "mix": mix, "from_deals": list(latest.index), "latest_deals_used": recent,
           "level_beyond_mix": float(latest["level_beyond_mix"].median()), "prepay": float(latest["prepay_level"].median()),
           "severity": float(latest["severity_added"].median()), "interest_on_late": late_share,
           "level_sd": level_sd, "severity_sd": severity_sd, "new_deal_loss_miss": loss_miss, "new_deal_loss_miss_since_2024": miss(test, "2024"),
           "deals_tested": int(len(seasoned))}
    print(f"\n4. For the next deal, from {', '.join(latest.index)}: level beyond pool mix {new['level_beyond_mix']:.3f}, prepayment {new['prepay']:.2f}, "
          f"added loss share {new['severity']:+.3f}, interest from late loans {late_share:.2f}")
    (args.out / f"{args.lender}.json").write_text(json.dumps(new, indent=1))
    levels.to_csv(args.out / f"{args.lender}_deal_levels.csv")
    test.to_csv(args.out / f"{args.lender}_new_deal_test.csv")
    paid.to_csv(args.out / f"{args.lender}_interest_paid.csv")

    paths_table = pd.concat([pd.DataFrame({"deal": n, "month": np.arange(1, len(a) + 1), "actual": 100 * a["cum_net_loss"].to_numpy(),
                                           "projected": 100 * m["cum_net_loss"].to_numpy()}) for n, (a, m) in curves.items()])
    paths_table.to_csv(args.out / f"{args.lender}_new_deal_paths.csv", index=False)
    chart(paths_table, args.lender, recent, args.out / f"{args.lender}_new_deal_test.png")
    print(f"\nWrote results to {args.out}")


if __name__ == "__main__":
    main()
