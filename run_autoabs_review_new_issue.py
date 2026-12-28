"""Investment review of an auto ABS deal that has just been issued: a credit view, a valuation and a recommendation for every class.

    python run_autoabs_review_new_issue.py <loan file> --deal eart_2026_5 --lender exeter

The same review as run_autoabs_review.py, with the same rules, for a deal that has no reports of its own.
What differs is the evidence: the deal's levels come from its lender's earlier deals (run_autoabs_shelf.py),
the market reference is its own pricing term sheet, and the report shows the lender's record in place of
the deal's performance to date. As there, the scenarios spread the pool's losses around its projection as the
losses of earlier deals were spread, here at issue. Run after run_autoabs_shelf.py, and after run_autoabs_scenarios.py and
run_autoabs_pricing.py with --new-issue.
"""
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from run_autoabs_review import (CSS, CUTS, RECOMMENDATIONS, ROOT, RULES, at_age, beyond_text, chance_text, chip, credit_view, day, esc, facts_strip,
                                image, in_scenarios, investment_grade, join, money, month, pickup, recommend, shown, span, table, use_notes, use_table,
                                use_text, years)


@dataclass
class Note:
    name: str
    ratings: str
    balance: float
    coupon: float
    legal_final: str
    public: bool
    behind: bool                # paid from leftover cash, behind the overcollateralisation
    support: float | None       # subordination and overcollateralisation below the class at issue, % of the pool
    life: float
    term_sheet_life: float
    window: tuple
    months_to_repay: tuple
    treasury: float
    spread: float
    price: float
    issue_price: float
    yield_: float
    price_up: float
    value_mean: float           # price averaged over scenarios at the same yield
    value_p05: float
    spread_after: float         # spread earned on the scenarios' average payments, bp
    chance: float               # % of scenarios with a loss of principal
    average_loss: float         # average loss of principal across scenarios, %
    loss_if_any: float
    breakeven: float | None
    overshoot: float | None     # the pool loss it can absorb as a distance above the reference projection, %
    rate: float | None          # and as how many times as often as projected the pool's loans would have to go bad
    record_beyond: int          # earlier deals in the record whose loans went bad that many times as often as projected
    multiple: float
    multiple_is_floor: bool
    severity: float
    view: str = ""
    recommendation: str = ""
    role: str = ""
    use: object = None          # the three tests of use of capital (capital.Use)
    good_use: bool = False


def assemble(deal_key: str, tape: Path, lender: str) -> dict:
    from autoabs import capital, pricing, today
    from autoabs import deal as deals

    hurdles = capital.Hurdles()

    out = lambda folder, name: ROOT / "outputs" / folder / f"{deal_key}_{name}"
    notes = json.loads((deals.DEALS / f"{deal_key}_review.json").read_text())
    scenario_summary = json.loads(out("autoabs_scenarios", "summary.json").read_text())
    scenarios = pd.read_csv(out("autoabs_scenarios", "scenarios.csv"))
    by_class = pd.read_csv(out("autoabs_scenarios", "classes.csv")).set_index("class")
    pricing_summary = json.loads(out("autoabs_pricing", "summary.json").read_text())
    priced = pd.read_csv(out("autoabs_pricing", "prices.csv")).set_index("class")
    residual = pd.read_csv(out("autoabs_pricing", "residual.csv"))
    average = pd.read_csv(out("autoabs_pricing", "average_payments.csv"), index_col=0, parse_dates=True)
    past = pd.read_csv(out("autoabs_scenarios", "record.csv"))
    check = pd.read_csv(out("autoabs_pricing", "issuance_check.csv")).set_index("class")
    record = json.loads((ROOT / "outputs" / "autoabs_shelf" / f"{lender}.json").read_text())
    levels = pd.read_csv(ROOT / "outputs" / "autoabs_shelf" / f"{lender}_deal_levels.csv", dtype={"deal": str}).set_index("deal")
    test = pd.read_csv(ROOT / "outputs" / "autoabs_shelf" / f"{lender}_new_deal_test.csv", dtype={"deal": str}).set_index("deal")
    static = pd.read_csv(ROOT / "data" / "autoabs_public" / f"{lender}_static_pools.csv", dtype={"deal": str})

    position = today.load_new(deal_key, tape, lender)
    deal = position.deal
    flows, base = position.run(position.continuing())
    settle = pd.Timestamp(pricing_summary["settlement"])
    curve_date, curve = pricing.treasury_curve(settle)
    sheet = pricing.new_issue_spreads(deal=notes["short_name"]).set_index("class")
    priced_on = pd.Timestamp(sheet["term_sheet_filed"].iloc[0])
    _, issue_curve = pricing.treasury_curve(priced_on)
    cut = deal.pool_balance_cutoff
    oc_issue = cut - deal.note_balance
    loss = scenario_summary["lifetime_net_loss_pct"]
    largest = scenario_summary["largest_pool_loss_tested_pct"]
    rank = lambda name: name[0]
    names = [c.name for c in deal.all_classes]

    classes = []
    for c in deal.all_classes:
        behind = c is deal.residual_note
        balance = float(c.balance)
        principal, cash = base.principal[c.name], base.cash_flows(c.name)
        paying = principal[principal > 1.0]
        life = pricing.average_life(principal, settle)
        accrued = pricing.accrued_interest(balance, c.coupon, deal.closing_date, settle, c.day_count)
        treasury = pricing.benchmark(curve, life)
        spread = float(pricing_summary["reference_spreads_bp"][c.name])
        at = lambda shift=0.0: pricing.clean_price(cash, settle, treasury + spread / 1e4 + shift, balance, accrued)
        price = at()
        lost = scenarios[f"loss_{c.name}"]
        paid = average[c.name].dropna()
        after = pricing.yield_at_price(paid[paid.index > settle], settle, price, balance, accrued)   # counts the losses in the scenarios where they occur
        breakeven = by_class.loc[c.name, "pool_loss_it_can_take_%"]
        breakeven = None if pd.isna(breakeven) else float(breakeven)
        note = Note(
            name=c.name, ratings=notes["ratings_at_issue"].get(c.name, "n/a"), balance=balance, coupon=100 * c.coupon,
            legal_final=pd.Period(c.final_payment, "M").strftime("%b %Y"), public=c.name not in notes.get("not_offered", []), behind=behind,
            support=None if behind else 100 * (sum(o.balance for o in deal.classes if rank(o.name) > rank(c.name)) + oc_issue) / cut,
            life=life, term_sheet_life=float(sheet.loc[c.name, "average_life_years"]), window=(paying.index[0], paying.index[-1]),
            months_to_repay=tuple(float(by_class.loc[c.name, f"months_to_repay_{k}"]) for k in ("p05", "median", "p95")),
            treasury=100 * treasury, spread=spread, price=price, issue_price=float(sheet.loc[c.name, "price"]), yield_=100 * treasury + spread / 100,
            price_up=at(0.005), value_mean=float(priced.loc[c.name, "price"]), value_p05=float(priced.loc[c.name, "price_p05"]),
            spread_after=1e4 * (after - treasury),
            chance=100 * float((lost > 1e-6).mean()), average_loss=100 * float(lost.mean()),
            loss_if_any=100 * float(lost[lost > 1e-6].mean()) if (lost > 1e-6).any() else 0.0,
            breakeven=breakeven, overshoot=None if breakeven is None else float(by_class.loc[c.name, "overshoot_it_can_take_%"]),
            rate=None if breakeven is None else float(by_class.loc[c.name, "rate_it_can_take"]),
            record_beyond=int(by_class.loc[c.name, "record_deals_beyond"]),
            multiple=(breakeven if breakeven is not None else largest) / loss["mean"], multiple_is_floor=breakeven is None,
            severity=100 * 0.01 * cut / balance,
        )
        note.view = credit_view(note.chance, note.multiple)
        note.use = hurdles.use(note.spread, note.spread_after, note.treasury + note.spread_after / 100.0, note.life, note.average_loss, 100 * lost.to_numpy(),
                               investment_grade(note.ratings))
        note.good_use = hurdles.passes(note.use)
        note.recommendation, note.role = recommend(note.view, note.life, note.chance, note.good_use)
        if behind and note.recommendation == "Buy":
            note.role = "Excess cash note"
        classes.append(note)

    periods = len(base.periods)
    ladder = {"interest": float(flows["interest"].iloc[:periods].sum()),
              "fees": float((base.periods["servicing_fees"] + base.periods["trustee_fees"]).sum()),
              "note_interest": float(base.interest[[c.name for c in deal.classes]].sum().sum()),
              "losses": float(flows["net_loss"].iloc[:periods].sum()), "oc": oc_issue, "reserve": deal.reserve_required}
    ladder["excess"] = ladder["interest"] - ladder["fees"] - ladder["note_interest"]
    path = 100 * flows["net_loss"].cumsum() / cut
    late = 100 * flows["late_balance"] / flows["pool_end"]
    reference = {m: (float(path.iloc[m - 1]), float(late.iloc[m - 1])) for m in (3, 6, 12, 24, 36)}

    # the lender's record
    static = static.assign(late_31=static["late_31_60"] + static["late_61_90"] + static["late_91_plus"])
    by_month = lambda column: static.pivot(index="deal", columns="month", values=column)
    net, gross, late31 = by_month("cum_net_loss"), by_month("cum_gross_loss"), by_month("late_31")
    last = static.sort_values("month").groupby("deal").tail(1).set_index("deal")
    info = static.groupby("deal")[["fico", "restricted_selection"]].first()
    alike = [d for d in info.index[info["restricted_selection"]]]                        # pools selected as this one was
    mature = last[last["month"] >= 36]
    basis = record["from_deals"]
    younger = [d for d in info.index if d > basis[-1] and d in gross.index and gross.loc[d].notna().sum() >= 4]
    newer = []
    for d in younger:                                                                    # too young to calibrate on: compared at the same age
        at_month = int(gross.loc[d].last_valid_index())
        newer.append({"deal": d, "month": at_month, "ratio": float(gross.loc[d, at_month] / gross.loc[basis[-1], at_month])})
    seasoned = test[test["months"] >= 12]
    shelf = {"record": record, "levels": levels, "net": net, "info": info, "last": last, "alike": alike,
             "lowest": (mature["cum_net_loss"].idxmin(), float(mature["cum_net_loss"].min())), "highest": (mature["cum_net_loss"].idxmax(), float(mature["cum_net_loss"].max())),
             "newer": newer, "tested": int(len(seasoned)), "ratio_low": float(seasoned["net_loss_ratio"].min()), "ratio_high": float(seasoned["net_loss_ratio"].max()),
             "ratio_median": float(seasoned["net_loss_ratio"].median()), "miss": float(record["new_deal_loss_miss"]),
             "benchmarks": {m: {"net": (float(net.loc[alike, m].min()), float(net.loc[alike, m].max())), "late": (float(late31.loc[alike, m].min()), float(late31.loc[alike, m].max())),
                                "deals": int(net.loc[alike, m].notna().sum())} for m in (3, 6, 12)},
             "deals_placed": int(len(levels))}

    compare = None
    if notes.get("compare_with"):
        other = ROOT / "outputs" / "autoabs_review" / f"{notes['compare_with']['key']}_recommendations.csv"
        if other.exists():
            compare = pd.read_csv(other).set_index("class")
    coupons = sum(c.balance * c.coupon for c in deal.classes) / cut
    by_year = past.assign(high=past["overshoot"] > np.log(1.2)).groupby("year")["high"].mean()
    rec = dict(scenario_summary["record"], bad_years=[int(y) for y in by_year.index[by_year >= 0.5]],
               typical=100 * (np.exp(scenario_summary["record"]["typical_error_log"]) - 1),
               own_lender=past[past["group"] == notes.get("record_group", "")]["overshoot"].to_list())
    from autoabs import learning
    reached = learning.load_panel().groupby(["group", "key"])["cum_net_loss"].max().reset_index()
    own_pools = reached[reached["group"] == notes.get("record_group", "")]
    history = {"own": float(own_pools["cum_net_loss"].max()), "own_pools": int(len(own_pools)), "all": float(reached["cum_net_loss"].max()), "all_pools": int(len(reached))}
    return {"history": history, "hurdles": hurdles, "deal": deal, "notes": notes, "classes": classes, "settle": settle, "curve_date": curve_date, "priced_on": priced_on,
            "loss": loss, "base_case_loss": scenario_summary["base_case_loss_pct"], "largest": largest, "scenarios": int(scenario_summary["scenarios"]),
            "record": rec, "ladder": ladder, "reference": reference, "residual": residual, "cut": cut, "oc_issue": oc_issue,
            "shelf": shelf, "compare": compare, "mix": position.mix, "servicing": position.servicing, "level_sd": position.level_sd,
            "treasury_3y_issue": 100 * issue_curve[3.0], "treasury_3y_now": 100 * curve[3.0],
            "contract_rate": 100 * float((position.pool.rate * (position.pool.current + position.pool.early + position.pool.serious)).sum() / position.pool.balance),
            "cost_of_notes": 100 * coupons, "check": check, "tape_share": 100 * float(pd.read_parquet(tape, columns=["reportingPeriodActualEndBalanceAmount"]).sum().iloc[0]) / cut,
            "scenario_losses": scenarios["lifetime_net_loss"], "called": base.called}


# ---------------------------------------------------------------------------------------------------------------
# text for each class
# ---------------------------------------------------------------------------------------------------------------
def percent(x: float) -> str:
    return "none" if x == 0 else f"{x:.1f}%"


def after_losses(k) -> str:
    """The spread a class earns once projected losses are counted, in basis points."""
    return f"{k.spread_after:.0f}" if k.spread_after > 0 else "negative"


def earns(k) -> str:
    return (f"Class {k.name} earns {k.spread_after:.0f} basis points, not {k.spread:.0f}" if k.spread_after > 0
            else f"Class {k.name} earns less than Treasuries")


def credit_text(k: Note, d: dict) -> str:
    loss, n, deal, rec = d["loss"], d["scenarios"], d["deal"], d["record"]
    if k.behind:
        support = (f"The class is paid only from cash left after the overcollateralisation target is met, and has a reserve of its own of "
                   f"{100 * deal.residual_note_reserve_pct:.2f}% of the pool. Nothing stands below it.")
    else:
        support = (f"Subordination and overcollateralisation below the class amount to {k.support:.1f}% of the pool at closing, and "
                   f"overcollateralisation is built up from there with excess interest.")
    tests = f"The class loses principal {in_scenarios(k.chance, n)}"
    tests += (f". Its average loss of principal is {k.average_loss:.1f}%; when it is hit, it loses {k.loss_if_any:.0f}% on average." if k.chance >= CUTS[0] else ".")
    if k.breakeven is None:
        room = f"It was still repaid in full at a pool loss of {d['largest']:.1f}%, the largest the test can produce and {k.multiple:.1f} times the expected {loss['mean']:.1f}%."
    else:
        room = (f"It first loses principal at a pool loss of {k.breakeven:.1f}%, {k.multiple:.1f} times the expected {loss['mean']:.1f}%. That would "
                f"take loans going bad {k.rate:.1f} times as often as projected. {beyond_text(k, rec)}")
        if k.chance >= CUTS[0] and k.severity >= 5:
            room += f" Each further point of pool loss would take about {k.severity:.0f}% of its principal."
    return f"{support} {tests} {room}"


def valuation_text(k: Note, d: dict) -> str:
    text = (f"The class priced on {day(d['priced_on'])} at {k.spread:.0f} basis points over Treasuries and a price of {k.issue_price:.2f}. On today's "
            f"Treasury curve that spread gives a yield of {k.yield_:.2f}% and an indicative price of {k.price:.2f}, at an average life of {k.life:.1f} years.")
    if k.spread - k.spread_after >= 5:
        text += (f" Expected losses of principal reduce what it earns: on the average of the scenarios' payments "
                 + (f"the spread is {k.spread_after:.0f} basis points, not {k.spread:.0f}." if k.spread_after > 0 else "it earns less than Treasuries."))
    else:
        text += " Expected losses do not reduce that spread materially."
    return text + f" A rise of 0.50 point in yields would lower the price by about {k.price - k.price_up:.2f}."


def recommendation_text(k: Note, d: dict) -> str:
    buys = [c for c in d["classes"] if c.recommendation == "Buy"]
    position = buys.index(k) if k in buys else -1
    senior = buys[position - 1] if position > 0 else None
    placed = "" if k.public else " " + d["notes"]["not_offered_note"]
    if k.recommendation == "Buy" and k.role == "Cash alternative":
        return (f"Buy, as a cash alternative. Principal is expected back between {month(k.window[0])} and {month(k.window[1])}. The return is a "
                f"short Treasury rate plus {k.spread:.0f} basis points, and the class loses principal {in_scenarios(k.chance)}. {use_text(k, d)}")
    step = (f"It yields {pickup(k, senior):.0f} basis points more than Class {senior.name} for an average life "
            f"{shown(k.life, 1) - shown(senior.life, 1):.1f} years longer") if senior else "It is the most senior class recommended"
    margin = f"{'more than ' if k.multiple_is_floor else ''}{k.multiple:.1f} times expected loss"
    if k.recommendation == "Buy" and k.role != "Higher yield":
        top = k is max((c for c in buys if c.role != "Higher yield"), key=lambda c: c.yield_)
        strong = " That margin is under 2.0 times, which is why its credit view is Strong and not Very strong." if k.view == "Strong" else ""
        return (f"Buy. {'This is the highest-yielding class that loses principal in fewer than 1 in 100 scenarios. ' if top else ''}{step}. It loses principal "
                f"{in_scenarios(k.chance)}, with a margin of {margin}.{strong} {use_text(k, d)}{placed}")
    if k.recommendation == "Buy":
        return (f"Buy, as a higher-yield holding. {step}. It loses principal {in_scenarios(k.chance)}, and loses {k.loss_if_any:.0f}% of its principal on "
                f"average when it does, so a position should be sized for that. After expected losses it earns about {k.spread_after:.0f} basis points "
                f"over Treasuries against {k.spread:.0f} offered. {use_text(k, d)} The first year's reports will show whether the pool is on the reference path in Section 5.{placed}")
    after = (f"After expected losses the class earns about {k.spread_after:.0f} basis points over Treasuries, against {k.spread:.0f} offered"
             if k.spread_after > 0 else f"After expected losses the class earns less than Treasuries, against {k.spread:.0f} basis points offered")
    if k.recommendation == "Neutral":
        return (f"Neutral. The class is safe enough to hold, but it is not a better use of capital than the alternatives. {use_text(k, d)} "
                f"It loses principal {in_scenarios(k.chance)}.{placed}")
    if k.recommendation == "Not recommended":
        why = f"It loses principal {in_scenarios(k.chance)}, and loses {k.loss_if_any:.0f}% of its principal on average when it does."
        return (f"Not recommended at present. {why} {after}. {use_text(k, d)}{placed} The view would change if the first year's reports track the reference "
                f"path in Section 5: by twelve months most of what is unknown about a pool of its own is known.")
    return (f"Avoid. The class loses principal {in_scenarios(k.chance)}, and when it is reached the loss is large: {k.loss_if_any:.0f}% of principal on "
            f"average. {after}. {use_text(k, d)}{placed}")


def monitor_text(k: Note, d: dict) -> str:
    if k.role == "Cash alternative":
        return "Monthly principal payments against the expected window."
    if k.view in ("Very strong", "Strong"):
        return "The first servicer reports, from January 2027: late loans and net loss against the benchmarks in Section 5."
    return ("The first servicer reports, from January 2027, against the benchmarks in Section 5. This class is among the first affected if the "
            "pool follows the sponsor's weaker vintages.")


# ---------------------------------------------------------------------------------------------------------------
# the report
# ---------------------------------------------------------------------------------------------------------------
def build(d: dict) -> str:
    deal, notes, classes, loss, shelf = d["deal"], d["notes"], d["classes"], d["loss"], d["shelf"]
    record = shelf["record"]
    buys = [k for k in classes if k.recommendation == "Buy"]
    held_back = [k for k in classes if k.recommendation == "Not recommended"]
    neutral = [k for k in classes if k.recommendation == "Neutral"]
    avoided = [k for k in classes if k.recommendation == "Avoid"]
    losing = [k for k in classes if k.chance >= CUTS[0]]
    rec = d["record"]
    residual = d["residual"].set_index("discount_rate_%")
    rate = float(notes["sponsor_residual_discount_pct"])
    residual_row = residual.loc[rate]
    cut = d["cut"]
    basis = record["from_deals"]
    parts: list[str] = []
    add = parts.append

    # ---- page 1 -------------------------------------------------------------------------------------------
    add(f'<div class="kicker">Investment review &nbsp;·&nbsp; {esc(notes["asset_type"])}</div>')
    add(f"<h1>{esc(deal.name)}</h1>")
    add('<div class="subtitle">Credit view, valuation and recommendation for each class of notes</div>')
    add('<div class="meta">'
        f'<div><span>Prepared</span>{day(pd.Timestamp.now(tz="UTC"))}</div>'
        f'<div><span>Priced</span>{day(d["priced_on"])}</div>'
        f'<div><span>Closed</span>{day(deal.closing_date)}</div>'
        f'<div><span>Indicative prices for settlement</span>{day(d["settle"])}</div>'
        f'<div><span>Treasury yields of</span>{day(d["curve_date"])}</div></div>')
    safest = [k for k in buys if k.role != "Higher yield"]
    higher = [k for k in buys if k.role == "Higher yield"]
    summary = []
    if safest:
        named = join([f"{'Classes ' if n == 0 and len(safest) > 1 else 'Class ' if n == 0 else ''}{k.name}" for n, k in enumerate(safest)])
        summary.append(f"{named} {'are' if len(safest) > 1 else 'is'} recommended for purchase at the spreads at which the transaction priced. Each loses "
                       f"principal in fewer than {CUTS[0]:.0f} in 100 scenarios and passes three tests of use of capital: it is paid for a bad case, it pays "
                       f"more than the same risk earns elsewhere, and it earns more than it costs to finance. They yield {min(k.yield_ for k in safest):.2f}% to "
                       f"{max(k.yield_ for k in safest):.2f}%.")
    for k in neutral:
        summary.append(f"Class {k.name} is safe enough to hold but is rated Neutral: the same money earns as much elsewhere.")
    for k in higher:
        summary.append(f"Class {k.name} is recommended as a higher-yield holding: it loses principal in {chance_text(k.chance)} of scenarios and earns about "
                       f"{k.spread_after:.0f} basis points over Treasuries after expected losses.")
    for k in held_back:
        summary.append(f"Class {k.name} is not recommended at present: it loses principal in {chance_text(k.chance)} of scenarios.")
    if avoided:
        summary.append(f"{'Classes' if len(avoided) > 1 else 'Class'} {join([k.name for k in avoided])} should be avoided under the same rules: "
                       f"{'they lose' if len(avoided) > 1 else 'it loses'} principal in {join([f'{k.chance:.0f}%' for k in avoided])} of scenarios.")
    summary.append(f"The scenarios spread this pool's losses around the projection as the losses of {rec['deals']} earlier subprime transactions were "
                   f"spread around theirs at issue. The residual interest is reviewed for information only.")
    add(f'<p class="lead">{" ".join(summary)}</p>')

    rows, row_classes = [], []
    for k in classes:
        rows.append([f"<b>{k.name}</b>", esc(k.ratings), f"{k.balance / 1e6:,.1f}", f"{k.life:.1f}", f"{k.yield_:.2f}%", f"{k.spread:.0f}",
                     after_losses(k), chance_text(k.chance), esc(k.view), esc(k.role), chip(k.recommendation)])
        row_classes.append("")
    rows.append(["<b>Residual</b>", "Not rated", f"{residual_row['value_$m']:,.1f}*", "n/a", f"{rate:.0f}%*", "n/a", "n/a", "n/a", "First loss", "Not offered", chip("Review only")])
    row_classes.append("muted")
    add("<h3>Recommendations</h3>")
    add(table(["Class", f"Ratings at issue<br>({esc(notes['rating_agencies'])})", "Size<br>($m)", "Average life<br>(years)", "Yield",
               "Spread<br>(bp)", "Spread after<br>losses (bp)", "Scenarios<br>with a loss", "Credit view", "Role", "Recommendation"], rows, "llrrrrrrlll", row_classes, tight=True))
    add(f"<p class='note'>Yields are at the spread over Treasuries at which each class priced, on today's Treasury curve; indicative prices are in Section 3. "
        f"Spread after losses is the spread earned on the average of the scenarios' payments, so it counts the losses of principal in the scenarios where "
        f"they occur. *Residual: present value of projected payments at {rate:.0f}%. Credit views and recommendations are assigned by the rules in Appendix B.</p>")

    add("<h3>Key conclusions</h3><ul>")
    add(f"<li><span class='label'>Credit.</span> Expected lifetime net loss is {loss['mean']:.1f}% of the pool, with nine scenarios in ten between "
        f"{loss['p05']:.1f}% and {loss['p95']:.1f}%. The range is wide because the transaction has no history of its own. It comes from the record: "
        f"at issue, the net loss of {rec['deals']} earlier subprime transactions ended a typical {rec['typical']:.0f}% from what could be projected, and "
        f"{rec['share_above_pct']['40']:.0f}% of them overshot by more than 40%.</li>")
    if losing:
        first_hit = min((k for k in classes if k.breakeven is not None and not k.behind), key=lambda k: k.breakeven)
        add(f"<li><span class='label'>Protection.</span> {span([k.name for k in classes if k.chance < CUTS[0]])} lose principal in fewer than {CUTS[0]:.0f} in 100 "
            f"scenarios. {'Classes' if len(losing) > 1 else 'Class'} {join([k.name for k in losing])} "
            f"{'lose' if len(losing) > 1 else 'loses'} principal in {join([chance_text(k.chance) for k in losing])}"
            + f". Class {first_hit.name}, the most junior class with protection below it, is reached at a pool loss of {first_hit.breakeven:.1f}%, "
            f"which would take loans going bad {first_hit.rate:.1f} times as often as projected.</li>")
    reduced = [k for k in classes if k.spread - k.spread_after >= 5]
    if reduced:
        add(f"<li><span class='label'>Valuation.</span> The transaction priced at {classes[0].spread:.0f} to {max(k.spread for k in classes):.0f} basis points over "
            f"Treasuries. Once projected losses of principal are counted, " + join([earns(k) for k in reduced])
            + ". The senior classes earn what they offer.</li>")
    passing = [k for k in classes if k.good_use and k.view in ("Very strong", "Strong")]
    if passing:
        best = max(passing, key=lambda k: k.use.margin)
        worst_fail = next((k for k in classes if k.view == "Adequate"), None)
        add(f"<li><span class='label'>Use of capital.</span> {len(passing)} of {len(classes)} classes pay more than corporate bonds or prime auto notes with the "
            f"same expected loss, by {min(k.use.margin for k in passing):.0f} to {max(k.use.margin for k in passing):.0f} basis points. The widest "
            f"margin is on Class {best.name}."
            + (f" Class {worst_fail.name} carries the expected loss of a {worst_fail.use.equivalent} corporate bond and pays {-worst_fail.use.margin:.0f} basis points less than one."
               if worst_fail is not None and worst_fail.use.margin < 0 else "") + "</li>")
    add(f"<li><span class='label'>The sponsor's record.</span> Net losses on the sponsor's pools that are three years old or more run from "
        f"{shelf['lowest'][1]:.0f}% ({shelf['lowest'][0]}) to {shelf['highest'][1]:.0f}% ({shelf['highest'][0]}) of the original balance. "
        + (f"The {'two' if len(shelf['newer']) == 2 else len(shelf['newer'])} pools issued since the one the projection rests on are too young to calibrate on; "
           f"their charge-offs so far are " + join([f"{100 * (x['ratio'] - 1):+.0f}% ({x['deal']}, at {x['month']} months)" for x in shelf["newer"]])
           + " against it at the same age." if shelf["newer"] else "") + "</li>")
    if d["compare"] is not None and "D" in d["compare"].index:
        mine, theirs = next(k for k in classes if k.name == "D"), d["compare"].loc["D"]
        add(f"<li><span class='label'>Against a seasoned alternative.</span> This Class D pays {mine.spread:.0f} basis points; the Class D of "
            f"{esc(notes['compare_with']['name'])} is valued at about {theirs['spread_bp']:.0f}. The extra {mine.spread - theirs['spread_bp']:.0f} is pay for "
            f"risk the analysis can measure: this class loses principal in {chance_text(mine.chance)} of scenarios and that one in "
            f"{chance_text(float(theirs['loss_frequency_%']))}, with margins of {mine.multiple:.1f} and {theirs['multiple_of_expected']:.1f} times expected loss. "
            f"Most of the difference is age: ten months of reports have removed much of what is unknown about that pool.</li>")
    add("</ul>")
    add('<p class="notice">This review is an analytical exercise based on public filings and a quantitative model. It is not investment advice, '
        'an offer or a solicitation, and it does not take account of any investor\'s objectives, constraints or funding. See Appendix C for the '
        'basis of preparation and its limitations.</p>')

    # ---- 1. transaction and the sponsor's record ----------------------------------------------------------
    add('<h2 class="pagebreak"><span class="num">1</span>Transaction and the sponsor\'s record</h2>')
    add(f"<p class='lead'>The transaction closed on {day(deal.closing_date)} and has not yet made a payment. How it will perform is judged from "
        f"the sponsor's {shelf['deals_placed']} earlier pools with enough history, and from how this pool's loans compare with theirs.</p>")
    extra = deal.residual_note
    left = table(["Transaction", ""], [
        ["Issuer", esc(deal.name)],
        ["Sponsor", esc(notes["sponsor"])],
        ["Collateral at cut-off", esc(notes["collateral"])],
        ["Selection", esc(notes.get("selection_note", ""))],
        ["Cut-off, closing, first payment", f"{day(deal.cutoff_date)}; {day(deal.closing_date)}; {day(deal.first_payment_date)}"],
        ["Pool", money(cut)],
        ["Notes", f"{money(deal.note_balance)} in Classes A to E" + (f", and {money(extra.balance)} of Class {extra.name}" if extra else "")],
        ["Payments", "Monthly. Principal is paid to Classes A to E in order of seniority."],
        ["Overcollateralisation", f"{100 * d['oc_issue'] / cut:.2f}% of the pool at closing; target the greater of {100 * deal.target_oc_pct_of_current_pool:.2f}% of the "
                                  f"current pool and {100 * deal.target_oc_pct_of_cutoff_pool:.2f}% of the original pool"],
        ["Reserve account", f"{100 * deal.reserve_pct_of_cutoff_pool:.2f}% of the original pool, not declining"],
    ] + ([[f"Class {extra.name}", f"Paid from cash left after the overcollateralisation target is met; its own reserve of {100 * deal.residual_note_reserve_pct:.2f}% of the pool"]] if extra else [])
      + [["Clean-up call", f"When the pool falls to {100 * deal.cleanup_call_pct:.0f}% of its original balance"]], "ll")
    net, info, last = shelf["net"], shelf["info"], shelf["last"]
    show = [x for x in net.index if x.endswith("-1")] + [x for x in shelf["alike"] if x not in basis]
    show = sorted(set(show + basis))[-12:]
    cell = lambda x: "" if pd.isna(x) else f"{x:.1f}"
    rows = [[f"<b>{x}</b>" + ("†" if x in shelf["alike"] else "") + ("‡" if x in basis else ""), f"{info.loc[x, 'fico']:.0f}",
             cell(net.loc[x].get(6)), cell(net.loc[x].get(12)), cell(net.loc[x].get(24)), f"{last.loc[x, 'cum_net_loss']:.1f} ({int(last.loc[x, 'month'])})"] for x in show]
    right = table(["Sponsor's pools", "Credit<br>score", "6<br>months", "12<br>months", "24<br>months", "Latest<br>(months)"], rows, "lrrrrr")
    add(f'<div class="cols"><div>{left}</div><div><h3 style="margin-top:0">Cumulative net loss on earlier pools, % of the original balance</h3>{right}'
        f"<p class='note'>From the static pool tables in the prospectus, to September 2026. Credit score is the weighted average FICO at issue. "
        f"† Selected in the same way as this pool. ‡ The transaction this review's levels are taken from.</p></div></div>")
    add(f"<p>The loans carry a contract rate of {d['contract_rate']:.1f}%. Interest on Classes A to E costs {d['cost_of_notes']:.1f}% of the pool a year and "
        f"servicing {100 * deal.servicing_fee:.1f}%, leaving about {d['contract_rate'] - d['cost_of_notes'] - 100 * deal.servicing_fee:.0f}% a year before losses and "
        f"before interest lost on late loans. This excess interest is the first protection the notes have, and it also has to build "
        f"overcollateralisation from {100 * d['oc_issue'] / cut:.1f}% to its target.</p>")
    add("<h3>Capital structure</h3>")
    rows = [[f"<b>{k.name}</b>", esc(k.ratings), f"{k.balance / 1e6:,.1f}", f"{k.coupon:.2f}%", "none" if k.behind else f"{k.support:.1f}%",
             f"{k.spread:.0f}", f"{month(k.window[0])} to {month(k.window[1])}", esc(k.legal_final), "Public" if k.public else "Rule 144A"] for k in classes]
    add(table(["Class", "Ratings at issue", "Size<br>($m)", "Coupon", "Credit support<br>at closing", "Spread at<br>pricing (bp)", "Expected repayment<br>of principal",
               "Legal final", "Offering"], rows, "llrrrrlll", tight=True))
    add(f"<p class='note'>Credit support is the subordinated notes and overcollateralisation below a class at closing, as a share of the pool; the reserve "
        f"account adds {100 * deal.reserve_pct_of_cutoff_pool:.1f}%. Classes with the same letter share losses equally. Expected repayment is from the reference "
        f"case, in which today's conditions continue.</p>")

    # ---- 2. credit ------------------------------------------------------------------------------------------
    add('<h2 class="pagebreak"><span class="num">2</span>Credit analysis</h2>')
    clean = [k.name for k in classes if k.chance < CUTS[0]]
    lead = f"Expected lifetime net loss is {loss['mean']:.1f}% of the pool. {span(clean)} lose principal in fewer than {CUTS[0]:.0f} in 100 scenarios."
    if losing:
        lead += (f" {'Classes' if len(losing) > 1 else 'Class'} {join([k.name for k in losing])} {'lose' if len(losing) > 1 else 'loses'} principal in "
                 f"{join([chance_text(k.chance) for k in losing])}.")
    add(f"<p class='lead'>{lead}</p>")
    add(f'<figure><div class="exhibit">Exhibit 1 &nbsp;·&nbsp; Projected lifetime losses and the loss each class can absorb</div>'
        f'<img src="{image(ROOT / "outputs" / "autoabs_scenarios" / (d["key"] + "_loss_distribution.png"), crop_top=120)}"></figure>')
    add("<h3>Lifetime net loss, % of the original pool</h3>")
    add(table(["Today's conditions<br>continue", "Mean", "5th<br>percentile", "Median", "95th<br>percentile", "99th<br>percentile", "Highest<br>scenario",
               "Sponsor's earlier pools,<br>three years old or more"],
              [[f"{d['base_case_loss']:.1f}", f"{loss['mean']:.1f}", f"{loss['p05']:.1f}", f"{loss['median']:.1f}", f"{loss['p95']:.1f}", f"{loss['p99']:.1f}",
                f"{loss['max']:.1f}", f"{shelf['lowest'][1]:.1f} to {shelf['highest'][1]:.1f}"]], "rrrrrrrr"))
    add(f"<p><span class='label'>How the pool's levels are set.</span> A new pool has no history, so three things are taken from the sponsor's record. "
        f"The monthly rates at which its loans fall late, catch up, are charged off and recover are measured on the sponsor's own loan-level filings. "
        f"This pool's loans are compared with the sponsor's earlier pools on their terms and credit scores, which puts them at {d['mix']:.2f} times the "
        f"average chance of falling late. And the level beyond that comparison is taken from the sponsor's latest transaction with enough history, "
        f"{join(basis)}. Together these put the pool at {d['servicing'].entry:.2f} times the sponsor's normal rate of falling late.</p>")
    add(f"<p><span class='label'>The method tested on this sponsor.</span> The same method was applied to each of the sponsor's earlier transactions, using "
        f"only what was known when it was issued. Across {shelf['tested']} transactions with a year or more of history, projected net loss was "
        f"{shelf['ratio_low']:.2f} to {shelf['ratio_high']:.2f} times the actual figure, with a typical miss of {100 * shelf['miss']:.0f}% (Exhibit 2). "
        f"Those transactions were issued from 2022 to 2025, a period in which conditions did not change much.</p>")
    own = rec["own_lender"]
    add(f"<p><span class='label'>How uncertain that is.</span> A longer and wider record sets the range. For {rec['deals']} subprime transactions of "
        f"{rec['lenders']} lenders issued from {rec['first_year']} to {rec['last_year']}, net loss at three years was compared with what could be projected "
        f"at issue from the lender's latest earlier transaction (Exhibit 3). {rec['share_lower_pct']:.0f}% lost less than projected. "
        f"{rec['share_above_pct']['20']:.0f}% overshot by more than 20%, {rec['share_above_pct']['40']:.0f}% by more than 40% and the largest by "
        f"{100 * (rec['largest_multiple'] - 1):.0f}%. Overshoots came together: most were on transactions issued in {years(rec['bad_years'])}. "
        + (f"This sponsor's own {len(own)} transactions in the record overshot by more than 40% in {100 * float(np.mean(np.array(own) > np.log(1.4))):.0f}% of cases. " if len(own) >= 10 else "")
        + f"</p><p><span class='label'>How a past miss is carried over.</span> Each scenario takes one transaction from the record and how many times as often its "
        f"loans went bad as had been projected, up to {rec['largest_rate']:.1f} times in the worst case, and has this pool's loans fall late that many times as "
        f"often, on top of paths for unemployment, used-vehicle prices and borrower condition. A miss is not carried over as a multiple of losses, because a "
        f"loan can default only once: most of the record's pools were expected to lose 5% to 15%, and this one is expected to lose {d['base_case_loss']:.0f}%. "
        f"The highest net loss on any of the 444 pools examined is 34%; the highest in these scenarios is {loss['max']:.0f}%.</p>")
    add(f'<figure><div class="exhibit">Exhibit 2 &nbsp;·&nbsp; The method tested: each earlier pool projected only from the one before it</div>'
        f'<img src="{image(ROOT / "outputs" / "autoabs_shelf" / (record["lender"] + "_new_deal_test.png"), crop_top=64)}"></figure>')
    add(f'<figure><div class="exhibit">Exhibit 3 &nbsp;·&nbsp; The record the range is taken from, and where each class would first lose</div>'
        f'<img src="{image(ROOT / "outputs" / "autoabs_scenarios" / (d["key"] + "_record.png"), crop_top=64)}"></figure>')
    add("<h3>Protection by class</h3>")
    rows = []
    for k in classes:
        limit = f"{k.breakeven:.1f}%" if k.breakeven is not None else f"above {d['largest']:.0f}%"
        over = f"{k.rate:.1f} times" if k.rate is not None else "over 12 times"
        rows.append([f"<b>{k.name}</b>", "none" if k.behind else f"{k.support:.1f}%", limit, over, f"{k.record_beyond} of {rec['deals']}", chance_text(k.chance),
                     "none" if k.average_loss == 0 else f"{k.average_loss:.1f}%", "n/a" if k.chance == 0 else f"{k.loss_if_any:.0f}%", esc(k.view)])
    add(table(["Class", "Credit support<br>at closing", "First loses principal<br>at a pool loss of", "Loans would have to go bad<br>this often against projection",
               "Earlier deals that<br>missed by as much", "Scenarios<br>with a loss", "Average loss<br>of principal", "Loss when<br>there is one", "Credit view"],
              rows, "lrrrrrrrl", tight=True))
    add("<p class='note'>Earlier deals that missed by as much counts the record directly. Scenarios with a loss also allows for the economic paths, which is "
        "why the two differ slightly. Average loss of principal is across all scenarios.</p>")
    limits = [f"Class {k.name} {'first loses ' if n == 0 else ''}at {k.breakeven:.1f}%" for n, k in enumerate(k for k in classes if k.breakeven is not None)]
    hist = d["history"]
    add(f"<p><span class='label'>Against what pools have lost.</span> The highest net loss reached by any of the sponsor's {hist['own_pools']} earlier pools "
        f"examined is {hist['own']:.1f}% of the original balance, and by any of the {hist['all_pools']} pools of all lenders {hist['all']:.1f}%. {join(limits)}.</p>")
    ladder = d["ladder"]
    add('<div class="cols keep"><div>')
    add("<h3>What stands in front of the notes</h3>")
    rows = [["Excess interest to come, before losses", f"{ladder['excess'] / 1e6:,.0f}", f"{100 * ladder['excess'] / cut:.1f}%"],
            ["Net losses to come", f"{ladder['losses'] / 1e6:,.0f}", f"{100 * ladder['losses'] / cut:.1f}%"],
            ["Overcollateralisation at closing", f"{ladder['oc'] / 1e6:,.0f}", f"{100 * ladder['oc'] / cut:.1f}%"],
            ["Reserve account", f"{ladder['reserve'] / 1e6:,.0f}", f"{100 * ladder['reserve'] / cut:.1f}%"]]
    rows += [[f"Class {k.name}", f"{k.balance / 1e6:,.0f}", f"{100 * k.balance / cut:.1f}%"] for k in reversed(classes) if not k.multiple_is_floor and not k.behind]
    add(table(["Reference case, from closing", "$m", "% of original pool"], rows, "lrr"))
    add("</div><div>")
    add("<h3>Points of caution</h3><ul>")
    if shelf["newer"]:
        add(f"<li>The projection rests on {join(basis)}. " + join([f"{x['deal']} has charged off {100 * (x['ratio'] - 1):+.0f}% against it at {x['month']} months" for x in shelf["newer"]])
            + ". These pools are too young to calibrate on, and early readings have narrowed on earlier pools, but they point up, not down.</li>")
    add(f"<li>Excess interest to come is smaller than the losses to come. Unlike a pool that covers its losses from interest alone, this one relies on "
        f"overcollateralisation and the junior classes in the expected case.</li>" if ladder["excess"] < ladder["losses"] else
        "<li>Higher defaults also reduce interest collected, so protection erodes faster than the balance of losses alone suggests.</li>")
    add(f"<li>How this sponsor's loans respond to a change in borrower condition could not be measured apart from its changes in lending. "
        f"The response measured on another subprime lender is applied to changes from today's level.</li>")
    add(f"<li>The loan-level file filed before closing covers {d['tape_share']:.0f}% of the final pool. The rest is taken to be alike.</li></ul>")
    add("</div></div>")

    # ---- 3. valuation ---------------------------------------------------------------------------------------
    add('<h2><span class="num">3</span>Valuation</h2>')
    lead = f"The transaction priced on {day(d['priced_on'])}. "
    lead += (f"At those spreads {span([k.name for k in classes if k not in reduced])} earn what they offer. {'Classes' if len(reduced) > 1 else 'Class'} "
             f"{join([k.name for k in reduced])} {'earn' if len(reduced) > 1 else 'earns'} less than the spread offered once expected losses are counted.") if reduced else \
            "At those spreads every class earns what it offers: expected losses of principal are negligible."
    add(f"<p class='lead'>{lead}</p>")
    matched = [n for n in d["check"].index if abs(d["check"].loc[n, "price_at_that_yield"] - d["check"].loc[n, "term_sheet_price"]) < 0.00015]
    add(f"<p>Auto ABS are quoted as a yield: the Treasury curve read at the class's average life, plus a spread. The price is the class's projected "
        f"payments discounted at that yield. For a new issue the market reference is its own pricing. Indicative prices apply each class's term-sheet "
        f"spread to today's Treasury curve and to the payments projected in the reference case. The convention reproduces the term-sheet prices of "
        f"{span(matched)} to within 0.0001 from their term-sheet yields. The three-year Treasury yield has moved from {d['treasury_3y_issue']:.2f}% at pricing to "
        f"{d['treasury_3y_now']:.2f}%.</p>")
    rows = []
    for k in classes:
        rows.append([f"<b>{k.name}</b>", f"{k.term_sheet_life:.2f}", f"{k.life:.1f}", f"{k.treasury:.2f}%", f"{k.spread:.0f}", f"<b>{k.price:.2f}</b>", f"<b>{k.yield_:.2f}%</b>",
                     f"{k.price_up - k.price:+.2f}", f"{k.value_mean:.2f}", f"{k.value_p05:.2f}", f"<b>{after_losses(k)}</b>"])
    add(table(["Class", "Average life:<br>term sheet", "Average life:<br>projected", "Treasury<br>yield", "Spread<br>(bp)", "Indicative<br>price", "Yield",
               "Price change if<br>yields rise 0.50", "Value averaged<br>over scenarios", "Value in the<br>worst 5%", "Spread after<br>losses (bp)"], rows, "lrrrrrrrrrr"))
    add("<p class='note'>The term sheet's average lives assume a prepayment speed of 1.5% ABS and no losses, to the clean-up call; projected lives are from the "
        "reference case, in which loans default and the pool pays down more slowly. Value averaged over scenarios discounts each scenario's payments at "
        "the class's yield. Spread after losses is the spread at which the average of the scenarios' payments is worth the indicative price.</p>")
    add("<h3>Is it a good use of capital?</h3>")
    add("<p>A class that is safe enough is recommended only if it also passes three tests. It must earn more over its life, after expected losses, than "
        "it would lose in a bad case. It must pay more than bonds with the same expected loss pay elsewhere. And it must earn more than it costs to finance.</p>")
    add(use_table(classes, d["hurdles"]))
    add(use_notes(d["hurdles"]))
    add(f'<figure><div class="exhibit">Exhibit 4 &nbsp;·&nbsp; Spreads at which subprime auto transactions have priced, by class</div>'
        f'<img src="{image(ROOT / "outputs" / "autoabs_pricing" / "new_issue_spreads.png", crop_top=60)}"></figure>')
    compare = d["compare"]
    if compare is not None:
        add(f"<h3>Against {esc(notes['compare_with']['name'])}, {esc(notes['compare_with']['note'])}</h3>")
        rows = []
        margin = lambda multiple, floor: f"above {multiple:.1f}×" if floor else f"{multiple:.1f}×"
        for name in ("B", "C", "D", "E"):
            mine = next((k for k in classes if k.name == name), None)
            if mine is None or name not in compare.index:
                continue
            o = compare.loc[name]
            rows.append([f"<b>{name}</b>", f"{mine.spread:.0f}", after_losses(mine), margin(mine.multiple, mine.multiple_is_floor), chance_text(mine.chance), esc(mine.view),
                         f"{o['spread_bp']:.0f}", margin(float(o["multiple_of_expected"]), pd.isna(o["pool_loss_it_can_take_%"])), chance_text(float(o["loss_frequency_%"])), esc(o["credit_view"])])
        other = esc(notes["compare_with"]["name"])
        add(table(["Class", "This deal:<br>spread (bp)", "Spread after<br>losses (bp)", "Margin over<br>expected loss", "Scenarios<br>with a loss", "Credit view",
                   f"{other}:<br>spread (bp)", "Margin over<br>expected loss", "Scenarios<br>with a loss", "Credit view"], rows, "lrrrrlrrrl", tight=True))
        add("<p class='note'>Both are reviewed with the same engine and rules. The seasoned transaction's range is taken from the record at ten months, "
            "when much more is known about a pool than at issue, which is why it is narrower; its spreads are those at which funds value the notes.</p>")
    add(f"<p><span class='label'>Liquidity.</span> {span([k.name for k in classes if k.public])} are publicly registered. "
        + (f"{esc(notes['not_offered_note'])} " if any(not k.public for k in classes) else "")
        + "A new issue trades most freely in its first weeks; indicative prices should be confirmed with dealers.</p>")

    # ---- 4. class reviews -----------------------------------------------------------------------------------
    add('<h2><span class="num">4</span>Review by class</h2>')
    for k in classes:
        facts = [
            ("Size", money(k.balance)), ("Coupon", f"{k.coupon:.2f}%"), ("Average life", f"{k.life:.1f} years"),
            ("Expected principal", f"{month(k.window[0])} to {month(k.window[1])}"), ("Legal final", esc(k.legal_final)),
            ("Offering", "Public" if k.public else "Rule 144A"),
            ("Indicative price", f"{k.price:.2f}"), ("Yield", f"{k.yield_:.2f}%"), ("Spread to Treasuries", f"{k.spread:.0f} bp"),
            ("Credit support at closing", "none" if k.behind else f"{k.support:.1f}%"),
            ("Loss it can absorb", f"{k.breakeven:.1f}%" if k.breakeven is not None else f"above {d['largest']:.0f}%"),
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
    facts = [(f"Value at {r:.0f}%", f"${row['value_$m']:,.0f}m") for r, row in residual.iterrows()]
    facts += [(f"5th to 95th pct, at {rate:.0f}%", f"${residual_row['p05_$m']:,.0f}m to ${residual_row['p95_$m']:,.0f}m"),
              (f"Lowest, at {rate:.0f}%", f"${residual_row['lowest_$m']:,.0f}m")]
    behind = f" and Class {deal.residual_note.name}" if deal.residual_note else ""
    add('<div class="review">'
        '<div class="review-head"><div class="title">Residual interest<small>The certificates &nbsp;·&nbsp; First loss</small></div>'
        f'<div class="tags"><span class="role">Not offered</span>{chip("Review only")}</div></div>'
        f'{facts_strip(facts)}<div class="review-text">'
        f"<p><span class='label'>Position.</span> The residual receives what is left each month after the notes{behind}, and the overcollateralisation and "
        f"reserve when the transaction ends. It absorbs losses before any note.</p>"
        f"<p><span class='label'>Valuation.</span> At a discount rate of {rate:.0f}%, projected payments are worth ${residual_row['value_$m']:,.0f} million, or "
        f"{residual_row['value_%_of_original_pool']:.1f}% of the original pool, with nine scenarios in ten between ${residual_row['p05_$m']:,.0f} million and "
        f"${residual_row['p95_$m']:,.0f} million.</p>"
        f"<p><span class='label'>Review.</span> The residual was not offered and has no market reference. Its value measures how much the pool can lose "
        f"before the notes are affected: it is {100 * ladder['oc'] / cut:.1f}% of the pool at closing and little more than that in present value, which is "
        f"the thin cushion the junior classes rely on.</p>"
        "</div></div>")

    # ---- 5. risks and monitoring ----------------------------------------------------------------------------
    add('<h2><span class="num">5</span>Risks and monitoring</h2>')
    junior = [k for k in classes if k.breakeven is not None and not k.behind]
    longest = max(buys, key=lambda k: k.life) if buys else classes[0]
    add(table(["Risk", "Why it matters", "Most exposed", "What to watch"], [
        ["<b>Losses above projection</b>", f"The expected loss is {loss['mean']:.0f}% and Class {junior[-1].name} is reached at {junior[-1].breakeven:.0f}%, which would take "
                                            f"loans going bad {junior[-1].rate:.1f} times as often as projected. {junior[-1].record_beyond} of {rec['deals']} earlier transactions missed by as much.",
         f"Classes {junior[-2].name} and {junior[-1].name}" + (f", and Class {deal.residual_note.name}" if deal.residual_note else ""), "The benchmarks below, from the first reports"],
        ["<b>No history of its own</b>", f"Every level is inferred from earlier pools. At issue that has missed by a typical {rec['typical']:.0f}% across lenders; by twelve months about half as much.",
         "All classes below the senior notes", "How quickly the first reports narrow the range"],
        ["<b>A bad stretch</b>", f"In the record, overshoots came together, on transactions issued in {years(rec['bad_years'])}. The chance of a loss is closer to the chance of being in such a stretch than to an independent draw.",
         "Junior classes; any holding of several new transactions", "The lenders' newest transactions against their own projections"],
        ["<b>The sponsor's lending</b>", f"Its pools' lifetime losses have run from {shelf['lowest'][1]:.0f}% to {shelf['highest'][1]:.0f}% within five years, as its "
                                         f"lending and its borrowers changed. This pool leaves out its strongest borrowers.",
         "Junior classes", "The newest pools selected in the same way"],
        ["<b>Interest rates</b>", f"Prices move with Treasury yields independently of credit. Class {longest.name} moves about {2 * (longest.price - longest.price_up):.1f} "
                                   f"points for one point in yields.", "Longer classes", "Treasury yields at two to three years"],
        ["<b>Timing of principal</b>", "Defaults slow the pool's repayment and lengthen the junior classes well beyond the term sheet's average lives.",
         "Junior classes", "Monthly prepayment and default rates"],
    ], "llll"))
    add('<div class="cols keep"><div>')
    add("<h3>Benchmarks for the first reports</h3>")
    bench, ref = shelf["benchmarks"], d["reference"]
    rows = []
    for m in (3, 6, 12):
        b = bench[m]
        rows.append([f"{m} months", f"{ref[m][0]:.1f}%", f"{b['net'][0]:.1f}% to {b['net'][1]:.1f}%", f"{ref[m][1]:.1f}%", f"{b['late'][0]:.1f}% to {b['late'][1]:.1f}%"])
    rows.append(["24 months", f"{ref[24][0]:.1f}%", "", f"{ref[24][1]:.1f}%", ""])
    rows.append(["Lifetime", f"{d['base_case_loss']:.1f}%", "", "", ""])
    add(table(["Months<br>seasoned", "Net loss:<br>reference case", "Net loss:<br>pools alike", "Late:<br>reference case", "Late:<br>pools alike"], rows, "lrrrr", tight=True))
    add("<p class='note'>Net loss is cumulative, as a share of the original pool. Late is the share of the pool then outstanding that is 30 or more days "
        "late. Pools alike are the sponsor's transactions since 2025 that leave out its strongest borrowers. The reference case sits above them because "
        "it is set from the sponsor's latest transaction, which is running worse.</p>")
    add("</div><div>")
    add("<h3>What would change the recommendations</h3><ul>")
    add("<li><span class='label'>The first six reports.</span> Losses and lateness at or below the reference case would narrow the range of outcomes and "
        "could lift the view of the classes not recommended. Readings above it would bring the next class up into question.</li>")
    add("<li><span class='label'>The sponsor's newest pools.</span> If the two issued since the one this projection rests on keep running above it, the "
        "expected loss here is too low.</li>")
    add("<li><span class='label'>Price.</span> The classes avoided are avoided at their pricing spreads. A materially wider spread could pay for the "
        "losses projected; the spread after losses in Section 3 shows how far each is from that.</li></ul>")
    add("</div></div>")

    # ---- appendices -----------------------------------------------------------------------------------------
    add('<h2><span class="num">A</span>Reading price, yield and spread</h2>')
    add("<p class='lead'>A note bought at 100 yields its coupon. What it earns after credit losses can be less.</p>")
    add("<p>The coupon is paid on face value, and a new issue is priced within a few hundredths of 100, so its yield is close to its coupon. The yield is "
        "the single rate that equates the price paid with all the payments promised. It is earned only if every payment is made.</p>")
    examples = ([buys[-1]] if buys else []) + [k for k in classes if k.recommendation != "Buy"][:2]
    rows = [
        ["Coupon, % of face value"] + [f"{k.coupon:.2f}%" for k in examples],
        ["Price at issue, per 100 of face"] + [f"{k.issue_price:.2f}" for k in examples],
        ["Indicative price today"] + [f"{k.price:.2f}" for k in examples],
        ["Yield at the indicative price, if every payment is made"] + [f"<b>{k.yield_:.2f}%</b>" for k in examples],
        ["&nbsp;&nbsp;of which Treasury yield at the average life"] + [f"{k.treasury:.2f}%" for k in examples],
        ["&nbsp;&nbsp;of which spread"] + [f"{k.spread / 100:.2f}%" for k in examples],
        ["Scenarios in which principal is lost"] + [chance_text(k.chance) for k in examples],
        ["Average loss of principal across scenarios"] + [percent(k.average_loss) if k.average_loss else "none" for k in examples],
        ["Spread earned on the scenarios' average payments"] + [f"<b>{k.spread_after / 100:.2f}%</b>" if k.spread_after > 0 else "<b>negative</b>" for k in examples],
    ]
    add(table([""] + [f"Class {k.name}" for k in examples], rows, "l" + "r" * len(examples)))
    add("<p><span class='label'>The three numbers are one statement.</span> Price, yield and spread each determine the others for a given set of payments. "
        "The spread is the part of the yield that pays for credit risk, uncertainty about timing and limited liquidity.</p>")
    add("<p><span class='label'>Spread after losses.</span> Where the scenarios include losses of principal, the promised payments overstate what a holder "
        "should expect. Averaging each month's payment across the scenarios and asking what spread makes that average worth the price gives the spread a "
        "holder earns in expectation. It is an average: in most scenarios the holder earns the full spread, and in the rest loses a large part of the principal.</p>")
    add(f"<p><span class='label'>Why indicative prices differ from issue prices.</span> The three-year Treasury yield was {d['treasury_3y_issue']:.2f}% when the notes "
        f"priced and is {d['treasury_3y_now']:.2f}% now. At an unchanged spread the price moves the other way. The projected average lives of the junior "
        f"classes are also longer than the term sheet's, which moves the Treasury yield they are measured against.</p>")

    add('<div class="keep"><h2><span class="num">B</span>How views and recommendations are assigned</h2>')
    add(f"<p>Views and recommendations follow fixed rules applied to the scenarios, so that every class of every transaction is treated alike. They are "
        f"the rules used for the seasoned transaction reviewed earlier. The scenarios spread the pool's losses around its projection as the losses of "
        f"{rec['deals']} earlier transactions were spread at issue, so the share of scenarios with a loss already allows for error in the projection.</p>")
    add('<div class="cols"><div>')
    add(table(["Credit view", "Rule"], [[f"<b>{name}</b>", esc(rule)] for name, rule in RULES], "ll"))
    add("</div><div>")
    add(table(["Recommendation", "Rule"], [[chip(name), esc(rule)] for name, rule in RECOMMENDATIONS], "ll"))
    add("</div></div>")
    add("<p class='note'>The tests of use of capital are set out with their benchmarks in Section 3. They compare each class with public corporate bonds and "
        "prime auto notes, not with every use an investor may have for the money.</p></div>")

    add('<h2 class="pagebreak"><span class="num">C</span>Basis of preparation</h2>')
    add("<h3>Sources</h3><ul>"
        "<li>Offering documents: prospectus and pricing term sheet filed with the SEC.</li>"
        "<li>The pool: the loan-level file filed with the prospectus (Form ABS-EE).</li>"
        "<li>The sponsor's record: static pool tables in the prospectus for 29 earlier transactions, and their loan-level files.</li>"
        "<li>Treasury yields: Federal Reserve daily constant-maturity series. New-issue spreads: pricing term sheets filed with the SEC.</li>"
        "<li>The record: the histories of earlier transactions printed in the prospectuses of five subprime lenders.</li>"
        "<li>Benchmarks for use of capital: the Treasury's high-quality market corporate bond yield curve; ICE BofA corporate index spreads published by "
        "the Federal Reserve Bank of St. Louis; S&amp;P Global Ratings' default statistics filed with the SEC (Form NRSRO, March 2026); the Federal "
        "Reserve Bank of New York's reference rates and tri-party repo statistics.</li></ul>")
    checks = list(notes["model_checks"]) + [
        f"Projected only from the transaction before it, net loss to date on {shelf['tested']} of the sponsor's earlier transactions was {shelf['ratio_low']:.2f} to "
        f"{shelf['ratio_high']:.2f} times the actual figure, with a median of {shelf['ratio_median']:.2f} and a typical miss of {100 * shelf['miss']:.0f}%.",
        f"The range of outcomes is not the model's own. It is taken from {rec['deals']} subprime transactions of {rec['lenders']} lenders issued from "
        f"{rec['first_year']} to {rec['last_year']}: a simple projection of each one's net loss at three years, made at issue from the lender's latest earlier "
        f"transaction, missed by a typical {rec['typical']:.0f}%."]
    add("<h3>Checks on the model</h3><ul>" + "".join(f"<li>{esc(item)}</li>" for item in checks) + "</ul>")
    add("<h3>Limitations</h3><ul>"
        "<li><span class='label'>No history of its own.</span> The transaction has made no payment. Every level is inferred from the sponsor's earlier pools, "
        "and the range of outcomes reflects how far that inference has been wrong before.</li>"
        f"<li><span class='label'>The record is short and comes in clusters.</span> It covers transactions issued from {rec['first_year']} to {rec['last_year']}, with no "
        f"ordinary recession, and its overshoots fall in a few stretches of years. It measures loss at three years, not over a transaction's life, against a "
        f"simpler projection than this review's. Each scenario's miss is produced by the rate at which loans fall late alone.</li>"
        "<li><span class='label'>Prices are indicative.</span> They are model values at the transaction's own pricing spreads. They are not quotations or trade prices.</li>"
        f"<li><span class='label'>A preliminary loan file.</span> The file filed before closing covers {d['tape_share']:.0f}% of the final pool and is dated before the cut-off date.</li>"
        "<li><span class='label'>Borrowed response.</span> The effect of a change in borrower condition is the one measured on another lender. "
        "The sponsor's loans were observed from 2021 to 2026, which contain no recession.</li>"
        "<li><span class='label'>Class N.</span> The prospectus tables do not cover Class N, so its payments could not be checked against the offering documents.</li>"
        "<li><span class='label'>Use of capital is tested against public benchmarks.</span> The corporate spreads are index levels of November and December "
        "2026, moved to each class's life in the proportion that high-quality spreads move. The rate at which the notes can be financed is an assumption. "
        "An investor's own alternatives and funding terms should replace both.</li>"
        "<li><span class='label'>Ratings are as at issue.</span></li></ul>")
    add('<p class="notice"><b>Important notice.</b> This document is an analytical exercise prepared from public information and a quantitative model. '
        'It is not investment advice, a recommendation to any particular person, an offer to sell or a solicitation of an offer to buy any security. '
        'The terms "Buy", "Not recommended", "Avoid" and "Review only" are the outputs of the rules in Appendix B and express a view of the security, '
        'not of its suitability for any investor. Projections are uncertain and actual results will differ. No representation is made as to the accuracy '
        'or completeness of the information, and prices should be verified with market participants before any transaction.</p>')

    return ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
            f"<title>Investment review: {esc(deal.name)}</title><style>{CSS}</style></head><body>{''.join(parts)}</body></html>")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("tape", type=Path)
    parser.add_argument("--deal", default="eart_2026_5")
    parser.add_argument("--lender", default="exeter")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs" / "autoabs_review")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    d = assemble(args.deal, args.tape, args.lender)
    d["key"] = args.deal
    summary = pd.DataFrame([{
        "class": k.name, "ratings_at_issue": k.ratings, "outstanding_$m": k.balance / 1e6, "coupon_%": k.coupon, "average_life_years": k.life,
        "indicative_price": k.price, "yield_%": k.yield_, "spread_bp": k.spread, "spread_basis": "own term sheet", "spread_after_losses_bp": k.spread_after,
        "credit_support_%": k.support, "pool_loss_it_can_take_%": k.breakeven, "overshoot_it_can_take_%": k.overshoot, "rate_it_can_take": k.rate, "multiple_of_expected": k.multiple,
        "loss_frequency_%": k.chance, "average_loss_%": k.average_loss, "loss_if_any_%": k.loss_if_any, "record_deals_beyond": k.record_beyond,
        "same_risk_as": k.use.equivalent, "hurdle_bp": k.use.hurdle, "margin_over_hurdle_bp": k.use.margin, "earned_over_life_%": k.use.earned,
        "bad_case_loss_%": k.use.bad_case, "carry_over_funding_bp": k.use.carry, "return_on_own_money_%": k.use.on_own_money, "good_use_of_capital": k.good_use,
        "credit_view": k.view, "role": k.role, "recommendation": k.recommendation} for k in d["classes"]])
    summary.to_csv(args.out / f"{args.deal}_recommendations.csv", index=False)
    pd.set_option("display.width", 230)
    print(summary[["class", "yield_%", "spread_bp", "spread_after_losses_bp", "loss_frequency_%", "same_risk_as", "hurdle_bp", "margin_over_hurdle_bp", "earned_over_life_%",
                   "bad_case_loss_%", "carry_over_funding_bp", "return_on_own_money_%", "good_use_of_capital", "credit_view", "role", "recommendation"]].round(1).to_string(index=False))

    page = args.out / f"{args.deal}_investment_review.html"
    page.write_text(build(d))
    print(f"\nWrote {page}")
    short = d["deal"].name.replace(" Automobile Receivables Trust", "").replace(" Auto Receivables Trust", "")
    pdf = ROOT / "reports" / f"Auto ABS investment review of {short}.pdf"
    if shutil.which("node"):
        footer = f"{d['deal'].name}  ·  Investment review  ·  Not investment advice"
        done = subprocess.run(["node", str(ROOT / "autoabs" / "render_pdf.js"), str(page), str(pdf), footer], capture_output=True, text=True)
        print(f"Wrote {pdf}" if done.returncode == 0 else f"PDF not written: {done.stderr.strip()[:300]}")
    else:
        print("Node is not available, so the PDF was not written. Open the HTML file and print it to PDF.")


if __name__ == "__main__":
    main()
