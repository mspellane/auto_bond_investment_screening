# Auto credit loop: two new channels, and a test of the repossession equation

**Result.** Neither piece of work delivered what it was meant to. The loan-size and slower-exit channels are built and behave as designed, but they did not fix the failures they were aimed at, and they made the model's forecast of unseen years much worse. The repossession-to-price equation has the right sign in a direct check, but the fitted model cannot tell a repossession share of 0.5% of auction supply from one of 38%: the equation is consistent with the history and is not pinned down by it. The preferred configuration is unchanged from the previous refit, with both new channels off.

## 1. The two new channels

### What was built

- **Loan size.** Each monthly cohort carries a loan size that rises with the used-vehicle price gap at origination and falls when lenders tighten. Larger loans raise that cohort's entry into delinquency (payment burden) and lower its recovery share if prices later fall.
- **Slower exits.** Under loss pressure, lenders lower the charge-off rate on delinquent loans, so loans stay delinquent longer.
- **Two more series to fit:** real average amount financed on new car loans at finance companies (FRED, from 2008) and the share of auto balances 90 or more days delinquent (New York Fed).

Both channels are off by default, so earlier results are unchanged. Five parameters were added to the fit, making nineteen.

### Fit to 2004–2026

| Series | Previous refit (channels off) | With the new channels |
|---|---|---|
| Used-vehicle prices | 81% | 80% |
| New 90+ day delinquency | 57% | 74% |
| New 30+ day delinquency | 45% | 26% |
| Real originations | 27% | 15% |
| Subprime share of originations | 26% | 21% |
| Real amount financed (new) | not fitted | 17% |
| Balance 90+ days delinquent (new) | not fitted | 30% |

Serious delinquency fits better; early delinquency and originations fit worse. The two specific failures the channels were aimed at remain: the model still has serious delinquency and the delinquent stock falling in 2025–26 while both stayed at highs, and it still expects a rise in the subprime share after 2021 that did not happen.

### Forecast for 2020–2026 from a fit to 2019

Every series is now worse than a flat line, including used-vehicle prices (64% explained before, below zero now) and serious delinquency (78% before, below zero now).

The cause is identification, not the mechanism. Before 2020 loan size barely moved, so the 2004–2019 data cannot say how strongly loan size affects delinquency. The fit set that elasticity to 19, against 0.43 on the full sample and about 0.45 implied by a Federal Reserve study, and gave up the price fit to do it. Run forward into the 2021 price spike, that value produces absurd delinquency.

### Regime

At the full-sample best fit the loop is a fading cycle with a half-life of 53 months; the lender reaction is 54% of its runaway threshold. Across 200 sampled parameter sets, 199 were self-correcting and one was a runaway, the first seen in any run. The lender reaction as a share of its threshold had a median of 23% and a 5th-to-95th percentile range of 3% to 52%.

### Reading

- The channels add freedom the data cannot discipline. Nineteen parameters on about three cycles is too many, and the uncertainty ranges widened accordingly.
- **The loan-size series is the wrong measure for this model.** It is the amount financed on new cars, while the model's loan size is driven by used-vehicle prices relative to new. The fitted pass-through of prices to loan size came out at 0.27, far below one, which is what that mismatch would produce.
- The better use of these channels is with their strengths fixed from outside evidence instead of fitted: the payment-burden elasticity at the published 0.45, and loan size taken from the loan-level filings, which report amount financed and vehicle value for every loan.

## 2. The repossession-to-price equation

### In the fitted model

The repossession share of auction supply was held at six values in turn, and every other parameter refitted each time.

| Repossession share of auction units | Fit to used prices | Log-likelihood against the best | Implied price response to 1% more repossessions |
|---|---|---|---|
| 0.5% | 81.0% | −1.9 | −0.002% |
| 5% | 81.5% | −0.2 | −0.03% |
| 10% | 81.6% | −0.6 | −0.05% |
| 20% | 81.7% | best | −0.06% |
| 30% | 80.6% | −8.8 | −0.07% |
| 38% | 81.9% | −1.8 | −0.09% |

The fit to prices is the same to within a point at every share. The best share is 20%, but a share of nearly zero is only 1.9 log-likelihood units behind, before any allowance for persistent errors, which would shrink that further. The 30% row is out of line with its neighbours and is most likely a search that did not converge. When the share was fitted freely, its range (3% to 28% of auction units) was about the same as the prior it started from. **The data do not identify this parameter.**

The reason is visible in the other parameters: as the repossession share rises, the fit raises the new-vehicle scarcity term and the buyers' price elasticity to compensate. Repossessions rise in the same quarters that demand falls, and aggregate history cannot separate the two.

### A direct check, outside the model

Quarterly changes in the used-vehicle price gap were regressed on changes in a repossession proxy (real dollars newly 90 or more days delinquent), with new-vehicle inventory, unemployment and the pandemic-support period as controls.

- **Sign:** negative, as the equation predicts. The three repossession coefficients sum to −0.17 on 2004–2026 and −0.12 on 2004–2019: a 10% rise in the proxy goes with a 1.2% to 1.7% lower used-vehicle price over three quarters.
- **Strength of evidence:** weak. The individual coefficients are −0.11, +0.09 and −0.15 with standard errors of 0.06 to 0.08 that ignore persistence, and the regression cannot rule out that both series are responding to something else.
- **Size:** larger than the model produces at any repossession share (at most −0.09), which is what one would expect if the regression is also picking up falling demand.

### Is the proxy a fair stand-in for repossessions?

Its growth is 31% from 2022 to 2023 and 52% from 2022 to 2024. Published estimates of repossession counts imply about 23% and 43%. The published figures came from press reports found in the literature review and were not checked at source. The loan-level data add that 60% to 71% of charged-off loans in four deals were repossessed, with proceeds arriving within about two months of charge-off.

### Verdict

The equation is not contradicted: the direct evidence has the right sign, and the proxy behaves like repossessions. But its strength cannot be estimated from quarterly national data, and the model fits equally well with the channel nearly switched off. It remains a structural assumption, defensible on mechanism, with a plausible range for its key input of roughly 3% to 28% of auction supply.

What would identify it is variation in forced supply that is not driven by weak demand: auction volumes by seller type (held by the auction companies, not public), or dated supply events such as a rental fleet liquidation or a wave of lease returns.

## Preferred configuration

Unchanged: measured borrower block, price links off, new channels off, loop parameters from `outputs/autoloop_refit_links_off/best_fit.json`. The repossession share stays at 10% of auction units, inside its plausible range.

## Files

`autoloop/model.py` (new fields `size_x`, `size_s`, `pay_el`, `xi`), `autoloop/calibrate.py` (seven series, nineteen parameters, parameters can be held fixed), `run_autoloop_repo_test.py`, results in `outputs/autoloop_refit_channels/` and `outputs/autoloop_repo_test/`.
