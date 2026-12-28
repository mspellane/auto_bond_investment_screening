"""Download the loan-level files the reviews read (SEC Form ABS-EE, Exhibit 102).

    SEC_USER_AGENT="<name and email>" python3 run_autoabs_fetch_tapes.py loan_files [--deal sdart_2026_1] [--as-of 2026-12-28]

For each deal it saves two files: the first the trust filed (the pool as it stood at issue) and the newest filed on or
before --as-of. For a deal that has just been issued they are the same file. The published reviews used the files as
of 28 December 2026. The files are large and are not kept in the repository.

The SEC asks automated requests to carry a contact string; it is read from the environment and never saved.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

from autoloop import loan_level

ROOT = Path(__file__).resolve().parent
DEALS = ROOT / "autoabs" / "deals"


def reviewed() -> list[str]:
    """Deals with terms entered in the repository."""
    return sorted(p.stem for p in DEALS.glob("*.json") if not p.stem.endswith(("_review", "_abs_tables")))


def fetch(deal: str, root: Path, as_of: str) -> tuple[Path, Path]:
    """The first loan-level file of a deal and the newest filed on or before `as_of`."""
    terms = json.loads((DEALS / f"{deal}.json").read_text())
    filings = [f for f in loan_level.list_filings(terms["cik"]) if f["filed"] <= as_of]
    if not filings:
        sys.exit(f"{terms['name']}: no loan-level file filed on or before {as_of}")
    paths = []
    for filing in (filings[0], filings[-1]):
        for attempt in range(3):
            try:
                paths.append(loan_level.fetch_month(filing, root / deal))
                break
            except Exception as error:      # network hiccups: wait and retry
                if attempt == 2:
                    sys.exit(f"{terms['name']} {filing['filed']}: failed after three tries ({error})")
                time.sleep(5 * (attempt + 1))
    return paths[0], paths[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folder", type=Path, help="where to save the files")
    parser.add_argument("--deal", choices=reviewed(), action="append", help="one deal; default is every deal in autoabs/deals")
    parser.add_argument("--as-of", default=dt.date.today().isoformat(), help="use the newest file filed on or before this date (YYYY-MM-DD)")
    args = parser.parse_args()
    for deal in args.deal or reviewed():
        first, latest = fetch(deal, args.folder, args.as_of)
        print(f"{deal}\n  at issue: {first}\n  latest:   {latest}" + ("   (the same file: the deal has not reported yet)" if first == latest else ""), flush=True)


if __name__ == "__main__":
    main()
