"""Cross-check a deal's prices against how the funds that own its notes value them.

    python run_autoabs_fund_marks.py <latest loan file> <cut-off loan file> [--deal sdart_2026_1]
    python run_autoabs_fund_marks.py --download "Santander Drive Auto Receivables Trust 2026-1"   # needs SEC_USER_AGENT

The download writes every matching holding as reported. The table in data/autoabs_public was made from it by
labelling each holding's class from its CUSIP (or its coupon where no CUSIP is given), keeping the later report
where a fund filed twice for a month, and setting price = value / face. Funds are identified by SEC series id.

Registered funds report every holding's size and value to the SEC each month (Form N-PORT; the reports
for the last month of each fund's quarter are public). Value over size is the price the fund carries
the note at. These are valuations from pricing services, not trades.

1. Prices by class and month-end, from the funds' reports.
2. The spread over Treasuries each valuation implies, using what the class has paid since and the
   model's projection from today.
3. Today's prices again, at spreads taken from the funds' valuations instead of from new issues.
4. Signs of trading: funds whose holdings changed between one report and the next.
"""
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import csv
import gzip
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

INK, INK2, GRID, AXIS, BLUE, ORANGE, GREY = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#257de0", "#f47230", "#b0b0b0"
CUSIPS = {"sdart_2026_1": {"80288FAB7": "A-2", "80288FAC5": "A-3", "80288FAD3": "B", "80288FAE1": "C", "80288FAF8": "D"}}


def download(deal_name: str, out: Path, cusips: tuple[str, ...] = ()) -> None:
    """Find the fund reports that name the deal or one of its CUSIPs (SEC full-text search) and pull out its holdings."""
    from autoloop.loan_level import _open

    def read(url: str) -> bytes:
        with _open(url) as handle:
            return handle.read()

    hits = []
    for phrase in [deal_name, *cusips]:                                          # funds abbreviate the name, so search by CUSIP as well
        query, start = urllib.parse.quote(f'"{phrase}"'), 0
        while True:
            page = json.loads(read(f"https://efts.sec.gov/LATEST/search-index?q={query}&forms=NPORT-P&from={start}"))["hits"]["hits"]
            hits += [(h["_source"]["adsh"], int(h["_source"]["ciks"][0])) for h in page]
            if len(page) < 100:
                break
            start += 100
            time.sleep(0.5)
    series = deal_name.rsplit(" ", 1)[1].lower()
    lender = deal_name.rsplit(" Auto ", 1)[0].lower()
    tag = lambda block, name: (re.search(rf"<(?:\w+:)?{name}>([^<]*)</(?:\w+:)?{name}>", block) or [None, ""])[1].strip()
    with open(out, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["accession", "series_id", "fund", "registrant", "period", "title", "cusip", "balance", "value", "coupon"])
        for accession, cik in sorted(set(hits)):
            text = read(f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/primary_doc.xml").decode("utf-8", "replace")
            fund, period = tag(text, "seriesName") or tag(text, "regName"), tag(text, "repPdDate")
            for block in re.findall(r"<(?:\w+:)?invstOrSec>.*?</(?:\w+:)?invstOrSec>", text, flags=re.S):
                if (lender in block.lower() and series in block.lower()) or any(c.lower() in block.lower() for c in cusips):
                    writer.writerow([accession, tag(text, "seriesId") or f"cik{cik}", fund, tag(text, "regName"), period, tag(block, "title") or tag(block, "name"),
                                     tag(block, "cusip"), tag(block, "balance"), tag(block, "valUSD"), tag(block, "annualizedRt")])
            time.sleep(0.3)
    print(f"Wrote {out}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("latest_tape", type=Path, nargs="?")
    parser.add_argument("cutoff_tape", type=Path, nargs="?")
    parser.add_argument("--deal", default="sdart_2026_1")
    parser.add_argument("--download", metavar="DEAL NAME", help="search the SEC for fund reports naming the deal and save its holdings")
    parser.add_argument("--settle", default="2026-12-28")
    parser.add_argument("--out", type=Path, default=Path("outputs/autoabs_fund_marks"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 230)
    if args.download:
        download(args.download, args.out / "holdings_raw.csv", tuple(CUSIPS.get(args.deal, {})))
        return

    from autoabs import pricing, today

    holdings = pd.read_csv(f"data/autoabs_public/{args.deal}_fund_holdings.csv", parse_dates=["period"])
    holdings["period"] = holdings["period"] + pd.offsets.MonthEnd(0)             # some funds date a report on the last business day
    position = today.load(args.deal, args.latest_tape, args.cutoff_tape)
    deal, reports = position.deal, position.reports
    coupons = {c.name: c.coupon for c in deal.classes}

    # 1. prices by class and month-end
    grouped = holdings.groupby(["period", "class"])
    prices = pd.DataFrame({"funds": grouped["series_id"].nunique(), "face_$m": grouped["balance"].sum() / 1e6, "price": grouped["price"].median(),
                           "lowest": grouped["price"].min(), "highest": grouped["price"].max()})
    print(f"1. {len(holdings)} holdings of {deal.name} reported by {holdings['series_id'].nunique()} funds in {holdings['accession'].nunique()} reports")
    print("   Median price per 100 of face, by month-end:")
    print(prices["price"].unstack().round(2).to_string(na_rep=""))
    print("   Funds reporting each class:")
    print(prices["funds"].unstack().to_string(na_rep=""))

    # 2. the spread each valuation implies
    _, base = position.run(position.continuing())
    nominal = [d.replace(day=15) for d in reports["payment_date"]]
    rows = []
    for (period, name), price in prices["price"].items():
        if name not in coupons:
            continue
        paid = {d: (reports[f"interest_{name}"].iloc[i], reports[f"balance_start_{name}"].iloc[i] - reports[f"balance_end_{name}"].iloc[i])
                for i, d in enumerate(nominal) if d > period}
        cash = pd.concat([pd.Series({d: i + p for d, (i, p) in paid.items()}, dtype=float), base.cash_flows(name)])
        principal = pd.concat([pd.Series({d: p for d, (_, p) in paid.items()}, dtype=float), base.principal[name]])
        earlier = [i for i, d in enumerate(nominal) if d <= period]
        balance = float(reports[f"balance_end_{name}"].iloc[earlier[-1]]) if earlier else next(c.balance for c in deal.classes if c.name == name)
        if balance <= 0:
            continue
        accrued = pricing.accrued_interest(balance, coupons[name], nominal[earlier[-1]] if earlier else deal.closing_date, period)
        y = pricing.yield_at_price(cash, period, float(price), balance, accrued)
        life = pricing.average_life(principal, period)
        _, curve = pricing.treasury_curve(period)
        rows.append({"date": period, "class": name, "funds": int(prices.loc[(period, name), "funds"]), "price": float(price), "average_life": life,
                     "yield_%": 100 * y, "treasury_%": 100 * pricing.benchmark(curve, life), "spread_bp": 1e4 * (y - pricing.benchmark(curve, life))})
    implied = pd.DataFrame(rows)
    wide = implied.pivot(index="date", columns="class", values="spread_bp")
    issue = pricing.new_issue_spreads(deal="SDART " + deal.name.rsplit(" ", 1)[1]).set_index("class")["spread_bp"]
    print("\n2. Spread over Treasuries implied by the funds' valuations, basis points:")
    print(wide.round(0).to_string(na_rep=""))
    print("   At issue the classes priced at: " + ", ".join(f"{n} +{issue[n]:.0f}" for n in wide.columns if n in issue.index))

    # 3. today's prices at seasoned spreads: the last three month-ends, moved by the change in new-issue spreads since
    recent = wide.tail(3).mean()
    new_issue = pricing.new_issue_spreads(shelf="Exeter").pivot(index="term_sheet_filed", columns="class", values="spread_bp")
    since = new_issue.iloc[-1] - new_issue[(new_issue.index >= wide.index[-3] - pd.Timedelta(days=45)) & (new_issue.index <= wide.index[-1] + pd.Timedelta(days=15))].mean()
    reference = pricing.new_issue_spreads(deal="EART 2026-5").set_index("class")["spread_bp"]
    settle = pd.Timestamp(args.settle)
    _, curve = pricing.treasury_curve(settle)
    rows = []
    for name in wide.columns:
        if position.balances[name] <= 0.005:
            continue
        seasoned = float(recent[name] + since.get(name, 0.0))
        life = pricing.average_life(base.principal[name], settle)
        accrued = pricing.accrued_interest(position.balances[name], coupons[name], position.last_payment, settle)
        at = lambda bp: pricing.clean_price(base.cash_flows(name), settle, pricing.benchmark(curve, life) + bp / 1e4, position.balances[name], accrued)
        rows.append({"class": name, "average_life": life, "new_issue_spread_bp": float(reference[name]), "price_at_new_issue_spread": at(float(reference[name])),
                     "funds_spread_last_3_month_ends_bp": float(recent[name]), "new_issue_move_since_bp": float(since.get(name, 0.0)),
                     "seasoned_spread_bp": seasoned, "price_at_seasoned_spread": at(seasoned),
                     "yield_at_seasoned_spread_%": 100 * (pricing.benchmark(curve, life) + seasoned / 1e4)})
    again = pd.DataFrame(rows)
    again["price_difference"] = again["price_at_seasoned_spread"] - again["price_at_new_issue_spread"]
    print(f"\n3. Prices for settlement {settle.date()} at spreads taken from the funds' valuations (reference case):")
    print(again.round(2).to_string(index=False))

    # 4. signs of trading. A fund reports every three months, so a change in face between two reports of a class
    #    that has paid no principal is a purchase or a sale; so is a holding that first appears, or stops appearing,
    #    when the fund's reports either side exist.
    original = {c.name: c.balance for c in deal.classes}
    unpaid = [n for n in wide.columns if abs(float(reports[f"balance_end_{n}"].iloc[-1]) - original[n]) < 1]
    held = holdings.assign(month=holdings["period"].dt.to_period("M")).groupby(["class", "series_id", "month"])["balance"].sum()
    counts = holdings.assign(month=holdings["period"].dt.to_period("M")).groupby("month")["accession"].nunique()
    last_full = counts[counts >= 0.5 * counts.median()].index[-1]                 # the latest month most funds have reported
    first_possible = pd.Period(deal.closing_date, "M") + 3                        # a first report from here on had one before it
    rows = []
    for name in wide.columns:
        pairs = changed = 0
        bought = sold = 0.0
        new_holders, new_face, gone_holders, gone_face = 0, 0.0, 0, 0.0
        for fund, series in held[name].groupby(level=0):
            series = series.droplevel(0)
            months = list(series.index)
            if months[0] >= first_possible:
                new_holders, new_face = new_holders + 1, new_face + float(series.iloc[0])
            if months[-1] + 3 <= last_full:
                gone_holders, gone_face = gone_holders + 1, gone_face + float(series.iloc[-1])
            if name in unpaid:
                for a, b in zip(months[:-1], months[1:]):
                    pairs += 1
                    move = float(series[b] - series[a])
                    changed += abs(move) > 1
                    bought, sold = bought + max(move, 0.0), sold + max(-move, 0.0)
        latest = sum(float(series.iloc[-1]) for _, series in held[name].groupby(level=0) if series.index[-1][-1] + 3 > last_full)
        rows.append({"class": name, "funds": held[name].index.get_level_values(0).nunique(), "held_by_funds_$m": latest / 1e6,
                     "share_of_class_%": 100 * latest / float(reports[f"balance_end_{name}"].iloc[-1] if name in unpaid else original[name]),
                     "report_pairs": pairs if name in unpaid else np.nan, "pairs_with_a_change": changed if name in unpaid else np.nan,
                     "added_$m": bought / 1e6 if name in unpaid else np.nan, "reduced_$m": sold / 1e6 if name in unpaid else np.nan,
                     "funds_first_holding_later": new_holders, "their_face_$m": new_face / 1e6,
                     "funds_no_longer_reporting_it": gone_holders, "their_last_face_$m": gone_face / 1e6})
    trading = pd.DataFrame(rows)
    print(f"\n4. Signs of trading in the funds' reports (reports are three months apart; most funds have reported to {last_full}):")
    print(trading.round(1).to_string(index=False))
    print("   Class A-2 has been paying down, so changes in its face are not counted. Share of class uses the original size for A-2.")

    # chart: the funds' implied spread against new-issue spreads for the same class
    all_new = pricing.new_issue_spreads()
    fig, axes = plt.subplots(1, 4, figsize=(11.5, 3.5), dpi=200)
    for ax, name in zip(axes, ("A-3", "B", "C", "D")):
        new = all_new[all_new["class"] == name]
        ax.scatter(new["term_sheet_filed"], new["spread_bp"], color=GREY, s=14, label="New subprime deals, same class")
        d = implied[implied["class"] == name]
        ax.plot(d["date"], d["spread_bp"], color=BLUE, linewidth=2, marker="o", markersize=3.5, label="This deal, from fund valuations")
        ax.set_title(f"Class {name}", loc="left", fontsize=9, color=INK, pad=6)
        ax.tick_params(colors=INK2, labelsize=7, length=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(AXIS)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.set_xlim(pd.Timestamp("2026-01-01"), pd.Timestamp("2027-01-01"))
        ax.set_xticks([pd.Timestamp("2026-01-01"), pd.Timestamp("2026-07-01"), pd.Timestamp("2027-01-01")])
        ax.set_xticklabels(["Jan 2026", "Jul 2026", "Jan 2027"])
    axes[0].set_ylabel("Spread over Treasuries, basis points", fontsize=8, color=INK2)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles[::-1], labels[::-1], frameon=False, fontsize=7.5, loc="upper left", bbox_to_anchor=(0.005, 0.935), ncol=2)
    fig.suptitle("As the deal aged, funds valued its notes at tighter spreads than new deals of the same class", x=0.01, ha="left", fontsize=11, color=INK)
    fig.text(0.01, 0.01, "Fund valuations are from monthly portfolio reports to the SEC and are not trades. New-deal spreads are from pricing term sheets.",
             fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.05, 1, 0.90))
    fig.savefig(args.out / "fund_valuations_against_new_issues.png")
    plt.close(fig)

    prices.reset_index().to_csv(args.out / f"{args.deal}_fund_prices.csv", index=False)
    implied.to_csv(args.out / f"{args.deal}_implied_spreads.csv", index=False)
    again.to_csv(args.out / f"{args.deal}_prices_at_seasoned_spreads.csv", index=False)
    trading.to_csv(args.out / f"{args.deal}_signs_of_trading.csv", index=False)
    print(f"\nWrote results to {args.out}")


if __name__ == "__main__":
    main()
