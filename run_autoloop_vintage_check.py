"""Is the model's 2025-26 delinquency miss an ordinary error, or a sign that something is missing?

    python run_autoloop_vintage_check.py <snapshot folder> <first-month folder> [--out outputs/autoloop_vintage_check]

1. The 2024-26 miss against the model's own past errors.
2. Loan-level vintages: for the first deal of each year 2017-2026 from six lender programmes,
   delinquency at the same deal age and the same credit-score mix, against the pre-pandemic norm.
3. What the model implies for the same vintages at the same ages.
4. The same figures by calendar year, and split into a part that belongs to the year and a part that
   belongs to the deal.
5. A monthly index of borrower condition built from them, which the model can take as an input.

The snapshot folder comes from `python -m autoloop.loan_level <folder> --snapshots`.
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
from autoloop.loan_level import vintage_deals

INK, INK2, GRID, AXIS, BLUE, ORANGE, GREY = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#257de0", "#f47230", "#b0b0b0"
CONFIG = "supply"
NORMAL_UNTIL = pd.Period("2020-02", "M")   # the pre-pandemic norm uses reports up to this month
PRIME_EDGES, SUBPRIME_EDGES = (620, 660, 700, 740), (540, 580, 620, 660)
LENDERS = ("Santander Drive", "Drive", "AmeriCredit", "CarMax", "GM Financial", "World Omni")
# From its 2025 deals CarMax moved riskier loans, at every score, into a separate series of deals, so
# its later deals are a different selection of borrowers. Its earlier deals are compared on scores of
# 620 and over only, because the later ones hold nobody below that.
NOT_COMPARABLE = {"CarMax": 2025}
SERIES = ("default", "entry", "delinquent_stock")
SERIES_LABEL = {"default": "New 90+ day delinquency", "entry": "New 30+ day delinquency", "delinquent_stock": "Balance 90+ days delinquent"}


# ---- 1: the miss against past errors ----------------------------------------------------

def error_check(fitter, mode) -> pd.DataFrame:
    errors = fitter.residuals(mode)   # observed less model, in logs
    rows = {}
    for name in SERIES:
        x = errors[name].dropna()
        past, late = x.loc[:"2023Q4"], x.loc["2024Q1":]
        rho = float(np.corrcoef(x.values[1:], x.values[:-1])[0, 1])
        surprise = pd.Series(x.values[1:] - rho * x.values[:-1], index=x.index[1:])
        surprise_sd = float(surprise.loc[:"2023Q4"].std())
        windows = x.rolling(len(late)).mean().loc[:"2023Q4"].dropna()
        h, start = len(late), float(x.loc["2023Q4"])
        expected = rho ** h * start
        spread = surprise_sd * np.sqrt((1 - rho ** (2 * h)) / (1 - rho ** 2))
        rows[SERIES_LABEL[name]] = {
            "typical error 2004-2023 (sd)": float(past.std()),
            "average error 2024Q1-2026Q3": float(late.mean()),
            "share of earlier windows of the same length at least as far off": float((windows.abs() >= abs(late.mean())).mean()),
            "largest earlier window": float(windows.abs().max()),
            "error in 2026Q3": float(late.iloc[-1]),
            "2026Q3 error in sd of what the 2023Q4 error implied": float((late.iloc[-1] - expected) / spread),
            "quarters in a row the error has grown": int((np.sign(late.diff().dropna().iloc[::-1]) > 0).cumprod().sum()),
        }
    return pd.DataFrame(rows)


# ---- 2: vintages from loan-level snapshots -------------------------------------------------

def _band(score: pd.Series, edges) -> pd.Series:
    value = pd.to_numeric(score, errors="coerce")
    value = value.where(value.between(300, 900))
    labels = [f"below {edges[0]}"] + [f"{a}-{b - 1}" for a, b in zip(edges[:-1], edges[1:])] + [f"{edges[-1]} and over"]
    band = pd.cut(value, [0, *edges, 1000], right=False, labels=labels).astype(object)
    return band.where(value.notna(), "no score")


def _folder(name: str) -> str:
    return name.replace(" ", "_")


def load_snapshots(root: Path, first_root: Path) -> pd.DataFrame:
    """Counts by lender, vintage, deal age and score band."""
    rows = []
    for name, deal in sorted(vintage_deals().items()):
        folder, first_path = root / _folder(name), first_root / f"{_folder(name)}.parquet"
        if not folder.is_dir() or not first_path.exists():
            continue
        edges = PRIME_EDGES if deal["tier"] == "prime" else SUBPRIME_EDGES
        first = pd.read_parquet(first_path, columns=["obligorCreditScore", "filed"])
        issued = pd.Timestamp(first["filed"].iloc[0])
        at_issue = _band(first["obligorCreditScore"], edges).value_counts()
        for path in sorted(folder.glob("*.parquet")):
            frame = pd.read_parquet(path, columns=["obligorCreditScore", "zeroBalanceCode", "currentDelinquencyStatus",
                                                   "reportingPeriodActualEndBalanceAmount", "reportingPeriodEndingDate", "filed"])
            filed = pd.Timestamp(frame["filed"].iloc[0])
            age = int(6 * round((filed - issued).days / 30.44 / 6))   # snapshots are taken six months apart
            if age == 0:
                continue
            period = pd.to_datetime(frame["reportingPeriodEndingDate"].iloc[0], format="%m-%d-%Y").to_period("M")
            code = frame["zeroBalanceCode"].astype("string")
            is_open = (code.isna() & (frame["reportingPeriodActualEndBalanceAmount"].fillna(0) > 0)).to_numpy()
            late = frame["currentDelinquencyStatus"].fillna(0).to_numpy()
            # most lenders report days past due; a few report the number of payments missed
            in_days = np.nanmax(late) > 12
            late30, late60 = (late >= 30, late >= 60) if in_days else (late >= 1, late >= 2)
            band = _band(frame["obligorCreditScore"], edges)
            counts = pd.DataFrame({"band": band, "open": is_open, "late30": is_open & late30, "late60": is_open & late60,
                                   "charged_off": (code == "4").to_numpy(dtype=bool, na_value=False)}).groupby("band").sum()
            for label, c in counts.iterrows():
                rows.append({"issuer": deal["lender"], "tier": deal["tier"], "vintage": deal["vintage"], "age": age, "period": period,
                             "band": label, "reported_in_days": bool(in_days), "loans_at_issue": int(at_issue.get(label, 0)),
                             **c.astype(int).to_dict()})
    return pd.DataFrame(rows)


def seasonal_factors(rates_by_month: Path) -> pd.DataFrame:
    """Month-of-year pattern in the share of open loans 30+ days late, by credit tier.

    From the four deals followed month by month: log share on a cubic in deal age for each deal plus
    month-of-year effects that average to zero, leaving out March 2020 to September 2021.
    """
    m = pd.read_csv(rates_by_month)
    m["month"] = pd.PeriodIndex(m["month"], freq="M")
    m["stock"] = m["loans_delinquent"] / (m["loans_current"] + m["loans_delinquent"])
    first = m.groupby("deal")["month"].transform("min")
    m["deal_age"] = [(a.year - b.year) * 12 + a.month - b.month for a, b in zip(m["month"], first)]
    m = m[(m["deal_age"] >= 4) & (m["deal_age"] <= 48)]
    m = m[~((m["month"] >= pd.Period("2020-03", "M")) & (m["month"] <= pd.Period("2021-09", "M")))]
    factors = {}
    for tier, g in m.groupby("tier"):
        columns = []
        for deal in sorted(g["deal"].unique()):
            flag, years = (g["deal"] == deal).to_numpy(float), g["deal_age"].to_numpy() / 12.0
            columns += [flag, flag * years, flag * years ** 2, flag * years ** 3]
        month = np.array([p.month for p in g["month"]])
        columns += [(month == k).astype(float) - (month == 12).astype(float) for k in range(1, 12)]
        beta = np.linalg.lstsq(np.column_stack(columns), np.log(g["stock"].to_numpy()), rcond=None)[0]
        effect = np.append(beta[-11:], -beta[-11:].sum())
        factors[tier] = np.exp(effect)
    return pd.DataFrame(factors, index=range(1, 13))


def standardise(counts: pd.DataFrame, seasonal: pd.DataFrame) -> pd.DataFrame:
    """Rates by lender, vintage and deal age at a fixed mix of score bands (each lender's all-vintage
    mix), with the month-of-year pattern taken out so deals issued in different seasons compare.

    A cell is `comparable` unless the lender had changed which loans it puts in these deals.
    """
    out = []
    for issuer, group in counts.groupby("issuer"):
        keep = group[~group["band"].isin([f"below {PRIME_EDGES[0]}", "no score"])] if issuer == "CarMax" else group
        mix = keep.drop_duplicates(["vintage", "band"]).groupby("band")["loans_at_issue"].sum()
        mix = mix / mix.sum()
        for (vintage, age), cell in keep.groupby(["vintage", "age"]):
            cell = cell.set_index("band").reindex(mix.index)
            weight = mix.where(cell["open"] > 0, 0.0)
            weight = weight / weight.sum()
            tier, period = cell["tier"].dropna().iloc[0], cell["period"].dropna().iloc[0]
            season = float(seasonal.loc[period.month, tier])
            out.append({
                "issuer": issuer, "tier": tier, "vintage": vintage, "age": age, "period": period,
                "open_loans": int(cell["open"].sum()), "seasonal_factor": season,
                "late30": float((weight * cell["late30"] / cell["open"]).sum()) / season,
                "late60": float((weight * cell["late60"] / cell["open"]).sum()) / season,
                "late30_unadjusted": float((weight * cell["late30"] / cell["open"]).sum()),
                # loans charged off since issue, as a share of loans at issue; cumulative, so not seasonal
                "charged_off": float((weight * cell["charged_off"] / cell["loans_at_issue"]).sum()),
            })
    rates = pd.DataFrame(out)
    rates["comparable"] = ~rates.apply(lambda r: r["vintage"] >= NOT_COMPARABLE.get(r["issuer"], 9999), axis=1)
    for column in ("late30", "late60", "charged_off"):
        normal = rates[(rates["period"] <= NORMAL_UNTIL) & rates["comparable"]].groupby(["issuer", "age"])[column].mean().rename("normal")
        rates = rates.join(normal, on=["issuer", "age"])
        rates[column + "_vs_normal"] = rates[column] / rates["normal"]
        rates = rates.drop(columns="normal")
    return rates


# ---- 3: what the model implies for the same cells -------------------------------------------

def model_implied(rates: pd.DataFrame, first_root: Path, fitter, mode) -> pd.DataFrame:
    """The model's delinquency for each vintage at each age, relative to its own pre-pandemic norm.

    In the model a cohort's entry into delinquency is its age curve times its quality (set by lending
    standards when it was made) times a period factor (unemployment and pandemic support).
    """
    values = fitter.complete(mode)
    model, out = fitter.run(mode)
    months = fitter.drivers.index
    quality = pd.Series(np.exp(-values["b_s"] * out["standards"]), index=months)
    period = pd.Series(np.exp(values["beta_u"] * fitter.drivers["unemployment_gap"].to_numpy()
                              - values["support"] * fitter.drivers["support"].to_numpy()), index=months)
    recent = period.rolling(3).mean()
    rows = []
    names = {(d["lender"], d["vintage"]): name for name, d in vintage_deals().items()}
    for (issuer, vintage), cells in rates.groupby(["issuer", "vintage"]):
        made = pd.to_datetime(pd.read_parquet(first_root / f"{_folder(names[(issuer, vintage)])}.parquet", columns=["originationDate"])["originationDate"],
                              format="%m/%Y", errors="coerce").dt.to_period("M").value_counts()
        made = made[made.index.isin(months)]
        cohort_quality = float((quality.reindex(made.index) * made).sum() / made.sum())
        for _, cell in cells.iterrows():
            if cell["period"] in recent.index:
                rows.append({"issuer": issuer, "vintage": vintage, "age": cell["age"], "period": cell["period"],
                             "cohort_quality": cohort_quality, "period_factor": float(recent[cell["period"]]),
                             "model": cohort_quality * float(recent[cell["period"]])})
    implied = pd.DataFrame(rows)
    normal = implied[(implied["period"] <= NORMAL_UNTIL) & (implied["vintage"] <= 2019)].groupby(["issuer", "age"])["model"].mean().rename("normal")
    implied = implied.join(normal, on=["issuer", "age"])
    implied["model_vs_normal"] = implied["model"] / implied["normal"]
    quality_normal = implied[implied["vintage"] <= 2019].groupby("issuer")["cohort_quality"].mean().rename("quality_normal")
    implied = implied.join(quality_normal, on="issuer")
    implied["cohort_quality_vs_normal"] = implied["cohort_quality"] / implied["quality_normal"]
    return implied.drop(columns=["normal", "quality_normal"])


def by_year(usable: pd.DataFrame, column: str = "late30_vs_normal") -> pd.DataFrame:
    """Delinquency relative to the pre-pandemic norm, by calendar year: each lender's snapshots averaged,
    then the lenders averaged, with the model's figure for the same deals at the same dates."""
    u = usable.dropna(subset=[column]).assign(year=lambda d: d["period"].map(lambda p: p.year))
    table = u.groupby(["year", "issuer"])[column].mean().unstack()
    lenders = [name for name in LENDERS if name in table.columns]
    table = table[lenders]
    table["average"] = table[lenders].mean(axis=1)
    modelled = u.dropna(subset=["model_vs_normal"])
    table["model"] = modelled.groupby(["year", "issuer"])["model_vs_normal"].mean().unstack().mean(axis=1)
    return table


def condition_series(usable: pd.DataFrame, column: str = "late30_vs_normal") -> pd.DataFrame:
    """A monthly index of borrower condition: delinquency relative to the pre-pandemic norm for the same
    lender, deal age, score mix and season.

    Lenders report in different months, so each lender's readings (averaged over its deals in a month)
    are joined up month by month first, without bridging gaps of more than eight months, and the lenders
    are then averaged. At the end each lender's last reading is carried for up to six months.
    """
    u = usable.dropna(subset=[column])
    months = pd.period_range(u["period"].min(), u["period"].max(), freq="M")
    lines = {}
    for issuer, g in u.groupby("issuer"):
        points = g.groupby("period")[column].mean().reindex(months)
        joined = np.log(points).interpolate(limit=8, limit_area="inside")
        lines[issuer] = joined.ffill(limit=6)
    frame = pd.DataFrame(lines)
    out = pd.DataFrame({"log_index": frame.mean(axis=1), "lenders": frame.notna().sum(axis=1)})
    out = out[out["lenders"] >= 3]
    out["index"] = np.exp(out["log_index"])
    out.index.name = "month"
    return out


def deal_and_date_effects(usable: pd.DataFrame, start: int = 2022) -> tuple[pd.Series, pd.DataFrame]:
    """Split the figures since `start` into a part that belongs to the calendar year (the same for every
    deal) and a part that belongs to the deal: log(ratio to norm) = deal effect + year effect."""
    u = usable.dropna(subset=["late30_vs_normal"]).assign(year=lambda d: d["period"].map(lambda p: p.year))
    u = u[u["year"] >= start]
    deals = sorted(set(zip(u["issuer"], u["vintage"])))
    years = sorted(u["year"].unique())
    x = np.zeros((len(u), len(deals) + len(years) - 1))
    for i, (issuer, vintage, year) in enumerate(zip(u["issuer"], u["vintage"], u["year"])):
        x[i, deals.index((issuer, vintage))] = 1.0
        if year != years[0]:
            x[i, len(deals) + years.index(year) - 1] = 1.0
    beta = np.linalg.lstsq(x, np.log(u["late30_vs_normal"].to_numpy()), rcond=None)[0]
    year_effect = pd.Series(np.exp(np.append(0.0, beta[len(deals):])), index=years, name=f"relative to {years[0]}")
    deal_effect = pd.Series(np.exp(beta[:len(deals)]), index=pd.MultiIndex.from_tuples(deals)).unstack(0)
    return year_effect, deal_effect[[name for name in LENDERS if name in deal_effect.columns]]


def chart_years(years: pd.DataFrame, path: Path) -> None:
    lenders = [c for c in years.columns if c not in ("average", "model")]
    fig, ax = plt.subplots(figsize=(8.6, 4.4), dpi=200)
    for i, name in enumerate(lenders):
        ax.plot(years.index, years[name], color=GREY, linewidth=1.1, label="Each of six lender programmes" if i == 0 else None)
    ax.plot(years.index, years["model"], color=BLUE, linewidth=2.2, label="Model, same deals and dates")
    ax.plot(years.index, years["average"], color=INK, linewidth=2.2, label="Average of the six")
    ax.axhline(1.0, color=INK, linewidth=1, linestyle=(0, (3, 3)))
    ax.set_title("Loans 30+ days late relative to the 2017-2019 norm for the same lender, deal age, credit score and season",
                 loc="left", fontsize=9, color=INK, pad=6)
    ax.tick_params(colors=INK2, labelsize=8, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_xticks(list(years.index))
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle("Delinquency at a given credit score has risen every year since 2021; the model expects a turn in 2026",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.text(0.01, 0.01, "First deal of each year from each programme, read every six months of its life up to three years. "
             "The model's 2026 figure uses reports to September.", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    fig.savefig(path)
    plt.close(fig)


def chart(table: pd.DataFrame, path: Path) -> None:
    lenders = [name for name in LENDERS if name in set(table["issuer"])]
    tier = table.drop_duplicates("issuer").set_index("issuer")["tier"]
    fig, axes = plt.subplots(2, 3, figsize=(11.5, 6.6), dpi=200, sharey=True, sharex=True)
    groups = (((2017, 2018, 2019), GREY, "2017-2019 deals"), ((2022, 2023), BLUE, "2022-2023 deals"), ((2024, 2025, 2026), ORANGE, "2024-2026 deals"))
    for ax in axes.ravel()[len(lenders):]:
        ax.axis("off")
    for ax, issuer in zip(axes.ravel(), lenders):
        data = table[(table["issuer"] == issuer) & (table["age"] <= 36) & table["comparable"]]
        for vintages, colour, label in groups:
            for i, vintage in enumerate(vintages):
                d = data[data["vintage"] == vintage].sort_values("age")
                if d.empty:
                    continue
                ax.plot(d["age"], d["late30_vs_normal"], color=colour, linewidth=2 if colour != GREY else 1.3,
                        marker="o", markersize=3.5, label=label if i == 0 else None)
                if colour != GREY:
                    ax.annotate(str(vintage), (d["age"].iloc[-1], d["late30_vs_normal"].iloc[-1]), xytext=(5, 0),
                                textcoords="offset points", fontsize=7.5, color=colour, va="center")
        ax.axhline(1.0, color=INK, linewidth=1, linestyle=(0, (3, 3)))
        ax.set_title(f"{issuer} ({tier[issuer]})", loc="left", fontsize=9, color=INK, pad=6)
        ax.tick_params(colors=INK2, labelsize=8, length=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(AXIS)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.set_xticks(range(6, 37, 6))
        ax.set_xlim(4, 40)
    for ax in axes[-1]:
        ax.set_xlabel("Months since the deal was issued", fontsize=8, color=INK2)
    for ax in axes[:, 0]:
        ax.set_ylabel("30+ days late, relative to\nthe pre-pandemic norm at that age", fontsize=8, color=INK2)
    axes.ravel()[0].legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle("Loans 30+ days late at the same deal age: recent deals against the 2017-2019 norm",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.text(0.01, 0.008, "First deal of each year from each lender programme, at a fixed mix of credit scores, with the seasonal pattern removed. "
             "The norm (dashed line) is the average of the 2017-2019 deals\nat the same age, using reports up to February 2020. "
             "CarMax deals from 2025 are not shown: they hold a different selection of borrowers.", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.05, 1, 0.96))
    fig.savefig(path)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("snapshots", type=Path)
    parser.add_argument("first_months", type=Path)
    parser.add_argument("--out", type=Path, default=Path("outputs/autoloop_vintage_check"))
    parser.add_argument("--series", type=Path, default=Path("data/autoloop_public/derived/borrower_condition.csv"),
                        help="where to write the monthly borrower-condition index the model reads")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 230)

    settings = presets.configuration(CONFIG)
    fitter = cal.Fitter.build(settings.pop("base"), **settings)
    mode = json.loads(Path(f"outputs/autoloop_config_{CONFIG}/best_fit.json").read_text())["full_sample"]

    errors = error_check(fitter, mode)
    print("1. The 2024-26 miss against the model's past errors (observed less model, log points)")
    print(errors.round(2).to_string())

    seasonal = seasonal_factors(Path("outputs/autoloop_loan_level/rates_by_month.csv"))
    counts = load_snapshots(args.snapshots, args.first_months)
    rates = standardise(counts, seasonal)
    implied = model_implied(rates, args.first_months, fitter, mode)
    table = rates.merge(implied[["issuer", "vintage", "age", "model_vs_normal", "cohort_quality_vs_normal", "period_factor"]],
                        on=["issuer", "vintage", "age"], how="left")
    lenders = [name for name in LENDERS if name in set(table["issuer"])]
    left_out = table[~table["comparable"]].groupby(["issuer", "vintage"]).size()
    usable = table[table["comparable"] & (table["age"] <= 36)]
    print(f"\n2. Loans 30+ days late as a share of open loans, relative to the pre-pandemic norm at the same deal age")
    print(f"   {counts['open'].sum():,} loan observations in {table.shape[0]} snapshots of {table.drop_duplicates(['issuer', 'vintage']).shape[0]} deals; "
          f"deals left out as not comparable: {', '.join(f'{i} {v}' for i, v in left_out.index) or 'none'}")
    for issuer in lenders:
        d = usable[usable["issuer"] == issuer]
        print(f"  {issuer} ({d['tier'].iloc[0]})")
        print(d.pivot(index="vintage", columns="age", values="late30_vs_normal").round(2).to_string(na_rep=""))

    # Charge-offs can be counted from a single file only where the lender keeps charged-off loans in its
    # files: CarMax throughout, Santander Drive for about the first year (checked against the monthly panels).
    print("\n   Loans charged off since issue, relative to the pre-pandemic norm at the same deal age")
    for issuer, last_age in (("CarMax", 36), ("Santander Drive", 12)):
        d = table[(table["issuer"] == issuer) & table["comparable"] & (table["age"] <= last_age)]
        print(f"  {issuer}")
        print(d.pivot(index="vintage", columns="age", values="charged_off_vs_normal").round(2).to_string(na_rep=""))

    print("\n3. What the model implies for the same deals (delinquency relative to its own pre-pandemic norm)")
    quality = table.drop_duplicates(["issuer", "vintage"]).pivot(index="vintage", columns="issuer", values="cohort_quality_vs_normal")
    print("   Model's quality of each deal's loans relative to the 2017-2019 deals (above 1: made when standards were loose, more delinquency expected)")
    print(quality[lenders].round(2).T.to_string(na_rep=""))

    # the comparison that decides it: at the same age, the newest deals against the 2022-2023 deals, data and model
    rows = []
    for issuer in lenders:
        d = usable[(usable["issuer"] == issuer) & (usable["age"] <= 18)]
        for label, vintages in (("2022-2023 deals", (2022, 2023)), ("2024 deal", (2024,)), ("2025-2026 deals", (2025, 2026))):
            cell = d[d["vintage"].isin(vintages)]
            if len(cell):
                rows.append({"issuer": issuer, "tier": cell["tier"].iloc[0], "deals": label, "snapshots": len(cell),
                             "data": cell["late30_vs_normal"].mean(), "model": cell["model_vs_normal"].mean()})
    summary = pd.DataFrame(rows)
    print("\n   Delinquency at 6 to 18 months, relative to the pre-pandemic norm at the same age")
    print(summary.round(2).to_string(index=False))
    wide = summary.pivot(index="issuer", columns="deals", values="data").reindex(lenders)
    print("\n   The same, data only, by lender")
    print(wide.round(2).to_string(na_rep=""))

    # the latest readings: every comparable deal's most recent snapshot in 2026
    latest = usable[usable["period"] >= pd.Period("2026-01", "M")].sort_values("period").groupby(["issuer", "vintage"]).tail(1)
    latest = latest[["issuer", "tier", "vintage", "age", "period", "late30_vs_normal", "model_vs_normal"]].sort_values(["tier", "issuer", "vintage"])
    print("\n   Latest reading in 2026 for each deal")
    print(latest.round(2).to_string(index=False))

    years = by_year(usable)
    print("\n4. By calendar year: delinquency relative to the pre-pandemic norm for the same lender, deal age, score mix and season")
    print(years.round(2).to_string(na_rep=""))
    print("   The same for loans 60+ days late (average of lenders):",
          by_year(usable, "late60_vs_normal")["average"].round(2).to_dict())
    year_effect, deal_effect = deal_and_date_effects(usable)
    print("\n   Split since 2022 into what belongs to the year (the same for every deal) and what belongs to the deal")
    print("   Year effect:", year_effect.round(2).to_dict())
    print("   Deal effect, by lender and deal year:")
    print(deal_effect.round(2).to_string(na_rep=""))
    mix = counts.drop_duplicates(["issuer", "vintage", "band"])
    lowest = mix[mix["band"].str.startswith("below") | (mix["band"] == "no score")].groupby(["issuer", "vintage"])["loans_at_issue"].sum()
    low_share = (lowest / mix.groupby(["issuer", "vintage"])["loans_at_issue"].sum()).unstack(0)[lenders]
    print("\n   Share of each deal's loans in the lowest score band or with no score (a check on whether lenders tightened)")
    print(low_share.round(3).to_string(na_rep=""))

    condition = condition_series(usable)
    print(f"\n5. Monthly borrower-condition index, {condition.index[0]} to {condition.index[-1]}; June of each year:")
    print(condition[condition.index.month == 6]["index"].round(2).to_string())
    args.series.parent.mkdir(parents=True, exist_ok=True)
    condition.assign(month=condition.index.astype(str)).set_index("month")[["index", "log_index", "lenders"]].round(5).to_csv(args.series)

    chart(table, args.out / "vintages_against_norm.png")
    chart_years(years, args.out / "delinquency_index_by_year.png")
    years.to_csv(args.out / "by_year.csv")
    year_effect.to_csv(args.out / "year_effects.csv")
    deal_effect.to_csv(args.out / "deal_effects.csv")
    low_share.to_csv(args.out / "lowest_score_share_by_deal.csv")
    errors.to_csv(args.out / "error_check.csv")
    seasonal.to_csv(args.out / "seasonal_factors.csv")
    counts.assign(period=counts["period"].astype(str)).to_csv(args.out / "counts_by_band.csv", index=False)
    table.assign(period=table["period"].astype(str)).to_csv(args.out / "vintage_rates.csv", index=False)
    summary.to_csv(args.out / "same_age_summary.csv", index=False)
    latest.assign(period=latest["period"].astype(str)).to_csv(args.out / "latest_readings.csv", index=False)
    print(f"\nWrote results to {args.out}")


if __name__ == "__main__":
    main()
