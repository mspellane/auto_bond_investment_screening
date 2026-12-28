"""Stability study of the closed-loop auto credit model.

    python run_autoloop_stability.py [--out outputs/autoloop]

Writes the stability map, threshold tables, shock responses and three charts.
Most parameters are guesses with no evidence behind them (see autoloop/model.py),
so the output describes how the equations behave, not how the market does.
"""
import os

# several runs at once otherwise fight over the linear-algebra library's threads
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse
from dataclasses import replace
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

from autoloop import stability as st
from autoloop.model import Model, Params, recession_path

INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE = "#257de0", "#f47230"
DIVERGING = LinearSegmentedColormap.from_list("stable_runaway", ["#0f4a96", "#6aabf1", "#efefef", "#f7a377", "#b8480f"])


def _style(ax, title: str = "", xlabel: str = "", ylabel: str = "") -> None:
    ax.set_title(title, loc="left", fontsize=10, color=INK, pad=8)
    ax.set_xlabel(xlabel, fontsize=9, color=INK2)
    ax.set_ylabel(ylabel, fontsize=9, color=INK2)
    ax.tick_params(colors=INK2, labelsize=8, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def chart_map(base: Params, out: Path) -> pd.DataFrame:
    theta = np.linspace(0.0, 3.0, 25)
    omega = np.linspace(0.0, 30.0, 25)
    grid = st.scan(base, "theta1", theta, "omega", omega)
    fig, ax = plt.subplots(figsize=(7.2, 5.0), dpi=200)
    spread = max(grid.max() - 1.0, 1.0 - grid.min())
    mesh = ax.pcolormesh(theta, omega, grid, cmap=DIVERGING, norm=TwoSlopeNorm(1.0, 1.0 - spread, 1.0 + spread), shading="gouraud")
    edge = ax.contour(theta, omega, grid, levels=[1.0], colors=[INK], linewidths=2)
    ax.clabel(edge, fmt="boundary", fontsize=8, colors=INK)
    ax.plot([base.theta1], [base.omega], marker="o", markersize=9, color="#ffffff", markeredgecolor=INK, markeredgewidth=1.5)
    ax.annotate("baseline", (base.theta1, base.omega), xytext=(8, 10), textcoords="offset points", fontsize=9, color=INK)
    ax.text(0.12, 3.0, "self-correcting", fontsize=10, color=INK, weight="bold")
    ax.text(2.0, 24.0, "runaway", fontsize=10, color=INK, weight="bold")
    _style(ax, "Where the loop corrects itself and where it runs away",
           "How hard lenders tighten after a loss surprise (theta1)",
           "How strongly weak prices raise default (omega)")
    ax.grid(False)
    bar = fig.colorbar(mesh, ax=ax, pad=0.02)
    bar.set_label("Monthly growth factor of a disturbance (below 1 it dies out)", fontsize=8, color=INK2)
    bar.ax.tick_params(labelsize=8, colors=INK2, length=0)
    bar.outline.set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "stability_map.png")
    plt.close(fig)
    return pd.DataFrame(grid, index=pd.Index(omega.round(3), name="omega"), columns=pd.Index(theta.round(3), name="theta1"))


def chart_responses(base: Params, out: Path) -> pd.DataFrame:
    cases = [
        ("Baseline: settles back", base),
        ("Lenders react 4x as hard: growing boom and bust", replace(base, theta1=2.0)),
        ("Weak prices raise default strongly: a cycle that never fades", replace(base, omega=15.0)),
    ]
    months = 360
    years = np.arange(months) / 12.0
    fig, axes = plt.subplots(2, 3, figsize=(11.0, 5.6), dpi=200, sharex=True, sharey="row")
    rows = []
    for col, (label, params) in enumerate(cases):
        result = Model(params).simulate(months, unemployment=recession_path(months, base=params.u_bar))
        axes[0, col].plot(years, 100 * result["loss_rate"], color=BLUE, linewidth=2)
        axes[1, col].plot(years, 100 * (np.exp(result["price_gap"]) - 1), color=ORANGE, linewidth=2)
        axes[1, col].axhline(0, color=AXIS, linewidth=1)
        _style(axes[0, col], label, "", "Annual loss rate, %" if col == 0 else "")
        _style(axes[1, col], "", "Years (unemployment rises 5 points in year 2)", "Used price vs trend, %" if col == 0 else "")
        for key in ("loss_rate", "price_gap", "standards", "originations", "delinquency_rate"):
            rows.append(pd.DataFrame({"case": label, "month": np.arange(months), "series": key, "value": result[key]}))
    fig.suptitle("The same recession under three settings of the loop", x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(out / "shock_responses.png")
    plt.close(fig)
    return pd.concat(rows, ignore_index=True)


def chart_thresholds(base: Params, out: Path) -> pd.DataFrame:
    variants = [
        ("All channels on", base),
        ("Without the auction-demand channel", replace(base, c_a=0.0)),
        ("Without the volume channel", replace(base, g_s=0.0)),
        ("Without the credit-quality channel", replace(base, b_s=0.0)),
        ("Price channel only", replace(base, g_s=0.0, b_s=0.0)),
        ("Lenders average losses over 24 months, not 6", replace(base, loss_smoothing=24.0)),
    ]
    rows = []
    for label, params in variants:
        limit = st.threshold(params, "theta1", 0.0, 200.0)
        at = st.analyse(Model(replace(params, theta1=limit * 1.02)))
        rows.append({"variant": label, "theta1_threshold": limit, "beyond_it": at.regime,
                     "cycle_years": at.period_months / 12.0 if at.oscillates else float("nan")})
    table = pd.DataFrame(rows)
    fig, ax = plt.subplots(figsize=(8.0, 3.6), dpi=200)
    positions = np.arange(len(table))[::-1]
    ax.barh(positions, table["theta1_threshold"], color=BLUE, height=0.55)
    for y, value in zip(positions, table["theta1_threshold"]):
        ax.text(value + 0.06, y, f"{value:.1f}", va="center", fontsize=9, color=INK)
    ax.axvline(base.theta1, color=INK2, linewidth=1, linestyle=(0, (3, 3)))
    ax.text(base.theta1 + 0.05, len(table) - 0.45, "baseline guess", fontsize=8, color=INK2)
    ax.set_yticks(positions, table["variant"])
    _style(ax, "How hard lenders can react before the cycle grows instead of fading", "Lender reaction to a loss surprise (theta1) at the boundary", "")
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.tick_params(axis="y", labelsize=9, colors=INK)
    fig.tight_layout()
    fig.savefig(out / "lender_thresholds.png")
    plt.close(fig)
    return table


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=Path("outputs/autoloop"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200)
    base = Params()
    model = Model(base)

    at = st.analyse(model)
    print("Steady state:", {k: round(float(v), 4) for k, v in model.steady_flows.items() if k in ("loss_rate", "delinquency_rate", "default_rate_annual", "lgd")})
    print(f"Baseline: {at.regime}; a disturbance shrinks by {100 * (1 - at.spectral_radius):.1f}% a month "
          f"(half-life {at.half_life_months:.0f} months), cycling every {at.period_months / 12:.1f} years.")
    print(f"Price elasticity to repossession volume near balance: {st.price_elasticity_to_repos(base):.3f}")

    limits = []
    for name, low, high, meaning in [
        ("theta1", 0.0, 200.0, "lender tightening per unit of loss surprise"),
        ("omega", 0.0, 400.0, "elasticity of default to the price gap"),
        ("c_a", 0.0, 200.0, "auction demand lost per unit of standards"),
        ("b_s", 0.0, 200.0, "credit-quality gain per unit of standards"),
        ("g_s", 0.0, 200.0, "origination cut per unit of standards"),
        ("repo_share", 0.01, 0.39, "repossession share of auction units"),
        ("psi", 0.0, 200.0, "repossession restraint when prices are weak"),
    ]:
        limit = st.threshold(base, name, low, high)
        limits.append({"parameter": name, "meaning": meaning, "baseline": getattr(base, name),
                       "runaway_from": limit, "multiple_of_baseline": (limit / getattr(base, name)) if limit and getattr(base, name) else float("nan")})
    limits = pd.DataFrame(limits)
    print("\nOne parameter at a time, others at baseline (blank: no runaway in the range tested):")
    print(limits.round(3).to_string(index=False, na_rep=""))

    omega_rows = []
    for label, params in [("lender loop on (baseline)", base), ("lender loop off", replace(base, theta1=0.0)),
                          ("repossessions 20% of auction units", replace(base, repo_share=0.20)),
                          ("buyers half as price-sensitive", replace(base, eps=1.0)),
                          ("dealers never withhold supply", replace(base, eta=0.0)),
                          ("lenders hold back repossessions (psi = 5)", replace(base, psi=5.0))]:
        omega_rows.append({"setting": label, "omega_runaway_from": st.threshold(params, "omega", 0.0, 400.0)})
    omega_table = pd.DataFrame(omega_rows)
    print("\nHow strong the price-to-default link must be before defaults feed on themselves:")
    print(omega_table.round(1).to_string(index=False))

    thresholds = chart_thresholds(base, args.out)
    print("\nLender reaction at the boundary, by which channels are active:")
    print(thresholds.round(2).to_string(index=False, na_rep=""))
    grid = chart_map(base, args.out)
    responses = chart_responses(base, args.out)

    memory = Model(replace(base, theta3=0.05)).simulate(600)
    tail = memory["loss_rate"][-240:]
    print(f"\nLender memory (standards loosen 0.05 a year after losses fade), no outside shock: "
          f"loss rate settles into a range of {100 * tail.min():.2f}% to {100 * tail.max():.2f}%.")

    limits.to_csv(args.out / "single_parameter_thresholds.csv", index=False)
    omega_table.to_csv(args.out / "omega_thresholds.csv", index=False)
    thresholds.to_csv(args.out / "lender_thresholds.csv", index=False)
    grid.to_csv(args.out / "stability_map.csv")
    responses.to_csv(args.out / "shock_responses.csv", index=False)
    print(f"\nWrote charts and CSVs to {args.out}")


if __name__ == "__main__":
    main()
