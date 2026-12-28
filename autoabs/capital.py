"""Is a class a good use of capital? Three tests beyond its credit view.

1. Paid for a bad case: what the class earns over Treasuries across its life, after expected losses, against what it
   loses in the worst one scenario in twenty.
2. Clears the market hurdle: it pays more than the same risk earns elsewhere. "The same risk" is the corporate
   rating with the same expected loss a year (how often its issuers have defaulted, times what is lost on default);
   "earns" is that rating's spread over Treasuries at the class's life. Nothing safer may pay as much either, so the
   hurdle is never below a prime AAA auto note of the same life.
3. Beats its funding cost: its yield after expected losses exceeds the rate at which it can be financed, and the
   return on the buyer's own money at a standard haircut is shown beside the size of a bad case.

The benchmarks are public and dated (data/autoabs_public/hurdle/). The rate paid to finance asset-backed securities
is the one input no public series gives; it is an assumption, to be replaced with a desk's own terms.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "autoabs_public"
LETTERS = ("A", "BBB", "BB", "B")
GRADES = {"A": ["AAA", "AA+", "AA", "AA-", "A+", "A", "A-"], "BBB": ["BBB+", "BBB", "BBB-"], "BB": ["BB+", "BB", "BB-"], "B": ["B+", "B", "B-"]}
NAMES = {"A": "single-A or better", "BBB": "BBB", "BB": "BB", "B": "single-B"}


@dataclass
class Use:
    """One class against the three tests."""
    earned: float            # % of principal earned over Treasuries across the class's life, after expected losses
    bad_case: float          # % of principal lost on average in the worst one scenario in twenty
    expected_loss: float     # bp a year: the class's average loss of principal across scenarios, spread over its life
    equivalent: str          # the corporate rating with about the same expected loss
    hurdle: float            # bp: the spread that risk earns elsewhere
    hurdle_basis: str        # "corporate bonds" or "prime AAA auto notes"
    margin: float            # bp: the class's spread less the hurdle
    funding: float           # % a year: the rate at which the class is financed
    carry: float             # bp: yield after expected losses less the funding rate
    haircut: float           # % of the price the buyer puts up
    on_own_money: float      # % a year earned on that money, after expected losses
    bad_case_on_own_money: float   # the bad case as a multiple of that money

    @property
    def covered(self) -> bool:
        return self.bad_case <= 0.005 or self.earned >= self.bad_case


class Hurdles:
    def __init__(self, folder: Path = DATA / "hurdle", marks: Path = DATA / "fund_marks_auto_abs.csv"):
        self.points = json.loads((folder / "benchmarks.json").read_text())
        curve = pd.read_csv(folder / "treasury_hqm_par_yields.csv").set_index("month")
        treasury = pd.read_csv(folder / "treasury_monthly_average_yields.csv").set_index("month")
        self.month = curve.index[-1]          # both are monthly averages of the same month
        self.high_quality_points = {float(years): 100 * float(curve.loc[self.month, f"years_{years}"] - treasury.loc[self.month, f"years_{years}"]) for years in (2, 5, 10)}
        rates = pd.read_csv(folder / "sp_default_rates_2026.csv")
        corporate = rates[rates["class_of_rating"] == "corporate issuers"]
        self.defaults = {}
        for years, table in corporate.groupby("years"):
            table = table.set_index("rating")
            self.defaults[int(years)] = {letter: float(np.average(table.loc[GRADES[letter], "default_pct"], weights=table.loc[GRADES[letter], "outstanding"])) for letter in LETTERS}
        prime = pd.read_csv(marks)
        prime = prime[(prime["tier"] == "prime") & (prime["letter"] == "A") & (prime["month"] >= sorted(prime["month"].unique())[-6])]
        self.prime_aaa = float(prime["spread"].median())
        self.prime_months = (prime["month"].min(), prime["month"].max())

    # ---- what corporate bonds pay
    def high_quality(self, life: float) -> float:
        """Spread of single-A-or-better corporate bonds over Treasuries at a maturity, bp. Flat below two years."""
        x = sorted(self.high_quality_points)
        return float(np.interp(life, x, [self.high_quality_points[k] for k in x]))

    def spread(self, letter: str, life: float) -> float:
        """Spread of a rating's corporate bonds at a maturity, bp: the index level, moved to the maturity in the
        proportion that high-quality spreads move."""
        if letter == "A":
            return self.high_quality(life)
        point = self.points["corporate_spread_bp"][letter]
        return point["value"] * self.high_quality(life) / self.high_quality(point["typical_maturity_years"])

    def default_rate(self, letter: str, life: float) -> float:
        """Share of a rating's corporate issuers that defaulted over a horizon, %, from the three-year and ten-year
        records; a floor of 0.05% stands in for ratings with no default in the record."""
        three, ten = self.defaults[3][letter], self.defaults[10][letter]
        rate = three * life / 3.0 if life < 3 else three + (ten - three) * min((life - 3.0) / 7.0, 1.0)
        return max(rate, 0.05)

    def expected_loss(self, letter: str, life: float) -> float:
        """Expected loss a year on a rating's corporate bonds over a horizon, bp."""
        return self.default_rate(letter, life) * self.points["corporate_loss_given_default_pct"] / 100.0 / life * 100.0

    def required(self, loss: float, life: float) -> tuple[float, str, str]:
        """The spread (bp) a class with this expected loss a year (bp) and this life must beat; the rating it is
        matched to; and which alternative sets the bar."""
        points = [(self.expected_loss(letter, life), self.spread(letter, max(life, 2.0)), letter) for letter in LETTERS]
        for k in range(1, len(points)):                     # a rating must not show a smaller loss than the one above it
            if points[k][0] <= points[k - 1][0]:
                points[k] = (points[k - 1][0] * 1.5, points[k][1], points[k][2])
        at = [np.log(p[0]) for p in points]
        if loss <= points[0][0]:
            gross, letter = points[0][1], "A"
        elif loss <= points[-1][0]:
            gross = float(np.interp(np.log(loss), at, [p[1] for p in points]))
            letter = points[int(np.argmin([abs(np.log(loss) - x) for x in at]))][2]
        else:                                               # beyond single-B: the spread rises with the square root of the loss
            gross = points[-1][1] * (loss / points[-1][0]) ** 0.5
            letter = "B" if loss <= 1.5 * points[-1][0] else "below B"
        if (life < 2.0 and letter == "A") or self.prime_aaa > gross:
            return self.prime_aaa, NAMES.get(letter, "below single-B"), "prime AAA auto notes"
        return gross, NAMES.get(letter, "below single-B"), "corporate bonds"

    # ---- the three tests for one class
    def use(self, spread: float, spread_after: float, yield_after: float, life: float, average_loss: float, losses: np.ndarray, investment_grade: bool) -> Use:
        """`spread`, `spread_after`: the class's spread over Treasuries, and what is left of it after expected losses, bp.
        `yield_after`: its yield after expected losses, %. `average_loss`: its average loss of principal across scenarios, %.
        `losses`: its loss of principal in each scenario, %."""
        worst = np.sort(np.asarray(losses, float))[-max(len(losses) // 20, 1):]
        expected = average_loss / life * 100.0
        hurdle, equivalent, basis = self.required(expected, life)
        grade = "investment grade" if investment_grade else "below investment grade"
        haircut = self.points["repo_haircut_pct"][grade]["median"]
        funding = self.points["sofr_pct"]["value"] + self.points["repo_spread_over_sofr_bp"][grade] / 100.0
        carry = 100 * (yield_after - funding)
        return Use(earned=spread_after * life / 100.0, bad_case=float(worst.mean()), expected_loss=expected, equivalent=equivalent, hurdle=hurdle,
                   hurdle_basis=basis, margin=spread - hurdle, funding=funding, carry=carry, haircut=haircut,
                   on_own_money=yield_after + (carry / 100.0) * (100.0 - haircut) / haircut, bad_case_on_own_money=float(worst.mean()) / haircut)

    def passes(self, use: Use) -> bool:
        return use.covered and use.margin >= self.points["margin_needed_bp"] and use.carry > 0
