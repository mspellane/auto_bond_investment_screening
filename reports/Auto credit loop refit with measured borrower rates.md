# Auto credit loop: refit with measured borrower rates

**Result.** With the measured borrower rates in place and the loop parameters re-estimated, the loop is still self-correcting, by about the same margin as before: the lender reaction is at roughly half its runaway threshold at the best fit, and all 200 sampled parameter sets were on the self-correcting side. The thinner margin reported after the loan-level work (70%) came from combining measured borrower rates with loop parameters fitted to the old guesses; it did not survive fitting the two together. The measured price links make the model fit history worse, so the preferred version leaves them off.

## What was run

The prime and subprime borrower rates measured from loan-level data were blended into one market-wide block, using the New York Fed's average subprime share of originations (21%). The fourteen loop parameters were then re-estimated on 2004–2026 exactly as before, twice: with the measured price links off, and with them on (charge-off elasticity 2.9, cure elasticity 0.3).

Blended borrower block: delinquency entry peaking at 2.2% a month at 26 months of age, cure 24% a month, charge-off 6.1% a month, prepayment 2.3% a month, severity 51%. That gives a 1.65% annual loss rate in balance.

## Comparison

| | Guessed borrower rates (earlier fit) | Measured, price links off | Measured, price links on |
|---|---|---|---|
| **Fit, share of variation explained** | | | |
| Used-vehicle prices | 81% | 81% | 43% |
| New 90+ day delinquency | 72% | 57% | 54% |
| New 30+ day delinquency | 33% | 45% | 51% |
| Real originations | 20% | 27% | 29% |
| Subprime share of originations | 22% | 26% | 31% |
| **Forecast for 2020–2026 from a fit to 2019** | | | |
| Used-vehicle prices | 65% | 64% | 26% |
| New 90+ day delinquency | 80% | 78% | below zero |
| **Lender reaction** | | | |
| Best fit | 0.58 | 0.37 | 0.30 |
| 5th to 95th percentile | 0.09 to 1.02 | 0.11 to 0.93 | 0.07 to 0.78 |
| Runaway threshold at the best fit | 1.30 | 0.73 | 0.63 |
| Reaction as a share of threshold, best fit | 45% | 51% | 48% |
| Same, median and 5th to 95th percentile | 35%, 12% to 55% | 36%, 15% to 57% | 32%, 16% to 55% |
| **Regime** | | | |
| Sampled sets that are self-correcting | 200 of 200 | 200 of 200 | 200 of 200 |
| Half-life of a disturbance, best fit | 33 months | 42 months | 38 months |
| Cycle length, best fit | 6.9 years | 6.7 years | 6.9 years |
| Correlation with the Fed loan officer survey (not used in the fit) | 0.69 | 0.72 | 0.73 |

## Readings

- **The stability margin is unchanged.** Measured borrower rates lower the runaway threshold from 1.30 to 0.73, because slower seasoning and slower charge-off lengthen the lender's correction delay. But the estimated lender reaction falls with it, from 0.58 to 0.37, so the ratio stays near one half.
- **Measured rates improve three of the five series and worsen one.** Early delinquency, originations and credit mix fit better; serious delinquency fits worse (57% against 72%).
- **The price links hurt.** Switching them on halves the fit to used-vehicle prices and removes the model's ability to forecast prices and serious delinquency after 2019. With the links on, high prices lower charge-offs and repossessions, which pushes prices higher still, and the fit compensates by shrinking the role of new-vehicle scarcity (0.45 to 0.08), which was the term that explained 2021–22.
- **So the loan-level price effects and the aggregate history disagree.** The likeliest reading is the one flagged in the loan-level write-up: in the four deals, high prices coincided with pandemic support, and part of what was measured as a price effect is support. The links should stay off, or be re-estimated on deals that span a price move without a support programme.

## Preferred configuration

Measured borrower block, price links off, loop parameters from `outputs/autoloop_refit_links_off/best_fit.json`.

## Limits that remain

- The 2020–2026 forecast still fails for early delinquency, originations and credit mix, for the reason found before: lenders loosened through loan size, which the model has no channel for.
- Serious delinquency after 2024 is still under-predicted; slow exits from delinquency are not modelled.
- The lender timing parameters are still not separately identified.
- The uncertainty ranges come from single sampling chains with acceptance rates of 11% and 21%; convergence was not checked.
- The blended borrower block is a mix of one prime and one subprime lender's loans, not a market sample.

## Files

`autoloop/presets.py` (measured borrower blocks), `run_autoloop_calibration.py --borrower measured [--price-links]`, and results in `outputs/autoloop_refit_links_off/` and `outputs/autoloop_refit_links_on/`.
