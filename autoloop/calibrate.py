"""Fit the loop's strengths and speeds to public history.

The model is driven by observed unemployment, new-vehicle inventories, loan
rates and a pandemic-support indicator, optionally with used-vehicle supply
and a borrower-condition index measured from loan-level filings. Its quarterly
output is compared with observed series (see autoloop.data.targets). Up to
twenty-one parameters are estimated; any of them can instead be held at a value fixed from outside
evidence, and everything else stays at its Params value.

History is short, about three cycles, so the estimates are loose. The
likelihood is discounted for the persistence of the fitting errors, and the
result should be read as a range, not a point.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from . import data
from .model import Model, Params

SERIES = ("price_gap", "entry", "default", "originations", "subprime_share", "loan_size", "delinquent_stock")

# name -> (start value, prior centre, prior log-sd, kind); "pos" is fitted in logs, "unit" on a logit scale
FITTED = {
    "theta1": (0.5, 0.5, 1.5, "pos"),          # lender tightening per unit of loss surprise
    "tau": (6.0, 6.0, 1.0, "pos"),             # months for standards to adjust
    "loss_smoothing": (6.0, 6.0, 1.0, "pos"),  # months over which lenders average losses
    "g_s": (1.0, 1.0, 1.5, "pos"),             # originations response to standards
    "b_s": (1.0, 1.0, 1.5, "pos"),             # credit-quality response to standards
    "c_a": (0.5, 0.5, 1.5, "pos"),             # auction demand response to standards
    "c_u": (0.02, 0.02, 1.5, "pos"),           # auction demand response to unemployment
    "c_n": (0.3, 0.3, 1.5, "pos"),             # auction demand response to new-vehicle scarcity
    "c_r": (0.01, 0.01, 1.5, "pos"),           # auction demand response to real loan rates
    "eps": (2.0, 2.0, 0.5, "pos"),             # buyers' price elasticity (published range 1.5 to 3 for new vehicles)
    "beta_u": (0.09, 0.09, 0.5, "pos"),        # entry into delinquency per point of unemployment (published 0.09)
    "lam": (0.25, 0.25, 1.0, "unit"),          # monthly speed of price adjustment
    "support": (0.5, 0.5, 1.5, "pos"),         # fall in entry while pandemic support was in place
    "share_k": (1.0, 1.0, 1.5, "pos"),         # subprime share of originations per unit of standards
    "size_x": (1.0, 1.0, 0.7, "pos"),          # loan size per unit of the price gap (1 = loans scale with prices)
    "size_s": (0.2, 0.2, 1.5, "pos"),          # loan size response to standards
    "pay_el": (0.45, 0.45, 0.7, "pos"),        # delinquency response to loan size (a Fed note implies about 0.45)
    "xi": (0.5, 0.5, 1.5, "pos"),              # charge-off deferral per unit of loss surprise
    "repo_frac": (0.25, 0.25, 1.0, "unit"),    # repossessions as a share of forced auction supply (0.25 = 10% of all units)
    # borrower condition, measured from loan-level filings (see Fitter.condition)
    "cond_entry": (0.5, 0.5, 1.5, "unit"),     # weight on the measured index, against the unemployment rule, in entry
    "cond_cure": (0.5, 0.5, 1.0, "pos"),       # fall in the cure rate per unit of the log index
}
NAMES = tuple(FITTED)
CONDITION = ("cond_entry", "cond_cure")
NOT_MODEL_FIELDS = ("c_n", "c_r", "support", "share_k", "repo_frac") + CONDITION
MODEL_FIELDS = tuple(n for n in NAMES if n not in NOT_MODEL_FIELDS)


def to_free(values: dict[str, float]) -> np.ndarray:
    out = []
    for name in NAMES:
        v = values[name]
        out.append(np.log(v / (1 - v)) if FITTED[name][3] == "unit" else np.log(v))
    return np.array(out)


def from_free(z: np.ndarray) -> dict[str, float]:
    return {name: float(1 / (1 + np.exp(-z[i])) if FITTED[name][3] == "unit" else np.exp(z[i])) for i, name in enumerate(NAMES)}


def start_values() -> dict[str, float]:
    return {name: spec[0] for name, spec in FITTED.items()}


def _transform(name: str, value: float) -> float:
    return float(np.log(value / (1 - value)) if FITTED[name][3] == "unit" else np.log(value))


def log_prior(z: np.ndarray, skip: tuple | set = (), priors: dict | None = None) -> float:
    """Log prior of a full parameter vector, leaving out any names in `skip` (those held fixed).

    priors: name -> (centre, sd) to use in place of the defaults in FITTED.
    """
    total = 0.0
    for i, name in enumerate(NAMES):
        if name in skip:
            continue
        _, centre, sd, _ = FITTED[name]
        if priors and name in priors:
            centre, sd = priors[name]
        total += -0.5 * ((z[i] - _transform(name, centre)) / sd) ** 2
    return total


@dataclass
class Fitter:
    base: Params
    drivers: pd.DataFrame
    observed: pd.DataFrame
    reference: Model
    series: tuple = SERIES            # which observed series enter the fit
    fixed: dict = field(default_factory=dict)  # parameters held at values from outside evidence
    supply_pass_through: float = 0.0  # weight on the predetermined used-vehicle supply series in the auction (1 = one for one)
    exit_shift: float = 0.0           # log change in cure and charge-off rates from 2022, as measured in loan-level data
    priors: dict = field(default_factory=dict)  # name -> (centre, sd), replacing the default prior
    # Whether the measured borrower-condition index is used. Where it is observed (from mid-2017) the
    # period part of entry into delinquency becomes a blend: (1 - cond_entry) of the unemployment rule
    # with its pandemic-support term, and cond_entry of the measured index. The cure rate falls by
    # cond_cure per unit of the log index.
    condition: bool = False

    @classmethod
    def build(cls, base: Params | None = None, start: str = "2004Q1", end: str = "2026Q3", **settings) -> "Fitter":
        base = base or Params()
        drivers = data.monthly_drivers(end=str(pd.Period(end, "Q").asfreq("M", "end")))
        if not settings.get("condition", False):   # the two strengths do nothing, so they are not fitted
            settings["fixed"] = {**{name: 0.0 for name in CONDITION}, **settings.get("fixed", {})}
        return cls(base, drivers, data.targets(start, end), Model(base), **settings)

    def complete(self, values: dict[str, float]) -> dict[str, float]:
        """Values with the fixed parameters put in."""
        return {**values, **self.fixed}

    def params(self, values: dict[str, float]) -> Params:
        values = self.complete(values)
        return replace(self.base, repo_share=values["repo_frac"] * self.base.forced_share,
                       **{name: values[name] for name in MODEL_FIELDS})

    def run(self, values: dict[str, float], drivers: pd.DataFrame | None = None) -> tuple[Model, dict[str, np.ndarray]]:
        """The model and its raw monthly output over the drivers' months."""
        values = self.complete(values)
        d = self.drivers if drivers is None else drivers
        model = Model(self.params(values), like=self.reference)
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            out = model.simulate(len(d), **self.inputs(values, d))
        return model, out

    def inputs(self, values: dict[str, float], drivers: pd.DataFrame) -> dict[str, np.ndarray]:
        """What the model is fed each month, built from the drivers: unemployment and the four shocks."""
        values = self.complete(values)
        d = drivers
        demand = (-values["c_n"] * d["log_inventory"].to_numpy() - values["c_r"] * d["real_rate_gap"].to_numpy()
                  - self.supply_pass_through * d["log_used_supply"].to_numpy())  # more supply acts like less demand
        entry_shock, cure_shock = self.shocks(values, d)
        return {"unemployment": self.base.u_bar + d["unemployment_gap"].to_numpy(), "demand_shock": demand, "entry_shock": entry_shock,
                "exit_shock": self.exit_shift * d["slow_exits"].to_numpy(), "cure_shock": cure_shock}

    def shocks(self, values: dict[str, float], drivers: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """Monthly shifts to log entry into delinquency (on top of the model's own unemployment term) and
        to the log cure rate."""
        values = self.complete(values)
        support = -values["support"] * drivers["support"].to_numpy()
        if not self.condition:
            return support, np.zeros(len(drivers))
        seen = drivers["condition_observed"].to_numpy()
        index = drivers["borrower_condition"].to_numpy()
        weight = values["cond_entry"] * seen
        rule = values["beta_u"] * drivers["unemployment_gap"].to_numpy() + support   # what the model would otherwise use
        # the model adds beta_u x unemployment gap itself, so the shift is the blend less that term
        entry = (1.0 - weight) * rule + weight * index - values["beta_u"] * drivers["unemployment_gap"].to_numpy()
        return entry, -values["cond_cure"] * index * seen

    def simulate(self, values: dict[str, float], drivers: pd.DataFrame | None = None) -> pd.DataFrame:
        """Model output by quarter, in the same units as the observed targets (before removing means)."""
        values = self.complete(values)
        d = self.drivers if drivers is None else drivers
        model, out = self.run(values, d)
        quarter = d.index.asfreq("Q")
        steady = model.steady_flows
        monthly = pd.DataFrame(
            {
                "price_gap": out["price_gap"],
                "entry": out["entry_rate"],
                "default": out["default_flow"],
                "originations": out["originations"],
                "subprime_share": -values["share_k"] * out["standards"],
                "loan_size": out["loan_size"],
                "delinquent_stock": out["delinquent_share"],
                "repos": out["repos"],
                "standards": out["standards"],
                "loss_rate": out["loss_rate"],
            },
            index=d.index,
        )
        with np.errstate(divide="ignore", invalid="ignore"):
            monthly["loan_size"] = np.log(out["loan_size"])
        q = monthly.groupby(quarter).mean()
        with np.errstate(divide="ignore", invalid="ignore"):
            q["entry"] = np.log(q["entry"] / steady["entry_rate"])
            q["default"] = np.log(q["default"] / steady["default_flow"])
            q["originations"] = np.log(q["originations"])
            q["delinquent_stock"] = np.log(q["delinquent_stock"] / steady["delinquent_share"])
        return q

    def residuals(self, values: dict[str, float]) -> pd.DataFrame:
        """Observed less model, each series with its own average gap removed."""
        model = self.simulate(values).reindex(self.observed.index)[list(self.series)]
        gap = self.observed[list(self.series)] - model
        return gap - gap.mean()

    def counts(self) -> np.ndarray:
        """Quarters observed for each series (loan size starts in 2008)."""
        return self.observed[list(self.series)].notna().sum().to_numpy(float)

    def sse(self, values: dict[str, float]) -> np.ndarray:
        r = self.residuals(values).to_numpy()
        missing = self.observed[list(self.series)].isna().to_numpy()
        if not np.isfinite(r[~missing]).all():
            return np.full(len(self.series), np.inf)
        return np.nansum(np.where(missing, np.nan, r) ** 2, axis=0)

    def log_posterior(self, z: np.ndarray, weights: np.ndarray | None = None, also_fixed: dict | None = None) -> float:
        """Gaussian likelihood with each series' error variance concentrated out, plus the prior.

        weights: effective observations per series (defaults to the actual count).
        also_fixed: further parameters to hold at given values for this evaluation.
        """
        if np.abs(z).max() > 12:
            return -np.inf
        held = {**self.fixed, **(also_fixed or {})}
        sse = self.sse({**from_free(z), **held})
        if not np.isfinite(sse).all():
            return -np.inf
        n = self.counts()
        w = n if weights is None else weights
        return float(-0.5 * (w * np.log(sse / n)).sum() + log_prior(z, skip=set(held), priors=self.priors))

    def effective_weights(self, values: dict[str, float]) -> np.ndarray:
        """Observations per series discounted for first-order persistence in the errors."""
        r = self.residuals(values)
        rho = np.clip(np.array([_persistence(r[c]) for c in self.series]), 0.0, 0.98)
        return self.counts() * (1 - rho) / (1 + rho)

    def fit_table(self, values: dict[str, float]) -> pd.DataFrame:
        r = self.residuals(values)
        obs = self.observed[list(self.series)]
        return pd.DataFrame(
            {
                "r_squared": 1 - (r ** 2).sum() / ((obs - obs.mean()) ** 2).sum(),
                "error_sd": r.std(),
                "observed_sd": obs.std(),
                "error_persistence": [_persistence(r[c]) for c in self.series],
            }
        )


def _persistence(series: pd.Series) -> float:
    """First-order autocorrelation of a series, ignoring missing quarters."""
    values = series.dropna().to_numpy()
    return float(np.corrcoef(values[1:], values[:-1])[0, 1]) if len(values) > 3 else 0.0


def find_mode(fitter: Fitter, starts: int = 4, seed: int = 0, weights: np.ndarray | None = None, maxiter: int = 3000,
              fixed: dict[str, float] | None = None) -> tuple[dict[str, float], float]:
    """Best-fitting parameters from several random starting points.

    fixed: parameters held at given values, in addition to the fitter's own, while the others are fitted.
    """
    from scipy.optimize import minimize

    extra = dict(fixed or {})
    held = {**fitter.fixed, **extra}
    free = [i for i, name in enumerate(NAMES) if name not in held]
    template = to_free(start_values())  # held entries are placeholders; their values come from `held`

    def expand(part: np.ndarray) -> np.ndarray:
        z = template.copy()
        z[free] = part
        return z

    def value(part: np.ndarray) -> float:
        return fitter.log_posterior(expand(part), weights, also_fixed=extra)

    rng = np.random.default_rng(seed)
    z0 = template[free]
    best_z, best_value = z0, value(z0)
    for k in range(starts):
        guess = z0 if k == 0 else z0 + rng.normal(0, 0.7, len(z0))
        result = minimize(lambda part: -value(part), guess, method="Nelder-Mead",
                          options={"maxiter": maxiter, "xatol": 1e-3, "fatol": 1e-4, "adaptive": True})
        if -result.fun > best_value:
            best_z, best_value = result.x, -result.fun
    return {**from_free(expand(best_z)), **held}, best_value


def sample(fitter: Fitter, mode: dict[str, float], weights: np.ndarray, draws: int = 6000, burn: int = 2000,
           seed: int = 1) -> pd.DataFrame:
    """Random-walk Metropolis around the mode, with the step size tuned during burn-in.

    Parameters the fitter holds fixed are not moved.
    """
    rng = np.random.default_rng(seed)
    moving = np.array([name not in fitter.fixed for name in NAMES])
    z = to_free({**mode, **{name: FITTED[name][0] for name in fitter.fixed}})
    current = fitter.log_posterior(z, weights)
    scale = np.where(moving, 0.08, 0.0)
    kept, accepted, window = [], 0, []
    for i in range(draws + burn):
        proposal = z + rng.normal(0, 1, len(z)) * scale
        value = fitter.log_posterior(proposal, weights)
        ok = np.log(rng.uniform()) < value - current
        if ok:
            z, current = proposal, value
        window.append(ok)
        if i < burn and len(window) == 100:
            rate = np.mean(window)
            scale *= 1.25 if rate > 0.30 else 0.8 if rate < 0.15 else 1.0
            window = []
        if i >= burn:
            accepted += ok
            kept.append(z.copy())
    frame = pd.DataFrame([fitter.complete(from_free(row)) for row in kept])
    frame.attrs["acceptance"] = accepted / draws
    return frame
