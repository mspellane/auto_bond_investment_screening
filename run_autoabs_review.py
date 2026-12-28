"""Investment review of an auto ABS deal: a credit view, a valuation and a recommendation for every class.

    python run_autoabs_review.py <latest loan file> <cut-off loan file> [--deal sdart_2026_1]

Run after run_autoabs_scenarios.py, run_autoabs_pricing.py and run_autoabs_fund_marks.py: the review reads their
results, reruns the reference case for the timing of each class's payments, and writes

    outputs/autoabs_review/<deal>_investment_review.html
    reports/Auto ABS investment review of <deal>.pdf        (if Node and Playwright's Chromium are available)

Credit views and recommendations are assigned by the rules in `credit_view` and `recommend`, so every class of any
deal put through the three runners gets one. The rules turn on the share of scenarios in which a class loses
principal, and the scenarios spread each pool's losses around its projection as the losses of earlier deals were
spread at the same age (autoabs/learning.py), so that share already allows for error in the projection. Facts that come from the offering documents and not from the model
(ratings, which classes were offered, the sponsor's own loss assumption) are in autoabs/deals/<deal>_review.json.
"""
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import base64
import html
import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
CUTS = (1.0, 5.0, 15.0)     # % of scenarios with a loss of principal that separate the four credit views
MARGIN = 2.0                # the top view also needs the class to absorb this multiple of the expected loss


# ---------------------------------------------------------------------------------------------------------------
# rules
# ---------------------------------------------------------------------------------------------------------------
def credit_view(chance: float, multiple: float) -> str:
    """The credit view of a class, from the share of scenarios (%) in which it loses principal and, for the top
    view, from how many times the expected loss it can absorb."""
    if chance < CUTS[0] and multiple >= MARGIN:
        return "Very strong"
    return "Strong" if chance < CUTS[1] else "Adequate" if chance < CUTS[2] else "Weak"


def recommend(view: str, average_life: float, chance: float = 0.0, good_use: bool = True, reference: bool = True) -> tuple[str, str]:
    """Recommendation and the role the class would play in a portfolio.

    good_use: whether the class passes the three tests of use of capital (autoabs/capital.py): paid for a bad case,
    pays more than the same risk earns elsewhere, and earns more than it costs to finance.
    reference: whether the class has a market reference of its own for its price (funds that value it, or its own
    public offering). Without one, a class is reviewed for information only."""
    by_life = "Cash alternative" if average_life < 1.0 else "Short duration" if average_life < 2.0 else "Core income"
    if view in ("Very strong", "Strong"):
        if not reference:
            return "Review only", "Not offered"
        role = by_life if chance < CUTS[0] else "Higher yield"
        return ("Buy", role) if good_use else ("Neutral", role)
    if view == "Adequate":
        return "Not recommended", "Speculative"
    return "Avoid", "Speculative"


def investment_grade(ratings: str) -> bool:
    """Whether a class's ratings at issue are all investment grade (BBB- / Baa3 or better)."""
    grades = [g.strip() for g in ratings.replace("(sf)", "").split("/")]
    good = lambda g: g.startswith(("AAA", "AA", "A", "BBB", "Baa", "P-1", "F1"))
    return bool(grades) and all(good(g) for g in grades)


def chance_text(chance: float) -> str:
    return "none" if chance == 0 else "under 0.1%" if chance < 0.1 else f"{chance:.1f}%"


def in_scenarios(chance: float, n: int = 0) -> str:
    """How often a class loses principal, in words."""
    of = f"the {n:,} " if n else ""
    return f"in none of {of}scenarios" if chance == 0 else f"in {chance_text(chance)} of {of}scenarios"


RULES = [
    ("Very strong", f"Loses principal in fewer than {CUTS[0]:.0f} in 100 scenarios, and can absorb at least {MARGIN:.1f} times the expected loss."),
    ("Strong", f"Loses principal in fewer than {CUTS[1]:.0f} in 100 scenarios, without meeting both tests for Very strong."),
    ("Adequate", f"Loses principal in {CUTS[1]:.0f} to {CUTS[2]:.0f} in 100 scenarios."),
    ("Weak", f"Loses principal in more than {CUTS[2]:.0f} in 100 scenarios."),
]
RECOMMENDATIONS = [
    ("Buy", "Credit view Very strong or Strong, a market reference of its own for the price, and all three tests of use of capital passed: it is "
            "paid for a bad case, it pays more than the same risk earns elsewhere, and it earns more than it costs to finance. The role is set by "
            f"average life; a class that loses principal in {CUTS[0]:.0f} or more in 100 scenarios is a higher-yield holding whatever its life."),
    ("Neutral", "Credit view Very strong or Strong, but one of the three tests fails. The class is safe enough to hold; the same money earns as much elsewhere."),
    ("Not recommended", "Credit view Adequate. Full repayment is the likely outcome, but a loss is not remote."),
    ("Avoid", "Credit view Weak."),
    ("Review only", "A class or interest that was not offered publicly and that no fund reports holding, such as the residual: there is no market "
                    "reference of its own for a price. It is valued for information."),
]


@dataclass
class ClassReview:
    name: str
    ratings: str
    original: float
    balance: float
    coupon: float
    legal_final: str
    offered: bool
    support_now: float          # subordination and overcollateralisation below the class, % of the current pool
    support_issue: float
    life: float
    window: tuple
    months_to_repay: tuple      # 5th percentile, median, 95th percentile across scenarios
    treasury: float
    new_issue_spread: float
    funds_spread: float | None
    spread: float
    basis: str                  # "funds" or "new issue"
    price: float
    price_new_issue: float
    yield_: float
    price_up: float             # price if yields rise 0.50 point
    price_down: float
    funds: int
    funds_share: float
    chance: float               # % of scenarios with a loss of principal
    average_loss: float         # average loss of principal across scenarios, %
    loss_if_any: float          # average loss of principal in the scenarios where there is one, %
    spread_after: float         # spread earned on the scenarios' average payments at the indicative price, bp
    breakeven: float | None     # pool loss at which the class first loses principal, % of the original pool
    overshoot: float | None     # the same as a distance above the reference projection, %
    rate: float | None          # and as how many times as often as projected the pool's loans would have to go bad
    record_beyond: int          # earlier deals in the record whose loans went bad that many times as often as projected
    multiple: float
    multiple_is_floor: bool
    severity: float             # % of the class lost per further point of pool loss
    view: str = ""
    recommendation: str = ""
    role: str = ""
    use: object = None          # the three tests of use of capital (capital.Use)
    good_use: bool = False


# ---------------------------------------------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------------------------------------------
def assemble(deal_key: str, latest_tape: Path, cutoff_tape: Path) -> dict:
    from autoabs import capital, pricing, today
    from autoabs import deal as deals

    out = lambda folder, name: ROOT / "outputs" / folder / f"{deal_key}_{name}"
    notes = json.loads((deals.DEALS / f"{deal_key}_review.json").read_text())
    scenario_summary = json.loads(out("autoabs_scenarios", "summary.json").read_text())
    scenarios = pd.read_csv(out("autoabs_scenarios", "scenarios.csv"))
    by_class = pd.read_csv(out("autoabs_scenarios", "classes.csv")).set_index("class")
    pricing_summary = json.loads(out("autoabs_pricing", "summary.json").read_text())
    priced = pd.read_csv(out("autoabs_pricing", "prices.csv")).set_index("class")
    residual = pd.read_csv(out("autoabs_pricing", "residual.csv"))
    average = pd.read_csv(out("autoabs_pricing", "average_payments.csv"), index_col=0, parse_dates=True)
    record = pd.read_csv(out("autoabs_scenarios", "record.csv"))
    hurdles = capital.Hurdles()
    seasoned = pd.read_csv(out("autoabs_fund_marks", "prices_at_seasoned_spreads.csv")).set_index("class")
    trading = pd.read_csv(out("autoabs_fund_marks", "signs_of_trading.csv")).set_index("class")
    holdings = pd.read_csv(ROOT / "data" / "autoabs_public" / f"{deal_key}_fund_holdings.csv", parse_dates=["period"])

    position = today.load(deal_key, latest_tape, cutoff_tape)
    deal, reports, last = position.deal, position.reports, position.last
    flows, base = position.run(position.continuing())
    settle = pd.Timestamp(pricing_summary["settlement"])
    curve_date, curve = pricing.treasury_curve(settle)
    cut = deal.pool_balance_cutoff
    pool_now, oc_now, reserve = float(last["pool_end"]), float(last["overcollateralisation"]), float(last["reserve_balance"])
    oc_issue = cut - deal.note_balance
    loss = scenario_summary["lifetime_net_loss_pct"]
    largest = scenario_summary["largest_pool_loss_tested_pct"]
    rank = lambda name: name[0]                                     # A-2 and A-3 share losses; B ranks below A, and so on

    classes = []
    for c in deal.classes:
        balance = position.balances[c.name]
        if balance <= 0.005:
            continue
        junior_now = sum(position.balances[o.name] for o in deal.classes if rank(o.name) > rank(c.name))
        junior_issue = sum(o.balance for o in deal.classes if rank(o.name) > rank(c.name))
        principal, cash = base.principal[c.name], base.cash_flows(c.name)
        paying = principal[principal > 1.0]
        life = pricing.average_life(principal, settle)
        accrued = pricing.accrued_interest(balance, c.coupon, position.last_payment, settle)
        treasury = pricing.benchmark(curve, life)
        new_issue = float(pricing_summary["reference_spreads_bp"][c.name])
        funds_spread = float(seasoned.loc[c.name, "seasoned_spread_bp"]) if c.name in seasoned.index else None
        spread = funds_spread if funds_spread is not None else new_issue
        at = lambda bp, shift=0.0: pricing.clean_price(cash, settle, treasury + bp / 1e4 + shift, balance, accrued)
        breakeven = by_class.loc[c.name, "pool_loss_it_can_take_%"]
        breakeven = None if pd.isna(breakeven) else float(breakeven)
        multiple = (breakeven if breakeven is not None else largest) / loss["mean"]
        lost = scenarios[f"loss_{c.name}"]
        paid = average[c.name].dropna()
        after = pricing.yield_at_price(paid[paid.index > settle], settle, at(spread), balance, accrued)
        review = ClassReview(
            name=c.name, ratings=notes["ratings_at_issue"].get(c.name, "n/a"), original=c.balance, balance=balance, coupon=100 * c.coupon,
            legal_final=pd.Period(c.final_payment, "M").strftime("%b %Y"), offered=c.name not in notes.get("not_offered", []),
            support_now=100 * (junior_now + oc_now) / pool_now, support_issue=100 * (junior_issue + oc_issue) / cut,
            life=life, window=(paying.index[0], paying.index[-1]),
            months_to_repay=tuple(float(by_class.loc[c.name, f"months_to_repay_{k}"]) for k in ("p05", "median", "p95")),
            treasury=100 * treasury, new_issue_spread=new_issue, funds_spread=funds_spread, spread=spread,
            basis="funds" if funds_spread is not None else "new issue", price=at(spread), price_new_issue=at(new_issue),
            yield_=100 * treasury + spread / 100, price_up=at(spread, 0.005), price_down=at(spread, -0.005),
            funds=int(trading.loc[c.name, "funds"]) if c.name in trading.index else 0,
            funds_share=float(trading.loc[c.name, "share_of_class_%"]) if c.name in trading.index else 0.0,
            chance=100 * float((lost > 1e-6).mean()), average_loss=100 * float(lost.mean()),
            loss_if_any=100 * float(lost[lost > 1e-6].mean()) if (lost > 1e-6).any() else 0.0,
            spread_after=1e4 * (after - treasury),
            breakeven=breakeven, overshoot=None if breakeven is None else float(by_class.loc[c.name, "overshoot_it_can_take_%"]),
            rate=None if breakeven is None else float(by_class.loc[c.name, "rate_it_can_take"]),
            record_beyond=int(by_class.loc[c.name, "record_deals_beyond"]),
            multiple=multiple, multiple_is_floor=breakeven is None, severity=100 * 0.01 * cut / balance,
        )
        review.view = credit_view(review.chance, review.multiple)
        review.use = hurdles.use(review.spread, review.spread_after, review.treasury + review.spread_after / 100.0, review.life, review.average_loss,
                                 100 * lost.to_numpy(), investment_grade(review.ratings))
        review.good_use = hurdles.passes(review.use)
        review.recommendation, review.role = recommend(review.view, review.life, review.chance, review.good_use,
                                                       reference=funds_spread is not None or review.offered)
        classes.append(review)

    # what stands in front of the notes, in the reference case
    periods = len(base.periods)
    ladder = {
        "interest": float(flows["interest"].iloc[:periods].sum()),
        "fees": float((base.periods["servicing_fees"] + base.periods["trustee_fees"]).sum()),
        "note_interest": float(base.interest.sum().sum()),
        "losses": float(flows["net_loss"].iloc[:periods].sum()),
        "oc": oc_now, "reserve": reserve,
    }
    ladder["excess"] = ladder["interest"] - ladder["fees"] - ladder["note_interest"]
    path = position.loss_to_date + 100 * flows["net_loss"].cumsum() / cut
    reference_path = [(path.index[k], float(path.iloc[k])) for k in (5, 11, 17) if k < len(path)]

    late = lambda columns: 100 * float(sum(last[c] for c in columns)) / pool_now
    months = len(reports)
    earlier = {}
    for label, key in notes.get("predecessors", {}).items():
        other = pd.read_csv(ROOT / "data" / "autoabs_public" / f"{key}_servicer_reports.csv")
        if len(other) >= months:
            earlier[label] = 100 * float(other["cumulative_net_loss"].iloc[months - 1] / other["pool_start"].iloc[0])
    average_pool = 0.5 * (float(last["pool_start"]) + pool_now)
    annual = lambda amount: 100 * 12 * float(amount) / average_pool
    note_interest_month = sum(float(last[f"interest_{c.name}"]) for c in deal.classes)
    reference = pricing.new_issue_spreads(deal=notes["reference_new_issue"])
    own_issue = pricing.new_issue_spreads(deal=notes["short_name"])
    issue_date = pd.Timestamp(own_issue["term_sheet_filed"].iloc[0])
    _, issue_curve = pricing.treasury_curve(issue_date)
    marks = pd.read_csv(out("autoabs_fund_marks", "implied_spreads.csv"), parse_dates=["date"])
    over = record["overshoot"]
    by_year = record.assign(high=over > np.log(1.2)).groupby("year")["high"].mean()
    rec = dict(scenario_summary["record"], bad_years=[int(y) for y in by_year.index[by_year >= 0.5]],
               typical=100 * (np.exp(scenario_summary["record"]["typical_error_log"]) - 1))

    from autoabs import learning
    reached = learning.load_panel().groupby(["group", "key"])["cum_net_loss"].max().reset_index()
    own_pools = reached[reached["group"] == notes.get("record_group", "")]
    history = {"own": float(own_pools["cum_net_loss"].max()), "own_pools": int(len(own_pools)), "all": float(reached["cum_net_loss"].max()), "all_pools": int(len(reached))}
    return {
        "history": history, "hurdles": hurdles,
        "deal": deal, "notes": notes, "classes": classes, "settle": settle, "curve_date": curve_date, "curve": curve,
        "loss": loss, "loss_to_date": position.loss_to_date, "base_case_loss": scenario_summary["base_case_loss_pct"],
        "largest": largest, "scenarios": int(scenario_summary["scenarios"]), "record": rec, "ladder": ladder,
        "reference_path": reference_path, "residual": residual, "cut": cut, "pool_now": pool_now, "oc_now": oc_now,
        "oc_target": float(last["target_overcollateralisation"]), "reserve": reserve, "months": months,
        "period_end": pd.Timestamp(last["period_end"]), "payment_date": pd.Timestamp(last["payment_date"]),
        "notes_outstanding": sum(position.balances.values()), "late_31": late(["late_31_60", "late_61_90", "late_91_120", "late_121_plus"]),
        "late_61": late(["late_61_90", "late_91_120", "late_121_plus"]), "earlier": earlier, "loans": int(last["loans"]),
        "to_certificates": float(last["to_certificates"]),
        "yield_on_pool": annual(last["interest_collected"]), "cost_of_notes": annual(note_interest_month),
        "cost_of_fees": annual(last["servicing_fee"] + last["administration_fee"] + last["trustee_fees"]),
        "loss_rate": annual(last["net_loss_in_period"]),
        "reference_priced": pd.Timestamp(reference["term_sheet_filed"].iloc[0]), "issue_date": issue_date,
        "treasury_3y_issue": 100 * issue_curve[3.0], "treasury_3y_now": 100 * curve[3.0],
        "funds_total": int(holdings["series_id"].nunique()), "fund_reports": int(holdings["accession"].nunique()),
        "marks_from": marks["date"].min(), "marks_to": marks["date"].max(),
        "pairs": int(trading["report_pairs"].sum()), "pairs_changed": int(trading["pairs_with_a_change"].sum()),
        "repaid": [c.name for c in deal.classes if position.balances[c.name] <= 0.005],
        "called": base.called,
    }


# ---------------------------------------------------------------------------------------------------------------
# presentation
# ---------------------------------------------------------------------------------------------------------------
CSS = """
@page { size: Letter; }
* { box-sizing: border-box; }
html { font-family: "Inter", "Helvetica Neue", Arial, sans-serif; font-size: 9.1pt; line-height: 1.43; color: #191919;
       -webkit-print-color-adjust: exact; }
td.r, th.r, .facts { font-feature-settings: "tnum" 1, "lnum" 1; }
body { margin: 0; }
.kicker { font-size: 7.4pt; letter-spacing: 0.13em; text-transform: uppercase; color: #1f3a5f; font-weight: 650; }
h1 { font-size: 21pt; font-weight: 650; letter-spacing: -0.012em; margin: 3pt 0 2pt; line-height: 1.15; }
.subtitle { font-size: 10.8pt; color: #444; margin: 0 0 9pt; }
.meta { display: flex; gap: 22pt; border-top: 1.6pt solid #1f3a5f; border-bottom: 0.5pt solid #c2c2c2; padding: 5pt 0 6pt; margin-bottom: 11pt; font-size: 8pt; }
.meta div span { display: block; font-size: 6.6pt; letter-spacing: 0.08em; text-transform: uppercase; color: #666; font-weight: 600; }
h2 { font-size: 12.4pt; font-weight: 650; color: #1f3a5f; margin: 17pt 0 6pt; padding-bottom: 3pt; border-bottom: 1pt solid #1f3a5f; break-after: avoid; }
h2 .num { color: #7d8ea3; font-weight: 500; margin-right: 5pt; }
h3 { font-size: 9.5pt; font-weight: 650; margin: 10pt 0 3pt; break-after: avoid; }
p { margin: 0 0 6pt; }
.lead { font-size: 10pt; line-height: 1.45; }
ul { margin: 0 0 6pt; padding-left: 12pt; }
li { margin-bottom: 3.5pt; }
table { border-collapse: collapse; width: 100%; margin: 3pt 0 9pt; font-size: 8.2pt; break-inside: avoid; }
th { text-align: left; font-weight: 600; color: #444; font-size: 7.4pt; line-height: 1.25; border-bottom: 0.9pt solid #191919; padding: 3pt 6pt; vertical-align: bottom; }
td { border-bottom: 0.4pt solid #d9d9d9; padding: 3.2pt 6pt; vertical-align: top; }
th:first-child, td:first-child { padding-left: 0; }
th:last-child, td:last-child { padding-right: 0; }
th.r, td.r { text-align: right; }
th.c, td.c { text-align: center; }
table.tight td, table.tight th { white-space: nowrap; }
td.strong, tr.total td { font-weight: 650; }
tr.muted td { color: #666; }
.chip { display: inline-block; padding: 1.2pt 6pt; border-radius: 2pt; font-size: 7.3pt; font-weight: 650; letter-spacing: 0.02em; white-space: nowrap; line-height: 1.35; }
.chip.buy { background: #1f3a5f; color: #fff; border: 0.8pt solid #1f3a5f; }
.chip.no { background: #fff; color: #b4480f; border: 0.8pt solid #b4480f; }
.chip.avoid { background: #b4480f; color: #fff; border: 0.8pt solid #b4480f; }
.chip.neutral { background: #fff; color: #555; border: 0.8pt solid #999; }
figure { margin: 5pt 0 9pt; break-inside: avoid; }
figure img { width: 100%; display: block; }
.exhibit { font-size: 7.4pt; letter-spacing: 0.08em; text-transform: uppercase; color: #666; font-weight: 600; margin-bottom: 3pt; }
.cols { display: grid; grid-template-columns: 1fr 1fr; gap: 16pt; }
.review { border-top: 1.2pt solid #1f3a5f; padding-top: 6pt; margin-top: 12pt; break-inside: avoid; }
.review-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 5pt; }
.review-head .title { font-size: 12pt; font-weight: 650; }
.review-head .title small { font-size: 8.2pt; font-weight: 400; color: #555; margin-left: 8pt; }
.review-head .tags { display: flex; align-items: center; gap: 8pt; }
.review-head .role { font-size: 7.8pt; color: #555; }
.facts { display: grid; grid-template-columns: 0.85fr 0.7fr 1fr 1.25fr 1.1fr 1.1fr; gap: 6pt 12pt; border-top: 0.4pt solid #d9d9d9; border-bottom: 0.4pt solid #d9d9d9;
         padding: 5pt 0; margin-bottom: 7pt; font-size: 8.4pt; font-weight: 600; }
.facts span { display: block; font-size: 6.5pt; font-weight: 500; color: #666; letter-spacing: 0.04em; text-transform: uppercase; margin-bottom: 0.5pt; white-space: nowrap; }
.facts div { white-space: nowrap; }
.review-text { columns: 2; column-gap: 20pt; font-size: 8.7pt; line-height: 1.42; }
.review-text p { break-inside: avoid; margin-bottom: 5pt; }
.label { font-weight: 650; }
.note { font-size: 7.5pt; color: #666; line-height: 1.4; }
.notice { font-size: 7.4pt; color: #555; border-top: 0.5pt solid #c2c2c2; padding-top: 6pt; margin-top: 12pt; line-height: 1.4; }
.pagebreak { break-before: page; }
.keep { break-inside: avoid; }
"""

CHIP = {"Buy": "buy", "Neutral": "neutral", "Not recommended": "no", "Avoid": "avoid", "Review only": "neutral"}


def esc(value) -> str:
    return html.escape(str(value))


def chip(recommendation: str) -> str:
    return f'<span class="chip {CHIP[recommendation]}">{esc(recommendation)}</span>'


def facts_strip(items: list) -> str:
    return '<div class="facts">' + "".join(f"<div><span>{esc(label)}</span>{value}</div>" for label, value in items) + "</div>"


def table(headers: list, rows: list, align: str, row_classes: list | None = None, tight: bool = False) -> str:
    """`align` has one letter per column: l, r or c. Cells are already HTML."""
    cls = lambda k: "" if align[k] == "l" else f' class="{align[k]}"'
    head = "".join(f"<th{cls(k)}>{h}</th>" for k, h in enumerate(headers))
    body = ""
    for n, row in enumerate(rows):
        tag = f' class="{row_classes[n]}"' if row_classes and row_classes[n] else ""
        body += f"<tr{tag}>" + "".join(f"<td{cls(k)}>{cell}</td>" for k, cell in enumerate(row)) + "</tr>"
    opening = '<table class="tight">' if tight else "<table>"
    return f"{opening}<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def image(path: Path, crop_top: int = 0) -> str:
    """A chart as an embedded image. `crop_top` removes that many pixels of headline, which the exhibit line replaces."""
    import io

    from PIL import Image

    picture = Image.open(path)
    if crop_top:
        picture = picture.crop((0, crop_top, picture.width, picture.height))
    buffer = io.BytesIO()
    picture.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def day(date) -> str:
    return pd.Timestamp(date).strftime("%-d %B %Y")


def month(date) -> str:
    return (date.to_timestamp() if isinstance(date, pd.Period) else pd.Timestamp(date)).strftime("%b %Y")


def money(amount: float) -> str:
    return f"${amount / 1e6:,.1f}m"


def join(names: list) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def shown(value: float, digits: int = 2) -> float:
    """A figure as the tables display it, so that differences quoted in the text can be checked against them."""
    return round(value + 1e-9, digits)


def inside(k) -> float:
    """Basis points by which the class's indicative spread is inside a new issue's."""
    return shown(k.new_issue_spread, 0) - shown(k.spread, 0)


def pickup(k, other) -> float:
    return 100 * (shown(k.yield_) - shown(other.yield_))


def span(names: list) -> str:
    return f"Class {names[0]}" if len(names) == 1 else f"Classes {names[0]} to {names[-1]}"


# ---------------------------------------------------------------------------------------------------------------
# text for each class
# ---------------------------------------------------------------------------------------------------------------
def years(values: list) -> str:
    """Runs of years in words: 2013 to 2015 and 2021 to 2022."""
    runs, values = [], sorted(values)
    for y in values:
        if runs and y == runs[-1][1] + 1:
            runs[-1][1] = y
        else:
            runs.append([y, y])
    return join([str(a) if a == b else f"{a} to {b}" for a, b in runs]) if runs else "no year"


def at_age(rec: dict) -> str:
    return "at issue" if rec["age_months"] < 6 else f"at {rec['age_months']} months"


def beyond_text(k, rec: dict) -> str:
    count = "none" if k.record_beyond == 0 else "one" if k.record_beyond == 1 else str(k.record_beyond)
    return f"Of the {rec['deals']} earlier transactions in the record, {count} missed {'its' if k.record_beyond == 1 else 'their'} projection by that much {at_age(rec)}."


def credit_text(k: ClassReview, d: dict) -> str:
    loss, n, rec = d["loss"], d["scenarios"], d["record"]
    support = (f"Subordination and overcollateralisation below the class amount to {k.support_now:.1f}% of the current pool, against "
               f"{k.support_issue:.1f}% at issue.")
    tests = f"The class loses principal {in_scenarios(k.chance, n)}"
    tests += f", and when it does it loses {k.loss_if_any:.0f}% of its principal on average." if k.chance >= CUTS[0] else "."
    if k.breakeven is None:
        room = (f"It was still repaid in full at a pool loss of {d['largest']:.1f}%, the largest tested and {k.multiple:.1f} times the "
                f"expected {loss['mean']:.1f}%.")
    else:
        room = (f"It first loses principal at a pool loss of {k.breakeven:.1f}%, {k.multiple:.1f} times the expected {loss['mean']:.1f}%. That would "
                f"take loans going bad {k.rate:.1f} times as often as projected from here. {beyond_text(k, rec)}")
        if k.chance >= CUTS[0] and k.severity >= 5:
            room += f" The class is thin: each further point of pool loss would take about {k.severity:.0f}% of its principal."
    return f"{support} {tests} {room}"


def after_text(k) -> str:
    """What expected losses of principal do to the spread a class earns."""
    if k.spread - k.spread_after < 1.5:
        return "Expected losses of principal do not reduce that spread."
    if k.spread_after <= 0:
        return "After expected losses of principal it earns less than Treasuries."
    return f"After expected losses of principal it earns about {k.spread_after:.0f} basis points, not {k.spread:.0f}."


def valuation_text(k: ClassReview, d: dict) -> str:
    move = f"A rise of 0.50 point in yields would lower the price by about {k.price - k.price_up:.2f}."
    if k.basis == "funds":
        return (f"At an indicative price of {k.price:.2f} the class yields {k.yield_:.2f}%: the Treasury rate of {k.treasury:.2f}% at its "
                f"average life of {k.life:.1f} years, plus {k.spread:.0f} basis points. The spread is taken from the valuations of the "
                f"{k.funds} funds that report holding the class ({k.funds_share:.0f}% of it). It is {inside(k):.0f} basis "
                f"points inside a new issue of the same class; at the new-issue spread of {k.new_issue_spread:.0f} the price would be "
                f"{k.price_new_issue:.2f}. {after_text(k)} {move}")
    text = (f"No fund reports holding the class, so the only market reference is a new issue of the same class at {k.new_issue_spread:.0f} "
            f"basis points. On that basis the price is {k.price:.2f} and the yield {k.yield_:.2f}%: the Treasury rate of {k.treasury:.2f}% at "
            f"an average life of {k.life:.1f} years, plus the spread.")
    return f"{text} {after_text(k)} {move}"


def use_text(k, d: dict) -> str:
    """The three tests of use of capital for a class, in a sentence or two."""
    u, need = k.use, d["hurdles"].points["margin_needed_bp"]
    alternative = (f"{u.equivalent} corporate bonds of the same life, which carry the same expected loss" if u.hurdle_basis == "corporate bonds"
                   else "a prime AAA auto note of the same life")
    if u.margin >= need:
        first = f"It pays {u.margin:.0f} basis points more than {alternative} ({u.hurdle:.0f})"
    elif u.margin >= 0:
        first = f"It pays only {u.margin:.0f} basis points more than {alternative} ({u.hurdle:.0f}), short of the {need:.0f} needed"
    else:
        first = f"It pays {-u.margin:.0f} basis points less than {alternative} ({u.hurdle:.0f})"
    if u.bad_case <= 0.005:
        second = "it loses nothing in a bad case"
    elif u.covered:
        second = f"over its life it earns {u.earned:.1f}% of principal against {u.bad_case:.1f}% lost in a bad case"
    else:
        second = f"over its life it earns {u.earned:.1f}% of principal, less than the {u.bad_case:.0f}% lost in a bad case"
    third = "" if u.carry > 0 else " Its yield after expected losses does not cover the cost of financing it."
    return f"{first}; {second}.{third}"


def verdict(k) -> str:
    """Whether a class is a good use of capital, for the table."""
    return "Yes" if k.good_use and k.view in ("Very strong", "Strong") else "No"


def use_table(classes: list, hurdles) -> str:
    rows = []
    for k in classes:
        u = k.use
        rows.append([f"<b>{k.name}</b>", f"{k.spread:.0f}", "none" if u.expected_loss < 0.05 else f"{u.expected_loss:.0f}" if u.expected_loss >= 1 else "under 1",
                     esc(u.equivalent) if u.hurdle_basis == "corporate bonds" else "prime AAA auto note", f"{u.hurdle:.0f}", f"{u.margin:+.0f}", f"{u.earned:.1f}%",
                     "none" if u.bad_case <= 0.005 else f"{u.bad_case:.1f}%", f"{u.carry:+.0f}" if u.carry > -999 else "negative",
                     f"{u.on_own_money:.0f}%" if u.on_own_money > 0 else "negative", "none" if u.bad_case <= 0.005 else f"{u.bad_case_on_own_money:.1f}×", f"<b>{verdict(k)}</b>"])
    return table(["Class", "Spread<br>(bp)", "Expected loss<br>a year (bp)", "Same expected<br>loss elsewhere", "which<br>pays (bp)", "Margin<br>(bp)",
                  "Earned over<br>its life", "Lost in a<br>bad case", "Yield less cost<br>of financing (bp)", "Return on the<br>buyer's own money",
                  "Bad case, times<br>own money", "Good use<br>of capital"], rows, "lrrlrrrrrrrl", tight=True)


def use_notes(hurdles) -> str:
    p = hurdles.points
    hq = hurdles.high_quality_points
    return ("<p class='note'>"
            f"<b>Same expected loss elsewhere.</b> Each class is matched to the corporate rating with the same expected loss a year: how often that rating's "
            f"issuers have defaulted (S&amp;P's three-year and ten-year records to December 2025) times a loss of {p['corporate_loss_given_default_pct']:.0f}% on default. "
            f"It must pay more than that rating's spread over Treasuries at the same life. Single-A or better corporates paid {hq[2.0]:.0f} basis points at "
            f"two years and {hq[5.0]:.0f} at five in {month(pd.Period(hurdles.month, 'M'))} (Treasury high-quality market curve); the BBB, BB and single-B indices stood at "
            f"{p['corporate_spread_bp']['BBB']['value']:.0f}, {p['corporate_spread_bp']['BB']['value']:.0f} and {p['corporate_spread_bp']['B']['value']:.0f} "
            f"(ICE BofA, November and December 2026). The bar is never below a prime AAA auto note, {hurdles.prime_aaa:.0f} basis points on fund valuations. "
            f"A margin of {p['margin_needed_bp']:.0f} basis points is needed, because the benchmarks are not exact. "
            f"<b>Earned over its life.</b> The spread after expected losses times the average life. "
            f"<b>Bad case.</b> The average loss of principal in the worst one scenario in twenty. "
            f"<b>Financing.</b> SOFR of {p['sofr_pct']['value']:.2f}% plus an assumed {p['repo_spread_over_sofr_bp']['investment grade']:.0f} basis points for "
            f"investment-grade classes and {p['repo_spread_over_sofr_bp']['below investment grade']:.0f} below that; the buyer puts up "
            f"{p['repo_haircut_pct']['investment grade']['median']:.0f}% and {p['repo_haircut_pct']['below investment grade']['median']:.0f}% of the price, the median "
            f"haircuts on asset-backed securities in tri-party repo (New York Fed, December 2026).</p>")


def recommendation_text(k: ClassReview, d: dict) -> str:
    buys = [c for c in d["classes"] if c.recommendation == "Buy"]
    position = buys.index(k) if k in buys else -1
    senior = buys[position - 1] if position > 0 else None
    n = d["scenarios"]
    offered = "" if k.offered else " " + d["notes"]["not_offered_note"]
    if k.recommendation == "Buy" and k.role == "Cash alternative":
        return (f"Buy, as a cash alternative. Principal is expected back between {month(k.window[0])} and {month(k.window[1])}. The return is a "
                f"short Treasury rate plus {k.spread:.0f} basis points, and the class loses principal {in_scenarios(k.chance)}. {use_text(k, d)}")
    step = (f"It yields {pickup(k, senior):.0f} basis points more than Class {senior.name} for an average life "
            f"{shown(k.life, 1) - shown(senior.life, 1):.1f} years longer") if senior else "It is the most senior class recommended"
    if k.recommendation == "Buy" and k.role != "Higher yield":
        margin = f"{'more than ' if k.multiple_is_floor else ''}{k.multiple:.1f} times expected loss"
        top = k is max((c for c in buys if c.role != "Higher yield"), key=lambda c: c.yield_)
        text = (f"Buy. {'This is the highest-yielding class that loses principal in fewer than 1 in 100 scenarios. ' if top else ''}{step}. It loses principal "
                f"{in_scenarios(k.chance)}, with a margin of {margin}.")
        if k.view == "Strong":
            text += f" That margin is under {MARGIN:.1f} times, which is why its credit view is Strong and not Very strong."
        if k.basis == "funds" and inside(k) >= 15:
            text += (f" The market already pays for the credit support gained since issue: the class is valued {inside(k):.0f} "
                     f"basis points inside a new issue.")
        return f"{text} {use_text(k, d)}"
    if k.recommendation == "Buy":
        return (f"Buy, as a higher-yield holding. {step}. It loses principal {in_scenarios(k.chance)}, and loses {k.loss_if_any:.0f}% of "
                f"its principal on average when it does, so a position should be sized for that. After expected losses it earns about "
                f"{k.spread_after:.0f} basis points over Treasuries against {k.spread:.0f} offered. {use_text(k, d)}{offered}")
    if k.recommendation == "Review only":
        return (f"Review only. Its credit view is {k.view}: it loses principal {in_scenarios(k.chance)}, and at the spread of a comparable new issue it "
                f"would earn about {k.spread_after:.0f} basis points over Treasuries after expected losses. But there is no market reference of its own "
                f"for a price.{offered} No fund reports holding it. {use_text(k, d)} The indicative price is for information.")
    if k.recommendation == "Neutral":
        return (f"Neutral. The class is safe enough to hold, but it is not a better use of capital than the alternatives. {use_text(k, d)} "
                f"It loses principal {in_scenarios(k.chance)}.")
    if k.recommendation == "Not recommended":
        why = (f"It loses principal {in_scenarios(k.chance)}, and loses {k.loss_if_any:.0f}% of its principal on average when it does. "
               + (f"After expected losses it earns about {k.spread_after:.0f} basis points over Treasuries against {k.spread:.0f} offered."
                  if k.spread_after > 0 else f"After expected losses it earns less than Treasuries, against {k.spread:.0f} basis points offered.")
               + f" {use_text(k, d)}")
        return (f"Not recommended at present. {why}{offered} The view would change with a further twelve months of losses at or below "
                f"the reference path in Section 5, which would narrow the range the record implies.")
    after = (f"After expected losses it earns about {k.spread_after:.0f} basis points over Treasuries, against {k.spread:.0f} offered"
             if k.spread_after > 0 else f"After expected losses it earns less than Treasuries, against {k.spread:.0f} basis points offered")
    return f"Avoid. The class loses principal {in_scenarios(k.chance)}, and loses {k.loss_if_any:.0f}% of its principal on average when it does. {after}.{offered}"


def monitor_text(k: ClassReview, d: dict) -> str:
    if k.role == "Cash alternative":
        return "Monthly principal payments against the expected window. Credit performance would have to change beyond anything in the record to matter."
    if k.view == "Very strong":
        return "Cumulative net loss against the reference path in Section 5, and the price of comparable new issues."
    if k.view == "Strong":
        return ("Cumulative net loss against the reference path in Section 5. A run more than about one point above the path would reduce "
                "the margin materially. Also any change in how the servicer treats late loans.")
    return ("Cumulative net loss against the reference path in Section 5: this class is the first to be affected by any shortfall. "
            "Also the share of late loans that cure, and any change in how the servicer treats late loans.")


# ---------------------------------------------------------------------------------------------------------------
# the report
# ---------------------------------------------------------------------------------------------------------------
def build(d: dict) -> str:
    deal, notes, classes, loss = d["deal"], d["notes"], d["classes"], d["loss"]
    buys = [k for k in classes if k.recommendation == "Buy"]
    others = [k for k in classes if k.recommendation != "Buy"]
    top = max(buys, key=lambda k: k.yield_) if buys else None
    residual = d["residual"].set_index("discount_rate_%")
    sponsor_rate = float(notes["sponsor_residual_discount_pct"])
    residual_row = residual.loc[sponsor_rate]
    cut = d["cut"]
    parts: list[str] = []
    add = parts.append

    # ---- page 1 -------------------------------------------------------------------------------------------
    add(f'<div class="kicker">Investment review &nbsp;·&nbsp; {esc(notes["asset_type"])}</div>')
    add(f"<h1>{esc(deal.name)}</h1>")
    add('<div class="subtitle">Credit view, valuation and recommendation for each class of notes</div>')
    add('<div class="meta">'
        f'<div><span>Prepared</span>{day(pd.Timestamp.now(tz="UTC"))}</div>'
        f'<div><span>Pool data to</span>{day(d["period_end"])}</div>'
        f'<div><span>Indicative prices for settlement</span>{day(d["settle"])}</div>'
        f'<div><span>Treasury yields of</span>{day(d["curve_date"])}</div></div>')

    rec = d["record"]
    safest = [k for k in buys if k.role != "Higher yield"]
    higher = [k for k in buys if k.role == "Higher yield"]
    summary = []
    if safest:
        named = join([f"{'Classes ' if n == 0 and len(safest) > 1 else 'Class ' if n == 0 else ''}{k.name}" for n, k in enumerate(safest)])
        summary.append(f"{named} {'are' if len(safest) > 1 else 'is'} recommended for purchase at indicative prices. Each loses principal in fewer than "
                       f"{CUTS[0]:.0f} in 100 scenarios and passes three tests of use of capital: it is paid for a bad case, it pays more than the same "
                       f"risk earns elsewhere, and it earns more than it costs to finance. They yield {min(k.yield_ for k in safest):.2f}% to "
                       f"{max(k.yield_ for k in safest):.2f}%.")
    for k in higher:
        summary.append(f"Class {k.name} is recommended as a higher-yield holding: it loses principal in {chance_text(k.chance)} of scenarios and earns "
                       f"about {k.spread_after:.0f} basis points over Treasuries after expected losses.")
    for k in others:
        if k.recommendation == "Not recommended":
            summary.append(f"Class {k.name} is not recommended at present: it loses principal in {chance_text(k.chance)} of scenarios.")
        elif k.recommendation == "Review only":
            summary.append(f"Class {k.name} loses principal in {chance_text(k.chance)} of scenarios, but was not offered publicly and has no market "
                           f"reference for a price, so it is reviewed for information only.")
        elif k.recommendation == "Neutral":
            summary.append(f"Class {k.name} is safe enough to hold but is rated Neutral: the same money earns as much elsewhere.")
        else:
            summary.append(f"Class {k.name} should be avoided: it loses principal in {chance_text(k.chance)} of scenarios.")
    summary.append(f"The scenarios spread this pool's losses around the projection as the losses of {rec['deals']} earlier subprime transactions were "
                   f"spread {at_age(rec)}. The residual interest is reviewed for information only.")
    add(f'<p class="lead">{" ".join(summary)}</p>')

    rows, row_classes = [], []
    for k in classes:
        rows.append([f"<b>{k.name}</b>", esc(k.ratings), f"{k.balance / 1e6:,.1f}", f"{k.life:.1f}", f"{k.price:.2f}",
                     f"{k.yield_:.2f}%", f"{k.spread:.0f}", chance_text(k.chance), esc(k.view), esc(k.role), chip(k.recommendation)])
        row_classes.append("")
    rows.append(["<b>Residual</b>", "Not rated", f"{residual_row['value_$m']:,.1f}*", "n/a", "n/a", f"{sponsor_rate:.0f}%*", "n/a", "n/a",
                 "First loss", "Not offered", chip("Review only")])
    row_classes.append("muted")
    add("<h3>Recommendations</h3>")
    add(table(["Class", f"Ratings at issue<br>({esc(notes['rating_agencies'])})", "Outstanding<br>($m)", "Average life<br>(years)",
               "Indicative<br>price", "Yield", "Spread<br>(bp)", "Scenarios<br>with a loss", "Credit view", "Role", "Recommendation"], rows, "llrrrrrrlll", row_classes, tight=True))
    basis = [k.name for k in classes if k.basis == "funds"]
    other_basis = [k.name for k in classes if k.basis != "funds"]
    note = (f"Indicative prices are model values per 100 of face, excluding accrued interest. They are not quotations. Spread is over the "
            f"Treasury curve at the class's average life. For {span(basis)} it is taken from the valuations reported by funds that hold the notes")
    if other_basis:
        note += f"; for {span(other_basis)}, which no fund reports holding, from the latest comparable new issue"
    note += (f". *Residual: present value of projected payments at the sponsor's {sponsor_rate:.0f}% discount rate. "
             f"Credit views and recommendations are assigned by the rules in Appendix B.")
    add(f'<p class="note">{note}</p>')

    add("<h3>Key conclusions</h3><ul>")
    first_hit = min((k for k in classes if k.breakeven is not None), key=lambda k: k.breakeven)
    add(f"<li><span class='label'>Credit.</span> Expected lifetime net loss is {loss['mean']:.1f}% of the original pool, with nine scenarios in "
        f"ten between {loss['p05']:.1f}% and {loss['p95']:.1f}%. Of this, {d['loss_to_date']:.1f}% has been realised in the first "
        f"{d['months']} months. The range comes from the record: {at_age(rec)}, the net loss of {rec['deals']} earlier subprime transactions "
        f"ended a typical {rec['typical']:.0f}% from what could be projected, and {rec['share_above_pct']['40']:.0f}% of them overshot by more than 40%. "
        f"Class {first_hit.name}, the first that losses would reach, is reached at {first_hit.breakeven:.1f}%, which would take loans going bad "
        f"{first_hit.rate:.1f} times as often as projected.</li>")
    add(f"<li><span class='label'>Valuation.</span> Indicative prices are {buys[0].price:.2f} to {buys[-1].price:.2f} "
        f"for {span([k.name for k in buys])}. The discount to par reflects a rise of {d['treasury_3y_now'] - d['treasury_3y_issue']:.1f} points in the "
        f"three-year Treasury yield since the notes were priced. It does not reflect credit.</li>")
    tighter = [inside(k) for k in classes if k.basis == "funds"]
    add(f"<li><span class='label'>Relative value.</span> Funds that hold the notes value them {min(tighter):.0f} to {max(tighter):.0f} basis points "
        f"inside comparable new issues. The credit support gained since issue is therefore already in the price, and the notes are fairly "
        f"valued, not cheap.")
    if top is not None and buys.index(top) > 0:
        senior = buys[buys.index(top) - 1]
        add(f" Class {top.name} offers the highest yield among the classes recommended. Class {senior.name} offers a larger margin "
            f"of protection for {pickup(top, senior):.0f} basis points less.")
    add("</li>")
    for k in classes:
        if k.chance >= CUTS[0]:
            near = (f" Its limit of {k.breakeven:.1f}% is also close to the {notes['sponsor_loss_assumption_pct']:.1f}% lifetime loss the sponsor "
                    f"assumed at issue.") if k.breakeven is not None and abs(k.breakeven - notes["sponsor_loss_assumption_pct"]) < 2.0 else ""
            add(f"<li><span class='label'>Class {k.name}.</span> Loses principal in {chance_text(k.chance)} of scenarios, and {k.loss_if_any:.0f}% of its "
                f"principal on average when it does. After expected losses it earns "
                + (f"about {k.spread_after:.0f} basis points over Treasuries" if k.spread_after > 0 else "less than Treasuries")
                + f", against {k.spread:.0f} at the reference spread.{near}</li>")
    passing = [k for k in classes if k.good_use and k.view in ("Very strong", "Strong")]
    best = max(passing, key=lambda k: k.use.margin) if passing else None
    add("<li><span class='label'>Use of capital.</span> "
        + (f"{len(passing)} of {len(classes)} classes pay more than corporate bonds or prime auto notes with the same expected loss, by "
           f"{min(k.use.margin for k in passing):.0f} to {max(k.use.margin for k in passing):.0f} basis points. The widest margin is on Class {best.name}." if passing else
           "No class pays more than the same expected loss earns elsewhere.")
        + " Section 3 sets out the test.</li>")
    add(f"<li><span class='label'>Liquidity.</span> The notes have traded lightly. Of {d['pairs']} pairs of consecutive fund reports examined, "
        f"{d['pairs_changed']} show a changed position. Indicative prices should be confirmed with dealers before acting.</li>")
    add("</ul>")
    add('<p class="notice">This review is an analytical exercise based on public filings and a quantitative model. It is not investment advice, '
        'an offer or a solicitation, and it does not take account of any investor\'s objectives, constraints or funding. See Appendix C for the '
        'basis of preparation and its limitations.</p>')

    # ---- 1. transaction and performance ---------------------------------------------------------------------
    add('<h2 class="pagebreak"><span class="num">1</span>Transaction and performance</h2>')
    add(f"<p class='lead'>The transaction is {d['months']} months old and performing in line with the lender's earlier transactions. "
        f"Overcollateralisation and the reserve account are both at their required levels.</p>")
    left = table(["Transaction", ""], [
        ["Issuer", esc(deal.name)],
        ["Sponsor", esc(notes["sponsor"])],
        ["Collateral at cut-off", esc(notes["collateral"])],
        ["Closing date", day(deal.closing_date)],
        ["Original pool", money(cut)],
        ["Original notes", money(deal.note_balance)],
        ["Payments", "Monthly. Principal is paid to the classes in order of seniority."],
        ["Overcollateralisation target", f"{100 * deal.target_oc_pct_of_current_pool:.2f}% of the current pool plus {100 * deal.target_oc_pct_of_cutoff_pool:.2f}% of the original pool"],
        ["Reserve account", f"{100 * deal.reserve_pct_of_cutoff_pool:.2f}% of the original pool, not declining"],
        ["Clean-up call", f"When the pool falls to {100 * deal.cleanup_call_pct:.0f}% of its original balance"],
    ], "ll")
    earlier = ", ".join(f"{value:.2f}% ({label})" for label, value in d["earlier"].items())
    right = table(["Performance", f"At {day(d['period_end'])}"], [
        ["Pool balance", f"{money(d['pool_now'])} ({100 * d['pool_now'] / cut:.1f}% of original)"],
        ["Loans outstanding", f"{d['loans']:,}"],
        ["Notes outstanding", money(d["notes_outstanding"])],
        ["Cumulative net loss", f"{d['loss_to_date']:.2f}% of the original pool"],
        ["Same age, earlier transactions", esc(earlier)],
        ["Loans 31 or more days late", f"{d['late_31']:.1f}% of the pool"],
        ["Loans 61 or more days late", f"{d['late_61']:.1f}% of the pool"],
        ["Overcollateralisation", f"{money(d['oc_now'])} (target {money(d['oc_target'])})"],
        ["Reserve account", money(d["reserve"])],
        ["Released to the residual, latest month", money(d["to_certificates"])],
    ], "ll")
    add(f'<div class="cols"><div>{left}</div><div>{right}</div></div>')
    add(f"<p>In the latest month the loans earned interest at an annual rate of {d['yield_on_pool']:.1f}% of the pool. Interest on the notes cost "
        f"{d['cost_of_notes']:.1f}% and fees {d['cost_of_fees']:.1f}%, leaving {d['yield_on_pool'] - d['cost_of_notes'] - d['cost_of_fees']:.1f}% "
        f"to absorb losses, which ran at {d['loss_rate']:.1f}%. This excess interest is the first protection the notes have.</p>")
    add("<h3>Capital structure</h3>")
    rows = [[f"<b>{k.name}</b>", esc(k.ratings), f"{k.original / 1e6:,.1f}", f"{k.balance / 1e6:,.1f}", f"{k.coupon:.2f}%", f"{k.support_now:.1f}%",
             f"{k.support_issue:.1f}%", f"{month(k.window[0])} to {month(k.window[1])}", esc(k.legal_final), "Yes" if k.offered else "No"] for k in classes]
    add(table(["Class", "Ratings at issue", "Original<br>($m)", "Outstanding<br>($m)", "Coupon", "Credit support<br>now", "Credit support<br>at issue",
               "Expected repayment<br>of principal", "Legal final", "Publicly<br>offered"], rows, "llrrrrrllc", tight=True))
    repaid = f" Class {join(d['repaid'])} has been repaid in full." if d["repaid"] else ""
    add(f"<p class='note'>Credit support is the subordinated notes and overcollateralisation below a class, as a share of the pool; the reserve "
        f"account adds {100 * d['reserve'] / d['pool_now']:.1f}% of the current pool. Classes with the same letter share losses equally. Expected repayment is from the reference case, in which "
        f"today's conditions continue.{repaid}</p>")

    # ---- 2. credit ------------------------------------------------------------------------------------------
    add('<h2 class="pagebreak"><span class="num">2</span>Credit analysis</h2>')
    exposed_now = [k for k in classes if k.chance >= CUTS[0]]
    lead = (f"Expected lifetime net loss is {loss['mean']:.1f}% of the original pool. {span([k.name for k in classes if k.chance < CUTS[0]])} lose principal in "
            f"fewer than {CUTS[0]:.0f} in 100 scenarios.")
    if exposed_now:
        lead += (f" {'Classes' if len(exposed_now) > 1 else 'Class'} {join([k.name for k in exposed_now])} {'lose' if len(exposed_now) > 1 else 'loses'} principal in "
                 f"{join([chance_text(k.chance) for k in exposed_now])}.")
    add(f"<p class='lead'>{lead}</p>")
    add(f'<figure><div class="exhibit">Exhibit 1 &nbsp;·&nbsp; Projected lifetime losses and the loss each class can absorb</div>'
        f'<img src="{image(ROOT / "outputs" / "autoabs_scenarios" / (d["key"] + "_loss_distribution.png"), crop_top=120)}"></figure>')
    add("<h3>Lifetime net loss, % of the original pool</h3>")
    add(table(["Realised<br>to date", "Today's conditions<br>continue", "Mean", "5th<br>percentile", "Median", "95th<br>percentile", "99th<br>percentile",
               "Highest<br>scenario", "Sponsor's assumption<br>at issue"],
              [[f"{d['loss_to_date']:.1f}", f"{d['base_case_loss']:.1f}", f"{loss['mean']:.1f}", f"{loss['p05']:.1f}", f"{loss['median']:.1f}",
                f"{loss['p95']:.1f}", f"{loss['p99']:.1f}", f"{loss['max']:.1f}", f"{notes['sponsor_loss_assumption_pct']:.1f}"]], "rrrrrrrrr"))
    add(f"<p>Each scenario draws a path for unemployment, used-vehicle supply and interest rates from history since 1994, and one of three paths for "
        f"the condition of borrowers. It then takes one of {rec['deals']} subprime transactions issued from {rec['first_year']} to {rec['last_year']}, "
        f"and how many times as often that transaction's loans went bad as could be projected {at_age(rec)}, and has this pool's loans fall late that "
        f"many times as often. A miss is carried over in that form, not as a multiple of losses, because a loan can default only once. The loans are "
        f"projected month by month and the cash is run through the transaction's priority of payments.</p>")
    add(f'<figure><div class="exhibit">Exhibit 2 &nbsp;·&nbsp; The record the range is taken from, and where each class would first lose</div>'
        f'<img src="{image(ROOT / "outputs" / "autoabs_scenarios" / (d["key"] + "_record.png"), crop_top=64)}"></figure>')
    add(f"<p>{at_age(rec).capitalize()}, {rec['share_lower_pct']:.0f}% of the transactions in the record went on to lose less than projected. "
        f"{rec['share_above_pct']['20']:.0f}% overshot by more than 20%, {rec['share_above_pct']['40']:.0f}% by more than 40% and the largest by "
        f"{100 * (rec['largest_multiple'] - 1):.0f}%, with loans going bad {rec['largest_rate']:.1f} times as often as projected. Overshoots came together: "
        f"most were on transactions issued in {years(rec['bad_years'])}.</p>")
    add("<h3>Protection by class</h3>")
    rows = []
    for k in classes:
        limit = f"{k.breakeven:.1f}%" if k.breakeven is not None else f"above {d['largest']:.1f}%"
        over = f"{k.rate:.1f} times" if k.rate is not None else "over 12 times"
        beyond = f"{k.record_beyond} of {rec['deals']}"
        rows.append([f"<b>{k.name}</b>", f"{k.support_now:.1f}%", limit, over, beyond, chance_text(k.chance),
                     "none" if k.average_loss == 0 else f"{k.average_loss:.2f}%", "n/a" if k.chance == 0 else f"{k.loss_if_any:.0f}%", esc(k.view)])
    add(table(["Class", "Credit support<br>now", "Pool loss at which the<br>class first loses principal", "Loans would have to go bad<br>this often against projection",
               "Earlier deals that<br>missed by as much", "Scenarios<br>with a loss", "Average loss<br>of principal", "Loss when<br>there is one", "Credit view"], rows, "lrrrrrrrl", tight=True))
    add("<p class='note'>Earlier deals that missed by as much counts the record directly. Scenarios with a loss also allows for the economic paths, "
        "which is why the two differ slightly. Average loss of principal is across all scenarios.</p>")
    limits = [f"Class {k.name} {'first loses ' if n == 0 else ''}at {k.breakeven:.1f}%" for n, k in enumerate(k for k in classes if k.breakeven is not None)]
    hist = d["history"]
    add(f"<p><span class='label'>Against what pools have lost.</span> The highest net loss reached by any of the sponsor's {hist['own_pools']} earlier pools "
        f"examined is {hist['own']:.1f}% of the original balance, and by any of the {hist['all_pools']} pools of all lenders {hist['all']:.1f}%. {join(limits)}.</p>")
    ladder = d["ladder"]
    add('<div class="cols"><div>')
    add("<h3>What stands in front of the notes</h3>")
    rows = [["Excess interest still to come, before losses", f"{ladder['excess'] / 1e6:,.0f}", f"{100 * ladder['excess'] / cut:.1f}%"],
            ["Net losses still to come", f"{ladder['losses'] / 1e6:,.0f}", f"{100 * ladder['losses'] / cut:.1f}%"],
            ["Overcollateralisation", f"{ladder['oc'] / 1e6:,.0f}", f"{100 * ladder['oc'] / cut:.1f}%"],
            ["Reserve account", f"{ladder['reserve'] / 1e6:,.0f}", f"{100 * ladder['reserve'] / cut:.1f}%"]]
    rows += [[f"Class {k.name}", f"{k.balance / 1e6:,.0f}", f"{100 * k.balance / cut:.1f}%"] for k in reversed(classes) if not k.multiple_is_floor]
    add(table(["Reference case, from today", "$m", "% of original pool"], rows, "lrr"))
    add("</div><div>")
    add("<h3>Points of caution</h3><ul>")
    add(f"<li>The expected loss of {loss['mean']:.1f}% is well below the {notes['sponsor_loss_assumption_pct']:.1f}% the sponsor assumed at issue. "
        f"{esc(notes['predecessor_note'])} Only {100 * float((d['scenario_losses'] > notes['sponsor_loss_assumption_pct']).mean()):.1f}% of scenarios "
        f"exceed the sponsor's figure.</li>")
    add(f"<li>{d['late_31']:.0f}% of the pool is 31 or more days late. Whether such loans cure or default in a recession could not be tested on "
        f"data from 2022 to 2026, and the record holds no ordinary recession.</li>")
    add("<li>Higher defaults also reduce interest collected, so protection erodes faster than the balance of losses alone suggests. "
        "The limits in the table above allow for this.</li></ul>")
    add("</div></div>")

    # ---- 3. valuation ---------------------------------------------------------------------------------------
    add('<h2><span class="num">3</span>Valuation</h2>')
    add(f"<p class='lead'>The notes are priced below par because Treasury yields have risen since issue, not because of credit. "
        f"Funds that hold them value them at tighter spreads than comparable new issues.</p>")
    add("<p>Auto ABS are quoted as a yield: the Treasury curve read at the class's average life, plus a spread. The price is the class's "
        "projected payments discounted at that yield. Two market references are available for the spread.</p>")
    add(f"<ul><li><span class='label'>Comparable new issue.</span> {esc(notes['reference_new_issue_name'])}, a subprime transaction priced on "
        f"{day(d['reference_priced'])}. This is the spread a buyer could obtain on a new note of the same class.</li>"
        f"<li><span class='label'>Fund valuations.</span> {d['funds_total']} registered funds reported holdings of these notes in {d['fund_reports']} "
        f"portfolio reports to the SEC, for month-ends from {month(d['marks_from'])} to {month(d['marks_to'])}. The value each fund reports, "
        f"divided by face amount, gives the price at which it carries the note. The indicative spread is the average of the last three month-ends, "
        f"adjusted for the change in new-issue spreads since. These are valuations from pricing services, not trades, and the notes have traded "
        f"lightly: of {d['pairs']} pairs of consecutive reports by the same fund, {d['pairs_changed']} show a changed position.</li></ul>")
    add(f'<figure><div class="exhibit">Exhibit 3 &nbsp;·&nbsp; Spreads implied by fund valuations, against new issues of the same class</div>'
        f'<img src="{image(ROOT / "outputs" / "autoabs_fund_marks" / "fund_valuations_against_new_issues.png", crop_top=58)}"></figure>')
    rows = []
    for k in classes:
        rows.append([f"<b>{k.name}</b>", f"{k.life:.1f}", f"{k.treasury:.2f}%", f"{k.new_issue_spread:.0f}", f"{k.funds_spread:.0f}" if k.funds_spread is not None else "n/a",
                     f"{k.price_new_issue:.2f}", f"<b>{k.price:.2f}</b>", f"<b>{k.yield_:.2f}%</b>", f"{k.price_up - k.price:+.2f}",
                     f"{k.spread_after:.0f}" if k.spread_after > 0 else "negative"])
    add(table(["Class", "Average life<br>(years)", "Treasury<br>yield", "Spread: new<br>issue (bp)", "Spread: fund<br>valuations (bp)", "Price at new-<br>issue spread",
               "Indicative<br>price", "Yield", "Price change if<br>yields rise 0.50", "Spread after<br>expected losses (bp)"], rows, "lrrrrrrrrr"))
    add("<p class='note'>The indicative price uses the spread from fund valuations where there is one, and the new-issue spread otherwise. "
        "Spread after expected losses is the spread at which the average of the scenarios' payments is worth the indicative price: it counts the losses "
        "of principal in the scenarios where they occur, and the timing of principal in all of them.</p>")
    add("<h3>Is it a good use of capital?</h3>")
    add("<p>A class that is safe enough is recommended only if it also passes three tests. It must earn more over its life, after expected losses, than "
        "it would lose in a bad case. It must pay more than bonds with the same expected loss pay elsewhere. And it must earn more than it costs to finance.</p>")
    add(use_table(classes, d["hurdles"]))
    add(use_notes(d["hurdles"]))
    # ---- 4. class reviews -----------------------------------------------------------------------------------
    add('<h2><span class="num">4</span>Review by class</h2>')
    for k in classes:
        facts = [
            ("Outstanding", money(k.balance)), ("Coupon", f"{k.coupon:.2f}%"), ("Average life", f"{k.life:.1f} years"),
            ("Expected principal", f"{month(k.window[0])} to {month(k.window[1])}"), ("Legal final", esc(k.legal_final)),
            ("Held by funds", f"{k.funds_share:.0f}% ({k.funds} funds)" if k.funds else "None"),
            ("Indicative price", f"{k.price:.2f}"), ("Yield", f"{k.yield_:.2f}%"), ("Spread to Treasuries", f"{k.spread:.0f} bp"),
            ("Credit support, now / issue", f"{k.support_now:.1f}% / {k.support_issue:.1f}%"),
            ("Loss it can absorb", f"{k.breakeven:.1f}%" if k.breakeven is not None else f"above {d['largest']:.1f}%"),
            ("Scenarios with a loss", chance_text(k.chance)),
        ]
        add('<div class="review">'
            f'<div class="review-head"><div class="title">Class {k.name}<small>{esc(k.ratings)} at issue &nbsp;·&nbsp; Credit view: {esc(k.view)}</small></div>'
            f'<div class="tags"><span class="role">{esc(k.role)}</span>{chip(k.recommendation)}</div></div>'
            f'{facts_strip(facts)}<div class="review-text">'
            f"<p><span class='label'>Credit.</span> {credit_text(k, d)}</p>"
            f"<p><span class='label'>Valuation.</span> {valuation_text(k, d)}</p>"
            f"<p><span class='label'>Recommendation.</span> {recommendation_text(k, d)}</p>"
            f"<p><span class='label'>Monitor.</span> {monitor_text(k, d)}</p>"
            "</div></div>")
    # the residual
    facts = [(f"Value at {rate:.0f}%", f"${row['value_$m']:,.0f}m") for rate, row in residual.iterrows()]
    facts += [(f"5th to 95th pct, at {sponsor_rate:.0f}%", f"${residual_row['p05_$m']:,.0f}m to ${residual_row['p95_$m']:,.0f}m"),
              (f"Lowest, at {sponsor_rate:.0f}%", f"${residual_row['lowest_$m']:,.0f}m")]
    add('<div class="review">'
        '<div class="review-head"><div class="title">Residual interest<small>The certificates &nbsp;·&nbsp; First loss</small></div>'
        f'<div class="tags"><span class="role">Not offered</span>{chip("Review only")}</div></div>'
        f'{facts_strip(facts)}<div class="review-text">'
        f"<p><span class='label'>Position.</span> The residual receives what is left each month after interest, fees and the principal needed to "
        f"keep overcollateralisation at its target, and the overcollateralisation and reserve when the transaction ends. It absorbs losses before any note.</p>"
        f"<p><span class='label'>Valuation.</span> At the {sponsor_rate:.0f}% discount rate the sponsor uses in its own disclosure, projected payments are worth "
        f"${residual_row['value_$m']:,.0f} million, or {residual_row['value_%_of_original_pool']:.1f}% of the original pool. This is where the scenarios matter "
        f"most: nine in ten lie between ${residual_row['p05_$m']:,.0f} million and ${residual_row['p95_$m']:,.0f} million, and the lowest is "
        f"${residual_row['lowest_$m']:,.0f} million.</p>"
        f"<p><span class='label'>Review.</span> The residual was not offered and has no market reference. It is included because its value is the "
        f"clearest measure of how much the pool can lose before the notes are affected, and because the sponsor's retention of it aligns the "
        f"servicer with noteholders.</p>"
        "</div></div>")

    # ---- 5. risks and monitoring ----------------------------------------------------------------------------
    add('<h2><span class="num">5</span>Risks and monitoring</h2>')
    exposed = [k for k in classes if not k.multiple_is_floor]
    junior = exposed[-1].name if exposed else classes[-1].name
    next_junior = exposed[-2].name if len(exposed) > 1 else junior
    longest = max(buys, key=lambda k: k.life) if buys else classes[-1]
    least_held = min((k for k in buys), key=lambda k: k.funds_share) if buys else classes[-1]
    add(table(["Risk", "Why it matters", "Most exposed", "What to watch"], [
        ["<b>Losses above projection</b>", f"Protection is sized to the expected loss. Class {junior} is reached at {first_hit.breakeven:.1f}%, which would take loans going bad {first_hit.rate:.1f} times as often as projected.",
         f"Class {junior}, then {next_junior}", "Cumulative net loss against the reference path below"],
        ["<b>A bad stretch</b>", f"In the record, overshoots came together, on transactions issued in {years(rec['bad_years'])}. The chance of a loss is closer to the chance of being in such a stretch than to an independent draw.",
         f"Class {junior}; any holding of several transactions", "The lenders' newer transactions against their own projections"],
        ["<b>Servicing practice</b>", "Late loans are currently carried for longer before charge-off than in earlier years. If charge-offs follow lateness more quickly, losses arrive sooner.",
         f"Classes {next_junior} and {junior}", "Monthly charge-offs relative to loans 61 or more days late"],
        ["<b>Interest rates</b>", f"Prices move with Treasury yields independently of credit. Class {longest.name} moves about {2 * (longest.price - longest.price_up):.1f} points for one point in yields.",
         "Longer classes", "Treasury yields at two to three years"],
        ["<b>Liquidity</b>", f"Trading is light and valuations come from pricing services. Reporting funds hold {least_held.funds_share:.0f}% of Class {least_held.name}.",
         f"Class {least_held.name}; any large position", "Dealer quotations; FINRA trade reports"],
        ["<b>Timing of principal</b>", "Faster repayment shortens average life and, at prices below par, raises yield. Slower repayment does the reverse.",
         "Classes priced furthest below par", "Monthly prepayment rate"],
    ], "llll"))
    add('<div class="cols"><div>')
    add("<h3>Reference path for cumulative net loss</h3>")
    rows = [[f"Realised, {month(d['period_end'])}", f"{d['loss_to_date']:.1f}%"]] + [[month(date), f"{value:.1f}%"] for date, value in d["reference_path"]]
    rows.append(["Lifetime", f"{d['base_case_loss']:.1f}%"])
    add(table(["Today's conditions continue", "% of original pool"], rows, "lr"))
    add("</div><div>")
    add("<h3>What would change the recommendations</h3><ul>")
    add("<li><span class='label'>Losses more than about one point above the reference path.</span> "
        f"This would materially raise the risk to Class {junior} and begin to reduce the margin on Class {next_junior}.</li>")
    add("<li><span class='label'>Trade prices.</span> Indicative spreads come from fund valuations. Trade reports or dealer quotations "
        "materially tighter would reduce the case for the longer classes relative to new issues.</li>")
    add("<li><span class='label'>New issues.</span> A new transaction's notes of the same class pay a wider spread. If the same analysis gave them "
        "a comparable credit view, they would be the better purchase. That analysis has not been done.</li></ul>")
    add("</div></div>")

    # ---- appendices -----------------------------------------------------------------------------------------
    add('<h2><span class="num">A</span>Reading price, yield and spread</h2>')
    add("<p class='lead'>A price below 100 raises the yield above the coupon. It does not lower it.</p>")
    add("<p>The coupon is paid on face value. A buyer who pays less than face receives that same coupon on a smaller outlay, and is then repaid "
        "at 100. Both effects add to the return. The yield is the single rate that equates the price paid with all the payments to come.</p>")
    examples = [k for k in buys if k.price < 99.0][-2:] or buys[-1:]
    rows = [
        ["Coupon, % of face value"] + [f"{k.coupon:.2f}%" for k in examples],
        ["Indicative price, per 100 of face"] + [f"{k.price:.2f}" for k in examples],
        ["Average life"] + [f"{k.life:.1f} years" for k in examples],
        ["Income on the money invested (coupon ÷ price)"] + [f"{100 * k.coupon / k.price:.2f}%" for k in examples],
        ["Gain as principal is repaid at 100 (discount ÷ average life ÷ price)"] + [f"{100 * (100 - k.price) / k.life / k.price:.2f}%" for k in examples],
        ["Approximate yield (sum of the two)"] + [f"{100 * k.coupon / k.price + 100 * (100 - k.price) / k.life / k.price:.2f}%" for k in examples],
        ["Yield, calculated exactly"] + [f"<b>{k.yield_:.2f}%</b>" for k in examples],
        ["&nbsp;&nbsp;of which Treasury yield at the average life"] + [f"{k.treasury:.2f}%" for k in examples],
        ["&nbsp;&nbsp;of which spread"] + [f"{k.spread / 100:.2f}%" for k in examples],
    ]
    add(table([""] + [f"Class {k.name}" for k in examples], rows, "l" + "r" * len(examples)))
    e = examples[-1]
    face = 10e6
    add(f"<p><span class='label'>In money.</span> Buying $10 million face of Class {e.name} costs ${face * shown(e.price) / 100:,.0f} plus accrued interest. "
        f"The holder receives interest of ${face * e.coupon / 100:,.0f} a year while the full balance is outstanding, and $10,000,000 of principal "
        f"between {month(e.window[0])} and {month(e.window[1])}. The ${face * (100 - shown(e.price)) / 100:,.0f} difference between cost and principal is "
        f"additional return.</p>")
    add(f"<p><span class='label'>Why the price is below 100.</span> The coupons were set in {month(d['issue_date'])}, when the three-year Treasury "
        f"yielded {d['treasury_3y_issue']:.2f}%. It now yields {d['treasury_3y_now']:.2f}%. A buyer today requires today's Treasury yield plus a "
        f"spread, so the price of a note with an older, lower coupon falls until it provides that. The discount is a statement about interest "
        f"rates. Had credit been the cause, the spread would have widened; it has narrowed.</p>")
    add("<p><span class='label'>The three numbers are one statement.</span> Price, yield and spread each determine the others for a given set of "
        "payments. The spread is the part of the yield that pays for credit risk, uncertainty about timing and limited liquidity. The credit "
        "analysis asks whether that payment is adequate. For a class graded Very strong the chance of any loss is under 1 in 100, so nearly all "
        "of its spread is earned for liquidity and for holding a note whose price moves with the market. For the others, the spread after "
        "expected losses in Section 3 shows what is left.</p>")
    add("<p><span class='label'>What can change the outcome.</span> A holder to maturity earns the yield at purchase if principal is repaid in full "
        "and on the expected schedule. Faster repayment raises the yield on a note bought below par, and slower repayment lowers it. A holder "
        "who sells earlier receives the market price at that time, which moves with Treasury yields and spreads.</p>")

    add('<div class="keep"><h2><span class="num">B</span>How views and recommendations are assigned</h2>')
    add(f"<p>Views and recommendations follow fixed rules applied to the scenarios, so that every class is treated alike. The scenarios spread the "
        f"pool's losses around its projection as the losses of {rec['deals']} earlier transactions were spread {at_age(rec)}, so the share of scenarios "
        f"with a loss already allows for error in the projection.</p>")
    add('<div class="cols"><div>')
    add(table(["Credit view", "Rule"], [[f"<b>{name}</b>", esc(rule)] for name, rule in RULES], "ll"))
    add("</div><div>")
    add(table(["Recommendation", "Rule"], [[chip(name), esc(rule)] for name, rule in RECOMMENDATIONS], "ll"))
    add("</div></div>")
    add("<p class='note'>The tests of use of capital are set out with their benchmarks in Section 3. They compare each class with public corporate bonds and "
        "prime auto notes, not with every use an investor may have for the money.</p></div>")

    add('<h2><span class="num">C</span>Basis of preparation</h2>')
    add("<h3>Sources</h3><ul>"
        "<li>Offering documents: prospectus and pricing term sheet filed with the SEC.</li>"
        "<li>Performance: monthly servicer reports (Form 10-D) and loan-level data (Form ABS-EE) filed with the SEC.</li>"
        "<li>Treasury yields: Federal Reserve daily constant-maturity series.</li>"
        "<li>New-issue spreads: pricing term sheets of subprime auto transactions filed with the SEC.</li>"
        "<li>Fund valuations: monthly portfolio reports of registered funds (Form N-PORT) filed with the SEC.</li>"
        "<li>The record: the histories of earlier transactions printed in the prospectuses of five subprime lenders.</li>"
        "<li>Benchmarks for use of capital: the Treasury's high-quality market corporate bond yield curve; ICE BofA corporate index spreads published by "
        "the Federal Reserve Bank of St. Louis; S&amp;P Global Ratings' default statistics filed with the SEC (Form NRSRO, March 2026); the Federal "
        "Reserve Bank of New York's reference rates and tri-party repo statistics.</li></ul>")
    checks = list(notes["model_checks"]) + [
        f"The range of outcomes is not the model's own. It is taken from {rec['deals']} subprime transactions of {rec['lenders']} lenders issued from "
        f"{rec['first_year']} to {rec['last_year']}: {at_age(rec)}, a simple projection of each one's net loss at three years, made only from what had been "
        f"reported by then, missed by a typical {rec['typical']:.0f}%."]
    add("<h3>Checks on the model</h3><ul>" + "".join(f"<li>{esc(item)}</li>" for item in checks) + "</ul>")
    add("<h3>Limitations</h3><ul>"
        "<li><span class='label'>Prices are indicative.</span> They are model values at spreads inferred from fund valuations and new issues. "
        "They are not quotations or trade prices. Fund valuations are supplied by pricing services and end two months before this review.</li>"
        "<li><span class='label'>One lender, no recession.</span> The response of this lender's loans to economic stress is measured on data from "
        "2022 to 2026, which contain no recession.</li>"
        "<li><span class='label'>Scenarios reflect history.</span> Economic paths are drawn from history since 1994. The three paths for borrower "
        "condition and their equal weights are a judgement. Each scenario's miss is produced by the rate at which loans fall late alone.</li>"
        f"<li><span class='label'>The record is short and comes in clusters.</span> It covers transactions issued from {rec['first_year']} to {rec['last_year']}, with no "
        f"ordinary recession, and its overshoots fall in a few stretches of years. It measures loss at three years, not over a transaction's life, against a "
        f"simpler projection than this review's.</li>"
        "<li><span class='label'>Use of capital is tested against public benchmarks.</span> The corporate spreads are index levels of November and December "
        "2026, moved to each class's life in the proportion that high-quality spreads move. The rate at which the notes can be financed is an assumption. "
        "An investor's own alternatives and funding terms should replace both.</li>"
        "<li><span class='label'>Ratings are as at issue.</span> Current ratings were not obtained.</li>"
        "<li><span class='label'>One method for every class.</span> The rules in Appendix B address credit. Tax, accounting, regulatory capital and "
        "portfolio fit are outside the scope of this review.</li></ul>")
    add('<p class="notice"><b>Important notice.</b> This document is an analytical exercise prepared from public information and a quantitative model. '
        'It is not investment advice, a recommendation to any particular person, an offer to sell or a solicitation of an offer to buy any security. '
        'The terms "Buy", "Not recommended", "Avoid" and "Review only" are the outputs of the rules in Appendix B and express a view of the security, '
        'not of its suitability for any investor. Projections are uncertain and actual results will differ. No representation is made as to the accuracy '
        'or completeness of the information, and prices should be verified with market participants before any transaction.</p>')

    return ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
            f"<title>Investment review: {esc(deal.name)}</title><style>{CSS}</style></head><body>{''.join(parts)}</body></html>")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("latest_tape", type=Path)
    parser.add_argument("cutoff_tape", type=Path)
    parser.add_argument("--deal", default="sdart_2026_1")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs" / "autoabs_review")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    d = assemble(args.deal, args.latest_tape, args.cutoff_tape)
    d["key"] = args.deal
    d["scenario_losses"] = pd.read_csv(ROOT / "outputs" / "autoabs_scenarios" / f"{args.deal}_scenarios.csv")["lifetime_net_loss"]

    summary = pd.DataFrame([{
        "class": k.name, "ratings_at_issue": k.ratings, "outstanding_$m": k.balance / 1e6, "coupon_%": k.coupon, "average_life_years": k.life,
        "indicative_price": k.price, "yield_%": k.yield_, "spread_bp": k.spread, "spread_basis": k.basis, "credit_support_%": k.support_now,
        "pool_loss_it_can_take_%": k.breakeven, "overshoot_it_can_take_%": k.overshoot, "rate_it_can_take": k.rate, "multiple_of_expected": k.multiple, "loss_frequency_%": k.chance,
        "average_loss_%": k.average_loss, "loss_if_any_%": k.loss_if_any, "record_deals_beyond": k.record_beyond, "spread_after_losses_bp": k.spread_after,
        "same_risk_as": k.use.equivalent, "hurdle_bp": k.use.hurdle, "margin_over_hurdle_bp": k.use.margin, "earned_over_life_%": k.use.earned,
        "bad_case_loss_%": k.use.bad_case, "carry_over_funding_bp": k.use.carry, "return_on_own_money_%": k.use.on_own_money, "good_use_of_capital": k.good_use,
        "credit_view": k.view, "role": k.role, "recommendation": k.recommendation} for k in d["classes"]])
    summary.to_csv(args.out / f"{args.deal}_recommendations.csv", index=False)
    pd.set_option("display.width", 220)
    print(summary[["class", "yield_%", "spread_bp", "spread_after_losses_bp", "loss_frequency_%", "same_risk_as", "hurdle_bp", "margin_over_hurdle_bp", "earned_over_life_%",
                   "bad_case_loss_%", "carry_over_funding_bp", "return_on_own_money_%", "good_use_of_capital", "credit_view", "role", "recommendation"]].round(1).to_string(index=False))

    page = args.out / f"{args.deal}_investment_review.html"
    page.write_text(build(d))
    print(f"\nWrote {page}")
    pdf = ROOT / "reports" / f"Auto ABS investment review of {d['deal'].name.replace(' Auto Receivables Trust', '')}.pdf"
    if shutil.which("node"):
        footer = f"{d['deal'].name}  ·  Investment review  ·  Not investment advice"
        done = subprocess.run(["node", str(ROOT / "autoabs" / "render_pdf.js"), str(page), str(pdf), footer], capture_output=True, text=True)
        print(f"Wrote {pdf}" if done.returncode == 0 else f"PDF not written: {done.stderr.strip()[:300]}")
    else:
        print("Node is not available, so the PDF was not written. Open the HTML file and print it to PDF.")


if __name__ == "__main__":
    main()
