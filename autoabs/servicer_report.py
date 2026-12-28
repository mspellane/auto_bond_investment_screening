"""Read the monthly servicer reports that an auto ABS trust files with the SEC (Form 10-D, Exhibit 99.1).

Each report states what was collected on the loans in the month, how the cash was paid out, and where
the pool, the notes, the reserve account, delinquencies and losses stood afterwards. Rows are numbered
"{n} label | {n} | value ..." and are read here by label, so small changes in numbering do not matter.
"""
from __future__ import annotations

import html
import json
import re
import time
from pathlib import Path

import pandas as pd

NUMBER = re.compile(r"^\(?-?[\d,]+(\.\d+)?$")


def flatten(raw: str) -> str:
    text = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    text = re.sub(r"(?i)</tr>", "\n", text)
    text = re.sub(r"(?i)</td>|</th>", " | ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text).replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text)
    return re.sub(r"( ?\| ?)+", " | ", text)


def _value(token: str) -> float | None:
    token = token.strip()
    if token in ("—", "-", "–"):
        return 0.0
    if NUMBER.match(token):
        number = float(token.replace(",", "").replace("(", ""))
        return -number if token.startswith("(") else number
    return None


def rows(text: str) -> list[dict]:
    """Every numbered row: its number, label and the values that follow its last number marker."""
    tokens = [t.strip() for t in text.split(" | ")]
    found: dict[int, dict] = {}
    order = []
    for i, token in enumerate(tokens):
        labelled = re.match(r"^\{(\d+)\}\s+(.+)$", token)
        pure = re.match(r"^\{(\d+)\}$", token)
        if labelled:
            n = int(labelled.group(1))
            if n not in found:
                found[n] = {"n": n, "label": labelled.group(2), "values": []}
                order.append(n)
        elif pure:
            n = int(pure.group(1))
            if n not in found:
                label = tokens[i + 1] if i + 1 < len(tokens) and _value(tokens[i + 1]) is None else ""
                found[n] = {"n": n, "label": label, "values": []}
                order.append(n)
            values = []
            for nxt in tokens[i + 1:]:
                if "{" in nxt:
                    break
                number = _value(nxt)
                if number is not None:
                    values.append(number)
                elif nxt not in (")", "%", "") and values:
                    break
            found[n]["values"] = values   # the last marker of a row is followed by its total
    return [found[n] for n in order]


def _header(text: str, label: str) -> str:
    match = re.search(re.escape(label) + r":? \| ([\d/]+)", text)
    return match.group(1) if match else ""


def parse(raw: str) -> dict:
    """One report as named figures."""
    text = flatten(raw)
    table = rows(text)

    def first(pattern: str, count: int | None = None, which: int = 0) -> list[float]:
        hits = [r["values"] for r in table if re.search(pattern, r["label"], flags=re.I) and (count is None or len(r["values"]) == count)]
        return hits[which] if len(hits) > which else []

    def one(pattern: str, which: int = 0) -> float:
        values = first(pattern, which=which)
        return values[0] if values else float("nan")

    classes = re.findall(r"Class ([A-E](?:-\d)?) [\d.]+% Asset Backed Notes", text)
    classes = list(dict.fromkeys(classes))
    balance_rows = [r["values"] for r in table if len(r["values"]) == len(classes) + 1]
    labels = [r["label"] for r in table if len(r["values"]) == len(classes) + 1]
    by_label = dict(zip(labels, balance_rows))
    begin = next(v for k, v in by_label.items() if re.search("Beginning of period Note Balance", k, flags=re.I))
    end = next(v for k, v in by_label.items() if re.search("End of period Note Balance", k, flags=re.I))
    interest = {}
    for r in table:   # a class's first numbered row is its interest for the period; the second is any shortfall
        label = re.match(r"^Class ([A-E](?:-\d)?)$", r["label"])
        if label and label.group(1) not in interest and r["values"]:
            interest[label.group(1)] = r["values"][0]
    out = {
        "period_start": _header(text, "Collection Period Beginning"), "period_end": _header(text, "Collection Period Ending"),
        "previous_payment_date": _header(text, "Previous Payment/Close Date"), "payment_date": re.search(r"Payment Date \| ([\d/]+)", text).group(1),
        "pool_start": one("Beginning of period aggregate Principal Balance"), "payments_received": one(r"^Payments Received"),
        "repurchased": one(r"^Repurchased Receivables"), "defaulted": one(r"^Defaulted Receivables"),
        "other_principal_adjustments": one("Cram Down Losses and Other Principal Adjustments"),
        "pool_end": one("End of period aggregate Principal Balance"),
        "interest_collected": one("Interest collected on Receivables"), "net_liquidation_proceeds": one(r"^Net Liquidation Proceeds$"),
        "other_amounts": one("Other amounts received"), "reserve_excess": one("Reserve Account Excess Amount"),
        "reserve_draw": one("Reserve Account Draw Amount"), "available_funds": one("Total Available Funds"),
        "trustee_fees": sum(one(p) for p in ("Indenture Trustee Fee", "Owner Trustee Fee", "Asset Representations Reviewer Fee")),
        "servicing_fee": one(r"^Servicing$"), "administration_fee": one(r"^Administration$"),
        # older deals have fewer classes and so fewer of these steps
        "priority_principal": sum((first(f"^{k} Allocation of Principal", count=1) or [0.0])[0] for k in ("First", "Second", "Third", "Fourth", "Fifth")),
        "regular_principal": (first("^Regular Allocation of Principal", count=1) or [float("nan")])[0],
        "reserve_deposit": one("Reserve Account deposit"), "to_certificates": one("Distribution to Residual Interestholder"),
        "reserve_balance": one("End of period Reserve Account balance"),
        "target_overcollateralisation": one("Targeted Overcollateralization equal to"),
        "overcollateralisation": one("Overcollateralization amount at the end"),
        "loans": (first("Number of Receivables") or [float("nan")])[-1],
        "late_31_60": (first(r"^31-60 days") + [float("nan")] * 2)[1], "late_61_90": (first(r"^61-90 days") + [float("nan")] * 2)[1],
        "late_91_120": (first(r"^91-120 days") + [float("nan")] * 2)[1], "late_121_plus": (first(r"^121 \+ days") + [float("nan")] * 2)[1],
        "defaults_in_period": (first("Receivables becoming Defaulted Receivables during period") + [float("nan")] * 2)[1],
        "recoveries_in_period": (first("Net Liquidation Proceeds collected during period") + [float("nan")] * 2)[1],
        "net_loss_in_period": one("^Net losses during period"),
        "cumulative_net_loss": one(r"Cumulative Net losses since Cut-off Date \(end"),
    }
    for name, b, e in zip(classes, begin, end):
        out[f"balance_start_{name}"], out[f"balance_end_{name}"] = b, e
        out[f"interest_{name}"] = interest.get(name, float("nan"))
    return out


def fetch(cik: int, folder: Path, pause: float = 0.5) -> list[Path]:
    """Download Exhibit 99.1 of every Form 10-D a trust has filed. Needs SEC_USER_AGENT."""
    from autoloop.loan_level import _open

    folder.mkdir(parents=True, exist_ok=True)
    with _open(f"https://data.sec.gov/submissions/CIK{cik:010d}.json") as handle:
        recent = json.load(handle)["filings"]["recent"]
    paths = []
    for form, filed, accession in sorted(zip(recent["form"], recent["filingDate"], recent["accessionNumber"]), key=lambda f: f[1]):
        if form != "10-D":
            continue
        target = folder / f"{filed}.htm"
        if not target.exists():
            base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}"
            time.sleep(pause)
            with _open(f"{base}/index.json") as handle:
                names = [i["name"] for i in json.load(handle)["directory"]["item"]]
            exhibit = next(n for n in names if re.search(r"ex99.?1\.htm$", n, flags=re.I))
            time.sleep(pause)
            with _open(f"{base}/{exhibit}") as handle:
                target.write_bytes(handle.read())
        paths.append(target)
    return paths


def read_folder(folder: Path) -> pd.DataFrame:
    """All reports in a folder as one table, one row per payment date."""
    table = pd.DataFrame([parse(path.read_text(encoding="utf-8", errors="replace")) for path in sorted(folder.glob("*.htm"))])
    for column in ("period_start", "period_end", "previous_payment_date", "payment_date"):
        table[column] = pd.to_datetime(table[column], format="%m/%d/%Y")
    return table.sort_values("payment_date").reset_index(drop=True)
