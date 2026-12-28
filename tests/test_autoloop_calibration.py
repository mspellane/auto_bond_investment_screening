"""Calibration data and fitting routine for the closed-loop auto credit model."""
import numpy as np
import pandas as pd
import pytest

from autoloop import calibrate as cal
from autoloop import data


@pytest.fixture(scope="module")
def fitter():
    return cal.Fitter.build()


def test_public_data_loads_and_looks_right():
    outcomes = data.quarterly_outcomes()
    assert outcomes.loc["2026Q3", "auto_balance"] == pytest.approx(1734.0)
    assert outcomes.loc["2026Q3", "new_delinquent_90"] == pytest.approx(3.02, abs=0.005)
    assert 0.1 < outcomes["subprime_share"].min() < outcomes["subprime_share"].max() < 0.4
    drivers = data.monthly_drivers()
    assert not drivers.drop(columns="cpi").isna().any().any()
    assert drivers.loc["2020-04", "unemployment"] > 14 and drivers.loc["2009-10", "unemployment_gap"] > 4
    assert drivers["support"].sum() == 18


def test_targets_capture_the_known_episodes():
    t = data.targets()
    assert t.shape == (91, 7)
    assert not t.drop(columns="loan_size").isna().any().any()
    assert t["loan_size"].notna().sum() == 75 and t["loan_size"].first_valid_index() == pd.Period("2008Q1", "Q")
    assert t.loc["2021Q4", "loan_size"] > 0.08                # loans grew with vehicle prices
    assert t.loc["2026Q3", "delinquent_stock"] > 0.3         # the stock of late loans is at a high
    assert t.loc["2009Q2", "price_gap"] < -0.08          # used prices fell in the financial crisis
    assert t.loc["2021Q4", "price_gap"] > 0.2            # and spiked in the vehicle shortage
    assert t.loc["2009Q2", "default"] > 0.3 > t.loc["2021Q4", "default"]
    assert t.loc["2009Q4", "originations"] < -0.3
    assert abs(t["entry"].mean()) < 1e-9


def test_parameter_transforms_round_trip():
    values = cal.start_values()
    back = cal.from_free(cal.to_free(values))
    assert all(back[name] == pytest.approx(values[name]) for name in cal.NAMES)
    assert cal.log_prior(cal.to_free(values)) == pytest.approx(0.0)
    assert cal.log_prior(cal.to_free(dict(values, theta1=50.0))) < -3.0


def test_model_output_lines_up_with_the_targets(fitter):
    sim = fitter.simulate(cal.start_values())
    assert set(cal.SERIES) <= set(sim.columns)
    residuals = fitter.residuals(cal.start_values())
    assert residuals.shape == fitter.observed[list(cal.SERIES)].shape
    assert np.abs(residuals.mean()).max() < 1e-9
    assert np.isfinite(fitter.log_posterior(cal.to_free(cal.start_values())))
    weights = fitter.effective_weights(cal.start_values())
    assert (weights > 1).all() and (weights < len(fitter.observed)).all()   # persistent errors carry less information


def test_unstable_parameters_are_rejected_not_crashed(fitter):
    wild = dict(cal.start_values(), theta1=500.0, g_s=50.0)
    assert fitter.log_posterior(cal.to_free(wild)) < fitter.log_posterior(cal.to_free(cal.start_values()))


def test_a_short_search_improves_the_fit(fitter):
    start = fitter.log_posterior(cal.to_free(cal.start_values()))
    mode, value = cal.find_mode(fitter, starts=1, maxiter=150)
    assert value >= start
    assert fitter.fit_table(mode).loc["price_gap", "r_squared"] > 0.4


def test_sampler_returns_draws_in_range(fitter):
    weights = fitter.effective_weights(cal.start_values())
    chain = cal.sample(fitter, cal.start_values(), weights, draws=40, burn=20)
    assert len(chain) == 40 and list(chain.columns) == list(cal.NAMES)
    free = [name for name in cal.NAMES if name not in fitter.fixed]
    assert (chain[free] > 0).all().all() and (chain["lam"] < 1).all()
    assert (chain[list(cal.CONDITION)] == 0).all().all()   # the borrower-condition driver is off here, so its strengths stay put
    assert 0.0 <= chain.attrs["acceptance"] <= 1.0


def test_measured_borrower_blocks():
    from autoloop import presets, stability
    from autoloop.model import Model

    prime, sub, mixed = presets.tier("prime"), presets.tier("subprime"), presets.blended()
    assert sub.entry_peak > 3 * prime.entry_peak
    assert prime.entry_peak < mixed.entry_peak < sub.entry_peak
    assert abs(sum(mixed.repo_weights) - 1.0) < 1e-9
    assert 0.15 < presets.subprime_weight() < 0.3
    assert mixed.omega == 0.0 and presets.blended(price_links=True).omega > 1.0
    assert Model(prime).loss_bar < Model(mixed).loss_bar < Model(sub).loss_bar
    assert stability.analyse(Model(mixed)).spectral_radius < 1.0


def test_new_channels_change_behaviour_only_when_switched_on():
    from dataclasses import replace

    from autoloop import presets
    from autoloop.model import Model, recession_path

    base = presets.blended()
    plain = Model(base).simulate(120, unemployment=recession_path(120), demand_shock=np.r_[np.zeros(60), np.full(24, 0.3), np.zeros(36)])
    sized = Model(replace(base, size_x=1.0, size_s=0.3, pay_el=0.45)).simulate(
        120, unemployment=recession_path(120), demand_shock=np.r_[np.zeros(60), np.full(24, 0.3), np.zeros(36)])
    assert np.allclose(plain["loan_size"], 1.0)
    assert sized["loan_size"].max() > 1.05                    # loans grow when prices are high
    assert sized["loan_size"].min() < 1.0                     # and shrink when lenders tighten
    deferred = Model(replace(base, xi=2.0)).simulate(120, unemployment=recession_path(120))
    off = Model(base).simulate(120, unemployment=recession_path(120))
    assert deferred["loss_rate"].max() < off["loss_rate"].max()              # charge-offs are pushed back
    assert deferred["delinquent_share"].max() > off["delinquent_share"].max()  # so loans pile up in delinquency


def test_parameters_can_be_held_fixed_in_a_fit(fitter):
    mode, _ = cal.find_mode(fitter, starts=1, maxiter=40, fixed={"repo_frac": 0.5, "pay_el": 0.45})
    assert mode["repo_frac"] == pytest.approx(0.5) and mode["pay_el"] == pytest.approx(0.45)
    assert fitter.params(mode).repo_share == pytest.approx(0.5 * fitter.base.forced_share)


def test_fitter_holds_evidence_fixed_and_adds_drivers():
    from autoloop import presets

    base = presets.blended()
    off = cal.Fitter.build(base, series=presets.SIX_SERIES, fixed={**presets.CHANNELS_OFF, "repo_frac": 0.25})
    assert list(off.residuals(cal.start_values()).columns) == list(presets.SIX_SERIES)
    values = cal.start_values()
    assert off.params(values).size_x == 0.0 and off.params(values).repo_share == pytest.approx(0.10)
    # fixed parameters do not enter the prior and are not moved by the sampler
    z = cal.to_free(values)
    shifted = z.copy()
    shifted[cal.NAMES.index("size_x")] += 3.0
    assert off.log_posterior(shifted) == pytest.approx(off.log_posterior(z))
    chain = cal.sample(off, values, off.effective_weights(values), draws=20, burn=10)
    assert (chain["size_x"] == 0.0).all() and (chain["repo_frac"] == 0.25).all() and chain["theta1"].nunique() > 1

    # supply fixed by past sales lowers the model's price when it is plentiful
    supplied = cal.Fitter.build(base, series=presets.SIX_SERIES, fixed=off.fixed, supply_pass_through=1.0)
    gap = supplied.simulate(values)["price_gap"] - off.simulate(values)["price_gap"]
    assert gap.loc["2012Q2"] > 0.02 > -0.02 > gap.loc["2019Q4"]   # scarce in 2012, plentiful in 2019

    # slower exits from 2022 raise the stock of delinquent loans afterwards and not before
    slowed = cal.Fitter.build(base, series=presets.SIX_SERIES, fixed=off.fixed, exit_shift=-0.11)
    stock = slowed.simulate(values)["delinquent_stock"] - off.simulate(values)["delinquent_stock"]
    assert abs(stock.loc["2019Q4"]) < 1e-9 and stock.loc["2024Q4"] > 0.05


def test_cohort_terms_are_set_at_origination():
    from dataclasses import replace

    from autoloop import presets
    from autoloop.model import Model

    base = replace(presets.blended(), size_x=0.6, size_s=0.4, pti_x=0.35, pti_s=-0.14, ltv_x=-0.15, ltv_s=0.18, pay_el=0.27, ltv_el=0.74)
    model = Model(base)
    state = model.steady_state()
    state.x[:] = 0.2          # prices 20% above trend
    state.standards = -0.5    # and lenders loose
    state.loss_surprise = -0.5 / base.theta1  # hold standards where they are
    new, flows = model.step(state)
    x, standards = new.x[0], new.standards
    assert standards == pytest.approx(-0.5)
    assert flows["loan_size"] == pytest.approx(np.exp(0.6 * x - 0.4 * standards))
    pti, ltv = 0.35 * x - 0.14 * standards, -0.15 * x + 0.18 * standards
    assert new.quality[0] == pytest.approx(np.exp(-base.b_s * standards + 0.27 * pti + 0.74 * ltv))
    assert new.exposure[0] == pytest.approx(ltv + x)
    assert new.quality[1] == 1.0 and new.size[1] == 1.0 and new.exposure[1] == 0.0   # older cohorts keep their terms

    # a cohort that bought at high prices recovers less once prices are back at trend
    later = model.steady_state()
    later.exposure[:] = 0.2
    _, at_trend = model.step(later)
    assert at_trend["lgd"] > base.lgd0 + 0.05


def test_named_configurations():
    from autoloop import presets

    both = presets.configuration("both")
    assert both["supply_pass_through"] == 1.0 and both["exit_shift"] < 0
    assert both["fixed"]["xi"] == 0.0 and 0.2 < both["fixed"]["size_x"] < 1.0 and 0.1 < both["fixed"]["pay_el"] < 0.6
    assert 0.2 < both["fixed"]["repo_frac"] < 0.5 and both["base"].ltv_el > 0.3
    # larger loans at high prices, but a lower loan-to-value: the two measured effects on delinquency nearly cancel
    base = both["base"]
    assert base.ltv_x < 0 < base.pti_x
    assert abs(both["fixed"]["pay_el"] * base.pti_x + base.ltv_el * base.ltv_x) < 0.1
    baseline = presets.configuration("baseline")
    assert baseline["fixed"]["size_x"] == 0.0 and "supply_pass_through" not in baseline and baseline["series"] == presets.SIX_SERIES
    fitter = cal.Fitter.build(both.pop("base"), **both)
    assert np.isfinite(fitter.log_posterior(cal.to_free(cal.start_values())))


def test_borrower_condition_driver_blends_with_the_unemployment_rule():
    from autoloop import presets

    settings = presets.configuration("condition")
    fitter = cal.Fitter.build(settings.pop("base"), **settings)
    d = fitter.drivers
    assert fitter.condition and "cond_entry" not in fitter.fixed
    seen = d["condition_observed"].to_numpy() == 1
    assert not seen[d.index < pd.Period("2017-07", "M")].any() and seen[-1] and (d.loc[~seen, "borrower_condition"] == 0).all()
    values = cal.start_values()
    gap, index = d["unemployment_gap"].to_numpy(), d["borrower_condition"].to_numpy()
    rule = values["beta_u"] * gap - values["support"] * d["support"].to_numpy()

    off_entry, off_cure = fitter.shocks({**values, "cond_entry": 1e-9, "cond_cure": 1e-9}, d)
    assert off_entry + values["beta_u"] * gap == pytest.approx(rule, abs=1e-6) and abs(off_cure).max() < 1e-6     # weight 0: the old rule
    on_entry, on_cure = fitter.shocks({**values, "cond_entry": 1.0, "cond_cure": 0.5}, d)
    total = on_entry + values["beta_u"] * gap                      # the model adds the unemployment term itself
    assert total[seen] == pytest.approx(index[seen]) and total[~seen] == pytest.approx(rule[~seen])   # weight 1: the measured index
    assert on_cure[seen] == pytest.approx(-0.5 * index[seen]) and (on_cure[~seen] == 0).all()
    # a worse index means more serious delinquency in the model
    worse = d.assign(borrower_condition=np.where(seen, index + 0.3, 0.0))
    base, shocked = fitter.simulate(values), fitter.simulate(values, worse)
    assert shocked["default"].iloc[-1] > base["default"].iloc[-1] + 0.05
    assert shocked["default"].loc["2015Q4"] == pytest.approx(base["default"].loc["2015Q4"])

    # configurations without the driver hold its strengths at zero and ignore the index
    plain = presets.configuration("supply")
    other = cal.Fitter.build(plain.pop("base"), **plain)
    assert other.fixed["cond_entry"] == 0.0 and other.simulate(values)["default"].equals(other.simulate(values, worse)["default"])
