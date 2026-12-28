"""What can be known about a pool's losses, and when.

Works on the panel of deal histories read from prospectuses (`static_pools`): cumulative net loss by month for
every earlier deal of each lender. Two ways to project a deal's net loss at a horizon:

  simple       the deal's loss to date, grown at the pace the lender's finished deals grew from the same age; before
               the deal has six months of its own, the same projection for the lender's latest earlier deal
  three parts  monthly net loss = the lender's usual pattern by age x the pool's own quality x an environment shared
               by every deal in the same month

Everything here can be run "as at" a date, using only months that had been reported by then, so a projection can
be scored against what happened later without looking ahead.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "data" / "autoabs_public" / "static_pool_panel.csv"
SAME_LENDER = {"DTAOT": "BLAST"}          # one lender whose shelf was renamed
MAX_AGE = 60


def load_panel(path: Path = PANEL) -> pd.DataFrame:
    """One row per deal and month. Adds the lender group, the set of deals that share an environment, the net loss
    in the month, and the calendar month (as a count of months, so that month = start + age - 1)."""
    panel = pd.read_csv(path, dtype={"deal": str})
    panel["group"] = panel["shelf"].replace(SAME_LENDER)
    panel["env"] = panel["tier"].replace({"near prime": "prime"})
    panel = panel.dropna(subset=["cum_net_loss"]).sort_values(["key", "month"])
    panel["flow"] = panel.groupby("key")["cum_net_loss"].diff().fillna(panel["cum_net_loss"])
    panel["t"] = panel["start"] + panel["month"] - 1
    return panel[panel["month"] <= MAX_AGE].reset_index(drop=True)


def deal_table(panel: pd.DataFrame) -> pd.DataFrame:
    return panel.groupby("key").agg(group=("group", "first"), env=("env", "first"), tier=("tier", "first"), start=("start", "first"),
                                    months=("month", "max")).assign(year=lambda d: [pd.Period(ordinal=int(s), freq="M").year for s in d["start"]])


def period(month: int) -> pd.Period:
    return pd.Period(ordinal=int(month), freq="M")


# ---------------------------------------------------------------------------------------------------------- simple

class Simple:
    """Loss to date grown at the lender's usual pace."""

    def __init__(self, panel: pd.DataFrame, horizon: int = 36, least: float = 0.015):
        self.horizon, self.least = horizon, least
        self.deals = deal_table(panel)
        self.loss = {key: g.set_index("month")["cum_net_loss"] for key, g in panel.groupby("key")}

    def known(self, key: str, at: int) -> int:
        """Months of the deal reported by calendar month `at`: a month is reported in the month after."""
        return int(min(self.deals.loc[key, "months"], at - self.deals.loc[key, "start"]))

    def value(self, key: str, month: int) -> float:
        v = self.loss[key].get(month, np.nan)
        return float(v) if v == v and v > self.least else np.nan

    def growth(self, key: str, age: int, at: int, recent: int = 10) -> tuple[float, float]:
        """Typical log growth of cumulative net loss from `age` to the horizon, and its spread, from the lender's
        latest deals that had reached the horizon by `at` (the lender's tier if it has fewer than four)."""
        me = self.deals.loc[key]

        def ratios(keys):
            out = []
            for other in keys:
                if other != key and self.known(other, at) >= self.horizon:
                    a, b = self.value(other, age), self.value(other, self.horizon)
                    if a == a and b == b:
                        out.append((self.deals.loc[other, "start"], np.log(b / a)))
            return [r for _, r in sorted(out)[-recent:]]

        own = ratios(self.deals.index[self.deals["group"] == me["group"]])
        if len(own) < 4:
            own = ratios(self.deals.index[self.deals["tier"] == me["tier"]])
        if len(own) < 4:
            return np.nan, np.nan
        return float(np.mean(own)), float(np.std(own, ddof=1))

    def project(self, key: str, at: int) -> tuple[float, int]:
        """Log of projected net loss at the horizon from the deal's own history as reported by `at`, and the age used."""
        age = self.known(key, at)
        if age >= self.horizon:
            return np.log(self.value(key, self.horizon)), self.horizon
        if age < 6 or self.value(key, age) != self.value(key, age):
            return np.nan, age
        grow, _ = self.growth(key, age, at)
        return np.log(self.value(key, age)) + grow, age

    def earlier(self, key: str, at: int, least: int = 6) -> list[tuple[str, float, int]]:
        """Projections for the lender's earlier deals with at least `least` months reported by `at`, newest first."""
        me = self.deals.loc[key]
        out = []
        for other in self.deals.index[(self.deals["group"] == me["group"]) & (self.deals["start"] < me["start"])]:
            projected, age = self.project(other, at)
            if age >= least and projected == projected:
                out.append((int(self.deals.loc[other, "start"]), other, projected, age))
        return [(other, projected, age) for _, other, projected, age in sorted(out, reverse=True)]


# ------------------------------------------------------------------------------------------------------ three parts

class Fit:
    """Monthly net loss = age pattern of the lender x quality of the pool x environment of the month.

    Fitted by scaling each part in turn until the three agree with the totals. The three are only pinned down once
    two conventions are fixed, because month = start + age - 1 lets a trend be moved between them without changing
    any fitted value. Here the environment has no trend over the period fitted, so a lasting drift counts as a
    change in the pools; and each lender's age pattern adds to one over the horizon, so a pool's quality reads as
    its net loss at the horizon in an average environment. Changes in the environment between two dates, and every
    fitted value, do not depend on the first convention; the level of the environment at a date does."""

    def __init__(self, data: pd.DataFrame, horizon: int = 36, sweeps: int = 80):
        self.horizon = horizon
        self.keys, ki = np.unique(data["key"], return_inverse=True)
        self.groups, gi = np.unique(data["group"], return_inverse=True)
        self.envs, ei = np.unique(data["env"], return_inverse=True)
        t0 = int(data["t"].min())
        nt = int(data["t"].max()) - t0 + 1
        ti = (data["t"] - t0).to_numpy()
        ai = (data["month"] - 1).to_numpy()
        flow = data["flow"].to_numpy(float)
        first = data.groupby("key").agg(start=("start", "first"))
        start = first["start"].reindex(self.keys).to_numpy()
        key_env = pd.Series(ei, index=data["key"].to_numpy()).groupby(level=0).first().reindex(self.keys).to_numpy()
        key_group = pd.Series(gi, index=data["key"].to_numpy()).groupby(level=0).first().reindex(self.keys).to_numpy()
        nk, ng, ne = len(self.keys), len(self.groups), len(self.envs)
        ga, et = gi * MAX_AGE + ai, ei * nt + ti
        q, a, e = np.ones(nk), np.full(ng * MAX_AGE, 1.0 / horizon), np.ones(ne * nt)
        count = np.bincount(et, minlength=ne * nt)
        for _ in range(sweeps):
            q = np.clip(np.bincount(ki, flow, nk) / np.maximum(np.bincount(ki, a[ga] * e[et], nk), 1e-12), 1e-4, None)
            e = np.clip(np.bincount(et, flow, ne * nt) / np.maximum(np.bincount(et, a[ga] * q[ki], ne * nt), 1e-12), 0.03, 30)
            e[count == 0] = 1.0
            a = np.clip(np.bincount(ga, flow, ng * MAX_AGE) / np.maximum(np.bincount(ga, q[ki] * e[et], ng * MAX_AGE), 1e-12), 1e-7, None)
            E, A, seen_all = e.reshape(ne, nt), a.reshape(ng, MAX_AGE), count.reshape(ne, nt)
            for j in range(ne):
                seen = seen_all[j] > 0
                x, y, w = np.arange(nt)[seen], np.log(E[j, seen]), seen_all[j, seen].astype(float)
                slope = np.polyfit(x, y, 1, w=np.sqrt(w))[0] if seen.sum() > 24 else 0.0
                level = np.average(y - slope * x, weights=w)
                E[j] *= np.exp(-slope * np.arange(nt) - level)
                mine = key_env == j
                q[mine] *= np.exp(slope * (start[mine] - t0) + level)
                for g in np.unique(key_group[mine]):
                    A[g] *= np.exp(slope * np.arange(MAX_AGE))
            total = A[:, :horizon].sum(axis=1)
            A /= total[:, None]
            q *= total[key_group]
            e, a = E.reshape(-1), A.reshape(-1)
        months = np.arange(t0, t0 + nt)
        self.quality = pd.Series(q, index=self.keys)
        self.age_pattern = {g: A[i].copy() for i, g in enumerate(self.groups)}
        self.count = {v: pd.Series(count.reshape(ne, nt)[j], index=months) for j, v in enumerate(self.envs)}
        self.environment = {v: pd.Series(E[j], index=months).where(self.count[v] > 0) for j, v in enumerate(self.envs)}

    def level(self, env: str, months: int = 12) -> float:
        """Where the environment stands: its average over the latest twelve months, which takes out the season."""
        return float(np.exp(np.log(self.environment[env].dropna()).iloc[-months:].mean()))

    def season(self, env: str) -> dict[int, float]:
        """Usual log level of each calendar month relative to the year around it."""
        s = np.log(self.environment[env].dropna())
        rel = s - s.rolling(12, min_periods=12).mean()
        month = np.array([period(i).month for i in rel.index])
        out = {m: float(rel[month == m].mean()) if rel[month == m].notna().sum() >= 2 else 0.0 for m in range(1, 13)}
        mean = float(np.mean(list(out.values())))
        return {m: v - mean for m, v in out.items()}

    def yearly_level(self, env: str) -> pd.Series:
        """Twelve-month average of the environment, indexed by month."""
        s = np.exp(np.log(self.environment[env].dropna()).rolling(12, min_periods=12).mean()).dropna()
        s.index = pd.PeriodIndex([period(i) for i in s.index])
        return s


def quality_from(flow: pd.Series, start: int, months: int, pattern: np.ndarray, environment: pd.Series) -> float:
    """A pool's quality from its first `months` months, taking the age pattern and the environment as given."""
    ages = np.arange(1, months + 1)
    env = np.nan_to_num(np.array([environment.get(start + a - 1, np.nan) for a in ages]), nan=1.0)
    base = float((pattern[:months] * env).sum())
    return float(flow.reindex(ages).fillna(0).sum() / base) if base > 0 else np.nan


CEILING = 55.0     # % of a pool's balance: the most it can lose as its loans go bad ever more often (see `record`)


def record(tier: str = "subprime", age: int = 0, horizon: int = 36, panel: pd.DataFrame | None = None, ceiling: float = CEILING) -> pd.DataFrame:
    """How far past deals' losses ended up from what could be projected at the same age.

    One row per deal of the tier that reached the horizon, with two measures of its miss:

    overshoot  the log of its net loss at the horizon over the simple projection made when it was `age` months old
               (at issue, from the lender's latest earlier deal; from six months, from its own losses to date; in
               between, the at-issue projection still stands). Positive is an overshoot.
    rate       how many times as often its loans went bad after that date as the projection implied. This is the
               measure to carry over to another pool. A loan can only default once, so a pool's loss does not rise
               in proportion to the rate at which its loans go bad: the pool engine's loss follows x / (x + b)
               towards a ceiling (about 59% of the balance for a new deep-subprime pool, about 50% of what is left
               for a ten-month-old one). The rate is the ratio of the odds of loss against that ceiling, actual to
               projected, on losses still to come as a share of the pool then outstanding. For a pool expected to
               lose little it is close to the plain multiple of losses; for one expected to lose a quarter of its
               balance, a given multiple of losses takes a much larger rate."""
    panel = load_panel() if panel is None else panel
    simple = Simple(panel, horizon)
    factor = panel.pivot_table(index="key", columns="month", values="pool_factor") if "pool_factor" in panel else pd.DataFrame()
    rows = []
    for key, d in simple.deals[simple.deals["tier"] == tier].iterrows():
        actual = simple.value(key, horizon) if d["months"] >= horizon else np.nan
        if actual != actual:
            continue
        if age < 6:
            earlier = simple.earlier(key, int(d["start"]) - 1)
            projected, to_date, left = (earlier[0][1] if earlier else np.nan), 0.0, 1.0
        else:
            own = simple.value(key, age)
            grow, _ = simple.growth(key, age, int(d["start"]) + age)
            projected = np.log(own) + grow if own == own else np.nan
            to_date = own
            left = float(factor.loc[key, age]) / 100.0 if key in factor.index and age in factor.columns and factor.loc[key, age] == factor.loc[key, age] else np.nan
        if projected == projected:
            rows.append({"key": key, "group": d["group"], "year": int(d["year"]), "overshoot": float(np.log(actual) - projected),
                         "actual": actual, "projected": float(np.exp(projected)), "to_date": to_date, "left": left})
    out = pd.DataFrame(rows)
    out["left"] = out["left"].fillna(out["left"].median() if out["left"].notna().any() else 1.0)       # a lender that does not print the pool factor
    odds = lambda loss: (loss.clip(lower=0.05, upper=ceiling - 1.0)) / (ceiling - loss.clip(lower=0.05, upper=ceiling - 1.0))
    out["rate"] = odds((out["actual"] - out["to_date"]) / out["left"]) / odds((out["projected"] - out["to_date"]) / out["left"])
    return out


def exceedance(log_over: pd.Series, marks=(1.2, 1.4, 1.6, 1.8, 2.1)) -> dict[str, float]:
    """Share of deals whose outcome exceeded the projection by more than each mark (log_over = log actual - log projected)."""
    return {f"{int(round((m - 1) * 100))}%": float((log_over > np.log(m)).mean()) for m in marks}
