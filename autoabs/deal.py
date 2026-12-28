"""Terms of an auto loan ABS deal, read from a JSON file written from its prospectus."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

DEALS = Path(__file__).resolve().parent / "deals"


@dataclass(frozen=True)
class NoteClass:
    name: str
    balance: float
    coupon: float
    day_count: str        # "actual/360" or "30/360"
    final_payment: str    # month of the final scheduled payment date, e.g. "2029-03"


@dataclass(frozen=True)
class Deal:
    name: str
    cutoff_date: pd.Timestamp
    closing_date: pd.Timestamp
    first_payment_date: pd.Timestamp
    pool_balance_cutoff: float
    classes: tuple[NoteClass, ...]
    servicing_fee: float                   # per year, on the pool balance at the start of the collection period
    administration_fee: float
    trustee_fees_annual: float             # indenture trustee, owner trustee and asset representations reviewer
    trustee_fee_cap_annual: float
    target_oc_pct_of_current_pool: float   # target overcollateralisation = this share of the current pool ...
    target_oc_pct_of_cutoff_pool: float    # ... plus this share of the pool at the cut-off date
    reserve_pct_of_cutoff_pool: float
    cleanup_call_pct: float                # the servicer may buy the pool once it is this share of the cut-off pool or less
    prospectus_assumptions: dict = field(default_factory=dict)
    # "sum": the target is the share of the current pool plus the share of the cut-off pool;
    # "greater_of": it is whichever of the two is larger
    oc_rule: str = "sum"
    first_collection_days: int = 30        # length of the first collection period, which sets the first servicing fee
    # A note paid only from what is left after the overcollateralisation target is met, with a reserve of its own.
    # It stands behind every class and the overcollateralisation, and is not counted in either.
    residual_note: NoteClass | None = None
    residual_note_reserve_pct: float = 0.0

    @property
    def note_balance(self) -> float:
        return sum(c.balance for c in self.classes)

    @property
    def reserve_required(self) -> float:
        return self.reserve_pct_of_cutoff_pool * self.pool_balance_cutoff

    @property
    def residual_note_reserve(self) -> float:
        return self.residual_note_reserve_pct * self.pool_balance_cutoff

    @property
    def all_classes(self) -> tuple[NoteClass, ...]:
        """The classes in order of seniority, with the residual note last if there is one."""
        return self.classes + ((self.residual_note,) if self.residual_note is not None else ())

    def target_oc(self, pool_balance: float) -> float:
        current, floor = self.target_oc_pct_of_current_pool * pool_balance, self.target_oc_pct_of_cutoff_pool * self.pool_balance_cutoff
        return max(current, floor) if self.oc_rule == "greater_of" else current + floor

    def payment_dates(self, periods: int) -> pd.DatetimeIndex:
        return pd.DatetimeIndex([self.first_payment_date + pd.DateOffset(months=k) for k in range(periods)])

    def with_coupons(self, coupons: dict[str, float]) -> "Deal":
        from dataclasses import replace

        other = self.residual_note
        if other is not None:
            other = replace(other, coupon=coupons.get(other.name, other.coupon))
        return replace(self, classes=tuple(replace(c, coupon=coupons.get(c.name, c.coupon)) for c in self.classes), residual_note=other)


def load(name: str) -> Deal:
    """Load `autoabs/deals/<name>.json`."""
    raw = json.loads((DEALS / f"{name}.json").read_text())
    return Deal(
        name=raw["name"],
        cutoff_date=pd.Timestamp(raw["cutoff_date"]),
        closing_date=pd.Timestamp(raw["closing_date"]),
        first_payment_date=pd.Timestamp(raw["first_payment_date"]),
        pool_balance_cutoff=float(raw["pool_balance_cutoff"]),
        classes=tuple(NoteClass(**c) for c in raw["classes"]),
        servicing_fee=raw["servicing_fee"],
        administration_fee=raw["administration_fee"],
        trustee_fees_annual=raw["trustee_fees_annual"],
        trustee_fee_cap_annual=raw["trustee_fee_cap_annual"],
        target_oc_pct_of_current_pool=raw["target_oc_pct_of_current_pool"],
        target_oc_pct_of_cutoff_pool=raw["target_oc_pct_of_cutoff_pool"],
        reserve_pct_of_cutoff_pool=raw["reserve_pct_of_cutoff_pool"],
        cleanup_call_pct=raw["cleanup_call_pct"],
        prospectus_assumptions=raw.get("prospectus_assumptions", {}),
        oc_rule=raw.get("oc_rule", "sum"),
        first_collection_days=raw.get("first_collection_days", 30),
        residual_note=NoteClass(**raw["residual_note"]) if raw.get("residual_note") else None,
        residual_note_reserve_pct=raw.get("residual_note_reserve_pct", 0.0),
    )
