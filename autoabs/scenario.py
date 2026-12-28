"""Link the national credit model to a deal: the monthly paths a loan pool needs, from history or from a scenario."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from autoloop import calibrate as cal
from autoloop import presets
from . import pool as pl


@dataclass(frozen=True)
class Response:
    """How the borrower-condition index shows up in one lender's pools, measured from its servicer reports.

    Per unit of the log index (net of unemployment): `entry` raises the rate of falling late, and `exit`
    slows moves out of the 30-89 day stage in both directions, so loans stay there longer before catching
    up or slipping to 90+.
    """
    entry: float = 0.0
    exit: float = 0.0
    # True where the deal's levels already reflect borrower condition as it stands today, so that only
    # changes in the index from here on move its rates (a new deal calibrated on its lender's recent deals)
    from_today: bool = False


@dataclass
class National:
    """The fitted national model and its path over history, month by month."""
    fitter: cal.Fitter
    values: dict
    months: pd.PeriodIndex
    price_gap: np.ndarray
    standards: np.ndarray
    unemployment: np.ndarray       # the rate, in points
    entry_shift: np.ndarray        # log shift to falling late common to all loans: unemployment, support, borrower condition
    cure_shift: np.ndarray

    @classmethod
    def load(cls, config: str = "condition", values: dict | None = None) -> "National":
        settings = presets.configuration(config)
        fitter = cal.Fitter.build(settings.pop("base"), **settings)
        if values is None:
            values = json.loads(Path(f"outputs/autoloop_config_{config}/best_fit.json").read_text())["full_sample"]
        return cls.from_fit(fitter, values)

    @classmethod
    def from_fit(cls, fitter: cal.Fitter, values: dict) -> "National":
        values = fitter.complete(values)
        _, out = fitter.run(values)
        d = fitter.drivers
        entry, cure = fitter.shocks(values, d)
        gap = d["unemployment_gap"].to_numpy()
        return cls(fitter, values, d.index, out["price_gap"], out["standards"], fitter.base.u_bar + gap,
                   values["beta_u"] * gap + entry, cure)

    def jump_off(self, values: dict):
        """The national model at the end of history for a set of parameters: the model, its state and its
        price gap there. Kept, so many scenarios with the same parameters run history only once."""
        if not hasattr(self, "_jump"):
            self._jump = {}
        key = tuple(sorted((k, round(float(v), 10)) for k, v in values.items()))
        if key not in self._jump:
            from autoloop.model import Model

            fitter = self.fitter
            model = Model(fitter.params(values), like=fitter.reference)
            with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
                out, state = model.simulate(len(fitter.drivers), return_state=True, **fitter.inputs(values, fitter.drivers))
            self._jump[key] = (model, state, float(out["price_gap"][-1]))
        return self._jump[key]

    def rates(self, tier: str) -> pl.Rates:
        """A credit tier's measured monthly rates with the national fit's sensitivities."""
        fitted = self.fitter.params(self.values)
        return pl.Rates.load(tier, lgd_u_yoy=fitted.lgd_u_yoy, kappa=fitted.kappa, omega=fitted.omega)

    def quality(self, made: pd.Period) -> float:
        """Propensity to fall late of loans made in a month, relative to normal: lower when lenders were tight."""
        made = min(max(made, self.months[0]), self.months[-1])
        return float(np.exp(-self.values["b_s"] * self.standards[self.months.get_loc(made)]))

    def exposure(self, made: pd.Period) -> float:
        """Log of what loans made in a month owed against their vehicles at trend prices, relative to normal.

        A loan made when used prices were above trend is larger against the vehicle's trend value. The
        measured fall in loan-to-value at high prices offsets part of that.
        """
        made = min(max(made, self.observed_gap.index[0]), self.observed_gap.index[-1])
        return float((1.0 + presets.evidence()["origination_pass_through"]["loan_to_value"]["price_gap"]) * self.observed_gap[made])

    @property
    def observed_gap(self) -> pd.Series:
        """The used-vehicle price gap as observed, monthly (the fit targets its quarterly average)."""
        if not hasattr(self, "_observed_gap"):
            from autoloop import data

            quarterly = data.targets()["price_gap"]
            monthly = quarterly.reindex(self.months.asfreq("Q")).to_numpy()
            self._observed_gap = pd.Series(monthly, index=self.months).ffill().bfill()
        return self._observed_gap

    @property
    def condition_net(self) -> np.ndarray:
        """The borrower-condition index (log) less what unemployment alone would explain; zero before it is measured."""
        d = self.fitter.drivers
        return (d["borrower_condition"].to_numpy() - self.values["beta_u"] * d["unemployment_gap"].to_numpy()) * d["condition_observed"].to_numpy()

    def deal_paths(self, first: pd.Period, months: int, response: Response, observed_prices: bool = True) -> pl.Paths:
        """Realised paths for a deal's pool: unemployment moves entry through the national sensitivity, and the
        borrower-condition index moves entry and exits through the lender's measured response."""
        i = self.months.get_loc(first) if first in self.months else len(self.months)
        take = np.minimum(np.arange(i, i + months), len(self.months) - 1)
        year_ago = np.maximum(take - 12, 0)
        gap = self.observed_gap.to_numpy() if observed_prices else self.price_gap
        net = self.condition_net[take]
        unemployment_part = self.values["beta_u"] * self.fitter.drivers["unemployment_gap"].to_numpy()[take]
        return pl.Paths(price_gap=gap[take], unemployment_change=self.unemployment[take] - self.unemployment[year_ago],
                        entry_shift=unemployment_part + response.entry * net, cure_shift=np.zeros(months), exit_shift=-response.exit * net)

    def paths(self, first: pd.Period, months: int, observed_prices: bool = True) -> pl.Paths:
        """Realised paths for `months` months starting at `first`; past the end of history the last values are held."""
        i = self.months.get_loc(first) if first in self.months else len(self.months)
        take = np.minimum(np.arange(i, i + months), len(self.months) - 1)
        year_ago = np.maximum(take - 12, 0)
        gap = self.observed_gap.to_numpy() if observed_prices else self.price_gap
        return pl.Paths(price_gap=gap[take], unemployment_change=self.unemployment[take] - self.unemployment[year_ago],
                        entry_shift=self.entry_shift[take], cure_shift=self.cure_shift[take])


def fit_response(national: National, rates: pl.Rates, pools: dict, actuals: dict, skip_months: int = 8,
                 servicing: dict | None = None) -> Response:
    """The lender response that best reproduces several deals' lateness and cumulative defaults.

    pools: deal -> Pool at its cut-off date; actuals: deal -> monthly table with late_share and cum_default.
    The first months of each deal are left out: a new pool has nobody late, so ratios there are noisy.
    servicing: deal -> its own levels, where deals differ in the loans they hold (the same for all if not given).
    """
    from scipy.optimize import minimize

    def miss(v: np.ndarray) -> float:
        response = Response(entry=float(np.exp(v[0])), exit=float(np.exp(v[1])))
        total, n = 0.0, 0
        for deal, pool in pools.items():
            a = actuals[deal]
            flows = pl.project(pool, rates, national.deal_paths(pool.as_of + 1, len(a), response),
                               pl.Servicing() if servicing is None else servicing[deal])
            keep = np.arange(len(a)) >= skip_months
            late = np.log((flows["late_balance"] / flows["pool_end"]).to_numpy()[keep] / a["late_share"].to_numpy()[keep])
            default = np.log((flows["defaults"].cumsum() / pool.balance).to_numpy()[keep] / a["cum_default"].to_numpy()[keep])
            total += float((late ** 2).sum() + (default ** 2).sum())
            n += 2 * int(keep.sum())
        return total / n

    best = minimize(miss, np.log([0.5, 0.5]), method="Nelder-Mead", options={"xatol": 1e-3, "fatol": 1e-7, "maxiter": 200})
    return Response(entry=float(np.exp(best.x[0])), exit=float(np.exp(best.x[1])))


def calibrate_deal(pool: pl.Pool, rates: pl.Rates, paths: pl.Paths, actual: pd.DataFrame, months: int,
                   start: pl.Servicing = pl.Servicing()) -> pl.Servicing:
    """Deal-specific levels that reproduce the deal's own first `months` months of reports.

    Four figures are matched at that month: cumulative defaults (the level of falling late), cumulative
    net loss (the loss share on charge-off), the pool balance (prepayments) and interest collected to
    date (what late loans pay). Everything is as a share of the cut-off pool.
    """
    from scipy.optimize import brentq

    short = pl.Paths(paths.price_gap[:months], paths.unemployment_change[:months], paths.entry_shift[:months], paths.cure_shift[:months],
                     None if paths.exit_shift is None else paths.exit_shift[:months])
    target = actual.iloc[months - 1]
    interest_to_date = float(actual["interest"].iloc[:months].sum())
    servicing = start
    for _ in range(4):
        def run(**changes) -> pd.DataFrame:
            return pl.project(pool, rates, short, servicing.with_(**changes))

        servicing = servicing.with_(entry=brentq(lambda k: run(entry=k)["defaults"].sum() / pool.balance - target["cum_default"], 0.3, 3.0, xtol=1e-4))
        servicing = servicing.with_(prepay=brentq(lambda k: run(prepay=k)["pool_end"].iloc[-1] / pool.balance - target["pool_factor"], 0.2, 4.0, xtol=1e-4))
        flows = run()
        gap = (target["cum_net_loss"] * pool.balance - flows["net_loss"].sum()) / max(flows["defaults"].sum(), 1.0)
        servicing = servicing.with_(severity=float(np.clip(servicing.severity + gap, -0.3, 0.3)))
        late_interest = interest_to_date - pl.project(pool, rates, short, servicing.with_(interest_on_late=0.0))["interest"].sum()
        full_late = pl.project(pool, rates, short, servicing.with_(interest_on_late=1.0))["interest"].sum() - (interest_to_date - late_interest)
        servicing = servicing.with_(interest_on_late=float(np.clip(late_interest / max(full_late, 1.0), 0.0, 1.0)))
    return servicing


# ---- scenarios from today forward ---------------------------------------------------------

CONDITION_PATHS = ("fades", "persists", "worsens")


@dataclass
class Scenario:
    """One possible future: where it was drawn from and the monthly paths the pool needs."""
    window_start: pd.Period        # the month in history whose following years supply the unemployment, inventory and rate moves
    condition: str                 # what borrower condition does: one of CONDITION_PATHS
    unemployment_peak_rise: float  # largest rise in the unemployment rate along the path, in points
    paths: pl.Paths
    entry_level: float             # multiplier on the deal's rate of falling late (how wrong the deal's level may be)
    severity_added: float


def condition_path(start: float, months: int, kind: str, rng: np.random.Generator, noise_sd: float = 0.04, persistence: float = 0.89,
                   half_life: float = 18.0, drift_per_year: float = 0.10, drift_years: float = 2.0) -> np.ndarray:
    """Borrower condition net of unemployment (log index) over the coming months.

    fades     returns towards the 2017-2019 norm, halving every `half_life` months
    persists  stays where it is
    worsens   keeps rising at the 2022-2026 pace for `drift_years` more years, then holds
    Month-to-month noise of the size and persistence seen since 2022 is added to each.
    """
    t = np.arange(1, months + 1)
    if kind == "fades":
        base = start * 0.5 ** (t / half_life)
    elif kind == "persists":
        base = np.full(months, start)
    elif kind == "worsens":
        base = start + drift_per_year * np.minimum(t, 12.0 * drift_years) / 12.0
    else:
        raise ValueError(f"unknown condition path {kind!r}")
    noise = np.zeros(months)
    shock = rng.normal(0.0, noise_sd * np.sqrt(1.0 - persistence ** 2), months)
    for i in range(months):
        noise[i] = (persistence * noise[i - 1] if i else 0.0) + shock[i]
    return base + noise


def similar_starts(national: National, months: int, tolerance: float = 1.0) -> pd.PeriodIndex:
    """Months in history when unemployment stood about where it does now, with `months` of history after them."""
    gap = national.fitter.drivers["unemployment_gap"]
    last_full = gap.index[-1] - months
    return gap.index[(np.abs(gap - gap.iloc[-1]) <= tolerance).to_numpy() & (gap.index <= last_full)]


def future_drivers(national: National, start: pd.Period, first: pd.Period, months: int, condition: np.ndarray, beta_u: float) -> pd.DataFrame:
    """The national model's inputs from the end of history to `months` months after `first`.

    Unemployment, new-vehicle inventories and loan rates move from today's levels as they did after
    `start` in history. Used-vehicle supply follows from new-vehicle sales already made, with sales held
    at their latest yearly average. Between the end of history and `first` the last values are held.
    """
    from autoloop import data

    d = national.fitter.drivers
    last = d.index[-1]
    index = pd.period_range(last + 1, first + months - 1, freq="M")
    bridge = len(index) - months
    step = np.concatenate([np.zeros(bridge), np.arange(1, months + 1)]).astype(int)
    frame = pd.DataFrame(index=index)
    for column in ("unemployment_gap", "log_inventory", "real_rate_gap"):
        history = d[column]
        frame[column] = history.iloc[-1] + (history.loc[start: start + months].to_numpy()[step] - history.loc[start])
    frame["unemployment"] = d["unemployment"].iloc[-1] + (frame["unemployment_gap"] - d["unemployment_gap"].iloc[-1])
    frame["support"], frame["slow_exits"] = 0.0, 1.0
    # supply fixed by past sales: extend sales flat at their latest twelve-month average
    sales = data.fred("TOTALSA")
    sales = sales.reindex(pd.period_range(sales.index.min(), index[-1], freq="M")).interpolate().fillna(sales.iloc[-12:].mean())
    supply = np.log(sum(sales.shift(k) for k in range(12, 61)) / 49.0)
    known = data.used_supply().reindex(d.index)
    frame["log_used_supply"] = d["log_used_supply"].iloc[-1] + (supply.reindex(index) - known.iloc[-1]).to_numpy()   # the trend was fitted before 2020
    frame["log_used_vs_new"], frame["cpi"] = np.nan, np.nan
    observed = data.borrower_condition()
    net = np.concatenate([np.full(bridge, np.nan), condition])
    frame["borrower_condition"] = net + beta_u * frame["unemployment_gap"].to_numpy()
    held = observed.reindex(index[:bridge]).ffill().fillna(observed.iloc[-1]).to_numpy()   # the index runs a little past the other series
    frame.iloc[:bridge, frame.columns.get_loc("borrower_condition")] = held
    frame["condition_observed"] = 1.0
    return frame[d.columns]


def draw(national: National, response: Response, first: pd.Period, months: int, rng: np.random.Generator,
         weights: dict[str, float] | None = None, values: dict | None = None, level_sd: float = 0.06, severity_sd: float = 0.02,
         condition: str | None = None, start: pd.Period | None = None) -> Scenario:
    """Draw one scenario for the `months` months beginning at `first` (the month after the pool's date).

    weights: probability of each borrower-condition path (equal if not given).
    values: national-model parameters to use (the best fit if not given), for example a posterior draw.
    level_sd, severity_sd: how uncertain the deal's own levels are, judged from how far projections made
    at ten months missed on earlier deals.
    """
    from autoloop import data

    values = national.values if values is None else national.fitter.complete(values)
    weights = weights or {k: 1.0 / len(CONDITION_PATHS) for k in CONDITION_PATHS}
    kind = condition or str(rng.choice(list(weights), p=np.array(list(weights.values())) / sum(weights.values())))
    start = start or rng.choice(similar_starts(national, months))
    d = national.fitter.drivers
    observed = data.borrower_condition()
    now = float(observed.iloc[-1] - values["beta_u"] * d["unemployment_gap"].iloc[-1])
    net = condition_path(now, months, kind, rng)
    future = future_drivers(national, start, first, months, net, values["beta_u"])
    model, state, price_now = national.jump_off(values)
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        out = model.simulate(len(future), state=state, unemployment_before=national.unemployment, **national.fitter.inputs(values, future))
    # prices: the model's moves from here, added to the latest observed gap
    price = national.observed_gap.iloc[-1] + (out["price_gap"][-months:] - price_now)
    unemployment = np.concatenate([national.unemployment, national.fitter.base.u_bar + future["unemployment_gap"].to_numpy()])
    change = (unemployment[12:] - unemployment[:-12])[-months:]
    gap = future["unemployment_gap"].to_numpy()[-months:]
    moved = net - now if response.from_today else net
    paths = pl.Paths(price_gap=price, unemployment_change=change, entry_shift=values["beta_u"] * gap + response.entry * moved,
                     cure_shift=np.zeros(months), exit_shift=-response.exit * moved)
    return Scenario(window_start=start, condition=kind, unemployment_peak_rise=float(gap.max() - d["unemployment_gap"].iloc[-1]), paths=paths,
                    entry_level=float(np.exp(rng.normal(0.0, level_sd))), severity_added=float(rng.normal(0.0, severity_sd)))
