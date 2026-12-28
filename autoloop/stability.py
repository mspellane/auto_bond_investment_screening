"""Where the closed loop corrects itself and where it runs away.

The one-month map is linearised around the steady state. If every eigenvalue
of that linear map lies inside the unit circle, a small disturbance dies out;
the largest modulus (the spectral radius) says how fast. A dominant complex
pair means the return is a damped cycle, and its angle gives the period.
A modulus above one means disturbances grow: a runaway feedback loop.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .model import Model, Params, State, recession_path


@dataclass
class Stability:
    spectral_radius: float
    half_life_months: float     # of the slowest-decaying mode; inf if not decaying
    oscillates: bool            # the slowest mode is a cycle
    period_months: float        # of that cycle; inf if none
    eigenvalue: complex

    @property
    def regime(self) -> str:
        if self.spectral_radius >= 1.0:
            return "runaway cycle" if self.oscillates else "runaway"
        return "damped cycle" if self.oscillates else "self-correcting"


def jacobian(model: Model, step_size: float = 1e-6) -> np.ndarray:
    """Finite-difference Jacobian of the one-month map at the steady state."""
    p = model.p
    n_lags = len(p.repo_weights)
    base = model.steady_state()
    base.memory = 1.0  # away from the kink at zero; memory only matters when theta3 > 0
    v0 = base.to_vector()

    def advance(v: np.ndarray) -> np.ndarray:
        new, _ = model.step(State.from_vector(v, p.term, n_lags))
        return new.to_vector()

    n = len(v0)
    jac = np.zeros((n, n))
    for j in range(n):
        up, down = v0.copy(), v0.copy()
        up[j] += step_size
        down[j] -= step_size
        jac[:, j] = (advance(up) - advance(down)) / (2.0 * step_size)
    return jac[:-1, :-1]  # drop the memory counter, which is not part of the linear dynamics


def analyse(model: Model) -> Stability:
    values = np.linalg.eigvals(jacobian(model))
    lead = values[np.argmax(np.abs(values))]
    radius = float(abs(lead))
    angle = abs(float(np.angle(lead)))
    oscillates = angle > 1e-6 and abs(angle - np.pi) > 1e-6
    return Stability(
        spectral_radius=radius,
        half_life_months=float(np.log(0.5) / np.log(radius)) if 0.0 < radius < 1.0 else float("inf"),
        oscillates=oscillates,
        period_months=float(2.0 * np.pi / angle) if oscillates else float("inf"),
        eigenvalue=complex(lead),
    )


def scan(base: Params, name_x: str, values_x, name_y: str, values_y) -> np.ndarray:
    """Spectral radius over a grid of two parameters. Rows follow values_y, columns values_x."""
    from dataclasses import replace

    grid = np.zeros((len(values_y), len(values_x)))
    for i, vy in enumerate(values_y):
        for j, vx in enumerate(values_x):
            grid[i, j] = analyse(Model(replace(base, **{name_x: vx, name_y: vy}))).spectral_radius
    return grid


def threshold(base: Params, name: str, low: float, high: float, tolerance: float = 1e-3) -> float | None:
    """Smallest value of one parameter in [low, high] at which the loop stops being self-correcting."""
    from dataclasses import replace

    reference = Model(base)  # its balanced state is reused when the parameter does not change it

    def radius(value: float) -> float:
        return analyse(Model(replace(base, **{name: value}), like=reference)).spectral_radius

    if radius(low) >= 1.0:
        return low
    # look for the threshold near the low end first, so a wide range costs few extra steps
    for share in (1 / 64, 1 / 16, 1 / 4):
        probe = low + share * (high - low)
        if radius(probe) >= 1.0:
            high = probe
            break
        low = probe
    else:
        if radius(high) < 1.0:
            return None
    while high - low > tolerance * max(1.0, abs(high)):
        mid = 0.5 * (low + high)
        if radius(mid) >= 1.0:
            high = mid
        else:
            low = mid
    return high


# ---- closed-form loop gains (for intuition; the eigenvalues are the test) --------

def price_elasticity_to_repos(p: Params) -> float:
    """Percent change in the clearing price per percent change in repossession volume, near balance."""
    return -p.repo_share / (p.eps + (1.0 - p.forced_share) * p.eta)


def equity_loop_gain(p: Params) -> float:
    """Defaults -> repossessions -> price -> defaults, per round, near balance.

    Above one, each wave of defaults causes a larger one.
    """
    return p.omega * -price_elasticity_to_repos(p)


def lender_fast_loop_gain(p: Params) -> float:
    """Losses -> standards -> auction demand -> price -> severity -> losses, per round, near balance."""
    price_per_standard = p.c_a / (p.eps + (1.0 - p.forced_share) * p.eta)
    lgd_per_price = (1.0 - p.lgd0) if p.severity_mode == "structural" else p.lgd_price_yoy
    return p.theta1 * price_per_standard * lgd_per_price / p.lgd0


def shock_response(model: Model, months: int = 240, peak_rise: float = 5.0) -> dict[str, np.ndarray]:
    return model.simulate(months, unemployment=recession_path(months, peak_rise=peak_rise, base=model.p.u_bar))
