"""Prices of auto ABS classes from the valuations registered funds report to the SEC (Form N-PORT data sets).

Each quarter the SEC publishes every fund's reported holdings: the security, the face amount held and its value.
Value over face is the fund's mark. This module keeps the auto ABS holdings, names each security's deal and class,
works out how long each class has left from the way funds' balances pay down, and turns marks into spreads over
Treasuries. These are valuations, mostly from pricing services, not trades.
"""
from __future__ import annotations

import csv
import io
import os
import re
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

SOURCE = "https://www.sec.gov/files/dera/data/form-n-port-data-sets/{}_nport.zip"
# shelf: how its deals are named in fund reports
SHELVES = [("SDART", r"SANTANDER DRIVE|\bSDART\b"), ("DRIVE", r"\bDRIVE AUTO REC|\bDRIVE 20\d\d"), ("EART", r"EXETER AUTO|\bEART\b"), ("AMCAR", r"AMERICREDIT|\bAMCAR\b"),
           ("BLAST", r"BRIDGECREST|\bBLAST\b"), ("DTAOT", r"DT AUTO|\bDTAOT\b"), ("CMXS", r"CARMAX SELECT|\bCMXS\b"), ("CARMX", r"CARMAX AUTO|\bCARMX\b"),
           ("WOSAT", r"WORLD OMNI SELECT|\bWOSAT\b"), ("WOART", r"WORLD OMNI AUTO REC|\bWOART\b"), ("GMCAR", r"GM FINANCIAL CONSUMER|\bGMCAR\b"), ("CRVNA", r"CARVANA|\bCRVNA\b"),
           ("TAOT", r"TOYOTA AUTO REC|\bTAOT\b"), ("WLAKE", r"WESTLAKE|\bWLAKE\b"), ("GCAR", r"GLS AUTO|\bGCAR\b"), ("FCAT", r"FLAGSHIP|\bFCAT\b"),
           ("ACAR", r"AMERICAN CREDIT ACC|\bACAR\b"), ("CPS", r"CPS AUTO|CONSUMER PORTFOLIO|\bCPSART\b"), ("CAALT", r"CREDIT ACCEPTANCE|\bCAALT\b")]
ANY = re.compile("|".join(pattern for _, pattern in SHELVES), re.I)
SUBPRIME = ("SDART", "DRIVE", "EART", "AMCAR", "BLAST", "DTAOT", "ACAR", "GCAR", "WLAKE", "CPS", "FCAT")
PRIME = ("CARMX", "WOART", "GMCAR", "TAOT")
RENAMED = {"BLAST": "DTAOT"}          # Bridgecrest issued as DT Auto until 2023
TENORS = {"1 Mo": 1 / 12, "3 Mo": 0.25, "6 Mo": 0.5, "1 Yr": 1.0, "2 Yr": 2.0, "3 Yr": 3.0, "5 Yr": 5.0, "7 Yr": 7.0}


def fetch_quarter(quarter: str, folder: Path) -> bool:
    """Download one quarter's data set (about 450 MB), keep the auto ABS holdings and what describes them, delete the rest."""
    if (folder / f"{quarter}_holdings.tsv").exists():
        return True
    path = folder / f"{quarter}.zip"
    request = urllib.request.Request(SOURCE.format(quarter), headers={"User-Agent": os.environ["SEC_USER_AGENT"]})
    try:
        with urllib.request.urlopen(request, timeout=600) as reply, open(path, "wb") as out:
            while block := reply.read(1 << 22):
                out.write(block)
    except urllib.error.HTTPError:
        path.unlink(missing_ok=True)
        return False
    csv.field_size_limit(1 << 30)
    with zipfile.ZipFile(path) as z:
        find = lambda part: next(n for n in z.namelist() if part in n.upper())
        keep, holdings, reports = [], set(), set()
        with z.open(find("FUND_REPORTED_HOLDING")) as f:
            reader = csv.reader(io.TextIOWrapper(f, encoding="utf-8", errors="replace"), delimiter="\t", quoting=csv.QUOTE_NONE)
            head = next(reader)
            col = {c: i for i, c in enumerate(head)}
            for row in reader:
                if len(row) >= len(head) and (ANY.search(row[col["ISSUER_NAME"]]) or ANY.search(row[col["ISSUER_TITLE"]])):
                    keep.append(row); holdings.add(row[col["HOLDING_ID"]]); reports.add(row[col["ACCESSION_NUMBER"]])
        with open(folder / f"{quarter}_holdings.tsv", "w", newline="") as out:
            csv.writer(out, delimiter="\t").writerows([head] + keep)
        for part, key, wanted in (("DEBT_SECURITY.", "HOLDING_ID", holdings), ("SUBMISSION", "ACCESSION_NUMBER", reports), ("FUND_REPORTED_INFO", "ACCESSION_NUMBER", reports)):
            with z.open(find(part)) as f, open(folder / f"{quarter}_{part.strip('.').lower()}.tsv", "w", newline="") as out:
                reader = csv.reader(io.TextIOWrapper(f, encoding="utf-8", errors="replace"), delimiter="\t", quoting=csv.QUOTE_NONE)
                head = next(reader)
                i = head.index(key)
                writer = csv.writer(out, delimiter="\t")
                writer.writerow(head)
                writer.writerows(row for row in reader if len(row) > i and row[i] in wanted)
    path.unlink()
    return True


def name_security(name: pd.Series, title: pd.Series) -> pd.DataFrame:
    """Shelf, series and class as far as a fund's own description of the holding gives them."""
    text = (name.fillna("") + " | " + title.fillna("")).str.upper()
    shelf = pd.Series("", index=text.index)
    for label, pattern in SHELVES:
        shelf = shelf.mask((shelf == "") & text.str.contains(pattern, regex=True), label)
    found = text.str.extract(r"(20\d{2})\s*-\s*([A-Z]{0,2}\d{1,2}[A-Z]?|[A-Z])(?![A-Z0-9])")
    series = (found[0] + "-" + found[1].str.replace(r"(?<=\d)A$", "", regex=True)).where(found[0].notna())
    after = text.str.extract(r"20\d{2}\s*-\s*[A-Z]{0,2}\d{0,2}[A-Z]?\b(.*)$")[0].fillna("")
    end = after.str.extract(r"(?:CLASS|CL\.?|TRANCHE|SER(?:IES)?|,)?\s*\b([A-E])\s*-?\s*([1-4])?[AB]?\b\s*$")
    cls = (end[0] + end[1].fillna("")).where(end[0].notna())
    said = text.str.extract(r"\bCL(?:ASS)?\.?\s+([A-E])\s*-?\s*([1-4])?")
    cls = cls.fillna((said[0] + said[1].fillna("")).where(said[0].notna()))
    return pd.DataFrame({"shelf": shelf, "series": series, "class_seen": cls})


def holdings(folder: Path) -> pd.DataFrame:
    """One row per fund, month and security: face held, value and price, with the security's deal and class."""
    def read(part):
        return pd.concat([pd.read_csv(f, sep="\t", dtype=str, quoting=csv.QUOTE_NONE) for f in sorted(folder.glob(f"*_{part}.tsv"))], ignore_index=True)
    h, s, d, f = read("holdings"), read("submission"), read("debt_security"), read("fund_reported_info")
    h = h.merge(s[["ACCESSION_NUMBER", "REPORT_DATE", "FILING_DATE"]].drop_duplicates("ACCESSION_NUMBER"), on="ACCESSION_NUMBER", how="left")
    h = h.merge(f[["ACCESSION_NUMBER", "SERIES_ID"]].drop_duplicates("ACCESSION_NUMBER"), on="ACCESSION_NUMBER", how="left")
    h = h.merge(d[["HOLDING_ID", "MATURITY_DATE", "ANNUALIZED_RATE"]].drop_duplicates("HOLDING_ID"), on="HOLDING_ID", how="left")
    for column in ("BALANCE", "CURRENCY_VALUE", "ANNUALIZED_RATE"):
        h[column] = pd.to_numeric(h[column], errors="coerce")
    h["report"] = pd.to_datetime(h["REPORT_DATE"], errors="coerce", format="mixed")
    h["filed"] = pd.to_datetime(h["FILING_DATE"], errors="coerce", format="mixed")
    h = h[(h["UNIT"] == "PA") & (h["CURRENCY_CODE"] == "USD") & (h["BALANCE"] > 0) & h["report"].notna() & h["ISSUER_CUSIP"].str.len().eq(9)]
    h["fund"] = h["SERIES_ID"].fillna(h["ACCESSION_NUMBER"])
    h = h[h["filed"] == h.groupby(["fund", "report"])["filed"].transform("max")]          # a fund that filed twice for a month: the later filing
    h = pd.concat([h, name_security(h["ISSUER_NAME"], h["ISSUER_TITLE"])], axis=1)
    h = h[h["shelf"] != ""]
    # funds describe the same security differently: take the commonest reading of each security, and of each issuer for the deal
    commonest = lambda x: x.dropna().mode().iloc[0] if x.notna().any() else np.nan
    by_security = h.groupby("ISSUER_CUSIP").agg(series=("series", commonest), cls=("class_seen", commonest))
    by_issuer = h.assign(issuer=h["ISSUER_CUSIP"].str[:6]).groupby("issuer")["series"].agg(commonest)
    h["series"] = h["ISSUER_CUSIP"].map(by_security["series"]).fillna(h["ISSUER_CUSIP"].str[:6].map(by_issuer))
    h["cls"] = h["ISSUER_CUSIP"].map(by_security["cls"])
    g = h.groupby(["fund", "report", "ISSUER_CUSIP"], as_index=False).agg(shelf=("shelf", "first"), series=("series", "first"), cls=("cls", "first"), balance=("BALANCE", "sum"),
                                                                        value=("CURRENCY_VALUE", "sum"), coupon=("ANNUALIZED_RATE", "median"))
    g["price"] = 100 * g["value"] / g["balance"]
    g = g[(g["price"] > 40) & (g["price"] < 120)].rename(columns={"ISSUER_CUSIP": "cusip"})
    g["month"] = g["report"].dt.to_period("M").astype(str)
    g["key"] = g["shelf"] + " " + g["series"].fillna("")
    return g


def date_deals(g: pd.DataFrame, filed: dict[str, str], data_begin: str = "2020-01-31") -> pd.DataFrame:
    """Age of each deal at each report. A deal's start is the date its prospectus was filed; a deal with no public
    prospectus is dated a month before any fund first reports it, if that is after the data begin."""
    g = g.copy()
    g["issued"] = pd.to_datetime(g["key"].map(filed))
    first = g.groupby("key")["report"].min()
    g["issued"] = g["issued"].fillna(g["key"].map(first[first > pd.Timestamp(data_begin)] - pd.Timedelta(days=30)))
    g = g.dropna(subset=["issued", "cls"])
    g["age"] = ((g["report"] - g["issued"]).dt.days / 30.44).round().astype(int)
    g = g[g["age"] >= 0].copy()
    g["letter"] = g["cls"].str[0]
    g["cls"] = g["cls"].where(g["letter"] == "A", g["letter"])
    return g


def class_lives(g: pd.DataFrame, issued_before: str = "2023-01-01") -> pd.DataFrame:
    """When each shelf's classes usually start to pay down and when they are last seen, in months since issue.
    A fund holding a class sees its balance fall as the class is repaid, so the median balance across holders,
    relative to each holder's largest, shows when paying starts. Deals old enough to have run their course only."""
    old = g[g["issued"] < pd.Timestamp(issued_before)].copy()
    old["left"] = old["balance"] / old.groupby(["fund", "cusip"])["balance"].transform("max")
    rows = []
    for (shelf, cls), part in old.groupby(["shelf", "cls"]):
        seen = part.groupby("cusip").agg(last=("age", "max"), holders=("fund", "nunique"))
        seen = seen[seen["holders"] >= 2]
        if len(seen) < 4:
            continue
        by_age = part.groupby("age")["left"].median()[part.groupby("age").size() >= 5]
        begin = next((a for a in by_age.index if a > 0 and by_age[a] < 0.97), np.nan)
        end = float(seen["last"].median()) + 1.5             # funds report once a quarter, so the last sighting is early
        rows.append({"shelf": shelf, "cls": cls, "securities": len(seen), "begin": min(begin, end - 3) if begin == begin else end - 8, "end": end})
    lives = pd.DataFrame(rows)
    # a shelf too new to have run its course takes the lives of the same lender's earlier shelf
    for new_shelf, earlier in RENAMED.items():
        if new_shelf not in set(lives["shelf"]) and earlier in set(lives["shelf"]):
            lives = pd.concat([lives, lives[lives["shelf"] == earlier].assign(shelf=new_shelf, securities=0)], ignore_index=True)
    return lives


def remaining_life(age, begin, end):
    """Average life left, in years: before a class starts to pay, the middle of its paying window; after, half of what is left."""
    age, begin, end = np.asarray(age, float), np.asarray(begin, float), np.asarray(end, float)
    return np.where(age < begin, (begin + end) / 2 - age, np.maximum((end - age) / 2, 1.5)) / 12.0


def bond_yield(price, coupon, life):
    """Bond-equivalent yield (%) of a note paying its coupon (% a year) monthly and its principal at `life` years."""
    P, c, n = np.asarray(price, float), np.asarray(coupon, float) / 1200.0, 12 * np.asarray(life, float)
    r = np.maximum(c + (100 - P) / (100 * n), 1e-5)
    for _ in range(60):
        v = (1 + r) ** -n
        f = 100 * c * (1 - v) / r + 100 * v - P
        slope = 100 * c * (-(1 - v) / r ** 2 + n * v / (r * (1 + r))) - 100 * n * v / (1 + r)
        r = np.clip(r - f / slope, 1e-6, 0.05)
    return 200 * ((1 + r) ** 6 - 1)


def spreads(g: pd.DataFrame, lives: pd.DataFrame, month_end_curve: pd.DataFrame) -> pd.DataFrame:
    """One row per security and month: the median mark across funds, its yield and its spread over Treasuries (bp)."""
    g = g.merge(lives[["shelf", "cls", "begin", "end"]], on=["shelf", "cls"], how="inner")
    s = g.groupby(["cusip", "month"], as_index=False).agg(shelf=("shelf", "first"), key=("key", "first"), cls=("cls", "first"), letter=("letter", "first"), price=("price", "median"),
                                                          funds=("fund", "nunique"), coupon=("coupon", "median"), age=("age", "first"), begin=("begin", "first"), end=("end", "first"))
    s = s[(s["coupon"] > 0.05) & (s["coupon"] < 20) & (s["age"] <= s["end"] + 6)].copy()
    s["life"] = remaining_life(s["age"], s["begin"], s["end"])
    s = s[s["life"] > 0.12].copy()
    s["yield"] = bond_yield(s["price"], s["coupon"], s["life"])
    tenor = np.array(list(TENORS.values()))
    rates = month_end_curve[list(TENORS)].reindex(s["month"]).to_numpy(float)
    s["treasury"] = [np.interp(w, tenor, row) if not np.isnan(row).any() else np.nan for w, row in zip(s["life"], rates)]
    s["spread"] = 100 * (s["yield"] - s["treasury"])
    s = s.dropna(subset=["spread"])
    s = s[(s["spread"] > -150) & (s["spread"] < 1500)].copy()
    s["quarter"] = pd.PeriodIndex(s["month"], freq="M").asfreq("Q").astype(str)
    s["tier"] = np.where(s["shelf"].isin(SUBPRIME), "subprime", np.where(s["shelf"].isin(PRIME), "prime", "other"))
    return s.drop(columns=["begin", "end"])
