"""What the market pays for auto ABS as deals age, from the valuations funds report to the SEC.

    python3 run_autoabs_market_marks.py                                                   # the tests, from the stored marks
    SEC_USER_AGENT="Name email" python3 run_autoabs_market_marks.py --download FOLDER     # rebuild the marks first (about an hour)

Tests
  1  a class's spread as its deal ages, against the same shelf's newest deals of the same class in the same quarter
  2  whether a pool's own reported losses show up in its classes' marks, and whether they do so at once

The marks are valuations, mostly from pricing services, not trades. Output: outputs/autoabs_market_marks/.
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from autoabs import marks as mk

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "autoabs_public"
OUT = ROOT / "outputs" / "autoabs_market_marks"
MARKS = DATA / "fund_marks_auto_abs.csv"
CURVE = DATA / "treasury" / "month_end_2019_2026.csv"
BANDS = ([0, 3, 6, 9, 12, 18, 24, 30, 36, 200], ["0-3", "3-6", "6-9", "9-12", "12-18", "18-24", "24-30", "30-36", "36+"])
pd.set_option("display.width", 220)


def treasury_curve() -> pd.DataFrame:
    """Month-end Treasury par yields from the Treasury's daily tables, one request a year."""
    years = []
    for year in range(2019, pd.Timestamp.today().year + 1):
        url = f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{year}/all?type=daily_treasury_yield_curve&field_tdr_date_value={year}&page&_format=csv"
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) research-script/1.0"})
        years.append(pd.read_csv(urllib.request.urlopen(request, timeout=60)))
        time.sleep(0.5)
    daily = pd.concat(years)
    daily["Date"] = pd.to_datetime(daily["Date"])
    daily = daily.sort_values("Date").set_index("Date")[list(mk.TENORS)].astype(float).ffill()
    month_end = daily.groupby(daily.index.to_period("M")).last()
    month_end.index = month_end.index.astype(str)
    return month_end.rename_axis("month")


def rebuild(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for year in range(2019, pd.Timestamp.today().year + 1):
        for quarter in range(1, 5):
            name = f"{year}q{quarter}"
            if (year, quarter) >= (2019, 4):
                print(name, "ok" if mk.fetch_quarter(name, folder) else "not published", flush=True)
    curve = treasury_curve()
    curve.to_csv(CURVE)
    held = mk.holdings(folder)
    filed = json.loads((DATA / "static_pool_prospectus_dates.json").read_text())
    dated = mk.date_deals(held, filed)
    lives = mk.class_lives(dated)
    lives.to_csv(DATA / "fund_marks_class_lives.csv", index=False)
    s = mk.spreads(dated, lives, curve)
    s.round({"price": 4, "coupon": 4, "life": 3, "yield": 4, "treasury": 4, "spread": 1}).to_csv(MARKS, index=False)
    print(f"{len(held)} fund-month-security rows from {held['fund'].nunique()} funds; {len(s)} security-months, {s['cusip'].nunique()} securities, {s['key'].nunique()} deals")


def within(part: pd.DataFrame, y: str, xs: list[str], cell: str, cluster: str = "key"):
    """Least squares within cells, with standard errors that allow a deal's observations to move together."""
    part = part.dropna(subset=[y] + xs)
    Y = (part[y] - part.groupby(cell)[y].transform("mean")).to_numpy()
    X = (part[xs] - part.groupby(cell)[xs].transform("mean")).to_numpy(float)
    b, *_ = np.linalg.lstsq(X, Y, rcond=None)
    resid = Y - X @ b
    meat = np.zeros((len(xs), len(xs)))
    for _, idx in part.groupby(cluster).indices.items():
        v = (X[idx] * resid[idx, None]).sum(axis=0)
        meat += np.outer(v, v)
    bread = np.linalg.pinv(X.T @ X)
    return b, np.sqrt(np.diag(bread @ meat @ bread)), len(part), part[cluster].nunique()


def fade(part: pd.DataFrame) -> pd.DataFrame:
    """Spread by age band relative to the youngest deals of the same shelf and class in the same quarter."""
    part = part.assign(cell=part["shelf"] + part["cls"] + part["quarter"])
    part = part[part.groupby("cell")["band"].transform(lambda b: (b == "0-3").any())]
    dummies = pd.get_dummies(part["band"]).astype(float)[BANDS[1][1:]]
    part = pd.concat([part, dummies], axis=1)
    names = [n for n in BANDS[1][1:] if part[n].sum() > 0]
    b, se, n, deals = within(part, "spread", names, "cell")
    out = pd.DataFrame({"against new deals (bp)": b, "se": se}, index=names)
    out["life left (yrs)"] = part.groupby("band", observed=True)["life"].median().reindex(names).to_numpy()
    out["security-months"] = part["band"].value_counts().reindex(names).to_numpy()
    out.attrs = {"new": float(part.loc[part["band"] == "0-3", "spread"].median()), "n": n, "deals": deals}
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--download", type=Path, help="folder for the SEC data sets; rebuilds the stored marks")
    args = parser.parse_args()
    if args.download:
        rebuild(args.download)
    OUT.mkdir(parents=True, exist_ok=True)
    s = pd.read_csv(MARKS)
    s["band"] = pd.cut(s["age"], BANDS[0], right=False, labels=BANDS[1])
    summary: dict = {"security_months": int(len(s)), "securities": int(s["cusip"].nunique()), "deals": int(s["key"].nunique()), "first": s["month"].min(), "last": s["month"].max()}
    print(f"{len(s)} security-months, {s['cusip'].nunique()} securities of {s['key'].nunique()} deals, {s['month'].min()} to {s['month'].max()}; median {s['funds'].median():.0f} funds a mark")
    sub = s[s["tier"] == "subprime"]
    new = sub[sub["age"] <= 2].assign(year=lambda d: d["month"].str[:4])
    check = new.pivot_table(index="year", columns="letter", values="spread", aggfunc="median").round(0)
    print("\nCheck: spread of subprime classes in their first two months, median by year (bp)"); print(check.to_string(na_rep=""))
    summary["new_issue_spread_by_year"] = check.to_dict("index")

    print("\n1. Spread as a deal ages, against the same shelf's newest deals of the same class in the same quarter (bp)")
    summary["fade"] = {}
    tables = {}
    for letter in ("B", "C", "D", "E"):
        base = sub[sub["letter"] == letter]
        cuts = {"all": base, "priced within 1.5 points of par": base[(base["price"] - 100).abs() <= 1.5], "2024 on": base[base["month"] >= "2024-01"],
                "held by three or more funds": base[base["funds"] >= 3]}
        main_table = fade(base)
        tables[letter] = main_table
        print(f"\n   class {letter}: new deals {main_table.attrs['new']:.0f} bp; {main_table.attrs['n']} security-months, {main_table.attrs['deals']} deals")
        print(main_table.round(1).T.to_string())
        rows = {}
        for name, part in cuts.items():
            if len(part) >= 300:
                t = fade(part)
                rows[name] = t["against new deals (bp)"].round(0).to_dict() | {"new deals": round(t.attrs["new"])}
        print("   the same on parts of the data:"); print(pd.DataFrame(rows).T.to_string(na_rep=""))
        summary["fade"][letter] = {"new": round(main_table.attrs["new"]), "by_age": main_table["against new deals (bp)"].round(1).to_dict(), "se": main_table["se"].round(1).to_dict(), "checks": rows}
    pd.concat(tables).to_csv(OUT / "spread_by_age.csv")

    # ---- 2. a pool's own reported losses against its marks
    panel = pd.read_csv(DATA / "static_pool_panel.csv", dtype={"deal": str})
    loss = panel.pivot_table(index=["shelf", "key", "start"], columns="month", values="cum_net_loss").reset_index()
    ages = [c for c in loss.columns if isinstance(c, (int, np.integer))]
    news = []
    for shelf, part in loss.groupby("shelf"):
        part = part.sort_values("start").reset_index(drop=True)
        for i in range(len(part)):
            older = part.iloc[max(0, i - 8):i]                       # the shelf's eight deals before this one
            if len(older) < 3:
                continue
            for a in ages:
                mine, base = part.loc[i, a], older[a].dropna()
                if a >= 4 and mine == mine and mine > 0.02 and len(base) >= 3 and base.median() > 0.02:
                    news.append({"key": part.loc[i, "key"], "age": int(a) + 1, "news": float(np.log(mine / base.median()))})    # a month is reported in the next
    m = sub.merge(pd.DataFrame(news), on=["key", "age"], how="inner")
    m["cell"] = m["shelf"] + m["cls"] + m["quarter"] + m["band"].astype(str)
    m["t"] = pd.PeriodIndex(m["month"], freq="M").astype("int64")
    for ahead in (3, 6):
        later = m[["cusip", "t", "spread"]].assign(t=lambda d: d["t"] - ahead).rename(columns={"spread": f"later_{ahead}"})
        m = m.merge(later, on=["cusip", "t"], how="left")
        m[f"change_{ahead}"] = m[f"later_{ahead}"] - m["spread"]
    print(f"\n2. Marks matched to the pool's reported losses: {len(m)} security-months, {m['key'].nunique()} deals of {m['shelf'].nunique()} shelves")
    print(f"   news = log of the pool's loss to date over the median of the shelf's eight previous deals at the same age (sd {m['news'].std():.2f}); bp per 1.00 of news, within shelf, class, quarter and age band")
    summary["news"] = {}
    for name, part in [(f"class {x}", m[m["letter"] == x]) for x in "ABCDE"] + [(f"classes C to E, age {lo} to {hi} months", m[m["letter"].isin(list("CDE")) & (m["age"] >= lo) & (m["age"] < hi)]) for lo, hi in ((4, 9), (9, 15), (15, 24), (24, 60))]:
        if part["key"].nunique() < 15:
            continue
        b, se, n, deals = within(part, "spread", ["news"], "cell")
        b6, se6, n6, _ = within(part, "change_6", ["news"], "cell")
        print(f"   {name:38s} now {b[0]:+7.1f} (t {b[0] / se[0]:+.1f}; {n} obs, {deals} deals) | change over the next 6 months {b6[0]:+6.1f} (t {b6[0] / se6[0]:+.1f}; {n6} obs)")
        summary["news"][name] = {"now": round(float(b[0]), 1), "t": round(float(b[0] / se[0]), 1), "obs": n, "deals": deals, "next_6_months": round(float(b6[0]), 1), "t_next": round(float(b6[0] / se6[0]), 1)}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    print(f"\nwritten to {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
