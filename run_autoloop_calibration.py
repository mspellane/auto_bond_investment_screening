"""Calibrate the closed-loop auto credit model to public history and test it.

    python run_autoloop_calibration.py [--out outputs/autoloop_calibration] [--quick]

1. Fit the loop parameters to 2004-2026. With --config, a named configuration from
   autoloop.presets decides which series are fitted and which strengths are held at
   values measured outside the model.
2. Sample the uncertainty around the fit, discounting for persistent errors.
3. For each sampled parameter set, test whether the loop is self-correcting.
4. Refit on data up to a split quarter (2019Q4 unless --split says otherwise) and score the
   forward run on the realised drivers.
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
from autoloop import data
from autoloop import presets
from autoloop import stability as st
from autoloop.model import Model

INK, INK2, GRID, AXIS, BLUE, ORANGE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#257de0", "#f47230"
LABELS = {
    "price_gap": "Used-vehicle price vs new, log gap",
    "entry": "New 30+ day delinquency, log deviation",
    "default": "New 90+ day delinquency, log deviation",
    "originations": "Real originations, log deviation",
    "subprime_share": "Subprime share of originations, log deviation",
    "loan_size": "Real amount financed, log deviation",
    "delinquent_stock": "Balance 90+ days delinquent, log deviation",
}


def _style(ax, title):
    ax.set_title(title, loc="left", fontsize=9, color=INK, pad=6)
    ax.tick_params(colors=INK2, labelsize=8, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def chart_fit(fitter, values, path, title, split=None):
    names = list(fitter.series)
    model = fitter.simulate(values).reindex(fitter.observed.index)[names]
    observed = fitter.observed[names]
    mask = np.ones(len(observed), bool) if split is None else np.asarray(observed.index <= pd.Period(split, "Q"))
    model = model - (model[mask] - observed[mask]).mean()
    years = observed.index.year + (observed.index.quarter - 1) / 4
    fig, axes = plt.subplots(4, 2, figsize=(10, 10), dpi=200)
    for ax in axes.ravel()[len(names):-1]:
        ax.axis("off")
    for ax, name in zip(axes.ravel(), names):
        ax.plot(years, observed[name], color=INK, linewidth=1.5, label="observed")
        ax.plot(years, model[name], color=BLUE, linewidth=2, label="model")
        if split is not None:
            ax.axvline(pd.Period(split, "Q").year + 1, color=INK2, linewidth=1, linestyle=(0, (3, 3)))
        _style(ax, LABELS[name])
    axes[0, 0].legend(frameon=False, fontsize=8, loc="upper left")
    axes.ravel()[-1].axis("off")
    note = "Black: observed. Blue: model driven only by unemployment, new-vehicle inventories, loan rates and a pandemic-support indicator."
    if split is not None:
        note += f"\nFitted on data to the dashed line ({split}); everything to its right is a forecast."
    axes.ravel()[-1].text(0.0, 0.6, note, fontsize=8, color=INK2, wrap=True, va="top")
    fig.suptitle(title, x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return model


def chart_regime(ratios, path):
    fig, ax = plt.subplots(figsize=(7.5, 3.8), dpi=200)
    clipped = np.clip(ratios, 0, 2.0)
    bins = np.linspace(0, 2.0, 41)
    inside, outside = clipped[clipped < 1], clipped[clipped >= 1]
    ax.hist(inside, bins=bins, color=BLUE, label="self-correcting")
    ax.hist(outside, bins=bins, color=ORANGE, label="runaway")
    ax.axvline(1.0, color=INK, linewidth=1.5)
    ax.text(1.02, ax.get_ylim()[1] * 0.92, "boundary", fontsize=8, color=INK)
    _style(ax, "Estimated lender reaction as a share of the level at which the cycle starts to grow")
    ax.set_xlabel("Lender reaction divided by its runaway threshold (values above 2 shown at 2)", fontsize=8, color=INK2)
    ax.set_ylabel("Sampled parameter sets", fontsize=8, color=INK2)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def r_squared(observed, model, rows):
    o, m = observed[rows], model[rows]
    m = m.where(o.notna())
    return 1 - ((o - m) ** 2).sum() / ((o - o.mean()) ** 2).sum()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=Path("outputs/autoloop_calibration"))
    parser.add_argument("--quick", action="store_true", help="fewer starts and draws, for a smoke test")
    parser.add_argument("--borrower", choices=("guess", "measured"), default="guess",
                        help="borrower block: the original guesses, or rates measured from loan-level data")
    parser.add_argument("--price-links", action="store_true", help="switch on the measured price links to default and exits")
    parser.add_argument("--config", choices=presets.CONFIGURATIONS,
                        help="a named configuration from autoloop.presets (overrides --borrower and --price-links)")
    parser.add_argument("--split", nargs="+", default=["2019Q4"],
                        help="last quarter of each holdout fit; the model is then run forward to the end of the sample")
    parser.add_argument("--holdout-only", action="store_true",
                        help="skip the full-sample steps and add holdout tests to an existing output folder")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 220)
    starts, iters, draws, burn, n_regime = (1, 300, 300, 100, 20) if args.quick else (4, 3000, 8000, 2000, 200)

    # 1. full-sample fit
    settings = {}
    if args.config:
        settings = presets.configuration(args.config)
        base = settings.pop("base")
        print(f"Configuration {args.config}: fixed {settings.get('fixed')}, supply pass-through "
              f"{settings.get('supply_pass_through', 0.0)}, exit shift {settings.get('exit_shift', 0.0):.3f}, "
              f"loan-to-value elasticity {base.ltv_el:.3f}, series {settings.get('series')}")
    else:
        base = presets.blended(price_links=args.price_links) if args.borrower == "measured" else None
        if base is not None:
            print("Borrower block measured from loan-level data, tiers blended"
                  + (" with price links on:" if args.price_links else ":"),
                  {k: getattr(base, k) for k in presets.BORROWER_FIELDS + ("repo_weights", "omega", "kappa")})
    fitter = cal.Fitter.build(base, **settings)
    series = list(fitter.series)
    if args.holdout_only:
        record = json.loads((args.out / "best_fit.json").read_text())
        for split in args.split:
            record[_key(split)] = holdout(fitter, base, settings, record["full_sample"], split, args.out, max(1, starts // 2), iters)
            (args.out / "best_fit.json").write_text(json.dumps(record, indent=1))
        return
    mode, _ = cal.find_mode(fitter, starts=starts, maxiter=iters)
    weights = fitter.effective_weights(mode)
    fit = fitter.fit_table(mode)
    print("Fit to 2004Q1-2026Q3:")
    print(fit.round(3).to_string())
    print("Effective observations per series (of %s):" % fitter.counts().astype(int).tolist(), np.round(weights, 1).tolist())
    chart_fit(fitter, mode, args.out / "fit_full_sample.png", "Model against history, fitted on the whole sample")

    # 2. uncertainty
    chain = cal.sample(fitter, mode, weights, draws=draws, burn=burn)
    summary = pd.DataFrame(
        {
            "prior_guess": {n: cal.FITTED[n][1] for n in cal.NAMES},
            "best_fit": mode,
            "p05": chain.quantile(0.05),
            "median": chain.median(),
            "p95": chain.quantile(0.95),
        }
    )
    print(f"\nParameters (acceptance rate {chain.attrs['acceptance']:.2f}):")
    print(summary.round(4).to_string(), flush=True)
    # saved now, so the fit survives if a later step is interrupted
    summary.to_csv(args.out / "parameters.csv")
    fit.to_csv(args.out / "fit.csv")
    chain.to_csv(args.out / "posterior_draws.csv", index=False)
    (args.out / "best_fit.json").write_text(json.dumps({"full_sample": mode}, indent=1))

    # 3. regime across the uncertainty
    best = st.analyse(Model(fitter.params(mode), like=fitter.reference))
    best_limit = st.threshold(fitter.params(mode), "theta1", 0.0, 500.0)
    print(f"\nAt the best fit: {best.regime}; disturbance factor {best.spectral_radius:.4f} a month, "
          f"half-life {best.half_life_months:.0f} months, cycle {best.period_months / 12:.1f} years. "
          f"Lender reaction {mode['theta1']:.3f} against a runaway threshold of {best_limit:.3f}.")
    picks = chain.iloc[np.linspace(0, len(chain) - 1, n_regime).astype(int)]
    rows = []
    for _, row in picks.iterrows():
        params = fitter.params(row.to_dict())
        result = st.analyse(Model(params, like=fitter.reference))
        limit = st.threshold(params, "theta1", 0.0, 500.0)
        rows.append({"theta1": row["theta1"], "threshold": limit, "ratio": row["theta1"] / limit if limit else 0.0,
                     "spectral_radius": result.spectral_radius, "regime": result.regime,
                     "cycle_years": result.period_months / 12 if result.oscillates else np.nan})
    regime = pd.DataFrame(rows)
    share = (regime["spectral_radius"] < 1).mean()
    print(f"Across {len(regime)} sampled parameter sets: {100 * share:.0f}% self-correcting. "
          f"Lender reaction as a share of its threshold: median {regime['ratio'].median():.2f}, "
          f"5th to 95th percentile {regime['ratio'].quantile(0.05):.2f} to {regime['ratio'].quantile(0.95):.2f}.")
    print(regime["regime"].value_counts().to_string(), flush=True)
    regime.to_csv(args.out / "regime_by_draw.csv", index=False)
    chart_regime(regime["ratio"].to_numpy(), args.out / "regime_distribution.png")

    # the Fed loan officer survey was not used in the fit: an outside check on the standards series
    corr = survey_correlation(fitter, mode)
    print(f"\nOutside check: correlation between the model's quarterly change in standards and the Fed survey's "
          f"net share of banks tightening auto standards: {corr:.2f}")
    record = {"full_sample": mode, "survey_correlation": corr}
    (args.out / "best_fit.json").write_text(json.dumps(record, indent=1))

    # 4. holdout tests: fit to the split quarter, run forward on the realised drivers
    for split in args.split:
        record[_key(split)] = holdout(fitter, base, settings, mode, split, args.out, max(1, starts // 2), iters)
        (args.out / "best_fit.json").write_text(json.dumps(record, indent=1))
    print(f"\nWrote results to {args.out}")


def survey_correlation(fitter, mode) -> float:
    sloos = data.fred("STDSAUTO").groupby(lambda p: p.asfreq("Q")).mean()
    standards = fitter.simulate(mode)["standards"]
    change = standards.diff().reindex(sloos.index).dropna()
    return float(np.corrcoef(change, sloos.reindex(change.index))[0, 1])


def _key(split: str) -> str:
    return "to_2019" if split == "2019Q4" else f"to_{split}"


def holdout(fitter, base, settings, mode, split: str, out: Path, starts: int, iters: int) -> dict:
    """Fit on data up to `split`, run forward to the end of the sample on the realised drivers, and score."""
    series = list(fitter.series)
    year = pd.Period(split, "Q").year
    early = cal.Fitter.build(base, end=split, **settings)
    early_mode, _ = cal.find_mode(early, starts=starts, maxiter=iters)
    if pd.Period(split, "Q") < pd.Period("2021Q4", "Q"):
        early_mode["support"] = mode["support"]  # not identifiable before 2020; taken from the full-sample fit
    first = split == "2019Q4"
    model = chart_fit(fitter, early_mode, out / ("fit_out_of_sample.png" if first else f"fit_holdout_{split}.png"),
                      f"Fitted on 2004-{year}, then run forward through {year + 1}-2026", split=split)
    observed = fitter.observed[series]
    after = np.asarray(observed.index > pd.Period(split, "Q"))
    no_support = dict(early_mode, support=1e-9)
    model_ns = fitter.simulate(no_support).reindex(observed.index)[series]
    model_ns = model_ns - (model_ns[~after] - observed[~after]).mean()
    gap = (observed - model)[after]
    test = pd.DataFrame(
        {
            f"in_sample_2004_{year}": r_squared(observed, model, ~after),
            f"forecast_{year + 1}_2026": r_squared(observed, model, after),
            "forecast_without_support_term": r_squared(observed, model_ns, after),
            # how far off the forecast was, in log points: the average gap and the typical size of the gap
            "forecast_average_gap": gap.mean(),
            "forecast_typical_gap": np.sqrt((gap ** 2).mean()),
        }
    )
    print(f"\nFitted to {split}. Share of variation explained (1 is perfect, below 0 is worse than a flat line), "
          "and the forecast's gap from the data in log points:")
    print(test.round(2).to_string())
    print(f"Parameters fitted on 2004-{year}:")
    print(pd.Series(early_mode).round(4).to_string(), flush=True)
    test.to_csv(out / ("out_of_sample.csv" if first else f"holdout_{split}.csv"))
    return early_mode


if __name__ == "__main__":
    main()
