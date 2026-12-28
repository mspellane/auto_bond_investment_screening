"""Loan-level measurement: parsing, month-to-month moves and charge-off accounting, on small made-up data."""
import io

import numpy as np
import pandas as pd
import pytest

from autoloop import loan_level as ll
from autoloop import loan_transitions as lt

XML = b"""<?xml version="1.0"?>
<assetData xmlns="http://www.sec.gov/edgar/document/absee/autoloan/assetdata">
 <assets><assetNumber>A1</assetNumber><reportingPeriodEndingDate>01-31-2020</reportingPeriodEndingDate>
  <originationDate>06/2019</originationDate><originalLoanAmount>20000.00</originalLoanAmount>
  <currentDelinquencyStatus>0</currentDelinquencyStatus><repossessedIndicator>false</repossessedIndicator>
  <reportingPeriodActualEndBalanceAmount>18000.00</reportingPeriodActualEndBalanceAmount><ignored>x</ignored></assets>
 <assets><assetNumber>A2</assetNumber><reportingPeriodEndingDate>01-31-2020</reportingPeriodEndingDate>
  <originationDate>01/2019</originationDate><originalLoanAmount>15000.00</originalLoanAmount>
  <currentDelinquencyStatus>45</currentDelinquencyStatus><zeroBalanceCode>4</zeroBalanceCode></assets>
</assetData>"""


def _panel(rows):
    frame = pd.DataFrame(rows, columns=["assetNumber", "month", "days", "code", "balance", "charged", "recovered", "repo", "proceeds"])
    return pd.DataFrame(
        {
            "assetNumber": frame["assetNumber"],
            "reportingPeriodEndingDate": [pd.Period(m, "M").end_time.strftime("%m-%d-%Y") for m in frame["month"]],
            "originationDate": "06/2019",
            "currentDelinquencyStatus": frame["days"].astype(float),
            "zeroBalanceCode": frame["code"],
            "reportingPeriodActualEndBalanceAmount": frame["balance"].astype(float),
            "chargedoffPrincipalAmount": frame["charged"].astype(float),
            "recoveredAmount": frame["recovered"].astype(float),
            "repossessedIndicator": frame["repo"],
            "repossessedProceedsAmount": frame["proceeds"].astype(float),
            "originalLoanAmount": 20000.0,
            "vehicleValueAmount": 22000.0,
        }
    )


@pytest.fixture
def panel(tmp_path):
    n = None
    rows = [
        # A: current, goes delinquent, cures
        ("A", "2020-01", 0, n, 10000, 0, 0, "false", 0), ("A", "2020-02", 35, n, 10000, 0, 0, "false", 0), ("A", "2020-03", 0, n, 9800, 0, 0, "false", 0),
        # B: delinquent, charged off, recoveries arrive later; the charge-off amount is reported twice
        ("B", "2020-01", 40, n, 8000, 0, 0, "false", 0), ("B", "2020-02", 70, n, 8000, 0, 0, "false", 0),
        ("B", "2020-03", 100, "4", 0, 8000, 0, "true", 0), ("B", "2020-04", 130, "4", 0, 8000, 3000, "true", 3000), ("B", "2020-05", 160, "4", 0, 0, 1000, "true", 0),
        # C: current, prepays
        ("C", "2020-01", 0, n, 5000, 0, 0, "false", 0), ("C", "2020-02", 0, "1", 0, 0, 0, "false", 0),
        # D: a month is missing, so the move across the gap is not counted
        ("D", "2020-01", 0, n, 7000, 0, 0, "false", 0), ("D", "2020-03", 0, n, 6800, 0, 0, "false", 0),
    ]
    folder = tmp_path / "deal"
    folder.mkdir()
    _panel(rows).to_parquet(folder / "all.parquet", index=False)
    return lt.load_deal(folder)


def test_exhibit_parser_keeps_wanted_fields_only():
    frame = ll.parse_exhibit(io.BytesIO(XML))
    assert list(frame.columns) == list(ll.FIELDS) and len(frame) == 2
    assert frame.loc[0, "assetNumber"] == "A1" and frame.loc[0, "originalLoanAmount"] == 20000.0
    assert frame.loc[1, "currentDelinquencyStatus"] == 45 and frame.loc[1, "zeroBalanceCode"] == "4"
    assert np.isnan(frame.loc[0, "chargedoffPrincipalAmount"])


def test_downloader_requires_a_declared_contact(monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    with pytest.raises(RuntimeError):
        ll.list_filings(1725618)


def test_conditions_and_ages(panel):
    by = panel.set_index(["assetNumber", "month"])["condition"]
    assert by[("A", pd.Period("2020-02", "M"))] == lt.DELINQUENT and by[("A", pd.Period("2020-03", "M"))] == lt.CURRENT
    assert by[("B", pd.Period("2020-03", "M"))] == lt.CHARGED_OFF and by[("C", pd.Period("2020-02", "M"))] == lt.PAID
    assert panel[panel["assetNumber"] == "A"]["age"].tolist() == [7, 8, 9]


def test_moves_between_conditions(panel):
    moves = lt.transitions(panel)
    assert len(moves) == 5                                   # A twice, B twice, C once; D's gap is dropped
    rates = lt.rates_by(moves, "month")
    january = rates.loc[pd.Period("2020-01", "M")]
    assert january["loans_current"] == 2 and january["entry"] == 0.5 and january["prepay"] == 0.5
    february = rates.loc[pd.Period("2020-02", "M")]
    assert february["loans_delinquent"] == 2 and february["cure"] == 0.5 and february["default"] == 0.5


def test_charge_off_accounting(panel):
    off = lt.charge_offs(panel)
    assert list(off.index) == ["B"]
    row = off.loc["B"]
    assert row["balance_before"] == 8000 and row["recovered"] == 4000
    assert row["net_loss"] == 4000                           # not inflated by the repeated charge-off amount
    assert bool(row["repossessed"]) and row["months_delinquent_to_charge_off"] == 2 and row["months_delinquent_to_proceeds"] == 3
    assert row["months_of_recovery_observed"] == 2
    assert lt.seasoned_losses(off, months=12).empty and len(lt.seasoned_losses(off, months=2)) == 1
