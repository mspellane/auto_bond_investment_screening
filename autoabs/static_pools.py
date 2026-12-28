"""Read the static pool tables of a prospectus: each earlier deal's history, month by month.

Auto lenders print, in every prospectus, how each of their earlier securitised pools has performed: cumulative
net loss, lateness, pool factor and prepayment speed by months since issue, one column per deal. The layout
differs between lenders, but the tables share a shape: a heading row naming the deals, then one row per month.
This reads any such table straight from the filed HTML, keeping empty cells, so that a deal which has been
repaid, or has not yet reached a given month, is not confused with its neighbours.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
from lxml import html

# a deal heading: an optional shelf name (a prospectus can show two shelves side by side), the year, the series
DEAL = re.compile(r"(?:\b([A-Z][A-Za-z]{2,7})\s*)?(20\d{2})\s*[-–]\s*([A-Z]{0,2}\d{0,2}[A-Z]?)\b")
NUMBER = re.compile(r"^\(?-?[\d,]*\.?\d+\)?%?$")
# what a table measures, from the words in or just above its heading; the first match wins
METRICS = (
    ("cum_gross_loss", r"cumulative (?:static )?gross loss|gross cumulative loss|cumulative gross charge|cumulative default|cumulative gross liquidated"),
    ("cum_net_loss", r"cumulative (?:static )?net loss|net cumulative loss|cumulative net charge|net loss(?:es)? as a percent|cumulative loss|static net loss|cumulative net liquidated"),
    ("late_31_60", r"3[01]\s*[-–to ]+\s*(?:59|60)\s*day"),
    ("late_61_90", r"6[01]\s*[-–to ]+\s*(?:89|90)\s*day"),
    ("late_91_120", r"9[01]\s*[-–to ]+\s*(?:119|120)\s*day"),
    ("late_91_plus", r"9[01]\s*\+|over 90|more than 90|greater than 90|9[01]\s*or more|9[01]\s*days? and over|120\s*\+|over 120|121\s*\+"),
    ("late_61_plus", r"6[01]\s*\+|over 60|more than 60|greater than 60|6[01]\s*or more|60\+"),
    ("late_31_plus", r"3[01]\s*\+|over 30|more than 30|greater than 30|3[01]\s*or more|total delinquen"),
    ("note_factor", r"note factor"),
    ("pool_factor", r"pool factor"),
    ("abs_speed", r"prepayment|abs speed"),
)


def _grid(table) -> list[list[tuple[int, int, str]]]:
    """Each row as (first grid column, last grid column + 1, text), with column spans laid out."""
    rows = []
    for tr in table.iter("tr"):
        cells, at = [], 0
        for cell in tr:
            if cell.tag not in ("td", "th"):
                continue
            width = int(cell.get("colspan") or 1)
            text = re.sub(r"\s+", " ", cell.text_content().replace("\xa0", " ")).strip()
            cells.append((at, at + width, text))
            at += width
        if cells:
            rows.append(cells)
    return rows


def _metric(text: str) -> str | None:
    """What a caption says the table measures. A caption sits after the previous table's footnotes, so where
    several measures are named the one named last, nearest the table, is the caption's."""
    text = text.lower()
    best, at = None, -1
    for name, pattern in METRICS:
        for found in re.finditer(pattern, text):
            if found.end() > at:
                best, at = name, found.end()
    return best


def read(path: Path) -> pd.DataFrame:
    """Every month-by-deal table in the document: one row per deal, metric and month. Values are percentages."""
    tree = html.parse(str(path))
    out, previous = [], None
    for table in tree.iter("table"):
        rows = _grid(table)
        head = next((i for i, row in enumerate(rows[:12]) if sum(bool(DEAL.search(text)) for _, _, text in row) >= 2), None)
        if head is None:
            continue
        deals = []
        for a, b, text in rows[head]:
            found = DEAL.search(text)
            if found:
                deals.append((a, b, (found.group(1) or "").upper(), f"{found.group(2)}-{found.group(3)}"))
        # what the table measures: its own first rows, else the text just before it, else (a page that carries
        # on a table without repeating the caption) what the table before it measured
        inside = " ".join(text for row in rows[:head] for _, _, text in row)
        before = " ".join(t.strip() for t in table.xpath("preceding::text()[normalize-space()][position() <= 14]"))
        metric = _metric(inside) or _metric(before[-400:]) or (previous if re.search(r"table of contents\s*$", before.strip().lower()) else None)
        previous = metric
        if metric is None:
            continue
        found = 0
        for row in rows[head + 1:]:
            filled = [(a, b, text) for a, b, text in row if text and text != "%"]
            if not filled or not re.fullmatch(r"\d{1,3}", filled[0][2]):
                continue
            month = int(filled[0][2])
            for a, b, shelf, deal in deals:
                # the value is the number that sits under the deal's heading; lenders align it left, centre or right
                value = next((text for x, y, text in filled[1:] if NUMBER.match(text) and x < b + 1 and y > a - 1 and (x >= a - 1)), None)
                if value is not None:
                    number = float(value.strip("()%").replace(",", ""))
                    out.append({"shelf": shelf, "deal": deal, "metric": metric, "month": month, "value": -number if value.startswith("(") else number})
                    found += 1
    table = pd.DataFrame(out)
    if table.empty:
        return table
    return table.drop_duplicates(["shelf", "deal", "metric", "month"], keep="first").reset_index(drop=True)


def wide(table: pd.DataFrame) -> pd.DataFrame:
    """One row per shelf, deal and month, one column per metric."""
    return table.pivot_table(index=["shelf", "deal", "month"], columns="metric", values="value").reset_index()
