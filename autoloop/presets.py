"""Borrower-block settings measured from loan-level data (see run_autoloop_loan_level.py)."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from . import data
from .model import Params

MEASURED = Path(__file__).resolve().parent.parent / "outputs" / "autoloop_loan_level" / "measured.json"
BORROWER_FIELDS = ("entry_peak", "seasoning_peak", "cure", "default_rate", "prepay", "lgd0")


def measured() -> dict:
    return json.loads(MEASURED.read_text())


def tier(name: str, base: Params | None = None, price_links: bool = False) -> Params:
    """Params with the measured borrower block of one tier ('prime' or 'subprime')."""
    m = measured()
    values = {k: m["tiers"][name][k] for k in BORROWER_FIELDS}
    values["seasoning_peak"] = int(values["seasoning_peak"])
    values["repo_weights"] = _repo_weights(m["tiers"][name]["share_proceeds_within_0_1_2_3_months"])
    if price_links:
        values.update(omega=m["omega"], kappa=m["kappa"])
    return replace(base or Params(), **values)


def subprime_weight() -> float:
    """Average share of auto originations going to credit scores below 620 (New York Fed, 2004 on)."""
    return float(data.quarterly_outcomes()["subprime_share"].dropna().mean())


def blended(base: Params | None = None, price_links: bool = False) -> Params:
    """One borrower block for the whole market: the two tiers mixed by origination share.

    Levels (entry, prepayment) are mixed by share of loans. Rates that apply
    to delinquent or defaulted loans are mixed by each tier's share of
    delinquency, since subprime loans make up most of that pool.
    """
    m = measured()
    prime, sub = m["tiers"]["prime"], m["tiers"]["subprime"]
    w = subprime_weight()
    late = w * sub["entry_peak"] / (w * sub["entry_peak"] + (1 - w) * prime["entry_peak"])

    def mix(key: str, weight: float) -> float:
        return weight * sub[key] + (1 - weight) * prime[key]

    weights3 = [mix_list(prime["share_proceeds_within_0_1_2_3_months"], sub["share_proceeds_within_0_1_2_3_months"], late)]
    values = {
        "entry_peak": mix("entry_peak", w),
        "seasoning_peak": int(round(mix("seasoning_peak", late))),
        "cure": mix("cure", late),
        "default_rate": mix("default_rate", late),
        "prepay": mix("prepay", w),
        "lgd0": mix("lgd0", late),
        "repo_weights": _repo_weights(weights3[0]),
    }
    if price_links:
        values.update(omega=m["omega"], kappa=m["kappa"])
    return replace(base or Params(), **values)


def mix_list(a: list[float], b: list[float], weight_b: float) -> list[float]:
    return [weight_b * y + (1 - weight_b) * x for x, y in zip(a, b)]


def _repo_weights(shares: list[float]) -> tuple:
    """Timing of auction proceeds after charge-off, squeezed into the model's three monthly lags."""
    first, second, rest = shares[0], shares[1], sum(shares[2:])
    total = first + second + rest
    return (round(first / total, 3), round(second / total, 3), round(1 - round(first / total, 3) - round(second / total, 3), 3))


# ---- configurations for the calibration runs ---------------------------------------------

EVIDENCE = Path(__file__).resolve().parent.parent / "outputs" / "autoloop_evidence" / "evidence.json"
SIX_SERIES = ("price_gap", "entry", "default", "originations", "subprime_share", "delinquent_stock")
CHANNELS_OFF = {"size_x": 0.0, "size_s": 0.0, "pay_el": 0.0, "xi": 0.0}
CONFIGURATIONS = ("baseline", "evidence", "supply", "both", "condition")


def evidence() -> dict:
    return json.loads(EVIDENCE.read_text())


def configuration(name: str) -> dict:
    """Settings for cal.Fitter.build: a base Params plus what is held fixed from outside evidence.

    baseline  measured borrower rates; new channels off; repossession share at the earlier 10%
    evidence  how loan terms at origination move with prices and standards, how they affect delinquency,
              and the slowdown in exits from 2022, all fixed at values measured from loan-level data
    supply    used-vehicle supply fixed by past new sales enters the auction one for one;
              repossession share from published counts
    both      evidence and supply together
    condition supply, plus the borrower-condition index measured from loan-level filings as a driver
    """
    if name not in CONFIGURATIONS:
        raise ValueError(f"unknown configuration {name!r}")
    e = evidence()
    base = blended()
    settings = {"series": SIX_SERIES, "fixed": {**CHANNELS_OFF, "repo_frac": 0.25}}
    if name in ("evidence", "both"):
        terms = e["origination_pass_through"]

        def response(term: str, driver: str) -> float:
            """A measured response, or zero if it is within two standard errors of zero."""
            value, error = terms[term][driver], terms[term][driver + "_se"]
            return value if abs(value) > 2.0 * error else 0.0

        base = replace(
            base,
            ltv_el=e["loan_to_value_elasticity"],
            ltv_x=response("loan_to_value", "price_gap"), ltv_s=response("loan_to_value", "standards"),
            pti_x=response("payment_to_income", "price_gap"), pti_s=response("payment_to_income", "standards"),
        )
        settings["fixed"].update(
            size_x=response("loan_amount", "price_gap"),
            size_s=-response("loan_amount", "standards"),  # the model's sign: tighter standards, smaller loans
            pay_el=e["payment_burden_elasticity"],
        )
        settings["exit_shift"] = e["exit_log_change_from_2022"]
    if name == "condition":
        settings["condition"] = True
    if name in ("supply", "both", "condition"):
        settings["supply_pass_through"] = 1.0
        settings["fixed"]["repo_frac"] = e["repossession_share_of_auction_units"] / base.forced_share
        # with supply entering one for one the data can speak on the buyers' elasticity, so loosen its prior
        settings["priors"] = {"eps": (2.0, 1.0)}
    return {"base": base, **settings}
