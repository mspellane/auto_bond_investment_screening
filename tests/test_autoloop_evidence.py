"""Checks on the outside-evidence measurements and the pieces that use them."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import run_autoloop_evidence as ev
from autoloop import data, presets
from autoloop import stability as st
from autoloop.loan_level import DEALS, origination_deals
from autoloop.model import Params

OUT = Path(__file__).resolve().parent.parent / "outputs" / "autoloop_evidence"


def test_deal_list_covers_both_lenders_and_the_four_followed_deals():
    deals = origination_deals()
    assert len(deals) == 80 and all(isinstance(cik, int) for cik in deals.values())
    assert sum(name.startswith("CarMax") for name in deals) == 40
    for label in DEALS:   # the first-month file of each followed deal is found by this name
        issuer, series = label.rsplit(" ", 1)
        assert f"{ev.FIRST_FILE[issuer]}{series}".replace("_", " ") in deals


def test_least_squares_recovers_a_known_slope():
    rng = np.random.default_rng(0)
    x = rng.normal(size=400)
    y = 2.0 - 0.5 * x + 0.1 * rng.normal(size=400)
    plain = ev.ols(y, {"x": x})
    robust = ev.ols(y, {"x": x}, hac_lags=4)
    assert plain.loc["x", "coefficient"] == pytest.approx(-0.5, abs=0.02)
    assert robust.loc["x", "coefficient"] == pytest.approx(plain.loc["x", "coefficient"])
    assert 0.002 < robust.loc["x", "std_error"] < 0.02 and plain.attrs["r_squared"] > 0.9


def test_thin_and_shifted_quarters_are_left_out():
    terms = pd.DataFrame(
        {
            "issuer": ["CarMax", "CarMax", "CarMax", "Santander Drive", "Santander Drive"],
            "loans": [60000, 60000, 5000, 40000, 3000],
            "share_score_below_620": [0.15, 0.03, 0.15, 0.60, 0.60],
        }
    )
    kept = ev.usable_terms(terms)
    assert kept.index.tolist() == [0, 3]


def test_supply_is_fixed_by_earlier_sales():
    supply = data.used_supply()
    # the 2008-2011 collapse in new sales leaves few young used vehicles around 2012
    assert supply.loc["2012-06"] < supply.loc["2006-06"] - 0.1
    assert supply.loc["2012-06"] < supply.loc["2019-06"] - 0.1
    drivers = data.monthly_drivers()
    assert abs(drivers.loc[:"2019-12", "log_used_supply"].mean()) < 1e-9
    assert (drivers.loc[:"2021-12", "slow_exits"] == 0).all() and (drivers.loc["2022-01":, "slow_exits"] == 1).all()


def test_saved_evidence_is_consistent():
    e = json.loads((OUT / "evidence.json").read_text())
    terms = e["origination_pass_through"]
    # larger loans and heavier payments at high prices, but a lower loan-to-value
    assert terms["loan_amount"]["price_gap"] > 0 > terms["loan_to_value"]["price_gap"]
    assert terms["payment_to_income"]["price_gap"] > 0
    # loan amount = vehicle value x loan-to-value, so the responses add up
    assert terms["loan_amount"]["price_gap"] == pytest.approx(
        terms["vehicle_value"]["price_gap"] + terms["loan_to_value"]["price_gap"], abs=0.03)
    low, high = e["price_per_log_supply_range"]
    assert high < e["price_per_log_supply"] < low < 0
    # recoveries follow the price now against the price at origination, as the model's form says
    for key in ("recovery_per_price_gap", "recovery_per_price_gap_at_origination"):
        r = e[key]
        assert abs(r["coefficient"] - r["model_form"]) < 2 * r["std_error"]
    saved = pd.read_csv(OUT / "price_gap_at_origination_by_deal.csv", index_col=0)["price_gap_at_origination"]
    table = ev.recovery_regression(Path("outputs/autoloop_loan_level/severity_by_quarter.csv"), saved)
    assert table.loc["price_gap", "coefficient"] == pytest.approx(e["recovery_per_price_gap"]["coefficient"])


def test_threshold_search_agrees_with_plain_bisection():
    from dataclasses import replace

    from autoloop.model import Model

    base = Params()
    fast = st.threshold(base, "theta1", 0.0, 500.0)
    low, high = 0.0, 8.0
    while high - low > 1e-3:
        mid = 0.5 * (low + high)
        if st.analyse(Model(replace(base, theta1=mid))).spectral_radius >= 1.0:
            high = mid
        else:
            low = mid
    assert fast == pytest.approx(high, abs=0.01)
    assert st.threshold(base, "repo_share", 0.0, 0.39) is None      # never a runaway on its own
    assert st.threshold(replace(base, theta1=fast + 0.2), "repo_share", 0.0, 0.39) == 0.0   # already past it


# ---- the vintage check ---------------------------------------------------------------------

def test_vintage_deal_list():
    from autoloop.loan_level import vintage_deals

    deals = vintage_deals()
    lenders = {d["lender"] for d in deals.values()}
    assert lenders == {"Santander Drive", "Drive", "AmeriCredit", "CarMax", "GM Financial", "World Omni"}
    assert all(d["tier"] in ("prime", "subprime") and 2017 <= d["vintage"] <= 2026 and d["cik"] > 0 for d in deals.values())
    assert len({(d["lender"], d["vintage"]) for d in deals.values()}) == len(deals)   # one deal a year per lender


def test_seasonal_pattern_is_lowest_at_tax_refund_time():
    import run_autoloop_vintage_check as vc

    seasonal = vc.seasonal_factors(Path("outputs/autoloop_loan_level/rates_by_month.csv"))
    assert list(seasonal.index) == list(range(1, 13)) and set(seasonal.columns) == {"prime", "subprime"}
    for tier in seasonal:
        assert np.log(seasonal[tier]).mean() == pytest.approx(0.0, abs=1e-9)
        assert seasonal[tier].idxmin() in (3, 4) and seasonal[tier].idxmax() in (12, 1)
        assert 0.8 < seasonal[tier].min() < 0.95 < 1.03 < seasonal[tier].max() < 1.2


def _counts(rate_by_year: dict, deal_shift: dict | None = None) -> pd.DataFrame:
    """Made-up snapshots for one prime lender: 30+ day lateness set by calendar year and by deal."""
    rows = []
    for vintage in range(2017, 2025):
        for age in (6, 12, 18, 24):
            month = pd.Period(f"{vintage}-01", "M") + age
            for band, base in (("620-659", 0.04), ("740 and over", 0.004)):
                rate = base * (1 + age / 24) * rate_by_year[month.year] * (deal_shift or {}).get(vintage, 1.0)
                rows.append({"issuer": "World Omni", "tier": "prime", "vintage": vintage, "age": age, "period": month, "band": band,
                             "reported_in_days": True, "loans_at_issue": 60000, "open": 50000, "late30": round(50000 * rate),
                             "late60": round(25000 * rate), "charged_off": round(600 * age / 6)})
    return pd.DataFrame(rows)


def test_vintage_comparison_recovers_known_effects():
    import run_autoloop_vintage_check as vc

    flat = pd.DataFrame({"prime": 1.0, "subprime": 1.0}, index=range(1, 13))
    by_year = {y: 1.0 for y in range(2017, 2021)} | {2021: 0.7, 2022: 1.0, 2023: 1.1, 2024: 1.2, 2025: 1.3, 2026: 1.4}
    rates = vc.standardise(_counts(by_year, {2024: 1.25}), flat)
    assert rates["comparable"].all()
    cell = rates.set_index(["vintage", "age"])["late30_vs_normal"]
    assert cell[(2018, 12)] == pytest.approx(1.0, abs=0.02)          # a pre-pandemic deal sits on the norm
    assert cell[(2022, 12)] == pytest.approx(1.1, abs=0.02)          # read in January 2023
    assert cell[(2024, 12)] == pytest.approx(1.3 * 1.25, abs=0.03)   # the weaker deal, read in January 2025
    usable = rates.assign(model_vs_normal=1.0)
    years = vc.by_year(usable)
    assert years.loc[2021, "average"] == pytest.approx(0.7, abs=0.02) and years.loc[2025, "average"] > years.loc[2023, "average"]
    year_effect, deal_effect = vc.deal_and_date_effects(usable)
    assert year_effect[2025] / year_effect[2023] == pytest.approx(1.3 / 1.1, abs=0.03)
    assert deal_effect.loc[2024, "World Omni"] / deal_effect.loc[2023, "World Omni"] == pytest.approx(1.25, abs=0.03)

    # a month-of-year pattern is taken out before comparing
    seasonal = flat.copy()
    seasonal.loc[7] = 1.2
    adjusted = vc.standardise(_counts(by_year), seasonal).set_index(["vintage", "age"])
    assert adjusted.loc[(2018, 6), "late30"] == pytest.approx(adjusted.loc[(2018, 6), "late30_unadjusted"] / 1.2)

    # CarMax deals from 2025 hold a different selection of borrowers and are set aside
    carmax = _counts(by_year).assign(issuer="CarMax")
    carmax.loc[carmax["vintage"] == 2024, "vintage"] = 2025
    assert not vc.standardise(carmax, flat).query("vintage == 2025")["comparable"].any()
