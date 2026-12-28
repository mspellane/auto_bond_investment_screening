"""Build the panel of deal histories from the static pool tables in lenders' prospectuses.

    SEC_USER_AGENT="Name email" python3 run_autoabs_static_panel.py FOLDER --download     # fetch the prospectuses, then build
    python3 run_autoabs_static_panel.py FOLDER                                            # build from files already there

Each prospectus shows about five years of the lender's earlier deals, so several prospectuses of different dates
are read for each lender and joined; where two show the same deal and month they must agree. A deal's first month
is the month its own prospectus was filed. A deal with no public prospectus is dated from the others: every deal
still outstanding in a prospectus has been reported up to the same month.

Output: data/autoabs_public/static_pool_panel.csv and static_pool_prospectus_dates.json.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from autoabs import static_pools

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "autoabs_public"
# shelf: (lender, tier, name of the trust with {} for the series, series whose prospectuses are read, newest first)
SHELVES = {
    "EART": ("exeter", "subprime", "Exeter Automobile Receivables Trust {}", ["2026-5", "2024-1", "2022-1", "2021-1"]),
    "SDART": ("sdart", "subprime", "Santander Drive Auto Receivables Trust {}", ["2026-1", "2022-1", "2019-3", "2017-1", "2014-3"]),
    "DRIVE": ("drive", "subprime", "Drive Auto Receivables Trust {}", ["2025-1", "2024-2", "2021-3", "2020-1", "2017-1"]),
    "AMCAR": ("amcar", "subprime", "AmeriCredit Automobile Receivables Trust {}", ["2024-1", "2023-2", "2022-1", "2019-3", "2017-1", "2014-3"]),
    "BLAST": ("blast", "subprime", "Bridgecrest Lending Auto Securitization Trust {}", ["2026-4", "2024-1", "2023-1"]),
    "CARMX": ("carmax", "prime", "CarMax Auto Owner Trust {}", ["2026-4", "2022-1", "2019-3", "2017-1", "2014-3", "2012-1", "2010-2"]),
    "WOART": ("woart", "prime", "World Omni Auto Receivables Trust {}", ["2026-D", "2022-A", "2019-C", "2017-A"]),
    "GMCAR": ("gmcar", "prime", "GM Financial Consumer Automobile Receivables Trust {}", ["2026-4", "2022-1", "2019-3"]),
    "CRVNA": ("carvana", "prime", "Carvana Auto Receivables Trust {}", ["2026-P3"]),
    "TAOT": ("toyota", "prime", "Toyota Auto Receivables {} Owner Trust", ["2026-A"]),
    "CMXS": ("cmxs", "near prime", "CarMax Select Receivables Trust {}", ["2026-C"]),
    "WOSAT": ("wosat", "near prime", "World Omni Select Auto Trust {}", ["2026-A"]),
}
TIER = {shelf: tier for shelf, (_, tier, _, _) in SHELVES.items()} | {"DTAOT": "subprime"}      # DT Auto: Bridgecrest's earlier shelf, shown in its prospectuses
METRICS = ["cum_net_loss", "cum_gross_loss", "late_31_60", "late_61_90", "late_91_120", "late_91_plus", "late_61_plus", "pool_factor", "abs_speed", "note_factor"]


def get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": os.environ["SEC_USER_AGENT"], "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(request, timeout=180) as reply:
        data = reply.read()
        return gzip.decompress(data) if reply.headers.get("Content-Encoding") == "gzip" else data


def filings(name: str) -> tuple[str | None, list[tuple[str, str]]]:
    """The trust's number at the SEC and its prospectus filings (date, link to the filing index), newest first."""
    base = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=424B&dateb=&owner=include&count=20&output=atom"
    text = get(base + "&company=" + urllib.parse.quote_plus(name)).decode("utf-8", "replace")
    single = re.search(r"<conformed-name>([^<]*)</conformed-name>", text)
    cik = re.search(r"<cik>(\d+)</cik>", text).group(1) if single and single.group(1).strip().lower() == name.lower() else None
    if cik is None:
        for entry in re.findall(r"<entry>(.*?)</entry>", text, flags=re.S):
            title, number = re.search(r"<title>([^<]*)</title>", entry), re.search(r"<cik>(\d+)</cik>", entry)
            if title and number and title.group(1).strip().lower() == name.lower():
                cik = number.group(1)
        if cik is None:
            return None, []
        time.sleep(0.3)
        text = get(base + "&CIK=" + cik).decode("utf-8", "replace")
    found = re.findall(r"<filing-date>([\d-]+)</filing-date>.*?<filing-href>([^<]+)</filing-href>", text, flags=re.S)
    return cik, sorted(found, reverse=True)


def download(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for shelf, (_, _, name, series) in SHELVES.items():
        for one in series:
            target = folder / f"{shelf}_{one}.htm"
            if target.exists():
                continue
            cik, found = filings(name.format(one))
            time.sleep(0.3)
            if not found:
                print("not found:", name.format(one)); continue
            index = get(found[0][1]).decode("utf-8", "replace")
            time.sleep(0.3)
            documents = re.findall(r'href="(/Archives/edgar/data/[^"]+\.htm)"', index)
            if not documents:
                print("no document:", name.format(one)); continue
            target.write_bytes(get("https://www.sec.gov" + documents[0].replace("/ix?doc=", "")))
            time.sleep(0.3)
            print(shelf, one, "filed", found[0][0], round(target.stat().st_size / 1e6, 1), "MB", flush=True)


def prospectus_dates(keys: list[str], known: dict[str, str]) -> dict[str, str]:
    """When each deal's own prospectus was filed, for the deals not already known."""
    out = dict(known)
    for key in keys:
        shelf, series = key.split()
        if key in out or shelf not in SHELVES:
            continue
        try:
            _, found = filings(SHELVES[shelf][2].format(series))
        except Exception:
            found = []
        if found:
            out[key] = found[0][0]
        time.sleep(0.35)
    return out


def build(folder: Path, look_up: bool) -> pd.DataFrame:
    parts = []
    for shelf, (lender, _, _, series) in SHELVES.items():
        for order, one in enumerate(series):
            path = folder / f"{shelf}_{one}.htm"
            if not path.exists():
                print("missing:", path.name); continue
            table = static_pools.wide(static_pools.read(path))
            table["shelf"] = table["shelf"].replace({"": shelf, "CARMAX": "CARMX"})
            parts.append(table.assign(lender=lender, doc=path.name, doc_order=order))
    every = pd.concat(parts, ignore_index=True)
    every = every[every["shelf"].isin(TIER)].copy()
    every["key"] = every["shelf"] + " " + every["deal"]
    dates_file = DATA / "static_pool_prospectus_dates.json"
    dates = json.loads(dates_file.read_text()) if dates_file.exists() else {}
    if look_up:
        dates = prospectus_dates(sorted(every["key"].unique()), dates)
        dates_file.write_text(json.dumps(dict(sorted(dates.items())), indent=0))
    # do the prospectuses agree where they overlap?
    seen = every.dropna(subset=["cum_net_loss"]).groupby(["key", "month"])["cum_net_loss"].agg(["min", "max", "count"])
    twice = seen[seen["count"] > 1]
    print(f"months shown by more than one prospectus: {len(twice)}; differing by more than 0.02 points: {int(((twice['max'] - twice['min']) > 0.02).sum())}")
    # first month of each deal
    n = every.dropna(subset=["cum_net_loss"]).groupby(["doc", "key"])["month"].max().rename("months").reset_index()
    start = {key: float(pd.Period(date[:7], "M").ordinal) for key, date in dates.items()}
    as_of: dict[str, float] = {}
    for _ in range(6):
        for doc, g in n.groupby("doc"):
            dated = g[g["key"].isin(start)]
            if len(dated):
                as_of[doc] = float((dated["key"].map(start) + dated["months"] - 1).mode().iloc[0])      # deals still outstanding all end at the as-of month
        changed = False
        for key, g in n.groupby("key"):
            if key not in start:
                ends = [as_of[d] - m + 1 for d, m in zip(g["doc"], g["months"]) if d in as_of]
                if ends:
                    start[key] = min(ends); changed = True     # where a deal had been repaid the estimate is too late: take the earliest
        if not changed:
            break
    # a deal repaid before every prospectus that shows it is still dated too late: its name gives the year
    names = n[["key"]].drop_duplicates().assign(shelf=lambda d: d["key"].str.split().str[0], year=lambda d: d["key"].str.split().str[1].str[:4].astype(int), series=lambda d: d["key"].str.split().str[1].str[5:])
    names["order"] = names.groupby(["shelf", "year"])["series"].rank(method="first")
    names["of"] = names.groupby(["shelf", "year"])["series"].transform("count")
    placed = []
    for row in names.itertuples():
        if row.key in dates:
            continue
        if row.key not in start or pd.Period(ordinal=int(start[row.key]), freq="M").year != row.year:
            month = int(round(12 * (row.order - 0.5) / max(row.of, 3) + 0.5))
            start[row.key] = float(pd.Period(f"{row.year}-{min(max(month, 1), 12):02d}", "M").ordinal); placed.append(row.key)
    print("dated from their names only:", placed)
    every = every.sort_values(["key", "month", "doc_order"])
    panel = every.groupby(["key", "month"], as_index=False).first()            # the newest prospectus that shows the month
    panel["tier"] = panel["shelf"].map(TIER)
    panel["start"] = panel["key"].map(start)
    panel = panel.dropna(subset=["start"])
    panel["start"] = panel["start"].astype(int)
    panel["start_exact"] = ~panel["key"].isin(placed)
    panel["public"] = panel["key"].isin(dates)
    panel["issued"] = [str(pd.Period(ordinal=s, freq="M")) for s in panel["start"]]
    panel["period"] = [str(pd.Period(ordinal=s + m - 1, freq="M")) for s, m in zip(panel["start"], panel["month"])]
    for column in ("pool_factor", "note_factor"):      # printed as a share by some lenders and as a percentage by others
        if column in panel:
            small = panel.groupby("shelf")[column].transform("max") <= 1.5
            panel.loc[small, column] = panel.loc[small, column] * 100
    columns = ["key", "shelf", "deal", "lender", "tier", "issued", "start", "start_exact", "public", "month", "period"] + [m for m in METRICS if m in panel]
    return panel[columns]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, help="where the prospectuses are, named SHELF_series.htm")
    parser.add_argument("--download", action="store_true", help="fetch the prospectuses and filing dates from the SEC (needs SEC_USER_AGENT)")
    args = parser.parse_args()
    if args.download:
        download(args.folder)
    panel = build(args.folder, look_up=args.download)
    falls = int((panel.dropna(subset=["cum_net_loss"]).sort_values(["key", "month"]).groupby("key")["cum_net_loss"].diff() < -0.5).sum())
    print(f"{panel['key'].nunique()} deals, {len(panel)} deal-months; months where cumulative net loss falls by more than half a point: {falls}")
    print(panel.groupby(["tier", "shelf"]).agg(deals=("key", "nunique"), first=("issued", "min"), last=("issued", "max")).to_string())
    panel.to_csv(DATA / "static_pool_panel.csv", index=False)


if __name__ == "__main__":
    main()
