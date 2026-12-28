"""A deal as it stands today, ready to project: its loans, notes, levels, and scenarios run through its waterfall."""
from __future__ import annotations

import json
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from . import deal as deals
from . import pool as pl
from . import learning, scenario, waterfall

MONTHS = 84


def performance(reports: pd.DataFrame) -> pd.DataFrame:
    """A deal's monthly reports as shares of its cut-off pool: what the pool engine is compared with."""
    cut = reports["pool_start"].iloc[0]
    late = reports[["late_31_60", "late_61_90", "late_91_120", "late_121_plus"]].fillna(0).sum(axis=1)
    frame = pd.DataFrame({
        "pool_factor": reports["pool_end"] / cut, "cum_default": reports["defaults_in_period"].fillna(0).cumsum() / cut,
        "cum_net_loss": reports["cumulative_net_loss"] / cut, "late_share": late / reports["pool_end"],
        "interest": reports["interest_collected"],
        "collections": reports["available_funds"] - reports["reserve_draw"].fillna(0) - reports["reserve_excess"].fillna(0),
    })
    frame.index = pd.PeriodIndex(reports["period_end"], freq="M")
    return frame


@dataclass
class Position:
    deal: deals.Deal
    reports: pd.DataFrame
    national: scenario.National
    rates: pl.Rates
    response: scenario.Response
    servicing: pl.Servicing          # the deal's own levels, from its reports to date
    pool: pl.Pool                    # the loans as of the latest loan-level file
    balances: dict[str, float]       # notes outstanding after the latest payment
    config: str
    new_issue: bool = False          # just issued: no reports yet, and the notes stand at their original balances
    first_period: float = 1.0        # length of the first collection period, in months
    level_sd: float | None = None    # how uncertain the deal's level of falling late is (log sd), where its lender's record says
    severity_sd: float | None = None
    stress: tuple = (1.17, 1.35)     # one and two typical errors in projected losses, as multiples of the rate of falling late
    mix: float = 1.0                 # the pool's chance of falling late relative to the lender's average pool
    record: pd.DataFrame | None = None   # how far past deals' losses ended up from projection at this deal's age (learning.record)
    age: int = 0                     # months since issue

    @property
    def last(self) -> pd.Series:
        if self.new_issue:           # the position at closing, in the form of a report
            d = self.deal
            return pd.Series({"payment_date": d.closing_date, "period_end": d.cutoff_date, "pool_start": d.pool_balance_cutoff,
                              "pool_end": d.pool_balance_cutoff, "reserve_balance": d.reserve_required, "cumulative_net_loss": 0.0,
                              "overcollateralisation": d.pool_balance_cutoff - d.note_balance,
                              "target_overcollateralisation": d.target_oc(d.pool_balance_cutoff)})
        return self.reports.iloc[-1]

    @property
    def loss_to_date(self) -> float:
        """Net loss so far, % of the cut-off pool."""
        return 100.0 * float(self.last["cumulative_net_loss"]) / self.deal.pool_balance_cutoff

    @property
    def last_payment(self) -> pd.Timestamp:
        """The date interest last stopped accruing: the latest payment date, or the closing date of a new deal."""
        return self.deal.closing_date if self.new_issue else self.last["payment_date"].replace(day=15)

    def run(self, paths: pl.Paths, level: float = 1.0, severity: float = 0.0):
        """Loan cash flows on a path, and the waterfall run on them from the notes' current balances."""
        levels = self.servicing.with_(entry=self.servicing.entry * level, severity=self.servicing.severity + severity)
        if self.new_issue:
            flows = pl.project(self.pool, self.rates, paths, levels, first_period=self.first_period)
            return flows, waterfall.run(self.deal, flows, business_days=True)
        recent = self.reports["defaults_in_period"].fillna(0).to_numpy()[::-1]   # recoveries on these are still arriving
        flows = pl.project(self.pool, self.rates, paths, levels, recent_defaults=recent)
        result = waterfall.run(self.deal, flows, note_balances=self.balances, reserve_start=float(self.last["reserve_balance"]),
                               first_payment_date=self.last_payment + pd.DateOffset(months=1), previous_payment_date=self.last_payment, business_days=True)
        return flows, result

    def lifetime_loss(self, flows: pd.DataFrame) -> float:
        return self.loss_to_date + 100.0 * float(flows["net_loss"].sum()) / self.deal.pool_balance_cutoff

    def continuing(self) -> pl.Paths:
        """Today's conditions held for the whole horizon: the reference case."""
        central = scenario.draw(self.national, self.response, self.pool.as_of + 1, MONTHS, np.random.default_rng(0), condition="persists")
        return pl.Paths(price_gap=np.full(MONTHS, central.paths.price_gap[0]), unemployment_change=np.zeros(MONTHS),
                        entry_shift=np.full(MONTHS, np.median(central.paths.entry_shift[:6])), cure_shift=np.zeros(MONTHS),
                        exit_shift=np.full(MONTHS, np.median(central.paths.exit_shift[:6])))

    def loss_by_level(self) -> tuple[np.ndarray, np.ndarray]:
        """Lifetime net loss in the reference case at a range of levels of falling late: (levels, losses in %)."""
        if not hasattr(self, "_loss_by_level"):
            flat = self.continuing()
            levels = np.exp(np.linspace(np.log(0.1), np.log(12.0), 30))
            self._loss_by_level = (levels, np.array([self.lifetime_loss(self.run(flat, float(x))[0]) for x in levels]))
        return self._loss_by_level

    def scenarios(self, n: int, seed: int = 7, weights: dict[str, float] | None = None, level_sd: float | None = None,
                  severity_sd: float | None = None, parameter_sets: int = 12, level_shift: float = 1.0):
        """Yield (scenario, loan cash flows, waterfall result) for n scenarios from today forward.

        How far the pool's own losses end up from projection is drawn, where the position has a record, from that
        record: each scenario takes one past deal at the same age, and this pool's loans fall late as many times as
        often as projected as that deal's went bad (`learning.record`). Without a record, or if level_sd is given,
        the level of falling late is drawn with that spread.
        level_shift: multiplies the deal's rate of falling late in every scenario.
        """
        from_record = self.record is not None and level_sd is None
        level_sd = (self.level_sd or 0.15) if level_sd is None else level_sd
        severity_sd = (self.severity_sd or 0.03) if severity_sd is None else severity_sd
        rng = np.random.default_rng(seed)
        draws = pd.read_csv(f"outputs/autoloop_config_{self.config}/posterior_draws.csv")
        sets = [self.national.values] + [draws.iloc[i].to_dict() for i in rng.choice(len(draws), parameter_sets - 1, replace=False)]
        pick = np.random.default_rng(seed + 1000)      # its own stream, so the economic paths are the same with and without a record
        for k in range(n):
            s = scenario.draw(self.national, self.response, self.pool.as_of + 1, MONTHS, rng, weights=weights, values=sets[k % len(sets)],
                              level_sd=0.0 if from_record else level_sd, severity_sd=0.0 if from_record else severity_sd)
            if from_record:
                s = replace(s, entry_level=float(pick.choice(self.record["rate"].to_numpy())))
            flows, result = self.run(s.paths, s.entry_level * level_shift, s.severity_added)
            yield s, flows, result


def load(deal_key: str, latest_tape: Path, cutoff_tape: Path, config: str = "condition", tier: str | None = "subprime") -> Position:
    """Assemble a deal's position from its terms, its saved servicer reports and two loan-level files.

    tier: whose record sets how far losses may end up from projection (None for no record)."""
    deal = deals.load(deal_key)
    reports = pd.read_csv(f"data/autoabs_public/{deal_key}_servicer_reports.csv", parse_dates=["payment_date", "period_end"])
    national = scenario.National.load(config)
    rates = national.rates("subprime")
    saved = json.loads(Path("outputs/autoabs_backtest/lender_response.json").read_text())
    response = scenario.Response(entry=saved["entry"], exit=saved["exit"])
    cutoff = pl.from_tape(pd.read_parquet(cutoff_tape), exposure=national.exposure)
    history = performance(reports)
    servicing = scenario.calibrate_deal(cutoff, rates, national.deal_paths(cutoff.as_of + 1, len(history), response), history, len(history))
    pool = pl.from_tape(pd.read_parquet(latest_tape), exposure=national.exposure)
    balances = {c.name: float(reports.iloc[-1][f"balance_end_{c.name}"]) for c in deal.classes}
    record = learning.record(tier, len(reports)) if tier else None
    return Position(deal, reports, national, rates, response, servicing, pool, balances, config, record=record, age=len(reports))


def load_new(deal_key: str, tape: Path, lender: str, config: str = "condition", tier: str | None = "subprime") -> Position:
    """A deal that has just been issued: its terms, a loan-level file of its pool, and its lender's record.

    With no reports of its own, the deal's levels come from the lender's latest deals (run_autoabs_shelf.py),
    scaled by how its loans compare with theirs. Those levels reflect borrower condition as it is now, so
    only changes in the index from here move the deal's rates; the response to such changes could not be
    measured on this lender and is the one measured on Santander Drive.
    """
    from . import shelf

    deal = deals.load(deal_key)
    record = json.loads(Path(f"outputs/autoabs_shelf/{lender}.json").read_text())
    national = scenario.National.load(config)
    rates = national.rates(lender)
    loans = pd.read_parquet(tape)
    pool = pl.from_tape(loans, as_of=pd.Period(deal.cutoff_date, "M"), exposure=national.exposure)
    scale = deal.pool_balance_cutoff / pool.balance      # the file filed before closing is of a preliminary pool
    pool.current, pool.early, pool.serious = pool.current * scale, pool.early * scale, pool.serious * scale
    mix = shelf.mix_index(loans, record["mix"])
    servicing = pl.Servicing(entry=mix * record["level_beyond_mix"], prepay=record["prepay"], severity=record["severity"],
                             interest_on_late=record["interest_on_late"])
    measured = json.loads(Path("outputs/autoabs_backtest/lender_response.json").read_text())
    response = scenario.Response(entry=measured["entry"], exit=measured["exit"], from_today=True)
    miss = record["new_deal_loss_miss"]
    position = Position(deal, pd.DataFrame(), national, rates, response, servicing, pool, {c.name: float(c.balance) for c in deal.all_classes}, config,
                        new_issue=True, first_period=deal.first_collection_days / 30.0, severity_sd=record["severity_sd"],
                        stress=(float(np.exp(miss)), float(np.exp(2.0 * miss))), mix=mix)
    # The record says how far projected losses on a new deal have been from actual. The level of falling late is
    # made uncertain by as much as reproduces that: lifetime loss moves less than in proportion to the level.
    flat = position.continuing()
    loss = [position.lifetime_loss(position.run(flat, level)[0]) for level in (1.0, 1.25)]
    position.level_sd = float(miss / (np.log(loss[1] / loss[0]) / np.log(1.25)))
    position.record = learning.record(tier, 0) if tier else None
    return position
