"""Size of the repossession-to-price effect once the auction's price response is pinned by supply events.

    python run_autoloop_repo_effect.py [--config supply] [--out outputs/autoloop_repo_effect]

Reads the fit saved by `run_autoloop_calibration.py --config <name>`.

1. The price response to supply and to repossessions, with its uncertainty.
2. A doubling of repossessions: the price change and the change in loss severity.
3. A recession with and without the repossession term.
4. Whether the term moves the loop towards a runaway.
5. The same questions if the auction were as inelastic as the raw correlation of prices with
   repossessions would imply (an upper bound on the effect).
"""
import os

# several runs at once otherwise fight over the linear-algebra library's threads
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse
import json
from dataclasses import replace
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from autoloop import calibrate as cal
from autoloop import presets
from autoloop import stability as st
from autoloop.model import Model

INK, INK2, GRID, AXIS, BLUE, ORANGE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#257de0", "#f47230"


def _style(ax, title):
    ax.set_title(title, loc="left", fontsize=9, color=INK, pad=6)
    ax.tick_params(colors=INK2, labelsize=8, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def supply_slope(eps, base) -> np.ndarray:
    """Long-run log price change per unit log change in auction supply."""
    return -1.0 / (np.asarray(eps, float) + (1.0 - base.forced_share) * base.eta)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", choices=presets.CONFIGURATIONS, default="supply")
    parser.add_argument("--out", type=Path, default=Path("outputs/autoloop_repo_effect"))
    parser.add_argument("--direct", type=Path, default=Path("outputs/autoloop_repo_test/direct_regression.csv"),
                        help="the regression of price changes on the repossession proxy, from run_autoloop_repo_test.py")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200)

    fit_folder = Path(f"outputs/autoloop_config_{args.config}")
    mode = json.loads((fit_folder / "best_fit.json").read_text())["full_sample"]
    draws = pd.read_csv(fit_folder / "posterior_draws.csv")
    evidence = presets.evidence()
    settings = presets.configuration(args.config)
    base = settings.pop("base")
    fitter = cal.Fitter.build(base, **settings)
    params = fitter.params(mode)
    low_share, high_share = evidence["repossession_share_range"]
    central_share = evidence["repossession_share_of_auction_units"]

    # 1. price response to supply, and to repossessions
    slopes = supply_slope(draws["eps"], base)
    quantile = lambda v: [float(np.quantile(v, q)) for q in (0.05, 0.5, 0.95)]
    response = pd.DataFrame(
        {
            "best_fit": [supply_slope(mode["eps"], base).item()] + [share * supply_slope(mode["eps"], base).item() for share in (low_share, central_share, high_share)],
            "p05": [quantile(slopes)[0]] + [share * quantile(slopes)[0] for share in (low_share, central_share, high_share)],
            "median": [quantile(slopes)[1]] + [share * quantile(slopes)[1] for share in (low_share, central_share, high_share)],
            "p95": [quantile(slopes)[2]] + [share * quantile(slopes)[2] for share in (low_share, central_share, high_share)],
        },
        index=["price per unit of log supply"] + [f"price per unit of log repossessions, share {100 * s:.0f}%" for s in (low_share, central_share, high_share)],
    )
    outside = evidence["price_per_log_supply_range"]
    print(f"1. Long-run price response in the fitted model ({args.config} configuration; buyers' elasticity "
          f"{mode['eps']:.2f}, 5th to 95th percentile {quantile(draws['eps'])[0]:.2f} to {quantile(draws['eps'])[2]:.2f})")
    print(response.round(4).to_string())
    print(f"   Direct regressions outside the model put the supply response between {outside[0]:.2f} and {outside[1]:.2f}.")

    # 2. a doubling of repossessions, held until the price has fully adjusted
    rows = []
    for share in (low_share, central_share, high_share):
        for label, eps in (("best fit", mode["eps"]), ("5th percentile of buyers' elasticity", quantile(draws["eps"])[0]),
                           ("95th percentile of buyers' elasticity", quantile(draws["eps"])[2])):
            p = replace(params, repo_share=share, eps=eps)
            x = Model(p, like=fitter.reference).clearing_gap(2.0, 0.0)
            # repossessions, as a multiple of normal, at which the auction clears 5% below normal
            target = np.log(0.95)
            multiple = (np.exp(-eps * target) - (p.forced_share - share) - (1.0 - p.forced_share) * np.exp(p.eta * target)) / share
            rows.append({"repossession_share": share, "case": label, "price_change": float(np.expm1(x)),
                         "severity_change_points": float(100 * (1.0 - params.lgd0) * -np.expm1(x)),
                         "multiple_for_5pct_price_fall": float(multiple)})
    doubling = pd.DataFrame(rows)
    print(f"\n2. Repossessions double and stay there (normal severity {100 * params.lgd0:.0f}% of the balance)")
    print(doubling.round(4).to_string(index=False))

    # 3. a recession with and without the term
    months = 120
    paths = {}
    for label, share in (("with", params.repo_share), ("without", 0.0)):
        model = Model(replace(params, repo_share=share), like=fitter.reference)
        paths[label] = st.shock_response(model, months=months, peak_rise=5.0)
    steady = Model(params, like=fitter.reference).steady_flows
    table = pd.DataFrame(
        {
            label: {
                "lowest price gap": float(p["price_gap"].min()),
                "peak repossessions, multiple of normal": float(p["repo_ratio"].max()),
                "peak severity": float(p["lgd"].max()),
                "peak annual loss rate": float(p["loss_rate"].max()),
                "losses over ten years, multiple of normal": float(p["loss_rate"].sum() / (months * steady["loss_rate"])),
            }
            for label, p in paths.items()
        }
    )
    table["difference"] = table["with"] - table["without"]
    print(f"\n3. Unemployment rises five points, holds a year and recovers over three (repossession share {100 * params.repo_share:.0f}%)")
    print(table.round(4).to_string())

    # 4. does the term move the loop towards a runaway?
    rows = []
    for share in (0.0, low_share, central_share, high_share, 0.38):
        p = replace(params, repo_share=share)
        result = st.analyse(Model(p, like=fitter.reference))
        rows.append({"repossession_share": share, "disturbance_factor": result.spectral_radius, "half_life_months": result.half_life_months,
                     "regime": result.regime, "lender_reaction_threshold": st.threshold(p, "theta1", 0.0, 500.0)})
    stability = pd.DataFrame(rows)
    print(f"\n4. Stability by repossession share (fitted lender reaction {params.theta1:.3f})")
    print(stability.round(4).to_string(index=False))

    # 5. stress: the auction as inelastic as the raw correlation of prices with repossessions would imply.
    # That correlation mixes cause with common cause (a weak economy raises repossessions and lowers
    # prices), so it is an upper bound on the effect. Lowering the buyers' elasticity to match it also
    # makes prices more sensitive to every other driver, which the fit does not support.
    direct = pd.read_csv(args.direct, index_col=0)["coefficient"]
    raw = float(direct[["d_repos", "d_repos_lag1", "d_repos_lag2"]].sum())
    rows = []
    for label, target in (("supply events (fitted)", st.price_elasticity_to_repos(params)), ("half the raw correlation", raw / 2), ("raw correlation", raw)):
        eps = params.repo_share / -target - (1.0 - params.forced_share) * params.eta
        q = replace(params, eps=eps)
        result = st.analyse(Model(q, like=fitter.reference))
        limit = st.threshold(q, "theta1", 0.0, 500.0)
        runs = {k: st.shock_response(Model(replace(q, repo_share=share), like=fitter.reference), months=months, peak_rise=5.0)
                for k, share in (("with", q.repo_share), ("without", 0.0))}
        x = Model(q, like=fitter.reference).clearing_gap(2.0, 0.0)
        rows.append({
            "price_response_to_repossessions": target, "buyers_elasticity": eps, "price_change_if_repossessions_double": float(np.expm1(x)),
            "severity_change_points": float(100 * (1.0 - params.lgd0) * -np.expm1(x)), "regime": result.regime,
            "half_life_months": result.half_life_months, "lender_reaction_share_of_threshold": params.theta1 / limit,
            "recession_price_trough_added": float(runs["with"]["price_gap"].min() - runs["without"]["price_gap"].min()),
            "recession_peak_loss_rate_added": float(runs["with"]["loss_rate"].max() - runs["without"]["loss_rate"].max()),
        })
    stress = pd.DataFrame(rows, index=[r for r in ("supply events (fitted)", "half the raw correlation", "raw correlation")])
    print(f"\n5. Stress: the price response to repossessions raised towards the raw correlation ({raw:.3f} per unit of log repossessions)")
    print(stress.round(4).T.to_string())

    years = np.arange(months) / 12.0
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.9), dpi=200)
    for ax, key, scale, title in ((axes[0], "price_gap", 100.0, "Used-vehicle price, gap from normal, log points (about %)"),
                                  (axes[1], "loss_rate", 100.0, "Annual loss rate, % of balance")):
        ax.plot(years, scale * paths["without"][key], color=INK, linewidth=1.5, label="Repossessions do not move prices")
        ax.plot(years, scale * paths["with"][key], color=BLUE, linewidth=2, label=f"Repossessions are {100 * params.repo_share:.0f}% of auction supply")
        _style(ax, title)
        ax.set_xlabel("Years", fontsize=8, color=INK2)
    axes[0].legend(frameon=False, fontsize=8, loc="lower right")
    gap = table.loc["lowest price gap", "difference"]
    fig.suptitle(f"In a recession, repossessions deepen the price fall by {abs(100 * gap):.1f} log points and barely move losses",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.text(0.01, 0.01, "Unemployment rises five points over a year, holds for a year and recovers over three; nothing else is shocked. "
             "Model fitted with used-vehicle supply entering the auction one for one.", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    fig.savefig(args.out / "recession_with_and_without.png")
    plt.close(fig)

    response.to_csv(args.out / "price_response.csv")
    doubling.to_csv(args.out / "doubling.csv", index=False)
    table.to_csv(args.out / "recession.csv")
    stability.to_csv(args.out / "stability_by_share.csv", index=False)
    stress.to_csv(args.out / "stress_raw_correlation.csv")
    print(f"\nWrote results to {args.out}")


if __name__ == "__main__":
    main()
