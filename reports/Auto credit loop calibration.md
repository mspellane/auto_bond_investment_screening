# Auto credit loop: calibration to public history

**Result.** Fitted to 2004–2026, the loop is self-correcting. The estimated lender reaction is about a third of the level at which the cycle would start to grow, and all 200 parameter sets sampled from the uncertainty around the fit were on the self-correcting side. The model reproduces used-vehicle prices and serious delinquency well and lending volumes and credit mix poorly, and the series it fits poorly are the ones that carry most of the information about the lender reaction. So the conclusion is "nothing in 22 years of data calls for a strong lender reaction", not "the lender reaction has been measured".

## What was done

Fourteen strengths and speeds were estimated by driving the model with four observed inputs and comparing its output with five observed series, by quarter.

| Inputs the model takes as given | Series it is fitted to |
|---|---|
| Unemployment, less its long-run level | Used-vehicle prices relative to new-vehicle prices |
| New-vehicle inventory relative to sales | New 30+ day delinquent auto balances |
| Real bank auto loan rate | New 90+ day delinquent auto balances |
| An indicator for pandemic income support, April 2020 to September 2021 | Real auto loan originations |
| | Share of originations to credit scores below 620 |

Inputs are from FRED; the fitted series are from the New York Fed's household debt workbook and the consumer price index. Sources are in `data/autoloop_public/SOURCE.txt`. Each parameter had a wide prior centred on the earlier guess. Because fitting errors persist from quarter to quarter, the 91 quarters were treated as only 4 to 21 independent observations per series when measuring uncertainty.

Two things were added to the model for this: the new-vehicle inventory and loan-rate terms in auction demand, and the pandemic-support term in delinquency.

## Fit

| Series | Variation explained | Reading |
|---|---|---|
| Used-vehicle price gap | 81% | Good, including the 2009 fall and the 2021–22 spike |
| New 90+ day delinquency | 72% | Good to 2024; the model has it falling in 2025–26 while it stayed high |
| New 30+ day delinquency | 33% | Right in 2008–10; too high in 2023–25 and mistimed in 2020 |
| Real originations | 20% | Captures the 2009–10 trough only |
| Subprime share of originations | 22% | Captures the 2009–10 trough only |

## Parameters

| Parameter | Earlier guess | Best fit | 5th to 95th percentile |
|---|---|---|---|
| Lender reaction to a loss surprise | 0.5 | 0.58 | 0.09 to 1.02 |
| Months for standards to adjust | 6 | 40 | 0.9 to 23 |
| Months over which lenders average losses | 6 | 0.7 | 0.9 to 27 |
| Originations response to standards | 1.0 | 1.5 | 0.14 to 3.9 |
| Credit-quality response to standards | 1.0 | 4.5 | 0.29 to 9.0 |
| Auction demand response to standards | 0.5 | 0.07 | 0.05 to 1.6 |
| Auction demand per point of unemployment | 0.02 | 0.002 | 0.001 to 0.04 |
| Auction demand response to new-vehicle scarcity | 0.3 | 0.44 | 0.14 to 0.75 |
| Buyers' price elasticity | 2.0 | 2.9 | 1.4 to 5.6 |
| Delinquency entry per point of unemployment | 0.09 | 0.08 | 0.04 to 0.12 |
| Monthly speed of price adjustment | 0.25 | 0.60 | 0.13 to 0.64 |
| Fall in delinquency entry under pandemic support | 0.5 | 0.45 | 0.06 to 0.79 |

Three readings:

- **The two lender timing parameters are not separately identified.** The best fit puts all the delay in the adjustment speed (40 months) and none in the averaging window; the sampled range puts it elsewhere, and the best fit lies outside that range for both. Only their combined delay is informed by the data.
- **Used-vehicle prices respond to new-vehicle scarcity, not to unemployment or credit standards.** The unemployment and standards terms in auction demand both fitted close to zero. This agrees with the Fed study in the literature review that found unemployment insignificant for vehicle spending.
- **The unemployment sensitivity of delinquency came out at 0.08 per point**, close to the published 0.09, but only with the pandemic-support term absorbing 2020–21.

## Regime

At the best fit the model is a damped cycle: a disturbance fades with a half-life of 33 months and a period of 6.9 years. The lender reaction is 0.58 against a runaway threshold of 1.30 at those parameters.

Across 200 sampled parameter sets, every one was self-correcting (195 as fading cycles, 5 without a cycle). The lender reaction as a share of its own runaway threshold had a median of 0.35 and a 5th-to-95th percentile range of 0.12 to 0.55.

The prior matters here. It allowed a lender reaction up to about 6 at its 95th percentile; the data pulled that down to about 1. With only a handful of effective observations, a different prior would move the range.

## Test on data the fit did not see

The model was refitted on 2004–2019 and run forward through 2020–2026, given the actual path of unemployment, inventories and rates. This tests the model's mechanics, not its ability to forecast those inputs. The pandemic-support strength cannot be learned from pre-2020 data, so it was taken from the full-sample fit; the last column removes it.

| Series | Fit, 2004–2019 | Forecast, 2020–2026 | Forecast without the support term |
|---|---|---|---|
| Used-vehicle price gap | 0.39 | 0.65 | 0.59 |
| New 90+ day delinquency | 0.62 | 0.80 | −0.22 |
| New 30+ day delinquency | 0.62 | −1.01 | −2.31 |
| Real originations | 0.32 | −1.31 | −2.59 |
| Subprime share of originations | 0.62 | −8.79 | −5.44 |

Values are the share of variation explained; below zero is worse than a flat line. The price block and serious delinquency carry over to the unseen period. Early delinquency, originations and credit mix do not: the model expected lenders to loosen by credit score after 2020, and they did not. The literature review found the same thing from the other side: the 2021–23 loosening came through larger loans and lower rejection rates, not lower scores.

## An outside check

The Fed's loan officer survey on auto lending standards was not used in the fit. The model's quarterly change in standards has a correlation of 0.69 with the survey's net share of banks tightening, from 2011 to 2026.

## What the calibration does not settle

- **Borrower-block parameters are still guesses**: cure and default rates from delinquency, the seasoning curve, prepayment, the repossession share and timing. These need the loan-level filings.
- **The price-to-default and equity links stayed at zero.** They were not estimated; aggregate data cannot separate them from the unemployment effect.
- **Slow exits from delinquency in 2025–26 are missing**, which is why the model has serious delinquency falling too early.
- **Standards are one number.** Loosening through loan size, which is what happened in 2021–23, has no channel in the model.
- **Used prices are the consumer price index**, which lags wholesale auction prices by two to three months.
- **The sampler's acceptance rate was 13%** and convergence was not checked with multiple chains, so the percentile ranges are approximate.

## Files

`autoloop/data.py`, `autoloop/calibrate.py`, `run_autoloop_calibration.py` (about 25 minutes; `--quick` for a smoke test), `tests/test_autoloop_calibration.py`, and results and charts in `outputs/autoloop_calibration/`.
