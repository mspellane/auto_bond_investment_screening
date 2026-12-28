"""Closed-loop auto credit model: accounting, steady state and stability."""
from dataclasses import replace

import numpy as np
import pytest

from autoloop import stability as st
from autoloop.model import Model, Params, State, recession_path


@pytest.fixture(scope="module")
def model():
    return Model()


def test_steady_state_is_a_fixed_point(model):
    out = model.simulate(120)
    assert np.abs(out["price_gap"]).max() < 1e-9
    assert np.abs(out["standards"]).max() < 1e-9
    assert out["loss_rate"] == pytest.approx(model.loss_bar, rel=1e-9)
    assert out["repo_ratio"] == pytest.approx(1.0, rel=1e-9)
    assert 0.005 < model.loss_bar < 0.05 and 0.005 < out["delinquency_rate"][0] < 0.05


def test_loans_are_conserved(model):
    s = model.steady_state()
    new, flows = model.step(s, unemployment=9.0)
    p = model.p
    entry = np.clip(p.entry_peak * model.seasoning * s.quality * np.exp(p.beta_u * (9.0 - p.u_bar)), 0, 0.9)
    prepaid = (s.current * (1 - entry) * p.prepay).sum()
    matured = s.current[-1] * (1 - entry[-1]) * (1 - p.prepay) + s.delinquent[-1] * (1 - p.default_rate) + s.current[-1] * entry[-1]
    before = s.current.sum() + s.delinquent.sum()
    after = new.current.sum() + new.delinquent.sum()
    assert after == pytest.approx(before - prepaid - flows["defaults"] - matured + flows["originations"], rel=1e-9)
    assert (new.current >= 0).all() and (new.delinquent >= 0).all()


def test_state_vector_round_trip(model):
    s = model.steady_state()
    back = State.from_vector(s.to_vector(), model.p.term, len(model.p.repo_weights))
    assert np.array_equal(back.to_vector(), s.to_vector())


def test_auction_clearing(model):
    p = model.p
    assert model.clearing_gap(1.0, 0.0) == pytest.approx(0.0, abs=1e-9)
    assert model.clearing_gap(2.0, 0.0) < 0 < model.clearing_gap(0.5, 0.0)   # more forced supply, lower price
    assert model.clearing_gap(1.0, -0.1) < 0 < model.clearing_gap(1.0, 0.1)  # weaker demand, lower price
    # near balance the closed-form elasticity holds
    small = model.clearing_gap(1.01, 0.0) / np.log(1.01)
    assert small == pytest.approx(st.price_elasticity_to_repos(p), rel=0.02)
    # and the effect of repossessions grows as they become a larger share of supply
    assert abs(model.clearing_gap(3.0, 0.0) - model.clearing_gap(2.0, 0.0)) > 0
    assert abs(Model(replace(p, repo_share=0.2)).clearing_gap(2.0, 0.0)) > abs(model.clearing_gap(2.0, 0.0))


def test_recession_raises_losses_and_the_market_recovers(model):
    out = model.simulate(360, unemployment=recession_path(360))
    assert out["loss_rate"].max() > 1.5 * model.loss_bar
    assert out["price_gap"].min() < -0.05
    assert out["originations"].min() < 0.9
    assert out["loss_rate"][-1] == pytest.approx(model.loss_bar, rel=0.01)
    assert abs(out["price_gap"][-1]) < 0.002


def test_open_loop_has_no_price_or_lending_response():
    opened = Model(Params(theta1=0.0, c_u=0.0, repo_share=1e-9))
    out = opened.simulate(120, unemployment=recession_path(120))
    assert np.abs(out["standards"]).max() < 1e-12
    assert np.abs(out["price_gap"]).max() < 1e-6
    assert out["loss_rate"].max() > opened.loss_bar  # losses still rise with unemployment


def test_baseline_is_a_damped_cycle(model):
    result = st.analyse(model)
    assert result.spectral_radius < 1.0 and result.oscillates
    assert result.regime == "damped cycle"
    assert 36 < result.period_months < 120
    assert 6 < result.half_life_months < 60


def test_with_every_loop_off_the_model_is_plainly_stable():
    result = st.analyse(Model(Params(theta1=0.0, omega=0.0)))
    assert result.spectral_radius < 1.0


def test_lender_reaction_has_a_runaway_threshold():
    base = Params()
    limit = st.threshold(base, "theta1", 0.0, 50.0)
    assert 1.0 < limit < 2.0
    assert st.analyse(Model(replace(base, theta1=limit * 0.9))).spectral_radius < 1.0
    beyond = st.analyse(Model(replace(base, theta1=limit * 1.1)))
    assert beyond.spectral_radius > 1.0 and beyond.regime == "runaway cycle"
    # slower-reacting lenders tolerate a stronger reaction
    assert st.threshold(replace(base, loss_smoothing=24.0), "theta1", 0.0, 50.0) > limit
    # with only the price channel the boundary is where the closed-form loop gain reaches one
    price_only = replace(base, g_s=0.0, b_s=0.0)
    edge = st.threshold(price_only, "theta1", 0.0, 50.0)
    assert st.lender_fast_loop_gain(replace(price_only, theta1=edge)) == pytest.approx(1.0, abs=0.02)


def test_equity_default_link_has_a_runaway_threshold():
    base = Params()
    with_lenders = st.threshold(base, "omega", 0.0, 400.0)
    alone = st.threshold(replace(base, theta1=0.0), "omega", 0.0, 400.0)
    assert 5.0 < with_lenders < alone   # the lender loop makes the borrower loop easier to tip
    assert st.threshold(replace(base, repo_share=0.2), "omega", 0.0, 400.0) < with_lenders
    assert st.analyse(Model(replace(base, omega=4.4))).spectral_radius < 1.0


def test_runaway_settings_do_not_settle():
    out = Model(replace(Params(), theta1=2.0)).simulate(480, unemployment=recession_path(480))
    tail = out["loss_rate"][-120:]
    assert tail.max() / tail.min() > 3.0
