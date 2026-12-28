"""Checks on the auto ABS deal code: the waterfall, the servicer-report reader, the loan-pool engine and scenarios."""
import json

import numpy as np
import pandas as pd
import pytest

from autoabs import collateral, deal as deals, pool as pl, scenario, servicer_report as sr, waterfall

DEAL = "sdart_2026_1"


@pytest.fixture(scope="module")
def deal():
    return deals.load(DEAL)


@pytest.fixture(scope="module")
def rates():
    return pl.Rates.load("subprime")


# ---- deal terms and waterfall ----------------------------------------------------------------

def test_deal_terms_add_up(deal):
    assert deal.note_balance == pytest.approx(1_893_570_000)
    assert 1 - deal.note_balance / deal.pool_balance_cutoff == pytest.approx(0.022, abs=0.0001)   # initial overcollateralisation
    assert deal.reserve_required == pytest.approx(19_361_667.16, abs=0.01)
    assert deal.target_oc(1_435_275_388.12) == pytest.approx(91_110_885.98, abs=0.01)             # as a servicer report states it
    assert sum(p["balance"] for p in deal.prospectus_assumptions["pools"]) == pytest.approx(deal.pool_balance_cutoff, abs=0.01)


def test_waterfall_reproduces_the_prospectus_tables(deal):
    assumed = deal.with_coupons(deal.prospectus_assumptions["coupons"])
    fees = deal.prospectus_assumptions["trustee_fees_monthly"]
    tables = json.loads((deals.DEALS / f"{DEAL}_abs_tables.json").read_text())
    cells = 0
    for j, speed in enumerate(tables["A-2"]["abs_speeds_pct"]):
        cash = collateral.abs_speed(deal, speed / 100.0)
        to_call = waterfall.run(assumed, cash, exercise_call=True, trustee_fees_monthly=fees)
        to_maturity = waterfall.run(assumed, cash, exercise_call=False, trustee_fees_monthly=fees)
        for c in deal.classes:
            table = tables[c.name]
            share = 100.0 * to_call.balance[c.name] / c.balance
            for date, row in table["percent_outstanding"].items():
                if date != "Closing Date":
                    when = pd.Timestamp(date)
                    ours = float(share.get(when, 0.0)) if when <= share.index[-1] else 0.0
                    assert ours == pytest.approx(row[j], abs=0.0051), (c.name, speed, date)
                    cells += 1
            assert round(to_call.summary().loc[c.name, "average_life_years"], 2) == pytest.approx(table["wal_to_call"][j], abs=0.0051)
            assert round(to_maturity.summary().loc[c.name, "average_life_years"], 2) == pytest.approx(table["wal_to_maturity"][j], abs=0.0051)
    assert cells == 1980


def test_waterfall_reproduces_the_servicer_reports(deal):
    import run_autoabs_replay as replay

    reports = pd.read_csv(f"data/autoabs_public/{DEAL}_servicer_reports.csv", parse_dates=["payment_date", "previous_payment_date"])
    _, gap = replay.replay(deal, reports)
    assert len(reports) >= 10 and gap.abs().to_numpy().max() < 0.05   # dollars, on figures in the millions


def _collateral(deal, pool_path, collections):
    start = np.concatenate([[deal.pool_balance_cutoff], pool_path[:-1]])
    return pd.DataFrame({"collections": collections, "pool_start": start, "pool_end": pool_path})


def test_cash_is_conserved_and_losses_fall_on_the_lowest_class_first(deal):
    # a pool that loses 40% of its balance in the first year and then pays down
    months = 60
    pool = deal.pool_balance_cutoff * np.concatenate([np.linspace(0.95, 0.45, 12), np.linspace(0.43, 0.0, months - 12)])
    paid = -np.diff(np.concatenate([[deal.pool_balance_cutoff], pool]))
    collections = np.where(np.arange(months) < 12, 0.25 * paid, paid) + 0.01 * pool
    result = waterfall.run(deal, _collateral(deal, pool, collections), exercise_call=False)
    p = result.periods
    paid_out = p["trustee_fees"] + p["servicing_fees"] + result.interest.sum(axis=1) + result.principal.sum(axis=1) + p["to_certificates"]
    reserve_change = p["reserve_balance"].diff().fillna(p["reserve_balance"].iloc[0] - deal.reserve_required)
    assert (paid_out + reserve_change).to_numpy() == pytest.approx(p["collections"].to_numpy(), abs=0.01)
    losses = result.summary()["principal_loss_pct"]
    assert losses["E"] == pytest.approx(1.0) and losses["A-2"] == pytest.approx(0.0, abs=1e-9)
    order = [losses[c.name] for c in deal.classes]
    assert all(a <= b + 1e-9 for a, b in zip(order, order[1:]))            # each class loses no more than the one below it
    # once the senior notes exceed the pool, cash goes to repaying them before junior interest is paid
    short = result.periods["priority_principal"] > 0
    assert short.any() and result.shortfall["E"].iloc[-1] > 0
    assert (result.periods["reserve_draw"] > 0).any() and result.periods["reserve_balance"].min() == pytest.approx(0.0, abs=0.01)


def test_overcollateralisation_builds_to_its_target_then_cash_is_released(deal):
    cash = collateral.abs_speed(deal, 0.015)
    result = waterfall.run(deal, cash, exercise_call=True)
    p = result.periods
    assert p["overcollateralisation"].iloc[0] < p["target_overcollateralisation"].iloc[0]
    reached = p.index[(p["overcollateralisation"] >= p["target_overcollateralisation"] - 0.01).to_numpy()]
    assert len(reached) > 0 and p.loc[: reached[0], "to_certificates"].iloc[:-1].sum() == pytest.approx(0.0, abs=0.01)
    assert p.loc[reached[0]:, "to_certificates"].sum() > 0
    assert result.called is not None and result.balance.iloc[-1].sum() == pytest.approx(0.0, abs=0.01)
    assert p["pool_end"].iloc[-1] <= deal.cleanup_call_pct * deal.pool_balance_cutoff


def test_a_run_can_start_part_way_through(deal):
    cash = collateral.abs_speed(deal, 0.015)
    whole = waterfall.run(deal, cash, exercise_call=True)
    k = 10
    later = waterfall.run(deal, cash.iloc[k:].reset_index(drop=True), exercise_call=True,
                          note_balances=whole.balance.iloc[k - 1].to_dict(), reserve_start=float(whole.periods["reserve_balance"].iloc[k - 1]),
                          first_payment_date=whole.balance.index[k], previous_payment_date=whole.balance.index[k - 1])
    assert later.balance.to_numpy() == pytest.approx(whole.balance.iloc[k:].to_numpy(), abs=0.01)
    assert later.interest.to_numpy() == pytest.approx(whole.interest.iloc[k:].to_numpy(), abs=0.01)


# ---- servicer reports -------------------------------------------------------------------------

def test_report_rows_are_read_by_label():
    text = ("Class A-1 3.909% Asset Backed Notes | {1} Beginning of period aggregate Principal Balance | {1} | 1,936,166,715.66 | "
            "{23} Net Liquidation Proceeds | {23} | (9,588.99 | ) | {35} | Servicing | 4,840,416.79 | — | — | 4,840,416.79 | {35} | 4,840,416.79 | "
            "{79} 31-60 days | {79} | 5,221 | 125,908,146.36 | 8.77 | % |")
    rows = {r["label"]: r["values"] for r in sr.rows(text)}
    assert rows["Beginning of period aggregate Principal Balance"] == [1936166715.66]
    assert rows["Net Liquidation Proceeds"] == [-9588.99]           # brackets mean negative
    assert rows["Servicing"] == [4840416.79]                         # the figure after the row's last marker is its total
    assert rows["31-60 days"] == [5221.0, 125908146.36, 8.77]


def test_saved_reports_are_consistent():
    for year in (2022, 2024, 2025, 2026):
        r = pd.read_csv(f"data/autoabs_public/sdart_{year}_1_servicer_reports.csv")
        assert (r["pool_start"].iloc[1:].to_numpy() == pytest.approx(r["pool_end"].iloc[:-1].to_numpy(), abs=0.01))
        moved = r["pool_start"] - r["payments_received"] - r["defaulted"].fillna(0) - r["repurchased"].fillna(0) - r["other_principal_adjustments"].fillna(0)
        assert moved.to_numpy() == pytest.approx(r["pool_end"].to_numpy(), abs=1.0)
        assert r["cumulative_net_loss"].is_monotonic_increasing or year == 2022   # late recoveries can exceed late defaults


# ---- the loan-pool engine ---------------------------------------------------------------------

def _pool(balance=1e9, late=0.0):
    ages = np.array([3, 3, 12, 24, 40])
    weights = np.array([0.3, 0.3, 0.2, 0.15, 0.05])
    return pl.Pool(age=ages, remaining=np.array([70, 66, 60, 48, 30]), rate=np.full(5, 0.18), current=balance * weights * (1 - late),
                   early=balance * weights * late, serious=np.zeros(5), quality=np.ones(5), exposure=np.zeros(5), as_of=pd.Period("2026-01", "M"))


def test_pool_balances_and_cash_reconcile(rates):
    flows = pl.project(_pool(), rates, pl.Paths.flat(96))
    moved = flows["pool_start"] - flows["scheduled_principal"] - flows["prepayments"] - flows["defaults"]
    assert moved.to_numpy() == pytest.approx(flows["pool_end"].to_numpy(), rel=1e-9, abs=1.0)
    assert flows["collections"].to_numpy() == pytest.approx((flows["interest"] + flows["scheduled_principal"] + flows["prepayments"] + flows["recoveries"]).to_numpy())
    assert flows["pool_end"].iloc[-1] < 1e-3 * 1e9                      # the pool has run off
    assert flows["defaults"].iloc[:2].sum() < 0.002 * 1e9 < flows["defaults"].iloc[4:8].sum()   # a new pool has no charge-offs at first
    recovered, lost = flows["recoveries"].sum(), flows["net_loss"].sum()
    assert lost == pytest.approx(flows["defaults"].sum() - recovered)
    assert 0.40 < lost / flows["defaults"].sum() < 0.65                 # the measured loss share on charge-off
    assert 0.10 < flows["defaults"].sum() / 1e9 < 0.30                  # subprime lifetime defaults


def test_a_loan_with_no_risk_pays_off_on_schedule(rates):
    from dataclasses import replace

    safe = replace(rates, entry_by_age=np.zeros(85), prepay_by_age=np.zeros(85))
    pool = pl.Pool(age=np.array([0]), remaining=np.array([60]), rate=np.array([0.12]), current=np.array([10000.0]), early=np.zeros(1),
                   serious=np.zeros(1), quality=np.ones(1), exposure=np.zeros(1), as_of=pd.Period("2026-01", "M"))
    flows = pl.project(pool, safe, pl.Paths.flat(60))
    payment = 10000.0 * 0.01 / (1 - 1.01 ** -60)
    assert (flows["interest"] + flows["scheduled_principal"]).to_numpy() == pytest.approx(np.full(60, payment), rel=1e-9)
    assert flows["pool_end"].iloc[-1] == pytest.approx(0.0, abs=1e-6) and flows["defaults"].sum() == 0.0


def test_pool_responds_to_conditions_as_described(rates):
    months = 84
    base = pl.project(_pool(), rates, pl.Paths.flat(months))
    zero = np.zeros(months)
    more_late = pl.project(_pool(), rates, pl.Paths(zero, zero, np.full(months, 0.3), zero))
    assert more_late["defaults"].sum() > 1.15 * base["defaults"].sum()
    # slower exits: more loans sit late, but charge-offs barely change
    slow = pl.project(_pool(), rates, pl.Paths(zero, zero, zero, zero, exit_shift=np.full(months, -0.3)))
    late = lambda f: (f["late_balance"] / f["pool_end"]).iloc[12:36].mean()
    assert late(slow) > 1.2 * late(base)
    assert slow["defaults"].sum() == pytest.approx(base["defaults"].sum(), rel=0.08)
    # lower used-vehicle prices, and loans made when prices were high, both cut recoveries
    cheap = pl.project(_pool(), rates, pl.Paths(np.full(months, -0.2), zero, zero, zero))
    assert cheap["defaults"].sum() == pytest.approx(base["defaults"].sum()) and cheap["net_loss"].sum() > 1.1 * base["net_loss"].sum()
    from dataclasses import replace

    exposed = pl.project(replace(_pool(), exposure=np.full(5, 0.2)), rates, pl.Paths.flat(months))
    assert exposed["net_loss"].sum() == pytest.approx(cheap["net_loss"].sum(), rel=1e-9)
    # this deal's own levels
    worse = pl.project(_pool(), rates, pl.Paths.flat(months), pl.Servicing(entry=1.3, severity=0.05))
    assert worse["defaults"].sum() > 1.15 * base["defaults"].sum()
    assert worse["net_loss"].sum() / worse["defaults"].sum() == pytest.approx(base["net_loss"].sum() / base["defaults"].sum() + 0.05, abs=0.01)


def test_recoveries_still_arriving_are_carried_forward(rates):
    seasoned = _pool(late=0.15)
    without = pl.project(seasoned, rates, pl.Paths.flat(36))
    with_pipeline = pl.project(seasoned, rates, pl.Paths.flat(36), recent_defaults=np.full(12, 10e6))
    extra = with_pipeline["recoveries"].sum() - without["recoveries"].sum()
    assert 0.5e6 < extra < 0.5 * 120e6                                   # part of the recovery on 120m of past charge-offs is still to come
    assert (with_pipeline["recoveries"] - without["recoveries"]).iloc[0] > (with_pipeline["recoveries"] - without["recoveries"]).iloc[12] >= 0
    assert with_pipeline["defaults"].to_numpy() == pytest.approx(without["defaults"].to_numpy())


def test_deal_levels_are_recovered_from_its_own_history(rates):
    true = pl.Servicing(entry=1.25, severity=0.04, prepay=0.8, interest_on_late=0.4)
    pool, paths = _pool(), pl.Paths.flat(30)
    flows = pl.project(pool, rates, paths, true)
    actual = pd.DataFrame({"pool_factor": flows["pool_end"] / pool.balance, "cum_default": flows["defaults"].cumsum() / pool.balance,
                           "cum_net_loss": flows["net_loss"].cumsum() / pool.balance, "interest": flows["interest"]})
    found = scenario.calibrate_deal(pool, rates, paths, actual, 14)
    assert found.entry == pytest.approx(1.25, abs=0.02) and found.prepay == pytest.approx(0.8, abs=0.02)
    assert found.severity == pytest.approx(0.04, abs=0.01) and found.interest_on_late == pytest.approx(0.4, abs=0.03)
    ahead = pl.project(pool, rates, paths, found)
    assert ahead["net_loss"].sum() == pytest.approx(flows["net_loss"].sum(), rel=0.02)   # and they project the rest of the deal


# ---- scenarios --------------------------------------------------------------------------------

def test_borrower_condition_paths():
    rng = np.random.default_rng(0)
    quiet = dict(noise_sd=0.0)
    fades = scenario.condition_path(0.4, 84, "fades", rng, **quiet)
    persists = scenario.condition_path(0.4, 84, "persists", rng, **quiet)
    worsens = scenario.condition_path(0.4, 84, "worsens", rng, **quiet)
    assert fades[17] == pytest.approx(0.2) and fades[-1] < 0.02          # halves every eighteen months
    assert (persists == 0.4).all()
    assert worsens[11] == pytest.approx(0.5) and worsens[23] == pytest.approx(0.6) and worsens[-1] == pytest.approx(0.6)
    noisy = scenario.condition_path(0.4, 600, "persists", rng)
    assert 0.02 < (noisy - 0.4).std() < 0.07
    with pytest.raises(ValueError):
        scenario.condition_path(0.4, 12, "improves", rng)


def test_scenarios_draw_on_history_and_repeat_with_a_seed():
    national = scenario.National.load("condition")
    response = scenario.Response(entry=0.5, exit=0.8)
    first = national.months[-1] + 3
    starts = scenario.similar_starts(national, 84)
    gap = national.fitter.drivers["unemployment_gap"]
    assert len(starts) > 100 and (abs(gap[starts] - gap.iloc[-1]) <= 1.0).all() and starts[-1] + 84 <= gap.index[-1]
    a = scenario.draw(national, response, first, 84, np.random.default_rng(3))
    b = scenario.draw(national, response, first, 84, np.random.default_rng(3))
    assert a.window_start == b.window_start and a.paths.entry_shift == pytest.approx(b.paths.entry_shift)
    assert a.paths.price_gap[0] == pytest.approx(float(national.observed_gap.iloc[-1]), abs=0.05)   # starts from today's price gap
    # a window that runs into 2008-09: unemployment rises, more loans fall late and losses on charge-off rise
    crisis = scenario.draw(national, response, first, 84, np.random.default_rng(1), condition="persists", start=pd.Period("2006-06", "M"))
    calm = scenario.draw(national, response, first, 84, np.random.default_rng(1), condition="persists", start=pd.Period("1995-06", "M"))
    assert crisis.unemployment_peak_rise > 4 > calm.unemployment_peak_rise
    assert crisis.paths.entry_shift.max() > calm.paths.entry_shift.max() + 0.2
    assert crisis.paths.unemployment_change.max() > 2
    worse = scenario.draw(national, response, first, 84, np.random.default_rng(1), condition="worsens", start=pd.Period("1995-06", "M"))
    assert worse.paths.exit_shift[30:].mean() < calm.paths.exit_shift[30:].mean() - 0.1


# ---- pricing ----------------------------------------------------------------------------------

def test_treasury_curve_and_benchmark():
    from autoabs import pricing

    date, curve = pricing.treasury_curve("2026-02-18")
    assert date == pd.Timestamp("2026-02-18") and curve[2.0] == pytest.approx(0.0347) and curve[5.0] == pytest.approx(0.0366)
    weekend, same = pricing.treasury_curve("2026-02-22")           # a Sunday: the last published day is used
    assert weekend == pd.Timestamp("2026-02-20") and set(same) == set(curve)
    assert pricing.benchmark(curve, 1.5) == pytest.approx((curve[1.0] + curve[2.0]) / 2)
    assert pricing.benchmark(curve, 0.01) == curve[1 / 12] and pricing.benchmark(curve, 30) == curve[7.0]


def test_price_and_yield_conventions():
    from autoabs import pricing

    settle = pd.Timestamp("2026-02-25")
    dates = pd.DatetimeIndex([settle + pd.DateOffset(months=k) for k in range(1, 25)])
    coupon = 0.06
    cash = pd.Series(100.0 * coupon / 12, index=dates)
    cash.iloc[-1] += 100.0
    par_yield = 2 * ((1 + coupon / 12) ** 6 - 1)                    # the twice-yearly yield equal to 6% paid monthly
    assert pricing.clean_price(cash, settle, par_yield, 100.0) == pytest.approx(100.0, abs=1e-9)
    assert pricing.clean_price(cash, settle, par_yield + 0.01, 100.0) < 100.0 < pricing.clean_price(cash, settle, par_yield - 0.01, 100.0)
    assert pricing.yield_at_price(cash, settle, 98.5, 100.0) == pytest.approx(
        pricing.yield_at_price(cash, settle, 98.5, 100.0), abs=1e-12) and pricing.clean_price(
        cash, settle, pricing.yield_at_price(cash, settle, 98.5, 100.0), 100.0) == pytest.approx(98.5, abs=1e-7)
    principal = pd.Series(0.0, index=dates)
    principal.iloc[-1] = 100.0
    assert pricing.average_life(principal, settle) == pytest.approx(2.0)
    assert pricing.accrued_interest(1e6, 0.048, pd.Timestamp("2026-12-15"), pd.Timestamp("2026-12-28")) == pytest.approx(1e6 * 0.048 * 13 / 360)


def test_term_sheet_yields_give_term_sheet_prices(deal):
    import run_autoabs_pricing as rp

    check = rp.issuance_check(deal, "SDART 2026-1")
    assert list(check["class"]) == ["A-2", "A-3", "B", "C", "D"]
    assert check["price_at_that_yield"].to_numpy() == pytest.approx(check["term_sheet_price"].to_numpy(), abs=0.0005)
    assert check["yield_at_that_price"].to_numpy() == pytest.approx(check["term_sheet_yield"].to_numpy(), abs=0.0005)
    assert check["average_life"].round(2).to_numpy() == pytest.approx(check["term_sheet_life"].to_numpy(), abs=0.0051)


def test_new_issue_spreads_table():
    from autoabs import pricing

    table = pricing.new_issue_spreads()
    own = pricing.new_issue_spreads(deal="SDART 2026-1").set_index("class")
    assert own.loc[["A-2", "A-3", "B", "C", "D"], "spread_bp"].tolist() == [53, 51, 63, 80, 125]
    assert {"Santander Drive", "Exeter", "Bridgecrest", "CarMax Select"} <= set(table["shelf"])
    for _, deal_rows in table.groupby("deal"):       # lower classes price wider
        by = deal_rows.set_index("class")["spread_bp"]
        ladder = [by[c] for c in ("B", "C", "D", "E") if c in by.index]
        assert ladder == sorted(ladder)
    # each row's yield is close to its coupon, and its price close to par, as new issues are
    assert (table["price"].between(99.0, 100.01)).all() and ((table["yield_pct"] - table["coupon_pct"]).abs() < 0.4).all()


def test_fund_holdings_table():
    """Fund holdings of the deal: one report per fund and month, classes from the CUSIP, prices near par."""
    import pandas as pd

    holdings = pd.read_csv("data/autoabs_public/sdart_2026_1_fund_holdings.csv", parse_dates=["period"])
    assert set(holdings["class"]) == {"A-2", "A-3", "B", "C", "D"}                     # Class E was never sold to funds
    assert holdings.groupby(["series_id", "period"])["accession"].nunique().max() == 1
    assert holdings.groupby("cusip")["class"].nunique().max() == 1
    assert holdings["price"].between(95, 101).all()
    assert (holdings["price"] - 100 * holdings["value"] / holdings["balance"]).abs().max() < 1e-9
    september = holdings[holdings["period"] == "2026-09-30"].groupby("class")["price"].median()
    assert september["A-3"] > september["B"] > september["C"] > september["D"] > 96    # longer classes fell further as yields rose


def test_review_rules_and_recommendations():
    """Every class gets a credit view and a recommendation, by rule."""
    import pandas as pd

    from run_autoabs_review import credit_view, recommend

    # the view turns on the share of scenarios with a loss; the top view also needs twice the expected loss in hand
    assert credit_view(0.0, 2.4) == "Very strong"
    assert credit_view(0.6, 1.8) == "Strong"                 # under 1 in 100, but a margin under 2.0 times
    assert credit_view(4.3, 1.5) == "Strong"
    assert credit_view(5.0, 1.8) == "Adequate"
    assert credit_view(16.7, 1.4) == "Weak"
    assert recommend("Very strong", 0.2) == ("Buy", "Cash alternative")
    assert recommend("Very strong", 1.6) == ("Buy", "Short duration")
    assert recommend("Strong", 3.1, 0.6) == ("Buy", "Core income")
    assert recommend("Strong", 4.2, 4.3) == ("Buy", "Higher yield")
    # safe enough, but not a better use of capital than the alternatives
    assert recommend("Very strong", 0.8, 0.0, good_use=False) == ("Neutral", "Cash alternative")
    assert recommend("Strong", 3.0, 4.9, good_use=False)[0] == "Neutral"
    # no market price of its own
    assert recommend("Strong", 4.0, 3.9, good_use=True, reference=False)[0] == "Review only"
    assert recommend("Adequate", 4.0)[0] == "Not recommended"
    assert recommend("Weak", 4.0)[0] == "Avoid"

    saved = pd.read_csv("outputs/autoabs_review/sdart_2026_1_recommendations.csv").set_index("class")
    assert list(saved.index) == ["A-2", "A-3", "B", "C", "D", "E"]
    assert saved["recommendation"].notna().all() and saved["credit_view"].notna().all()
    assert (saved.loc[["A-2", "B", "C", "D"], "recommendation"] == "Buy").all() and saved.loc[["A-2", "B", "C", "D"], "good_use_of_capital"].all()
    assert saved.loc["A-3", "recommendation"] == "Neutral"          # no loss in any scenario, but it pays little more than a prime AAA note
    assert (saved.loc[["A-2", "A-3", "B", "C"], "credit_view"] == "Very strong").all() and saved.loc["D", "credit_view"] == "Strong"
    # the junior class passes on credit but has no market price of its own: not offered, and held by no fund
    assert saved.loc["E", "recommendation"] == "Review only" and 1.0 <= saved.loc["E", "loss_frequency_%"] < 5.0
    assert saved["loss_frequency_%"].is_monotonic_increasing and (saved["spread_after_losses_bp"] <= saved["spread_bp"] + 1.0).all()
    new = pd.read_csv("outputs/autoabs_review/eart_2026_5_recommendations.csv").set_index("class")
    assert list(new["recommendation"]) == ["Neutral", "Buy", "Buy", "Buy", "Buy", "Not recommended", "Avoid", "Avoid"]
    assert new.loc["D", "credit_view"] == "Adequate" and new.loc["N", "spread_after_losses_bp"] < 0
    # the class rated BBB carries the expected loss of a junk-rated corporate bond and pays less than one
    assert new.loc["D", "same_risk_as"] in ("BB", "single-B") and new.loc["D", "margin_over_hurdle_bp"] < -30
    assert new.loc["D", "earned_over_life_%"] < new.loc["D", "bad_case_loss_%"]
    assert saved["yield_%"].is_monotonic_increasing          # each class down the structure pays more
    assert saved["indicative_price"].between(90, 100).all()  # below par: yields are above the coupons
    assert (saved["yield_%"] > saved["coupon_%"]).all()


# ---- a second lender's structure, and a deal with no history of its own ----

def test_exeter_terms_and_overcollateralisation_rule():
    from autoabs import deal as deals

    deal = deals.load("eart_2026_5")
    assert abs(1 - deal.note_balance / deal.pool_balance_cutoff - 0.0785) < 1e-4          # initial overcollateralisation, as the prospectus states
    assert deal.oc_rule == "greater_of"
    assert abs(deal.target_oc(1e9) - 0.141 * 1e9) < 1.0                                   # 14.10% of the current pool ...
    assert abs(deal.target_oc(5e7) - 0.015 * deal.pool_balance_cutoff) < 1.0              # ... but never less than 1.50% of the original pool
    assert deal.residual_note.name == "N" and [c.name for c in deal.all_classes][-1] == "N"
    assert "N" not in [c.name for c in deal.classes]                                      # Class N is not part of the protected structure
    sdart = deals.load("sdart_2026_1")
    assert sdart.oc_rule == "sum" and sdart.residual_note is None


def test_exeter_waterfall_matches_term_sheet_lives():
    from autoabs import collateral, deal as deals, waterfall

    deal = deals.load("eart_2026_5")
    assumed = deal.with_coupons(deal.prospectus_assumptions["coupons"])
    cash = collateral.abs_speed(deal, 0.015)
    result = waterfall.run(assumed, cash, trustee_fees_monthly=deal.prospectus_assumptions["trustee_fees_monthly"])
    lives = result.summary()["average_life_years"]
    for name, life in {"A-2": 0.59, "A-3": 1.49, "B": 2.26, "C": 2.85, "D": 3.72, "E": 4.62}.items():   # the pricing term sheet
        assert abs(round(float(lives[name]), 2) - life) < 0.0051, name
    tables = json.loads((deals.DEALS / "eart_2026_5_abs_tables.json").read_text())
    share = 100 * result.balance["D"] / 160570000
    for date, row in tables["D"]["percent_outstanding"].items():
        if date != "Closing Date" and pd.Timestamp(date) <= share.index[-1]:
            assert abs(float(share[pd.Timestamp(date)]) - row[2]) <= 0.5 + 1e-6, date       # the prospectus prints whole numbers


def test_residual_note_is_paid_from_what_is_left_and_changes_nothing_above_it():
    from dataclasses import replace

    from autoabs import collateral, deal as deals, waterfall

    deal = deals.load("eart_2026_5")
    cash = collateral.abs_speed(deal, 0.015)
    with_note = waterfall.run(deal, cash)
    without = waterfall.run(replace(deal, residual_note=None), cash)
    names = [c.name for c in deal.classes]
    assert np.allclose(with_note.principal[names], without.principal[names]) and np.allclose(with_note.interest[names], without.interest[names])
    assert abs(with_note.principal["N"].sum() - 25_000_000) < 1.0 and with_note.balance["N"].iloc[-1] < 0.01
    assert with_note.periods["residual_note_reserve"].iloc[0] <= deal.residual_note_reserve + 1e-6
    assert with_note.periods["residual_note_reserve"].iloc[-1] == 0.0                         # its reserve is released once it is repaid
    # what goes to Class N comes out of what the certificate holders would have had
    paid_to_n = with_note.principal["N"].sum() + with_note.interest["N"].sum() - deal.residual_note_reserve
    assert abs((without.periods["to_certificates"].sum() - with_note.periods["to_certificates"].sum()) - paid_to_n) < 1.0


def test_first_period_longer_than_a_month():
    from autoabs import pool as pl

    rates = pl.Rates.load("exeter")
    pool = pl.Pool(age=np.array([2]), remaining=np.array([70]), rate=np.array([0.20]), current=np.array([1e6]), early=np.array([0.0]),
                   serious=np.array([0.0]), quality=np.array([1.0]), exposure=np.array([0.0]), as_of=pd.Period("2026-11", "M"))
    normal = pl.project(pool, rates, pl.Paths.flat(3))
    longer = pl.project(pool, rates, pl.Paths.flat(3), first_period=1.5)
    assert abs(longer["interest"].iloc[0] / normal["interest"].iloc[0] - 1.5) < 1e-9
    assert longer["pool_end"].iloc[0] < normal["pool_end"].iloc[0]
    assert longer["late_balance"].iloc[0] > normal["late_balance"].iloc[0]


def test_exeter_static_pool_history():
    history = pd.read_csv("data/autoabs_public/exeter_static_pools.csv", dtype={"deal": str})
    assert history["deal"].nunique() == 29 and "2026-5" not in set(history["deal"])
    for deal, g in history.sort_values("month").groupby("deal"):
        assert g["pool_factor"].is_monotonic_decreasing, deal
        assert (g["cum_gross_loss"].diff().dropna() > -0.01).all() and (g["cum_net_loss"] <= g["cum_gross_loss"] + 0.01).all(), deal
    latest = history.sort_values("month").groupby("deal").tail(1).set_index("deal")
    assert 14 < latest.loc["2021-1", "cum_net_loss"] < 15 and 28 < latest.loc["2022-3", "cum_net_loss"] < 30   # the range of the lender's older pools


def test_mix_regression_recovers_known_effects():
    from autoabs import shelf

    rng = np.random.default_rng(3)
    x = np.column_stack([np.ones(200_000), rng.normal(size=200_000), rng.integers(0, 2, 200_000)])
    truth = np.array([-2.7, 0.35, -0.2])
    y = (rng.random(200_000) < 1 / (1 + np.exp(-(x @ truth)))).astype(float)
    assert np.abs(shelf._logistic(x, y) - truth).max() < 0.03


# ---------------------------------------------------------------- deal histories from prospectuses, and what they teach

def _static_pool_page() -> str:
    head = "<tr><td>Month</td><td>ABC 2020-1</td><td></td><td>ABC 2020-2</td><td></td><td>XYZ 2020-1</td><td></td></tr>"
    def body(rows):
        return "".join("<tr><td>%d</td>" % m + "".join("<td>%s</td><td>%s</td>" % (v, "%" if v else "") for v in values) + "</tr>" for m, values in rows)
    return ("<html><body><p>31-60 Day Delinquencies are described above.</p><p>Cumulative Net Losses (1)</p><table>" + head
            + body([(1, ["0.10", "0.20", "0.30"]), (2, ["0.40", "0.50", "0.60"])]) + "</table>"
            + "<p>A-7 Table of Contents</p><table>" + head + body([(3, ["0.70", "", "0.90"])]) + "</table>"
            + "<p>The calculation of Cumulative Net Losses is described on page A-1.</p><p>31-60 Day Delinquencies</p><table>" + head
            + body([(1, ["5.00", "6.00", "7.00"])]) + "</table></body></html>")


def test_static_pool_reader_names_each_table_by_its_own_caption(tmp_path):
    from autoabs import static_pools
    page = tmp_path / "prospectus.htm"
    page.write_text(_static_pool_page())
    table = static_pools.read(page)
    wide = static_pools.wide(table).set_index(["shelf", "deal", "month"])
    # the first table is losses although a lateness footnote precedes its caption; the last is lateness although a loss footnote precedes it
    assert wide.loc[("ABC", "2020-1", 1), "cum_net_loss"] == 0.10 and wide.loc[("ABC", "2020-1", 1), "late_31_60"] == 5.00
    # two shelves with the same series name are kept apart
    assert wide.loc[("XYZ", "2020-1", 2), "cum_net_loss"] == 0.60 and wide.loc[("ABC", "2020-1", 2), "cum_net_loss"] == 0.40
    # a page that carries a table on without repeating the caption, and a deal with nothing printed for the month
    assert wide.loc[("ABC", "2020-1", 3), "cum_net_loss"] == 0.70 and wide.loc[("XYZ", "2020-1", 3), "cum_net_loss"] == 0.90
    assert ("ABC", "2020-2", 3) not in wide.index


def test_static_pool_panel_is_consistent():
    from autoabs import learning
    panel = learning.load_panel()
    assert panel["key"].nunique() == 444 and panel["group"].nunique() == 12
    assert (panel["t"] == panel["start"] + panel["month"] - 1).all()
    assert all(str(learning.period(t)) == p for t, p in zip(panel["t"].iloc[::500], panel["period"].iloc[::500]))
    # cumulative net loss can dip when recoveries arrive, but never by much
    assert panel["flow"].min() > -0.5
    assert panel.groupby("key")["month"].apply(lambda m: (m.diff().dropna() == 1).all()).mean() > 0.98


def _made_up_panel(seed=3):
    rng = np.random.default_rng(seed)
    months = np.arange(600, 720)
    environment = {"subprime": np.exp(0.5 * np.sin((months - 600) / 9.0)), "prime": np.exp(0.4 * np.cos((months - 600) / 7.0))}
    for k, v in environment.items():                                  # no trend, average one in logs: the fit's own conventions
        x = months - months.mean()
        environment[k] = np.exp(np.log(v) - np.polyval(np.polyfit(x, np.log(v), 1), x))
    pattern = {"AAA": np.exp(-((np.arange(60) - 14) / 12.0) ** 2), "BBB": np.exp(-((np.arange(60) - 20) / 15.0) ** 2), "CCC": np.exp(-((np.arange(60) - 10) / 10.0) ** 2)}
    rows, quality = [], {}
    for group, tier in (("AAA", "subprime"), ("BBB", "subprime"), ("CCC", "prime")):
        shape = pattern[group] / pattern[group][:36].sum()
        for n, start in enumerate(range(600, 690, 3)):
            key = f"{group} {n}"
            quality[key] = float(np.exp(rng.normal(np.log(10.0 if tier == "subprime" else 1.0), 0.3)))
            total = 0.0
            for age in range(1, min(60, 720 - start) + 1):
                total += quality[key] * shape[age - 1] * environment[tier][start + age - 1 - 600]
                rows.append({"key": key, "shelf": group, "deal": str(n), "lender": group, "tier": tier, "start": start, "month": age, "cum_net_loss": total})
    return pd.DataFrame(rows), quality, environment


def test_three_part_fit_recovers_made_up_parts(tmp_path):
    from autoabs import learning
    made, quality, environment = _made_up_panel()
    path = tmp_path / "panel.csv"
    made.to_csv(path, index=False)
    panel = learning.load_panel(path)
    fit = learning.Fit(panel)
    # a trend can be moved between the three parts without changing any fitted value, so the parts are compared
    # after taking a straight line out of the difference: what is left must be nothing
    def beyond_a_line(x, y):
        return np.abs(y - np.polyval(np.polyfit(x, y, 1), x)).max()

    tiers = panel.groupby("key")["tier"].first()
    starts = panel.groupby("key")["start"].first()
    recovered = np.log(fit.quality / pd.Series(quality))
    for tier in ("subprime", "prime"):
        keys = tiers.index[tiers == tier]
        assert beyond_a_line(starts[keys].to_numpy(float), recovered[keys].to_numpy()) < 0.02
        found = fit.environment[tier].dropna()
        assert beyond_a_line(found.index.to_numpy(float), np.log(found.to_numpy() / environment[tier][found.index.to_numpy() - 600])) < 0.02
    # and the fitted values themselves match what was made up
    fitted = panel["key"].map(fit.quality).to_numpy() * np.array([fit.age_pattern[g][m - 1] for g, m in zip(panel["group"], panel["month"])]) \
        * np.array([fit.environment[e][t] for e, t in zip(panel["env"], panel["t"])])
    assert np.abs(fitted - panel["flow"].to_numpy()).max() < 0.01 * panel["flow"].abs().max()
    # each lender's age pattern adds to one over the horizon
    assert all(abs(p[:36].sum() - 1.0) < 1e-9 for p in fit.age_pattern.values())


def test_projection_uses_only_months_already_reported(tmp_path):
    from autoabs import learning
    made, quality, environment = _made_up_panel()
    path = tmp_path / "panel.csv"
    made.to_csv(path, index=False)
    panel = learning.load_panel(path)
    simple = learning.Simple(panel, 36)
    key = "AAA 20"                                                    # issued month 660
    assert simple.known(key, 660) == 0 and simple.known(key, 666) == 6 and simple.known(key, 800) == 60
    projected, age = simple.project(key, 672)
    assert age == 12
    # changing what happened after the forecast date must not change the forecast
    later = made.copy()
    later.loc[(later["key"] == key) & (later["month"] > 12), "cum_net_loss"] *= 3.0
    later.to_csv(path, index=False)
    again, _ = learning.Simple(learning.load_panel(path), 36).project(key, 672)
    assert abs(again - projected) < 1e-12
    # with the environment known and no noise, a pool's quality is recovered from its first months exactly
    fit = learning.Fit(panel)
    flows = panel[panel["key"] == key].set_index("month")["flow"]
    found = learning.quality_from(flows, 660, 9, fit.age_pattern["AAA"], fit.environment["subprime"])
    assert abs(np.log(found / fit.quality[key])) < 0.02
    assert learning.exceedance(pd.Series(np.log([1.0, 1.3, 1.5, 2.5])))["40%"] == 0.5


# ---------------------------------------------------------------- market valuations from fund reports

def test_fund_reports_name_the_deal_and_class():
    from autoabs import marks
    names = pd.Series(["Santander Drive Auto Receivables Trust 2024-3", "EXETER AUTOMOBILE RECEIVABLES TRUST 2026-1", "Exeter Automobile Receivables Trust", "GM Financial Consumer Automobile Receivables Trust 2025-2", "Some Bank"])
    titles = pd.Series(["Santander Drive Auto Receivables Trust 2024-3, Class D", "EART 2026-1A A3", "Exeter Automobile Receivables Trust 2024-4", "GMCAR 2025-2 A2A", "Senior note 2024-1 A"])
    found = marks.name_security(names, titles)
    assert found["shelf"].tolist() == ["SDART", "EART", "EART", "GMCAR", ""]
    assert found["series"].tolist()[:4] == ["2024-3", "2026-1", "2024-4", "2025-2"]
    assert found["class_seen"].tolist()[:2] == ["D", "A3"] and pd.isna(found["class_seen"][2]) and found["class_seen"][3] == "A2"


def test_yield_and_remaining_life_of_a_class():
    from autoabs import marks
    # at par the yield is the coupon, restated from monthly to twice-yearly compounding
    assert abs(marks.bond_yield(100.0, 6.0, 3.0) - 200 * (1.005 ** 6 - 1)) < 1e-9
    # a price built from a known yield gives that yield back
    monthly, n = 0.07 / 12, 30
    price = 100 * (0.05 / 12) * (1 - (1 + monthly) ** -n) / monthly + 100 * (1 + monthly) ** -n
    assert abs(marks.bond_yield(price, 5.0, 2.5) - 200 * ((1 + monthly) ** 6 - 1)) < 1e-8
    assert marks.bond_yield(97.0, 5.0, 3.0) > marks.bond_yield(99.0, 5.0, 3.0) > marks.bond_yield(99.0, 5.0, 1.0) - 10
    # before a class starts to pay, its life is to the middle of its paying window; then half of what is left; never under six weeks
    life = marks.remaining_life([10, 40, 49.5], [35, 35, 35], [50, 50, 50])
    assert np.allclose(life, [32.5 / 12, 5.0 / 12, 1.5 / 12])


def test_stored_fund_marks():
    marks_table = pd.read_csv("data/autoabs_public/fund_marks_auto_abs.csv")
    assert len(marks_table) > 40000 and marks_table["cusip"].nunique() > 1900
    assert not marks_table.duplicated(["cusip", "month"]).any()
    new = marks_table[(marks_table["tier"] == "subprime") & (marks_table["age"] <= 2) & (marks_table["month"].str[:4] == "2025")]
    by_class = new.groupby("letter")["spread"].median()
    # a deal's classes are ordered by spread, and the levels are those of the 2025 market
    assert by_class["A"] < by_class["B"] < by_class["C"] < by_class["D"] < by_class["E"]
    assert 110 < by_class["D"] < 180 and 30 < by_class["A"] < 80
    # new classes are marked close to par
    assert (new["price"] - 100).abs().median() < 0.6
    lives = pd.read_csv("data/autoabs_public/fund_marks_class_lives.csv").set_index(["shelf", "cls"])
    assert lives.loc[("SDART", "B"), "end"] < lives.loc[("SDART", "C"), "end"] < lives.loc[("SDART", "D"), "end"]


def test_record_of_past_misses_and_how_they_carry_over():
    from autoabs import learning
    panel = learning.load_panel()
    at_issue = learning.record("subprime", 0, panel=panel)
    assert len(at_issue) > 120 and at_issue["group"].nunique() == 5 and (at_issue["rate"] > 0).all()
    # a pool expected to lose little: how much more often its loans went bad is close to the plain multiple of losses
    low = at_issue[(at_issue["projected"] < 5) & (at_issue["actual"] < 8)]
    assert (np.log(low["rate"]) - low["overshoot"]).abs().max() < 0.12
    # a pool that lost a quarter of its balance against a projection of a tenth: the rate is well above the multiple
    worst = at_issue.set_index("key").loc["DTAOT 2022-2"]
    assert worst["rate"] > 1.4 * np.exp(worst["overshoot"]) > 3.0
    # and the two measures always agree on direction
    assert ((at_issue["rate"] > 1) == (at_issue["overshoot"] > 0)).all()
    seasoned = learning.record("subprime", 10, panel=panel)
    assert seasoned["left"].between(0.5, 0.95).all() and (seasoned["to_date"] > 0).all()
    # ten months in, less is unknown than at issue
    spread = lambda r: float(np.sqrt((r["overshoot"] ** 2).mean()))
    assert spread(seasoned) < 0.7 * spread(at_issue)


def test_use_of_capital_hurdles_and_tests():
    from autoabs import capital
    hurdles = capital.Hurdles()
    # single-A-or-better corporates pay more for longer, and each lower rating pays more at the same life
    assert 30 < hurdles.high_quality(2) < hurdles.high_quality(5) < hurdles.high_quality(10) < 150
    assert hurdles.spread("A", 3) < hurdles.spread("BBB", 3) < hurdles.spread("BB", 3) < hurdles.spread("B", 3)
    assert hurdles.default_rate("A", 3) < hurdles.default_rate("BBB", 3) < hurdles.default_rate("BB", 3) < hurdles.default_rate("B", 3)
    # with no expected loss and a short life the bar is a prime AAA auto note; with more expected loss it rises, and the matched rating falls
    safe, name, basis = hurdles.required(0.0, 0.6)
    assert safe == hurdles.prime_aaa and name == "single-A or better" and basis == "prime AAA auto notes"
    bars = [hurdles.required(loss, 3.0) for loss in (0.0, 6.0, 30.0, 150.0, 600.0)]
    assert [b[0] for b in bars] == sorted(b[0] for b in bars) and [b[1] for b in bars] == ["single-A or better", "BBB", "BB", "single-B", "below single-B"]
    assert abs(bars[2][0] - hurdles.spread("BB", 3.0)) < 2.0          # an expected loss of 30 bp a year is a BB corporate bond's
    # a class that pays well, loses little in a bad case and costs less to finance than it yields is a good use of capital
    losses = np.concatenate([np.zeros(95), np.full(5, 2.0)])
    good = hurdles.use(spread=110.0, spread_after=107.0, yield_after=5.9, life=3.0, average_loss=0.1, losses=losses, investment_grade=True)
    assert abs(good.bad_case - 2.0) < 1e-9 and abs(good.earned - 3.21) < 1e-9 and abs(good.expected_loss - 100 / 30) < 1e-9
    assert good.covered and good.carry > 0 and good.margin > 10 and hurdles.passes(good)
    # the same class paying less than the same expected loss earns elsewhere is not, and nor is one whose bad case outweighs what it earns
    assert not hurdles.passes(hurdles.use(55.0, 52.0, 5.4, 3.0, 0.1, losses, True))
    heavy = hurdles.use(300.0, 280.0, 7.6, 3.0, 2.0, np.concatenate([np.zeros(95), np.full(5, 40.0)]), True)
    assert heavy.margin > 50 and not heavy.covered and not hurdles.passes(heavy)
    # borrowing against a class multiplies both what it earns and what a bad case costs
    assert good.on_own_money > 5.9 and abs(heavy.bad_case_on_own_money - 40.0 / heavy.haircut) < 1e-9
