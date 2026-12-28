"""A closed-loop monthly model of an auto loan market.

Three blocks step forward together:

  borrowers  cohorts of loans move between current, delinquent, defaulted and
             paid off; unemployment drives entry into delinquency.
  auction    defaults become repossessions, which are forced supply at the
             wholesale auction; the used-vehicle price clears forced and
             voluntary supply against dealer demand, with sluggish adjustment.
  lenders    loss surprises tighten lending standards, which cut originations,
             improve the credit quality of new loans, shrink loan sizes and
             reduce the credit available to used-vehicle buyers. Under loss
             pressure lenders can also defer charge-offs, which slows exits
             from delinquency.

Loan terms are carried by each monthly cohort. Loan amount, payment-to-income
and loan-to-value at origination move with vehicle prices and standards. They
set the cohort's propensity to go delinquent, the dollars it owes, and how
much of its balance a repossession recovers when prices later change.

Prices feed back into losses through severity, and, if switched on, into
default and exits through borrower equity and into repossession policy.

Parameter provenance is noted on each field: [pub] published coefficient,
[anchor] loosely based on a published figure, [guess] no evidence found.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

X_LAGS = 12  # months of price history kept (for year-on-year changes)


@dataclass(frozen=True)
class Params:
    term: int = 72                 # loan term in months
    apr: float = 0.09              # note rate, for the amortisation schedule

    # --- borrowers
    entry_peak: float = 0.012      # [guess] monthly current -> delinquent at the seasoning peak
    seasoning_peak: int = 12       # [anchor] losses peak in the first year or two
    beta_u: float = 0.09           # [pub] +9% entry risk per point of unemployment (Cleveland Fed, 2000-2019)
    cure: float = 0.25             # [guess] monthly delinquent -> current
    default_rate: float = 0.12     # [guess] monthly delinquent -> default
    prepay: float = 0.015          # [anchor] about 45% of loans prepaid within 36 months
    pay_el: float = 0.0            # elasticity of a cohort's delinquency entry to its payment-to-income at origination
    ltv_el: float = 0.0            # elasticity of a cohort's delinquency entry to its loan-to-value at origination
    xi: float = 0.0                # lenders defer charge-offs under loss pressure: fall in charge-off rate per unit of loss surprise
    omega: float = 0.0             # equity -> default: elasticity of delinquent -> default to the price gap
    kappa: float = 0.0             # equity -> exits: elasticity of prepayment and cure to the price gap

    # --- severity
    lgd0: float = 0.49             # [pub] Fed supervisory intercept
    severity_mode: str = "structural"  # "structural": recovery scales with price; "fed_yoy": Fed coefficient on yearly change
    lgd_price_yoy: float = 0.21    # [pub] Fed: -0.0021 of LGD per 1% yearly change in used prices
    lgd_u_yoy: float = 0.0168      # [pub] Fed: +0.0168 of LGD per point of yearly change in unemployment

    # --- repossession and the auction
    repo_weights: tuple = (0.3, 0.4, 0.3)  # [guess] months from default to auction
    psi: float = 0.0               # lenders repossess less when prices are weak (0 = policy fixed)
    forced_share: float = 0.40     # [anchor] lease, fleet and repossession share of auction units
    repo_share: float = 0.10       # [guess] repossession share of auction units
    eps: float = 2.0               # [anchor] buyers' price elasticity (new-vehicle range 1.5 to 3)
    eta: float = 1.0               # [guess] voluntary sellers' supply elasticity
    lam: float = 0.25              # [guess] monthly speed of price adjustment
    c_u: float = 0.02              # [guess] fall in auction demand per point of unemployment

    # --- lenders
    theta1: float = 0.5            # [guess] tightening per unit of proportional loss surprise
    tau: float = 6.0               # [guess] months for standards to adjust
    loss_smoothing: float = 6.0    # [guess] months over which lenders average realised losses
    theta3: float = 0.0            # loosening per year since the last loss surprise (lender memory)
    memory_cap_years: float = 5.0
    g_s: float = 1.0               # [guess] originations fall exp(-g_s * standards)
    b_s: float = 1.0               # [guess] new-loan default propensity falls exp(-b_s * standards)
    c_a: float = 0.5               # [guess] auction demand falls c_a per unit of standards
    # terms at origination, as log deviations from normal, per unit of the price gap (x) and of standards (s)
    size_x: float = 0.0            # loan amount per unit of the price gap (1 = loans scale with prices)
    size_s: float = 0.0            # loan amount falls size_s per unit of standards
    pti_x: float | None = None     # payment-to-income per unit of the price gap (None: same as loan amount)
    pti_s: float | None = None     # payment-to-income per unit of standards (None: same as loan amount)
    ltv_x: float = 0.0             # loan-to-value per unit of the price gap
    ltv_s: float = 0.0             # loan-to-value per unit of standards

    u_bar: float = 4.5             # unemployment rate at which the market is in balance


@dataclass
class State:
    current: np.ndarray    # loans current, by age
    delinquent: np.ndarray  # loans delinquent, by age
    quality: np.ndarray    # delinquency-propensity multiplier of each cohort, by age (set at origination)
    size: np.ndarray       # loan size of each cohort relative to normal, by age
    exposure: np.ndarray   # log of what each cohort owes against its vehicle at trend prices, relative to normal, by age
    defaults: np.ndarray   # defaults (loan count) in each of the last len(repo_weights) months
    x: np.ndarray          # log price gap in each of the last X_LAGS + 1 months, newest first
    standards: float
    loss_surprise: float   # smoothed proportional loss surprise
    memory: float          # years since the last positive loss surprise

    def copy(self) -> "State":
        return State(self.current.copy(), self.delinquent.copy(), self.quality.copy(), self.size.copy(),
                     self.exposure.copy(), self.defaults.copy(), self.x.copy(), self.standards, self.loss_surprise, self.memory)

    def to_vector(self) -> np.ndarray:
        return np.concatenate([self.current, self.delinquent, self.quality, self.size, self.exposure, self.defaults, self.x,
                               [self.standards, self.loss_surprise, self.memory]])

    @classmethod
    def from_vector(cls, v: np.ndarray, term: int, n_lags: int) -> "State":
        i = 0
        parts = []
        for width in (term, term, term, term, term, n_lags, X_LAGS + 1):
            parts.append(np.array(v[i:i + width], dtype=float))
            i += width
        return cls(*parts, standards=float(v[i]), loss_surprise=float(v[i + 1]), memory=float(v[i + 2]))


class Model:
    # fields that change the balanced state; everything else only matters away from it
    STRUCTURAL = ("term", "apr", "entry_peak", "seasoning_peak", "cure", "default_rate", "prepay", "lgd0", "repo_weights")

    def __init__(self, params: Params | None = None, like: "Model | None" = None):
        """`like`: a model whose balanced state can be reused (same structural fields)."""
        self.p = params or Params()
        p = self.p
        ages = np.arange(p.term)
        # seasoning shape: rises to 1 at the peak, then decays, so that tier
        # differences fade late in a loan's life
        self.seasoning = (np.maximum(ages, 0.5) / p.seasoning_peak) * np.exp(1.0 - np.maximum(ages, 0.5) / p.seasoning_peak)
        r = p.apr / 12.0
        self.balance = (1.0 - (1.0 + r) ** -(p.term - ages)) / (1.0 - (1.0 + r) ** -p.term)  # per $1 originated
        self._steady: State | None = None
        self.loss_bar = float("nan")
        self.repo_bar = float("nan")
        if like is not None and all(getattr(like.p, f) == getattr(p, f) for f in self.STRUCTURAL):
            self._steady, self.loss_bar, self.repo_bar = like._steady, like.loss_bar, like.repo_bar
            self.steady_flows = like.steady_flows
        else:
            self._find_steady_state()

    # ------------------------------------------------------------------ price
    def clearing_gap(self, repo_ratio: float, demand_shift: float) -> float:
        """Log price gap that clears the auction (unlinearised).

        forced supply + voluntary supply = demand, each in units of normal volume:
            (forced - repo) + repo * repo_ratio + (1 - forced) * exp(eta * x) = exp(demand_shift) * exp(-eps * x)
        """
        p = self.p
        forced = (p.forced_share - p.repo_share) + p.repo_share * repo_ratio
        voluntary, demand = 1.0 - p.forced_share, np.exp(demand_shift)
        low, high = -5.0, 5.0
        for _ in range(60):
            mid = 0.5 * (low + high)
            if forced + voluntary * np.exp(p.eta * mid) - demand * np.exp(-p.eps * mid) > 0.0:
                high = mid
            else:
                low = mid
        return 0.5 * (low + high)

    # ------------------------------------------------------------------- step
    def step(self, s: State, unemployment: float | None = None, unemployment_year_ago: float | None = None,
             demand_shock: float = 0.0, funding_shock: float = 0.0, entry_shock: float = 0.0,
             exit_shock: float = 0.0, cure_shock: float = 0.0) -> tuple[State, dict]:
        """Advance one month. Returns the new state and the month's flows."""
        p = self.p
        u = p.u_bar if unemployment is None else unemployment
        u_lag = u if unemployment_year_ago is None else unemployment_year_ago
        s = s.copy()

        # 1. lenders: standards move toward their target
        target = p.theta1 * s.loss_surprise + funding_shock - p.theta3 * min(s.memory, p.memory_cap_years)
        standards = s.standards + (target - s.standards) / p.tau

        # 2. auction: repossessions from recent defaults, then the price
        x_prev = s.x[0]
        repo_policy = np.exp(p.psi * x_prev)
        repos = repo_policy * float(np.dot(p.repo_weights, s.defaults))
        repo_ratio = repos / self.repo_bar if self.repo_bar == self.repo_bar else 1.0
        demand_shift = -p.c_a * standards - p.c_u * (u - p.u_bar) + demand_shock
        x_star = self.clearing_gap(repo_ratio, demand_shift)
        x = x_prev + p.lam * (x_star - x_prev)

        # 3. borrowers
        entry = np.clip(p.entry_peak * self.seasoning * s.quality * np.exp(p.beta_u * (u - p.u_bar) + entry_shock), 0.0, 0.9)
        prepay = np.clip(p.prepay * np.exp(p.kappa * x), 0.0, 0.9)
        cure = p.cure * np.exp(p.kappa * x + exit_shock + cure_shock)
        default = p.default_rate * np.exp(-p.omega * x - p.xi * s.loss_surprise + exit_shock)
        scale = np.maximum(1.0, cure + default)  # keep the two exits from exceeding the stock
        cure, default = cure / scale, default / scale

        new_dq = s.current * entry
        prepaid = s.current * (1.0 - entry) * prepay
        cured = s.delinquent * cure
        defaulted = s.delinquent * default
        current = s.current - new_dq - prepaid + cured
        delinquent = s.delinquent + new_dq - cured - defaulted

        # 4. severity and losses
        dollars = s.size * self.balance  # balance per loan: the cohort's loan size times the amortisation factor
        if p.severity_mode == "structural":
            # recovery is the vehicle's value today against the balance owed: a cohort that
            # borrowed more against its car, or bought when prices were high, recovers a smaller share
            lgd_by_cohort = 1.0 - (1.0 - p.lgd0) * np.exp(x - s.exposure)
        elif p.severity_mode == "fed_yoy":
            lgd_by_cohort = np.full(p.term, p.lgd0 - p.lgd_price_yoy * (x - s.x[X_LAGS - 1]))
        else:
            raise ValueError(f"unknown severity_mode {p.severity_mode!r}")
        lgd_by_cohort = np.clip(lgd_by_cohort + p.lgd_u_yoy * (u - u_lag), 0.0, 1.0)
        default_balance = float((defaulted * dollars).sum())
        pool_balance = float(((s.current + s.delinquent) * dollars).sum())
        losses = float((defaulted * dollars * lgd_by_cohort).sum())
        lgd = losses / default_balance if default_balance > 0 else float(lgd_by_cohort.mean())
        loss_rate = 12.0 * losses / pool_balance if pool_balance > 0 else 0.0
        if self.loss_bar == self.loss_bar:
            surprise = loss_rate / self.loss_bar - 1.0
            loss_surprise = s.loss_surprise + (surprise - s.loss_surprise) / p.loss_smoothing
        else:
            loss_surprise = 0.0
        memory = 0.0 if loss_surprise > 1e-6 else s.memory + 1.0 / 12.0

        # 5. new lending, and everyone gets a month older (loans at term pay off)
        originations = np.exp(-p.g_s * standards)
        log_size = p.size_x * x - p.size_s * standards
        loan_size = float(np.exp(log_size))
        pti = (p.size_x if p.pti_x is None else p.pti_x) * x + (-p.size_s if p.pti_s is None else p.pti_s) * standards
        ltv = p.ltv_x * x + p.ltv_s * standards
        # A cohort's propensity to go delinquent is set at origination: credit
        # quality, payment burden and loan-to-value.
        propensity = float(np.exp(-p.b_s * standards + p.pay_el * pti + p.ltv_el * ltv))
        # What the cohort owes against its vehicle valued at trend prices: its
        # loan-to-value, plus the price gap it bought at, which it stands to lose.
        exposure = (ltv + x) if (p.size_x or p.size_s or p.ltv_x or p.ltv_s) else 0.0
        new = State(
            current=np.concatenate([[originations], current[:-1]]),
            delinquent=np.concatenate([[0.0], delinquent[:-1]]),
            quality=np.concatenate([[propensity], s.quality[:-1]]),
            size=np.concatenate([[loan_size], s.size[:-1]]),
            exposure=np.concatenate([[exposure], s.exposure[:-1]]),
            defaults=np.concatenate([[float(defaulted.sum())], s.defaults[:-1]]),
            x=np.concatenate([[x], s.x[:-1]]),
            standards=standards,
            loss_surprise=loss_surprise,
            memory=memory,
        )
        loans = float((s.current + s.delinquent).sum())
        flows = {
            "price_gap": x, "clearing_gap": x_star, "standards": standards, "loss_surprise": loss_surprise,
            "lgd": lgd, "loss_rate": loss_rate, "defaults": float(defaulted.sum()), "repos": repos,
            "repo_ratio": repo_ratio, "originations": originations * loan_size, "origination_count": originations,
            "loan_size": loan_size,
            "delinquent_share": float((s.delinquent * dollars).sum()) / pool_balance if pool_balance > 0 else 0.0,
            "delinquency_rate": float(s.delinquent.sum()) / loans if loans > 0 else 0.0,
            "default_rate_annual": 12.0 * float(defaulted.sum()) / loans if loans > 0 else 0.0,
            "pool_balance": pool_balance,
            # balance-weighted flows, annualised, comparable with credit-bureau flow measures
            "entry_rate": 12.0 * float((new_dq * dollars).sum()) / max(float((s.current * dollars).sum()), 1e-12),
            "default_flow": 12.0 * default_balance / pool_balance if pool_balance > 0 else 0.0,
        }
        return new, flows

    # ----------------------------------------------------------- steady state
    def _find_steady_state(self) -> None:
        p = self.p
        s = State(np.zeros(p.term), np.zeros(p.term), np.ones(p.term), np.ones(p.term), np.zeros(p.term),
                  np.zeros(len(p.repo_weights)), np.zeros(X_LAGS + 1), 0.0, 0.0, 0.0)
        flows = {}
        for _ in range(4 * p.term):
            s, flows = self.step(s)
            s.standards, s.loss_surprise, s.memory = 0.0, 0.0, 0.0
            s.x[:] = 0.0
            s.quality[:], s.size[:], s.exposure[:] = 1.0, 1.0, 0.0
        self.loss_bar = flows["loss_rate"]
        self.repo_bar = float(np.dot(p.repo_weights, s.defaults))
        self._steady = s
        self.steady_flows = flows

    def steady_state(self) -> State:
        return self._steady.copy()

    # ------------------------------------------------------------- simulation
    def simulate(self, months: int, unemployment: np.ndarray | None = None, demand_shock: np.ndarray | None = None,
                 funding_shock: np.ndarray | None = None, state: State | None = None,
                 entry_shock: np.ndarray | None = None, exit_shock: np.ndarray | None = None,
                 cure_shock: np.ndarray | None = None, unemployment_before: np.ndarray | None = None,
                 return_state: bool = False):
        """Run forward month by month and return each flow as an array.

        state: where to start (the balanced state if not given).
        unemployment_before: the twelve months of unemployment before the first month, for year-on-year
        changes when continuing from a saved state.
        return_state: also return the state after the last month.
        """
        p = self.p
        e = np.zeros(months) if entry_shock is None else np.asarray(entry_shock, float)
        z = np.zeros(months) if exit_shock is None else np.asarray(exit_shock, float)
        c = np.zeros(months) if cure_shock is None else np.asarray(cure_shock, float)
        u = np.full(months, p.u_bar) if unemployment is None else np.asarray(unemployment, float)
        d = np.zeros(months) if demand_shock is None else np.asarray(demand_shock, float)
        f = np.zeros(months) if funding_shock is None else np.asarray(funding_shock, float)
        s = self.steady_state() if state is None else state.copy()
        rows = []
        before = None if unemployment_before is None else np.asarray(unemployment_before, float)[-12:]
        for t in range(months):
            u_lag = u[t - 12] if t >= 12 else (p.u_bar if before is None else before[t])
            s, flows = self.step(s, u[t], u_lag, d[t], f[t], e[t], z[t], c[t])
            flows["unemployment"] = u[t]
            rows.append(flows)
        out = {key: np.array([row[key] for row in rows]) for key in rows[0]}
        return (out, s) if return_state else out

    def with_params(self, **changes) -> "Model":
        return Model(replace(self.p, **changes), like=self)


def recession_path(months: int, peak_rise: float = 5.0, start: int = 12, ramp: int = 12, hold: int = 12,
                   recovery: int = 36, base: float = 4.5) -> np.ndarray:
    """Unemployment that rises by `peak_rise` points, holds, and recovers."""
    u = np.full(months, base)
    for t in range(months):
        k = t - start
        if 0 <= k < ramp:
            u[t] = base + peak_rise * (k + 1) / ramp
        elif ramp <= k < ramp + hold:
            u[t] = base + peak_rise
        elif ramp + hold <= k < ramp + hold + recovery:
            u[t] = base + peak_rise * (1.0 - (k - ramp - hold + 1) / recovery)
    return u
