"""One-page research summary: what the auto ABS work found, what it means for a desk, and what was tested and dropped.

Every figure is read from the saved results of the other scripts, except the three marked below, which come from
tests that were run once and not kept as files.

    python3 run_autoabs_memo.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from run_autoabs_review import CSS, ROOT, chip, esc, image, table

OUT = ROOT / "outputs" / "autoabs_memo"
PDF = ROOT / "reports" / "Auto ABS research summary.pdf"
BLUE, ORANGE, INK, SECONDARY, GRID, AXIS = "#257de0", "#f47230", "#191919", "#666666", "#e7e7e7", "#c2c2c2"

# From tests run once during the project and not kept as files.
STRUCTURAL = (24.0, 24.1, 22.9)                # Exeter 2026-5 expected lifetime loss, % of pool, 500 scenarios: as built; price feedback off; all drivers off
FIRST_METHOD_LOSS, WORST_POOL = 50.0, 33.6     # % of pool: losses the first carry-over method produced; the worst of 444 pools

EXTRA_CSS = """
html { font-size: 8.7pt; line-height: 1.4; }
h1 { font-size: 16.5pt; margin: 2pt 0 3pt; }
.subtitle { font-size: 9.6pt; margin: 0 0 5pt; }
h2 { font-size: 10.4pt; margin: 8pt 0 4pt; padding-bottom: 2pt; }
p { margin: 0 0 4pt; }
ul { margin: 2pt 0 3pt; padding-left: 12pt; }
li { margin-bottom: 2.4pt; }
table { margin: 2pt 0 4pt; font-size: 8pt; }
.cols { gap: 14pt; grid-template-columns: 1.3fr 1fr; }
figure { margin: 0; }
.note { margin-top: 2pt; }
.small { font-size: 7.6pt; color: #555; border-top: 0.5pt solid #c2c2c2; padding-top: 4pt; margin-top: 6pt; }
"""


def share(log_error: float) -> float:
    """A typical miss in logs, as a percentage."""
    return 100 * (np.exp(log_error) - 1)


def chart(risk: dict, spread: dict, path: Path) -> None:
    """Two measures of one class as a deal ages, each as a share of its level at issue."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(3.3, 2.25), dpi=200)
    ax.plot(list(spread), list(spread.values()), color=BLUE, linewidth=2, marker="o", markersize=4, clip_on=False)
    ax.plot(list(risk), list(risk.values()), color=ORANGE, linewidth=2, marker="o", markersize=4, clip_on=False)
    ax.set_xlim(0, 24.5); ax.set_ylim(0, 105)
    ax.set_xticks([0, 6, 12, 18, 24]); ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels(["0", "25", "50", "75", "100%"])
    ax.set_xlabel("Age of the deal, months", fontsize=7, color=SECONDARY)
    ax.tick_params(axis="both", labelsize=7, colors=SECONDARY, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.6); ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    end = list(spread.items())[-1]
    ax.annotate("Spread still paid", end, xytext=(0, -13), textcoords="offset points", ha="right", fontsize=7.4, color=INK, fontweight="bold")
    ax.text(13.2, 33, "Chance of a large\novershoot in losses", ha="left", va="center", fontsize=7.4, color=INK, fontweight="bold")
    fig.tight_layout(pad=0.4)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def build() -> str:
    learned = json.loads((ROOT / "outputs" / "autoabs_learning" / "summary.json").read_text())
    marks = json.loads((ROOT / "outputs" / "autoabs_market_marks" / "summary.json").read_text())
    new = pd.read_csv(ROOT / "outputs" / "autoabs_review" / "eart_2026_5_recommendations.csv").set_index("class")
    old = pd.read_csv(ROOT / "outputs" / "autoabs_review" / "sdart_2026_1_recommendations.csv").set_index("class")

    error = learned["simple"]["error_by_age"]["subprime"]
    over = {age: row["40%"] for age, row in learned["frequency_above_projection"]["subprime"].items()}
    common = learned["share_common"]["subprime"]
    fade, new_spread = marks["fade"]["D"]["by_age"], marks["fade"]["D"]["new"]
    checks = marks["fade"]["D"]["checks"]
    prices, real = learned["used_prices"]["environment"]["subprime, all months"], learned["real_time"]["all"]

    # the chart: both series as a share of the level at issue
    risk = {0: 100.0} | {int(age[:-1]): 100 * over[age] / over["at issue"] for age in ("6m", "9m", "12m", "18m", "24m")}
    middle = {"3-6": 4.5, "6-9": 7.5, "9-12": 10.5, "12-18": 15.0, "18-24": 21.0}
    spread = {0: 100.0} | {at: 100 * (new_spread + fade[bucket]) / new_spread for bucket, at in middle.items()}
    OUT.mkdir(parents=True, exist_ok=True)
    chart(risk, spread, OUT / "risk_and_spread_by_age.png")
    pd.DataFrame({"measure": ["chance of an overshoot above 40%"] * len(risk) + ["Class D spread"] * len(spread), "age_months": list(risk) + list(spread),
                  "share_of_level_at_issue_%": list(risk.values()) + list(spread.values())}).round(1).to_csv(OUT / "risk_and_spread_by_age.csv", index=False)

    kept = 100 * (new_spread + fade["12-18"]) / new_spread
    near_par = [-checks["priced within 1.5 points of par"][b] for b in ("3-6", "6-9", "9-12", "12-18")]
    d_new, d_old, c_new = new.loc["D"], old.loc["D"], new.loc["C"]
    yearly = lambda row: row["average_loss_%"] / row["average_life_years"] * 100
    assert d_new["recommendation"] == "Not recommended" and d_old["recommendation"] == "Buy" and c_new["recommendation"] == "Buy"
    assert d_new["margin_over_hurdle_bp"] < 0 < d_old["margin_over_hurdle_bp"] and over["12m"] < over["at issue"] / 3

    def column(row) -> list:
        loss = yearly(row)
        return [esc(row["ratings_at_issue"]), f"{row['loss_frequency_%']:.1f}%", f"{row['spread_bp']:.0f}", f"{loss:.0f}" if loss >= 1 else "under 1",
                f"{esc(row['same_risk_as'])}, {row['hurdle_bp']:.0f}", f"{row['margin_over_hurdle_bp']:+.0f}", chip(row["recommendation"])]

    labels = ["Ratings at issue", "Scenarios with a loss of principal", "Spread over Treasuries (bp)", "Expected loss a year (bp)",
              "Corporate bonds with that expected loss, and their spread (bp)", "Margin over those bonds (bp)", "Recommendation"]
    columns = [column(d_new), column(c_new), column(d_old)]
    rows = [[f"<b>{label}</b>"] + [c[k] for c in columns] for k, label in enumerate(labels)]

    html = []
    add = html.append
    add(f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}{EXTRA_CSS}</style></head><body>")
    add('<div class="kicker">Research summary &nbsp;·&nbsp; Subprime auto ABS</div>')
    gone, cost = 1 - over["12m"] / over["at issue"], -fade["12-18"] / new_spread
    assert 0.75 < gone < 0.85 and 0.14 < cost < 0.19          # the fractions named in the title
    add("<h1>Waiting a year removes four fifths of the risk of a large overshoot in a subprime auto pool, and costs a sixth of the spread.</h1>")
    add(f"<p class='subtitle'>What the histories of {learned['deals']} deals and {marks['security_months']:,} fund valuations say about how much can be known "
        f"about a pool of auto loans, and when.</p>")

    add("<div class='cols'><div>")
    add("<h2>What was found</h2><ul>"
        f"<li><b>At issue, the loss on a pool is not known well.</b> A projection from the lender's earlier deals missed the loss at three years by a typical "
        f"{share(error['at issue']):.0f}%, and losses came in more than 40% above it in {over['at issue']:.0f}% of subprime deals.</li>"
        f"<li><b>A year later it is.</b> After twelve monthly reports the typical miss is {share(error['12m']):.0f}%, and {over['12m']:.0f}% of deals went on to "
        f"overshoot by more than 40%.</li>"
        f"<li><b>What stays unknown is shared.</b> {100 * common['at issue']:.0f}% of the uncertainty at issue, and {100 * common['12m']:.0f}% after a year, is common "
        f"to every lender's deals in the market at the time. Picking the better lender does not remove it.</li>"
        f"<li><b>Spreads move far less than the risk.</b> Funds value a Class D of twelve to eighteen months {-fade['12-18']:.0f} basis points inside a new deal's "
        f"{new_spread:.0f}. It still pays {kept:.0f}% of the spread with about a fifth of the chance of a large overshoot.</li></ul>")
    add(f"<p class='note'>Deal histories of {learned['lenders']} lending programmes, {learned['first_issue'][:4]} to {learned['last_issue'][:4]}, read from "
        f"prospectuses. Valuations of {marks['securities']:,} auto ABS classes reported by registered funds to the SEC, {marks['first'][:4]} to {marks['last'][:4]}.</p>")
    add("</div><div>")
    add('<figure><div class="exhibit">Subprime Class D, share of the level at issue</div>'
        f'<img src="{image(OUT / "risk_and_spread_by_age.png")}"></figure>')
    add("<p class='note'>Overshoot: deals whose loss at three years exceeded the projection made at that age by more than 40%. Spread: fund valuations against "
        "the same lender's newest deals.</p>")
    add("</div></div>")

    add("<h2>What it means for a desk</h2>")
    add("<p>On this evidence the junior classes are better value a year in than at issue. The two transactions reviewed in full show it. Each class is set "
        "against corporate bonds with the same expected loss at the same life, and is a Buy only if it is safe enough, pays more than those bonds, and earns "
        "more over its life than it would lose in a bad case.</p>")
    add(table(["", "Exeter 2026-5 Class D<br>at issue", "Exeter 2026-5 Class C<br>at issue", "Santander Drive 2026-1 Class D<br>ten months old"], rows, "lrrr", tight=True))
    add(f"<ul><li><b>The new BBB class is not paid for its risk.</b> It carries the expected loss of a {esc(d_new['same_risk_as'])} corporate bond and pays "
        f"{-d_new['margin_over_hurdle_bp']:.0f} basis points less than one. The single-A class above it pays {c_new['margin_over_hurdle_bp']:.0f} more than its equivalent.</li>"
        f"<li><b>The seasoned BBB class is.</b> Ten months of reports leave it losing principal in {d_old['loss_frequency_%']:.1f}% of scenarios, and it pays "
        f"{d_old['margin_over_hurdle_bp']:.0f} basis points more than its equivalent.</li></ul>")

    add("<h2>What was tested and dropped</h2><ul>"
        f"<li><b>A model of borrowers, the auction and lenders feeding back on each other.</b> With its price feedback switched off, the expected loss on the new "
        f"deal moved from {STRUCTURAL[0]:.1f}% to {STRUCTURAL[1]:.1f}% of the pool; with every economic driver off, to {STRUCTURAL[2]:.1f}%. The range across "
        f"scenarios is {new_range()}. The model did not earn its complexity.</li>"
        f"<li><b>Used-vehicle prices as a forecaster.</b> They track the shared conditions looking back (t = {prices['t']:.1f}). But even with future prices handed "
        f"to it, a forecast built on them missed by a typical {share(real['three parts, used prices known in advance']['at issue']):.0f}% at issue across prime "
        f"and subprime deals, against {share(real['simple']['at issue']):.0f}% for the simple projection.</li>"
        f"<li><b>A first way of carrying past misses onto a new pool.</b> It produced pool losses above {FIRST_METHOD_LOSS:.0f}%. No pool among {learned['deals']} "
        f"has lost more than {WORST_POOL:.0f}%, so it was replaced before any result was used.</li></ul>")

    add(f"<p class='small'><b>Limits.</b> Prices are fund valuations, not trades, and a seasoned junior class may be hard to buy in size. On bonds priced near "
        f"par, Class D's spread fades {min(near_par):.0f} to {max(near_par):.0f} basis points through eighteen months, less than shown. Two transactions were "
        f"reviewed in full. Corporate spreads are late-2026 index levels moved to each class's life, and the cost of financing is an assumption. Analysis of "
        f"public data, not investment advice.</p>")
    add("</body></html>")
    return "\n".join(html)


def new_range() -> str:
    """The middle nine tenths of the new deal's lifetime loss across scenarios."""
    losses = pd.read_csv(ROOT / "outputs" / "autoabs_scenarios" / "eart_2026_5_scenarios.csv")["lifetime_net_loss"]
    low, high = np.percentile(losses * (100 if losses.max() <= 1.5 else 1), [5, 95])
    return f"{low:.0f}% to {high:.0f}%"


def main() -> None:
    page = OUT / "research_summary.html"
    OUT.mkdir(parents=True, exist_ok=True)
    page.write_text(build())
    done = subprocess.run(["node", str(ROOT / "autoabs" / "render_pdf.js"), str(page), str(PDF), "Subprime auto ABS · Research summary · Not investment advice"],
                          capture_output=True, text=True)
    if done.returncode:
        sys.exit(done.stderr)
    print(f"Wrote {PDF}")


if __name__ == "__main__":
    main()
