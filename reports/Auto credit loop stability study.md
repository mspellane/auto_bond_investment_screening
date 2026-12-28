# Auto credit loop: where it corrects itself and where it runs away

**Status of this study.** The model is an assembled first version. Its structure follows the literature review in this folder; most of its strengths and speeds are guesses, marked `[guess]` in `autoloop/model.py`. The results describe how these equations behave. They are not estimates of how the US auto market behaves, and nothing here has been fitted to data or tested against 2008, 2020 or 2022-23.

## The system

One month at a time, three blocks step forward together.

- **Borrowers.** Monthly cohorts of loans move between current, delinquent, defaulted and paid off. Entry into delinquency follows a seasoning curve that peaks at month 12, scaled by the cohort's credit quality and by unemployment (+9% per point, the Cleveland Fed's 2000-2019 estimate).
- **Auction.** Defaults become repossessions over the following three months. The wholesale price gap `x` clears forced supply (lease, fleet, repossessions) and voluntary dealer supply against dealer demand, and the price moves a quarter of the way to the clearing level each month:

      (forced − repo) + repo × (repossessions ÷ normal) + (1 − forced) × exp(η·x) = exp(a) × exp(−ε·x)
      x_t = x_(t−1) + λ × (x* − x_(t−1))

- **Lenders.** A smoothed loss surprise moves a standards level, which cuts originations, improves the credit quality of new loans and reduces credit to used-vehicle buyers:

      S*_t = θ1 × LossSurprise        S_t = S_(t−1) + (S* − S_(t−1)) ÷ τ
      originations = exp(−g·S)    new-loan default propensity = exp(−b·S)    a = −c_A·S − c_u·(u − ū)

- **Severity.** Recovery scales with the price: `LGD = 1 − (1 − 0.49) × exp(x)`, plus the Fed's unemployment term. The Fed's own price coefficient (on the yearly change in the index) is available as an alternative and moves the results little.
- **Two links start at zero**, as agreed: `ω`, weak prices raising default among delinquent borrowers, and `κ`, borrower equity changing payoffs and cures. `ψ`, lenders holding back repossessions when prices are weak, also starts at zero.

In balance the model has a 1.4% annual loss rate, a 1.7% delinquency rate, 8.5% lifetime default and 49% severity.

## How stability is measured

The one-month step is linearised around the balanced state. If a small disturbance shrinks every month it is self-correcting; the number reported is the monthly growth factor of the slowest-fading disturbance (below 1 it dies out, above 1 it grows). If that disturbance is a cycle, its length is reported too. Thresholds were then checked by simulating the full, unlinearised model through a recession.

## Findings

**1. At the baseline the loop corrects itself, as a fading cycle.** A disturbance shrinks 3.2% a month (half-life 21 months) and cycles about every 5.9 years. A five-point rise in unemployment takes prices 11% below trend, lifts the loss rate from 1.4% to 2.5% and cuts originations 28%, then everything returns.

**2. The loop that tips first is the lenders' delayed correction, not the price spiral.** Raising the lender reaction `θ1` from the baseline 0.5 to about 1.4 turns the fading cycle into a growing one, with a period of about five years. Removing channels one at a time shows which one matters:

| Channels active | `θ1` at the boundary | Beyond it |
|---|---|---|
| All | 1.4 | growing cycle, 5.3 years |
| Without the auction-demand (price) channel | 1.6 | growing cycle, 4.9 years |
| Without the volume channel | 2.2 | growing cycle, 5.2 years |
| Without the credit-quality channel | 3.9 | growing cycle, 7.1 years |
| Price channel only | 5.0 | steady runaway, no cycle |
| Lenders average losses over 24 months, not 6 | 2.4 | growing cycle, 6.9 years |

Tightening is a correction that arrives late: lenders react to today's losses, but better and fewer new loans only lower losses a year or two later, once they season. By then standards have tightened too far, losses undershoot, standards loosen too far, and the swing grows. The price spiral on its own (losses, tighter credit, weaker auction demand, lower prices, higher severity, more losses) needs `θ1` of 5.0, exactly where its closed-form gain reaches one:

    gain = θ1 × c_A ÷ (ε + (1 − forced)·η) × (1 − LGD0) ÷ LGD0

**3. Patience stabilises.** Lenders who average losses over two years can react 65% harder before the cycle grows (2.4 against 1.4).

**4. The borrower-equity loop needs a strong link to run away, and the lender loop makes it easier.** With lenders reacting at the baseline, defaults feed on themselves once a 1% price fall raises default among delinquent borrowers by about 12% (`ω` ≈ 11.8). With the lender loop off the threshold is 40.

| Setting | `ω` at the boundary |
|---|---|
| Baseline | 11.8 |
| Lender loop off | 40.1 |
| Repossessions 20% of auction units (baseline 10%) | 7.5 |
| Buyers half as price-sensitive | 6.9 |
| Dealers never withhold supply | 8.9 |
| Lenders hold back repossessions when prices are weak | 13.6 |

The only estimate the literature review found for this elasticity is about 4.4, from Sri Lanka and from a search summary; US studies found no effect. On these settings that is inside the self-correcting region.

**5. The two loops compound.** The boundary in the chart curves toward the origin: a lender reaction that is safe on its own becomes unsafe once the equity link is switched on, and the reverse.

**6. Past the boundary the full model does not explode, it cycles without fading.** Limits in the model (severity cannot pass 100%, originations cannot go negative) contain the growth. With `θ1` = 2.0 the loss rate swings between about 0.3% and 5.5%, and prices between −65% and +22% of trend, indefinitely. Those magnitudes are implausible, which is itself information: either the real parameters sit inside the boundary or the model is missing a stabiliser.

**7. Lender memory produces a cycle with no outside shock.** If standards loosen slowly while losses stay quiet (0.05 a year), the model settles into a small permanent cycle with the loss rate between 1.32% and 1.50%.

**8. Repossession share alone does not tip the system.** With the equity link at zero, no repossession share up to 39% of auction units produces a runaway. Repossessions matter for how deep prices fall, and they lower every other threshold.

## What this means for calibration

- The parameter that decides the regime is `θ1`, and it has no auto-lending evidence behind it at all. The boundary is under three times my baseline guess, so the conclusion "self-correcting" is not robust until `θ1` is estimated.
- Estimation should constrain the fitted system to the self-correcting side of the boundary, or explain why not.
- The loss-averaging window and the adjustment speed matter as much as the strength of the reaction, so they need estimating together.

## Limits

- One aggregate lender and one borrower tier. The proposed design has four lender types that substitute for each other, which probably stabilises.
- The loss surprise is measured against the balanced-state loss rate, not against what each vintage was priced for.
- No funding-spread shock was run, no new-vehicle market, no lease-return supply shocks.
- Linear analysis describes small disturbances; large shocks were checked by simulation for three settings only.

## Files

`autoloop/model.py` (the system), `autoloop/stability.py` (the analysis), `run_autoloop_stability.py` (reproduces every number and chart here, about 90 seconds), `tests/test_autoloop.py`, and charts and tables in `outputs/autoloop/`.
