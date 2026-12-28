"""Compare the four named configurations after `run_autoloop_calibration.py --config <name>` has run for each.

    python run_autoloop_config_summary.py [--out outputs/autoloop_config_summary]

Prints and saves: fit to the whole sample, the 2020-2026 forecast from a fit that stops in
2019, the stability verdict, the main fitted parameters, and how far each configuration
is from the data in 2024-2026.
"""
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from autoloop import calibrate as cal
from autoloop import presets

INK, INK2, GRID, AXIS, BLUE, ORANGE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#257de0", "#f47230"
LABELS = {"baseline": "Baseline", "evidence": "Measured channels", "supply": "Supply driver", "both": "Both"}
LATE = ("2024Q1", "2026Q3")
COMPARED = ("baseline", "evidence", "supply", "both")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=Path("outputs/autoloop_config_summary"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 220)

    fit, forecast, early_fit, stability, parameters, late, paths = {}, {}, {}, {}, {}, {}, {}
    for name in COMPARED:
        folder = Path(f"outputs/autoloop_config_{name}")
        best = json.loads((folder / "best_fit.json").read_text())
        fit[name] = pd.read_csv(folder / "fit.csv", index_col=0)["r_squared"]
        test = pd.read_csv(folder / "out_of_sample.csv", index_col=0)
        forecast[name], early_fit[name] = test["forecast_2020_2026"], test["in_sample_2004_2019"]
        regime = pd.read_csv(folder / "regime_by_draw.csv")
        draws = pd.read_csv(folder / "posterior_draws.csv")
        mode = best["full_sample"]
        stability[name] = {
            "lender reaction, best fit": mode["theta1"],
            "lender reaction, 5th percentile": draws["theta1"].quantile(0.05),
            "lender reaction, 95th percentile": draws["theta1"].quantile(0.95),
            "share of threshold, median": regime["ratio"].median(),
            "share of threshold, 95th percentile": regime["ratio"].quantile(0.95),
            "sampled sets self-correcting, of 200": int((regime["spectral_radius"] < 1).sum()),
            "survey correlation": best["survey_correlation"],
        }
        parameters[name] = {k: mode[k] for k in ("theta1", "tau", "loss_smoothing", "g_s", "b_s", "c_a", "c_u", "c_n", "eps", "lam", "beta_u")}
        settings = presets.configuration(name)
        fitter = cal.Fitter.build(settings.pop("base"), **settings)
        residual = fitter.residuals(mode)   # observed less model, means removed over the whole sample
        late[name] = residual.loc[LATE[0]:LATE[1]].mean()
        model = fitter.simulate(mode).reindex(fitter.observed.index)[list(fitter.series)]
        paths[name] = model - (model - fitter.observed[list(fitter.series)]).mean()
        observed = fitter.observed[list(fitter.series)]

    tables = {
        "fit_2004_2026": pd.DataFrame(fit), "fit_2004_2019_when_fitted_to_2019": pd.DataFrame(early_fit),
        "forecast_2020_2026": pd.DataFrame(forecast), "stability": pd.DataFrame(stability),
        "parameters": pd.DataFrame(parameters), "gap_2024_2026": pd.DataFrame(late),
    }
    titles = {
        "fit_2004_2026": "Share of variation explained, fitted to 2004-2026",
        "fit_2004_2019_when_fitted_to_2019": "Share of variation explained in 2004-2019, fitted to 2004-2019",
        "forecast_2020_2026": "Share of variation explained in 2020-2026 by the fit that stops in 2019 (below 0 is worse than a flat line)",
        "stability": "Stability", "parameters": "Best-fit parameters",
        "gap_2024_2026": "Average of observed less model over 2024Q1-2026Q3, log points (positive: the model is too low)",
    }
    for key, table in tables.items():
        print(f"\n{titles[key]}")
        print(table.round(3).to_string())
        table.to_csv(args.out / f"{key}.csv")

    # the three delinquency series since 2015, observed against baseline and the measured-channel configuration
    names = ("entry", "default", "delinquent_stock")
    heads = ("New 30+ day delinquency", "New 90+ day delinquency", "Balance 90+ days delinquent")
    window = observed.loc["2015Q1":]
    years = window.index.year + (window.index.quarter - 1) / 4
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), dpi=200)
    for ax, name, head in zip(axes, names, heads):
        ax.plot(years, window[name], color=INK, linewidth=1.5, label="Observed")
        ax.plot(years, paths["baseline"].loc["2015Q1":, name], color=BLUE, linewidth=2, label="Baseline")
        ax.plot(years, paths["evidence"].loc["2015Q1":, name], color=ORANGE, linewidth=2, label="Measured channels")
        ax.set_title(head + ", log deviation", loc="left", fontsize=9, color=INK, pad=6)
        ax.tick_params(colors=INK2, labelsize=8, length=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(AXIS)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
    axes[0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.suptitle("Delinquency since 2015: the measured channels move the model only slightly", x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(args.out / "delinquency_since_2015.png")
    plt.close(fig)
    print(f"\nWrote results to {args.out}")


if __name__ == "__main__":
    main()
