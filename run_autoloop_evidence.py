"""Measure, outside the fitted model, the strengths the aggregate data cannot identify.

    python run_autoloop_evidence.py <monthly panel folder> <first-month folder> [--out outputs/autoloop_evidence]

1. Delinquency response to payment burden and to loan-to-value (loan-level, four deals).
2. Severity response to loan-to-value (loan-level, four deals).
3. Change in exit rates from delinquency between the 2018 and 2022 deals at the same deal age.
4. Loan size, loan-to-value and credit score at origination, 2016-2026, from the first
   loan-level file of every CarMax and Santander Drive deal, and how they move with prices.
5. Price response to used-vehicle supply fixed by new-vehicle sales one to five years earlier.
6. Repossession share of auction supply from published counts.
7. Recoveries on charged-off loans against prices now and prices when the loans were made.

Writes evidence.json, which autoloop.presets reads.
"""
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from autoloop import calibrate as cal
from autoloop import data, presets
from autoloop import loan_transitions as lt
from autoloop.loan_level import DEALS
from autoloop.model import Model


INK, INK2, GRID, AXIS, BLUE, ORANGE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#257de0", "#f47230"
SUPPLY_CONTROLS = ["inventory", "unemployment", "rate", "support", "trend"]


def _style(ax, title):
    ax.set_title(title, loc="left", fontsize=9, color=INK, pad=6)
    ax.tick_params(colors=INK2, labelsize=8, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def within(frame: pd.DataFrame, columns: list[str], group: pd.Series) -> pd.DataFrame:
    return frame[columns] - frame.groupby(group)[columns].transform("mean")


def ols(y, columns: dict, hac_lags: int = 0) -> pd.DataFrame:
    """Least squares with a constant; Newey-West standard errors if hac_lags > 0."""
    x = np.column_stack([np.ones(len(y))] + list(columns.values()))
    beta = np.linalg.lstsq(x, y, rcond=None)[0]
    e = y - x @ beta
    xtx = np.linalg.inv(x.T @ x)
    if hac_lags:
        s = (x * e[:, None]).T @ (x * e[:, None])
        for lag in range(1, hac_lags + 1):
            g = (x[lag:] * e[lag:, None]).T @ (x[:-lag] * e[:-lag, None])
            s += (1 - lag / (hac_lags + 1)) * (g + g.T)
        cov = xtx @ s @ xtx
    else:
        cov = xtx * e.var(ddof=x.shape[1])
    table = pd.DataFrame({"coefficient": beta, "std_error": np.sqrt(np.diag(cov))}, index=["constant"] + list(columns))
    table.attrs["r_squared"] = float(1 - e.var() / np.var(y))
    return table


# ---- 1 and 2: loan-level elasticities ------------------------------------------------

def loan_level_elasticities(panel_root: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    entry_rows, severity_rows = [], []
    for label, (_, tier) in DEALS.items():
        panel = lt.load_deal(panel_root / label.replace(" ", "_"))
        panel["ltv"] = panel["originalLoanAmount"] / panel["vehicleValueAmount"]
        panel["score"] = pd.to_numeric(panel["obligorCreditScore"], errors="coerce")
        moves = lt.transitions(panel)
        moves = moves[(moves["condition"] == lt.CURRENT) & (moves["age"] <= 60)]
        pti = moves["paymentToIncomePercentage"]
        moves = moves[(moves["ltv"] > 0.3) & (moves["ltv"] < 2.5) & moves["score"].between(300, 900) & (pti > 0.01) & (pti < 0.5)]
        if len(moves) > 1_500_000:
            moves = moves.sample(1_500_000, random_state=0)
        frame = pd.DataFrame(
            {
                "y": (moves["next_condition"] == lt.DELINQUENT).astype(float),
                "log_pti": np.log(moves["paymentToIncomePercentage"]),
                "log_ltv": np.log(moves["ltv"]),
                "new": (moves["vehicleNewUsedCode"].astype(str) == "1").astype(float),
                "term": moves["originalLoanTerm"],
            }
        )
        # compare loans within the same month, 20-point score band and six-month age band
        cell = moves["month"].astype(str) + "|" + (moves["score"] // 20).astype(int).astype(str) + "|" + (moves["age"] // 6).astype(int).astype(str)
        columns = ["log_pti", "log_ltv", "new", "term"]
        d = within(frame, ["y"] + columns, cell)
        fit = ols(d["y"].to_numpy(), {c: d[c].to_numpy() for c in columns})
        mean = frame["y"].mean()
        entry_rows.append({"deal": label, "tier": tier, "loan_months": len(frame), "monthly_entry": mean,
                           "payment_burden_elasticity": fit.loc["log_pti", "coefficient"] / mean,
                           "payment_burden_se": fit.loc["log_pti", "std_error"] / mean,
                           "loan_to_value_elasticity": fit.loc["log_ltv", "coefficient"] / mean,
                           "loan_to_value_se": fit.loc["log_ltv", "std_error"] / mean})

        off = lt.seasoned_losses(lt.charge_offs(panel))
        off = off.assign(ltv=off["original_amount"] / off["vehicle_value"], loss_share=(off["net_loss"] / off["balance_before"]).clip(-0.5, 1.5))
        off = off[(off["ltv"] > 0.3) & (off["ltv"] < 2.5)]
        d = within(off.assign(log_ltv=np.log(off["ltv"])), ["loss_share", "log_ltv"], off["charge_off_month"].dt.asfreq("Q").astype(str))
        slope = float((d["log_ltv"] * d["loss_share"]).sum() / (d["log_ltv"] ** 2).sum())
        resid = d["loss_share"] - slope * d["log_ltv"]
        severity_rows.append({"deal": label, "tier": tier, "charge_offs": len(off), "mean_severity": off["loss_share"].mean(),
                              "severity_per_log_ltv": slope, "se": float(np.sqrt(resid.var() / (d["log_ltv"] ** 2).sum())),
                              "structural_form_implies": 1 - off["loss_share"].mean()})
        print(f"  loan-level elasticities: {label} done", flush=True)
    return pd.DataFrame(entry_rows).set_index("deal"), pd.DataFrame(severity_rows).set_index("deal")


# ---- 3: exits at the same deal age ----------------------------------------------------

def exit_slowdown(rates_by_month: Path) -> pd.DataFrame:
    monthly = pd.read_csv(rates_by_month)
    monthly["month"] = pd.PeriodIndex(monthly["month"], freq="M")
    first = monthly.groupby("deal")["month"].transform("min")
    monthly["deal_age"] = [(a.year - b.year) * 12 + a.month - b.month for a, b in zip(monthly["month"], first)]
    window = monthly[(monthly["deal_age"] >= 6) & (monthly["deal_age"] <= 24)]
    rates = window.groupby("deal").apply(
        lambda d: pd.Series({"cure": np.average(d["cure"], weights=d["loans_delinquent"]),
                             "charge_off": np.average(d["default"], weights=d["loans_delinquent"])}), include_groups=False)
    rows = []
    for issuer, early, late in (("CarMax", "CarMax 2018-1", "CarMax 2022-1"), ("Santander Drive", "Santander Drive 2018-1", "Santander Drive 2022-1")):
        rows.append({"issuer": issuer,
                     "cure_2018_deal": rates.loc[early, "cure"], "cure_2022_deal": rates.loc[late, "cure"],
                     "cure_log_change": float(np.log(rates.loc[late, "cure"] / rates.loc[early, "cure"])),
                     "charge_off_2018_deal": rates.loc[early, "charge_off"], "charge_off_2022_deal": rates.loc[late, "charge_off"],
                     "charge_off_log_change": float(np.log(rates.loc[late, "charge_off"] / rates.loc[early, "charge_off"]))})
    return pd.DataFrame(rows).set_index("issuer")


# ---- 4: origination terms over time -----------------------------------------------------

def origination_terms(first_month_root: Path) -> pd.DataFrame:
    """Average terms of loans by issuer and origination quarter, from each deal's first loan-level file."""
    columns = ["originationDate", "originalLoanAmount", "vehicleValueAmount", "obligorCreditScore", "originalLoanTerm",
               "originalInterestRatePercentage", "paymentToIncomePercentage", "vehicleNewUsedCode", "deal", "filed"]
    frames = []
    for path in sorted(first_month_root.glob("*.parquet")):
        frame = pd.read_parquet(path, columns=columns)
        origin = pd.to_datetime(frame["originationDate"], format="%m/%Y", errors="coerce").dt.to_period("M")
        filed = pd.Period(frame["filed"].iloc[0][:7], "M")
        months_before = (filed.year - origin.dt.year) * 12 + filed.month - origin.dt.month
        frame = frame[(months_before >= 0) & (months_before <= 12)].assign(quarter=origin.dt.asfreq("Q"))
        frame["issuer"] = "CarMax" if frame["deal"].iloc[0].startswith("CarMax") else "Santander Drive"
        frame["ltv"] = frame["originalLoanAmount"] / frame["vehicleValueAmount"]
        score = pd.to_numeric(frame["obligorCreditScore"], errors="coerce")
        frame["score"] = score.where(score.between(300, 900))  # borrowers with no score are reported as zero or blank
        frame = frame[(frame["ltv"] > 0.3) & (frame["ltv"] < 2.5) & (frame["originalLoanAmount"] > 1000)]
        frames.append(frame)
    loans = pd.concat(frames, ignore_index=True)
    grouped = loans.groupby(["issuer", "quarter"])
    table = pd.DataFrame(
        {
            "loans": grouped.size(),
            "loan_amount": grouped["originalLoanAmount"].mean(),
            "vehicle_value": grouped["vehicleValueAmount"].mean(),
            "loan_to_value": grouped["ltv"].mean(),
            "credit_score": grouped["score"].mean(),
            "term_months": grouped["originalLoanTerm"].mean(),
            "rate": grouped["originalInterestRatePercentage"].mean(),
            "payment_to_income": grouped["paymentToIncomePercentage"].mean(),
            "share_new": grouped["vehicleNewUsedCode"].apply(lambda s: (s.astype(str) == "1").mean()),
            "share_score_below_620": grouped["score"].apply(lambda s: (s.dropna() < 620).mean()),
            "share_no_score": grouped["score"].apply(lambda s: s.isna().mean()),
        }
    ).reset_index()
    return table[table["loans"] >= 2000]


TERM_COLUMNS = ("loan_amount", "vehicle_value", "loan_to_value", "payment_to_income")
ISSUER_TIER = {"CarMax": "prime", "Santander Drive": "subprime"}


def loan_size_pass_through(terms: pd.DataFrame, price_gap_q: pd.Series, cpi_q: pd.Series, standards_q: pd.Series) -> dict:
    """How origination terms move with the used-price gap and with lending standards.

    One regression per lender (on the price gap, standards and a trend, plus the share of
    new vehicles where the lender finances them), then blended with the same prime and
    subprime weights as the borrower block.
    """
    t = usable_terms(terms).copy()
    t["quarter"] = pd.PeriodIndex(t["quarter"], freq="Q")  # text when read back from the saved table
    quarters = pd.PeriodIndex(t["quarter"], freq="Q")
    t["price_gap"] = price_gap_q.reindex(quarters).to_numpy()
    t["cpi"] = cpi_q.reindex(quarters).to_numpy()
    t["standards"] = standards_q.reindex(quarters).to_numpy()
    t["trend"] = quarters.year - 2016 + (quarters.quarter - 1) / 4
    t = t.dropna(subset=["price_gap", "cpi", "standards"])
    weight = {"subprime": presets.subprime_weight()}
    weight["prime"] = 1.0 - weight["subprime"]
    by_issuer, blended = {}, {}
    for issuer, tier in ISSUER_TIER.items():
        g = t[t["issuer"] == issuer]
        columns = ["price_gap", "standards", "trend"] + (["share_new"] if g["share_new"].std() > 0.02 else [])
        by_issuer[issuer] = {"quarters": len(g), "first": str(g["quarter"].iloc[0]), "last": str(g["quarter"].iloc[-1]), "controls": columns[2:]}
        for name in TERM_COLUMNS:
            y = np.log(g[name] / g["cpi"]) if name in ("loan_amount", "vehicle_value") else np.log(g[name])
            fit = ols(y.to_numpy(), {c: g[c].to_numpy() for c in columns}, hac_lags=4)
            by_issuer[issuer][name] = {"price_gap": float(fit.loc["price_gap", "coefficient"]), "price_gap_se": float(fit.loc["price_gap", "std_error"]),
                                       "standards": float(fit.loc["standards", "coefficient"]), "standards_se": float(fit.loc["standards", "std_error"]),
                                       "r_squared": fit.attrs["r_squared"]}
    for name in TERM_COLUMNS:
        blended[name] = {}
        for driver in ("price_gap", "standards"):
            blended[name][driver] = float(sum(weight[tier] * by_issuer[issuer][name][driver] for issuer, tier in ISSUER_TIER.items()))
            blended[name][driver + "_se"] = float(np.sqrt(sum((weight[tier] * by_issuer[issuer][name][driver + "_se"]) ** 2 for issuer, tier in ISSUER_TIER.items())))
    return {"blended": blended, "by_issuer": by_issuer}


# ---- 5: supply fixed by past sales ---------------------------------------------------------

def supply_frame() -> pd.DataFrame:
    drivers = data.monthly_drivers(start="1994-01")
    quarter = drivers.index.asfreq("Q")
    q = lambda s: s.groupby(quarter).mean()
    supply = data.used_supply()
    frame = pd.DataFrame(
        {
            "price": q(drivers["log_used_vs_new"]),
            "supply": supply.groupby(supply.index.asfreq("Q")).mean(),
            "inventory": q(drivers["log_inventory"]),
            "unemployment": q(drivers["unemployment_gap"]),
            "rate": q(drivers["real_rate_gap"]),
            "support": q(drivers["support"]),
        }
    ).loc["1994Q1":].dropna()
    frame["trend"] = np.arange(len(frame)) / 4.0
    return frame


def supply_slope(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []

    def add(label, f, columns):
        fit = ols(f["price"].to_numpy(), {c: f[c].to_numpy() for c in columns}, hac_lags=8)
        rows.append({"specification": label, "quarters": len(f), "supply_coefficient": fit.loc["supply", "coefficient"],
                     "std_error": fit.loc["supply", "std_error"], "inventory_coefficient": fit.loc["inventory", "coefficient"],
                     "r_squared": fit.attrs["r_squared"]})

    levels = ["supply", "inventory", "unemployment", "rate", "support", "trend"]
    add("levels, 1994-2026", frame, levels)
    add("levels, 1994-2019", frame.loc[:"2019Q4"], [c for c in levels if c != "support"])
    add("levels, 2004-2026", frame.loc["2004Q1":], levels)
    for horizon in (4, 8, 12):
        change = frame.diff(horizon).dropna()
        add(f"{horizon}-quarter changes, 1994-2026", change, ["supply", "inventory", "unemployment", "rate"])
        add(f"{horizon}-quarter changes, 1994-2019", change.loc[:"2019Q4"], ["supply", "inventory", "unemployment", "rate"])
    return pd.DataFrame(rows).set_index("specification")


# ---- 7: recoveries against the price at origination ---------------------------------------

FIRST_FILE = {"CarMax": "CarMax_Auto_Owner_Trust_", "Santander Drive": "Santander_Drive_Auto_Receivables_Trust_"}


def origination_price_gap(first_month_root: Path, price_gap_q: pd.Series) -> pd.Series:
    """Dollar-weighted average used-price gap in the quarters each of the four deals' loans were made."""
    rows = {}
    for label in DEALS:
        issuer, series = label.rsplit(" ", 1)
        frame = pd.read_parquet(first_month_root / f"{FIRST_FILE[issuer]}{series}.parquet", columns=["originationDate", "originalLoanAmount"])
        quarter = pd.to_datetime(frame["originationDate"], format="%m/%Y", errors="coerce").dt.to_period("Q")
        gap = quarter.map(price_gap_q.to_dict())
        ok = gap.notna()
        rows[label] = float(np.average(gap[ok], weights=frame.loc[ok, "originalLoanAmount"]))
    return pd.Series(rows, name="price_gap_at_origination")


def recovery_regression(severity_by_quarter: Path, at_origination: pd.Series) -> pd.DataFrame:
    """Log share of the balance recovered on charged-off loans, by deal and quarter, against the
    price gap in that quarter and the price gap when the deal's loans were made.

    The model's form says one for one on the first and minus (1 + the loan-to-value response) on
    the second. Weighted by the number of charge-offs; controls for the lender and the deal's age.
    """
    s = pd.read_csv(severity_by_quarter)
    s = s[s["loans"] >= 100].copy()
    s["quarter"] = pd.PeriodIndex(s["quarter"], freq="Q")
    first = s.groupby("deal")["quarter"].transform("min")
    s["deal_age_quarters"] = [(a.year - b.year) * 4 + a.quarter - b.quarter for a, b in zip(s["quarter"], first)]
    s["price_gap_at_origination"] = s["deal"].map(at_origination)
    s["subprime_lender"] = s["deal"].str.startswith("Santander").astype(float)
    weight = np.sqrt(s["loans"].to_numpy())
    columns = ["price_gap", "price_gap_at_origination", "subprime_lender", "deal_age_quarters"]
    x = np.column_stack([np.ones(len(s))] + [s[c].to_numpy() for c in columns]) * weight[:, None]
    y = np.log(1.0 - s["severity"].to_numpy()) * weight
    beta = np.linalg.lstsq(x, y, rcond=None)[0]
    resid = y - x @ beta
    cov = np.linalg.inv(x.T @ x) * resid.var(ddof=x.shape[1])
    table = pd.DataFrame({"coefficient": beta, "std_error": np.sqrt(np.diag(cov))}, index=["constant"] + columns)
    table.attrs["deal_quarters"] = len(s)
    return table


def usable_terms(terms: pd.DataFrame) -> pd.DataFrame:
    """Issuer-quarters with enough loans and a stable mix of borrowers.

    Quarters with fewer than 15,000 loans are the thin edges of a lender's first and last
    deals. CarMax moved its lower-score loans into a separate series of deals, so its later
    quarters are a different mix of borrowers; they are left out once fewer than 9% of
    scored borrowers are below 620 (the share was 10% to 17% before).
    """
    shifted = (terms["issuer"] == "CarMax") & (terms["share_score_below_620"] < 0.09)
    return terms[(terms["loans"] >= 15000) & ~shifted]


def chart_terms(terms: pd.DataFrame, price_gap_q: pd.Series, cpi_q: pd.Series, path: Path) -> None:
    t = usable_terms(terms).copy()
    quarters = pd.PeriodIndex(t["quarter"], freq="Q")
    t["year"] = quarters.year + (quarters.quarter - 1) / 4
    t["real_amount"] = t["loan_amount"] / cpi_q.reindex(quarters).to_numpy() * float(cpi_q.iloc[-1]) / 1000.0
    price = price_gap_q.loc["2016Q3":]
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.4), dpi=200, sharex=True)
    ax = axes[0, 0]
    ax.plot(price.index.year + (price.index.quarter - 1) / 4, price, color=INK, linewidth=2)
    _style(ax, "Used-vehicle price against new, log gap from trend")
    panels = (
        (axes[0, 1], "real_amount", "Average loan amount, thousands of today's dollars"),
        (axes[1, 0], "loan_to_value", "Average loan amount divided by vehicle value"),
        (axes[1, 1], "payment_to_income", "Average payment as a share of income"),
    )
    for ax, column, title in panels:
        for issuer, colour in (("CarMax", BLUE), ("Santander Drive", ORANGE)):
            d = t[t["issuer"] == issuer].sort_values("year")
            ax.plot(d["year"], d[column], color=colour, linewidth=2, label=issuer)
        _style(ax, title)
    axes[1, 0].legend(frameon=False, fontsize=8, loc="lower right")
    fig.suptitle("At the price peak loans got larger, but not larger against the vehicle", x=0.01, ha="left", fontsize=11, color=INK)
    fig.text(0.01, 0.005, "Loans by quarter of origination, from the first loan-level file of each CarMax Auto Owner Trust and Santander Drive "
             "deal, 2017 to 2026.\nCarMax stops in mid-2023: its later deals leave out lower-score borrowers. "
             "Quarters with fewer than 15,000 loans are not shown.", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.045, 1, 0.97))
    fig.savefig(path)
    plt.close(fig)


def chart_supply(frame: pd.DataFrame, path: Path) -> None:
    """Price left after the other drivers, against the part explained by supply."""
    columns = ["supply"] + SUPPLY_CONTROLS
    fit = ols(frame["price"].to_numpy(), {c: frame[c].to_numpy() for c in columns})
    others = sum(fit.loc[c, "coefficient"] * frame[c] for c in SUPPLY_CONTROLS) + fit.loc["constant", "coefficient"]
    from_supply = fit.loc["supply", "coefficient"] * frame["supply"]
    left = frame["price"] - others
    centre = from_supply.mean()
    years = frame.index.year + (frame.index.quarter - 1) / 4
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=200)
    ax.plot(years, left - centre, color=INK, linewidth=1.5, label="Used-vehicle price against new, after the other drivers")
    ax.plot(years, from_supply - centre, color=BLUE, linewidth=2.2,
            label=f"Explained by the stock of one- to five-year-old vehicles (slope {fit.loc['supply', 'coefficient']:.2f})")
    ax.axhline(0, color=AXIS, linewidth=0.8)
    _style(ax, "Used-vehicle prices tend to run high when few young used vehicles exist, and low when many do")
    ax.set_ylabel("Log points", fontsize=8, color=INK2)
    ax.set_ylim(top=float((left - centre).max()) + 0.045)  # room for the legend above the lines
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.text(0.01, 0.01, "The stock is fixed by new-vehicle sales one to five years earlier.\nOther drivers: new-vehicle inventories, "
             "unemployment, loan rates, pandemic support and a trend. Quarterly, 1994 to 2026.", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(path)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("panel", type=Path)
    parser.add_argument("first_months", type=Path)
    parser.add_argument("--out", type=Path, default=Path("outputs/autoloop_evidence"))
    parser.add_argument("--charts-only", action="store_true", help="redraw the charts from the saved tables")
    parser.add_argument("--reuse-loan-level", action="store_true",
                        help="reuse the saved loan-level tables (parts 1, 2 and 4) and redo the rest")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 230)
    drivers = data.monthly_drivers()
    cpi_q = drivers["cpi"].groupby(drivers.index.asfreq("Q")).mean()
    price_q = data.targets()["price_gap"]
    if args.charts_only:
        terms = pd.read_csv(args.out / "origination_terms.csv")
        chart_terms(terms, price_q, cpi_q, args.out / "origination_terms.png")
        chart_supply(supply_frame(), args.out / "supply_and_price.png")
        print(f"Redrew the charts in {args.out}")
        return

    if args.reuse_loan_level:
        entry = pd.read_csv(args.out / "entry_elasticities.csv", index_col="deal")
        severity = pd.read_csv(args.out / "severity_on_loan_to_value.csv", index_col="deal")
    else:
        entry, severity = loan_level_elasticities(args.panel)
    print("\n1. Delinquency entry: elasticity to payment-to-income and to loan-to-value, each holding the other fixed")
    print(entry.round(3).to_string())
    print("\n2. Severity per unit of log loan-to-value")
    print(severity.round(3).to_string())

    exits = exit_slowdown(Path("outputs/autoloop_loan_level/rates_by_month.csv"))
    print("\n3. Exit rates from delinquency at deal ages 6 to 24 months")
    print(exits.round(4).to_string())

    # the preferred model's standards series, as an outside regressor for origination terms
    best = json.loads(Path("outputs/autoloop_refit_links_off/best_fit.json").read_text())["full_sample"]
    fitter = cal.Fitter.build(presets.blended(), fixed={"size_x": 0.0, "size_s": 0.0, "pay_el": 0.0, "xi": 0.0, "repo_frac": 0.25})
    simulated = fitter.simulate({**cal.start_values(), **best})

    terms = pd.read_csv(args.out / "origination_terms.csv") if args.reuse_loan_level else origination_terms(args.first_months)
    passes = loan_size_pass_through(terms, price_q, cpi_q, simulated["standards"])
    used = usable_terms(terms)
    print(f"\n4. Origination terms by issuer and quarter ({len(used)} issuer-quarters used, {int(used['loans'].sum()):,} loans; "
          f"{len(terms)} and {int(terms['loans'].sum()):,} before leaving out thin and shifted quarters)")
    print(used.groupby("issuer")[["loan_amount", "vehicle_value", "loan_to_value", "credit_score", "term_months", "payment_to_income"]].agg(["first", "max", "last"]).round(3).T.to_string())
    print("Response of origination terms (logs) to the used-price gap and to the model's lending standards:")
    for issuer, table in passes["by_issuer"].items():
        print(f"  {issuer}, {table['quarters']} quarters {table['first']} to {table['last']}, controls {table['controls']}")
        print(pd.DataFrame({k: table[k] for k in TERM_COLUMNS}).T.round(3).to_string())
    print("  Blended with prime and subprime weights:")
    print(pd.DataFrame(passes["blended"]).T.round(3).to_string())

    frame = supply_frame()
    slope = supply_slope(frame)
    print("\n5. Used-vehicle price on the stock of one- to five-year-old vehicles (fixed by earlier new sales)")
    print(slope.round(3).to_string())

    saved_gap = args.out / "price_gap_at_origination_by_deal.csv"
    if args.reuse_loan_level and saved_gap.exists():
        at_origination = pd.read_csv(saved_gap, index_col=0)["price_gap_at_origination"]
    else:
        at_origination = origination_price_gap(args.first_months, price_q)
    recovery = recovery_regression(Path("outputs/autoloop_loan_level/severity_by_quarter.csv"), at_origination)
    implied = -(1.0 + passes["blended"]["loan_to_value"]["price_gap"])
    print(f"\n7. Log share recovered on charged-off loans, {recovery.attrs['deal_quarters']} deal-quarters of the four deals")
    print(pd.concat([at_origination.round(3)], axis=1).T.to_string())
    print(recovery.round(3).to_string())
    print(f"   The model's form implies 1 on the price gap and {implied:.2f} on the price gap at origination.")

    share = presets.subprime_weight()
    tier_mean = lambda column: entry.groupby("tier")[column].mean()
    blend = lambda column: float(share * tier_mean(column)["subprime"] + (1 - share) * tier_mean(column)["prime"])
    evidence = {
        "payment_burden_elasticity": blend("payment_burden_elasticity"),
        "loan_to_value_elasticity": blend("loan_to_value_elasticity"),
        "severity_per_log_ltv": float(severity["severity_per_log_ltv"].mean()),
        "exit_log_change_from_2022": float(exits[["cure_log_change", "charge_off_log_change"]].to_numpy().mean()),
        "price_per_log_supply": float(slope["supply_coefficient"].median()),
        "price_per_log_supply_range": [float(slope["supply_coefficient"].max()), float(slope["supply_coefficient"].min())],
        # Published estimates, from press reports found in the literature review and not checked at source:
        # repossessions of about 1.2 to 1.8 million a year against wholesale auction volume of about 10 to 12 million.
        "repossession_share_of_auction_units": 0.14,
        "repossession_share_range": [0.10, 0.18],
        "recovery_per_price_gap": {"coefficient": float(recovery.loc["price_gap", "coefficient"]), "std_error": float(recovery.loc["price_gap", "std_error"]), "model_form": 1.0},
        "recovery_per_price_gap_at_origination": {"coefficient": float(recovery.loc["price_gap_at_origination", "coefficient"]),
                                                  "std_error": float(recovery.loc["price_gap_at_origination", "std_error"]), "model_form": implied},
        "origination_pass_through": passes["blended"],
        "origination_pass_through_by_issuer": passes["by_issuer"],
    }
    print("\nEvidence carried into the model:")
    print(json.dumps({k: v for k, v in evidence.items() if k != "origination_pass_through_by_issuer"}, indent=1))

    entry.to_csv(args.out / "entry_elasticities.csv")
    severity.to_csv(args.out / "severity_on_loan_to_value.csv")
    exits.to_csv(args.out / "exit_rates_by_vintage.csv")
    terms.to_csv(args.out / "origination_terms.csv", index=False)
    slope.to_csv(args.out / "supply_regressions.csv")
    at_origination.to_csv(saved_gap)
    recovery.to_csv(args.out / "recovery_regression.csv")
    chart_terms(terms, price_q, cpi_q, args.out / "origination_terms.png")
    chart_supply(frame, args.out / "supply_and_price.png")
    (args.out / "evidence.json").write_text(json.dumps(evidence, indent=1))
    print(f"\nWrote results to {args.out}")


if __name__ == "__main__":
    main()
