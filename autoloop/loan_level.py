"""Download and reduce public loan-level auto ABS data (SEC Form ABS-EE, Exhibit 102).

Each monthly file lists every loan in a deal. Files run to hundreds of
megabytes, so each is streamed, cut down to the fields the model needs and
saved as a small table; the XML itself is not kept.

The SEC requires automated clients to declare a contact in the User-Agent
header. It is read from the environment variable SEC_USER_AGENT.
"""
from __future__ import annotations

import gzip
import io
import json
import os
import time
import urllib.request
from pathlib import Path

import pandas as pd
from lxml import etree

# deal label -> (SEC identifier, credit tier)
DEALS = {
    "CarMax 2018-1": (1725618, "prime"),
    "CarMax 2022-1": (1899236, "prime"),
    "Santander Drive 2018-1": (1726794, "subprime"),
    "Santander Drive 2022-1": (1905242, "subprime"),
}

TEXT_FIELDS = ("assetNumber", "reportingPeriodEndingDate", "originationDate", "zeroBalanceEffectiveDate",
               "vehicleNewUsedCode", "zeroBalanceCode", "modificationTypeCode", "repossessedIndicator",
               "obligorCreditScore", "subvented")
NUMBER_FIELDS = ("originalLoanAmount", "originalLoanTerm", "originalInterestRatePercentage", "vehicleValueAmount",
                 "remainingTermToMaturityNumber", "reportingPeriodBeginningLoanBalanceAmount",
                 "reportingPeriodActualEndBalanceAmount", "currentDelinquencyStatus", "chargedoffPrincipalAmount",
                 "recoveredAmount", "repossessedProceedsAmount", "paymentExtendedNumber", "paymentToIncomePercentage",
                 "actualInterestCollectedAmount", "actualPrincipalCollectedAmount", "actualOtherCollectedAmount",
                 "otherPrincipalAdjustmentAmount")
FIELDS = TEXT_FIELDS + NUMBER_FIELDS


def _user_agent() -> str:
    agent = os.environ.get("SEC_USER_AGENT")
    if not agent:
        raise RuntimeError("set SEC_USER_AGENT to a contact string, as the SEC requires for automated access")
    return agent


def _open(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": _user_agent(), "Accept-Encoding": "gzip"})
    response = urllib.request.urlopen(request, timeout=180)
    if response.headers.get("Content-Encoding") == "gzip":
        return gzip.GzipFile(fileobj=response)
    return response


def list_filings(cik: int) -> list[dict]:
    """Every ABS-EE filing of a trust, oldest first, with the address of its loan-level file."""
    with _open(f"https://data.sec.gov/submissions/CIK{cik:010d}.json") as handle:
        recent = json.load(handle)["filings"]["recent"]
    filings = []
    for form, filed, accession in zip(recent["form"], recent["filingDate"], recent["accessionNumber"]):
        if form == "ABS-EE":
            filings.append({"cik": cik, "filed": filed, "accession": accession})
    return sorted(filings, key=lambda f: f["filed"])


def exhibit_url(filing: dict) -> str:
    """The loan-level exhibit is the largest XML file in the filing."""
    folder = f"https://www.sec.gov/Archives/edgar/data/{filing['cik']}/{filing['accession'].replace('-', '')}"
    with _open(f"{folder}/index.json") as handle:
        items = json.load(handle)["directory"]["item"]
    xml = [(int(i["size"] or 0), i["name"]) for i in items if i["name"].lower().endswith(".xml")]
    return f"{folder}/{max(xml)[1]}"


def parse_exhibit(stream) -> pd.DataFrame:
    """One row per loan with the fields in FIELDS; streamed, so memory stays small."""
    wanted = set(FIELDS)
    rows, row = [], {}
    for _, element in etree.iterparse(stream, events=("end",), huge_tree=True):
        tag = etree.QName(element).localname
        if tag in wanted:
            row[tag] = element.text
        elif tag == "assets":
            rows.append(row)
            row = {}
            element.clear()
            while element.getprevious() is not None:
                del element.getparent()[0]
    frame = pd.DataFrame(rows, columns=list(FIELDS))
    for column in NUMBER_FIELDS:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


def fetch_month(filing: dict, folder: Path, pause: float = 0.3) -> Path:
    """Download one monthly file, reduce it and save it; skipped if already there."""
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{filing['filed']}_{filing['accession']}.parquet"
    if target.exists():
        return target
    url = exhibit_url(filing)
    time.sleep(pause)
    with _open(url) as stream:
        frame = parse_exhibit(stream)
    frame["filed"] = filing["filed"]
    frame.to_parquet(target, index=False)
    time.sleep(pause)
    return target


def fetch_deal(label: str, root: Path) -> list[Path]:
    cik, _ = DEALS[label]
    folder = root / label.replace(" ", "_")
    paths = []
    for filing in list_filings(cik):
        for attempt in range(3):
            try:
                paths.append(fetch_month(filing, folder))
                break
            except Exception as error:  # network hiccups: wait and retry, then give up on this month
                if attempt == 2:
                    print(f"{label} {filing['filed']}: failed after three tries ({error})", flush=True)
                time.sleep(5 * (attempt + 1))
    return paths


def origination_deals() -> dict[str, int]:
    """Every CarMax and Santander Drive public auto deal since 2017, with its SEC identifier."""
    return json.loads((Path(__file__).resolve().parent / "origination_deals.json").read_text())


def fetch_first_month(label: str, cik: int, folder: Path) -> Path | None:
    """The first loan-level file of a deal: its loans as they stood at issuance."""
    target = folder / f"{label.replace(' ', '_')}.parquet"
    if target.exists():
        return target
    folder.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            first = list_filings(cik)[0]
            time.sleep(0.3)
            url = exhibit_url(first)
            time.sleep(0.3)
            with _open(url) as stream:
                frame = parse_exhibit(stream)
            frame["deal"] = label
            frame["filed"] = first["filed"]
            frame.to_parquet(target, index=False)
            return target
        except Exception as error:
            if attempt == 2:
                print(f"{label}: failed after three tries ({error})", flush=True)
            time.sleep(5 * (attempt + 1))
    return None


def vintage_deals() -> dict[str, dict]:
    """The first deal of each year from six public shelves, 2017-2026, where one was issued.

    name -> {lender, tier, vintage, cik}. One vintage a year, issued in the same season.
    """
    return json.loads((Path(__file__).resolve().parent / "vintage_deals.json").read_text())


def fetch_snapshots(label: str, cik: int, root: Path, ages=(6, 12, 18, 24, 30, 36, 42)) -> list[Path]:
    """A deal's monthly file at each of the given deal ages (months after its first file), where it exists.

    First deals of a year are issued in the same season, so the same deal age falls in the same
    calendar months for every vintage and seasonal swings in delinquency cancel in comparisons.
    """
    filings = list_filings(cik)
    first = pd.Timestamp(filings[0]["filed"])
    folder = root / label.replace(" ", "_")
    paths = []
    for age in ages:
        target = first + pd.DateOffset(months=age)
        nearest = min(filings, key=lambda f: abs((pd.Timestamp(f["filed"]) - target).days))
        if abs((pd.Timestamp(nearest["filed"]) - target).days) > 20:
            continue  # the deal is not that old yet, or has been paid off
        for attempt in range(3):
            try:
                paths.append(fetch_month(nearest, folder))
                break
            except Exception as error:
                if attempt == 2:
                    print(f"{label} at {age} months: failed after three tries ({error})", flush=True)
                time.sleep(5 * (attempt + 1))
    return paths


if __name__ == "__main__":
    import sys

    out = Path(sys.argv[1])
    if len(sys.argv) > 3 and sys.argv[2] == "--snapshots":
        # python -m autoloop.loan_level <folder> --snapshots <first-month folder> [k of n]:
        # the first file and six-monthly files of each year's first deal
        first_folder = Path(sys.argv[3])
        k, n = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (0, 1)
        for i, (name, deal) in enumerate(sorted(vintage_deals().items())):
            if i % n == k:
                start = time.time()
                first = fetch_first_month(name, deal["cik"], first_folder)
                done = fetch_snapshots(name, deal["cik"], out)
                print(f"{name}: {'first file ok' if first else 'FIRST FILE FAILED'}, {len(done)} later files in {time.time() - start:.0f}s", flush=True)
        sys.exit(0)
    if len(sys.argv) > 2 and sys.argv[2] == "--first-months":
        # python -m autoloop.loan_level <folder> --first-months [k of n]: one file per deal, optionally a share of the list
        k, n = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 1)
        for i, (name, cik) in enumerate(sorted(origination_deals().items())):
            if i % n == k:
                start = time.time()
                done = fetch_first_month(name, cik, out)
                print(f"{name}: {'ok' if done else 'FAILED'} in {time.time() - start:.0f}s", flush=True)
        sys.exit(0)
    for name in sys.argv[2:] or DEALS:
        start = time.time()
        files = fetch_deal(name, out)
        print(f"{name}: {len(files)} monthly files in {time.time() - start:.0f}s", flush=True)
