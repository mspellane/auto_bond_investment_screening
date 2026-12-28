# Auto credit loop: borrower block measured from loan-level data

**Result.** The borrower rates that were guesses are now measured on 357,000 loans in four public deals, and the loop is still self-correcting with them in place. The data also gave the first direct readings on the two price links that had been left at zero: when used-vehicle prices are high, fewer delinquent loans are charged off and more loans prepay. Both effects are well inside the range where the loop stays stable. The evidence is four deals from two lenders, with one stress episode, so these are first measurements, not settled values.

## Data

| Deal | Tier | Loans | Months reported |
|---|---|---|---|
| CarMax Auto Owner Trust 2018-1 | prime | 84,935 | December 2017 to January 2022 |
| CarMax Auto Owner Trust 2022-1 | prime | 86,274 | December 2021 to February 2026 |
| Santander Drive Auto Receivables Trust 2018-1 | subprime | 79,166 | December 2017 to February 2022 |
| Santander Drive Auto Receivables Trust 2022-1 | subprime | 106,810 | January 2022 to September 2025 |

Source: the monthly loan-level exhibit (Exhibit 102) to each trust's Form ABS-EE on SEC EDGAR, 204 files in all. Each file was streamed and reduced to 23 fields; the reduced tables are not in the repository (about 500 MB) and can be rebuilt with `python -m autoloop.loan_level`.

Each loan-month is classed as current (under 30 days past due), delinquent (30 or more), charged off, or paid off, and the moves from one month to the next are counted.

## Measured borrower rates

| Monthly rate | Prime | Subprime | Earlier guess |
|---|---|---|---|
| Current to delinquent, at the seasoning peak | 1.3% | 5.3% | 1.2% |
| Loan age at that peak | 31 months | 22 months | 12 months |
| Delinquent back to current | 24% | 24% | 25% |
| Delinquent to charged off | 5.2% | 6.9% | 12% |
| Prepayment | 2.3% | 2.2% | 1.5% |
| Severity (loss as a share of balance at charge-off) | 53% | 50% | 49% |

Also measured:

- **Charged-off share of loans over the reported life:** 4.3% and 5.6% for the two prime deals, 20.1% and 16.6% for the two subprime deals.
- **Repossession:** 60% of charged-off prime loans and 71% of subprime were repossessed.
- **Timing:** a median of five to seven months from first delinquency to charge-off, and seven to eleven to auction proceeds. About a third of repossession proceeds arrive in the month of charge-off and another fifth to a quarter in the month after.

Three things changed against the guesses. Delinquency peaks much later in a loan's life than assumed. Delinquent loans are charged off at about half the assumed monthly rate, so they sit in delinquency longer. Subprime entry into delinquency is four times prime. Severity came out close to the Federal Reserve's 49% in all four deals.

## Do prices show up in borrower behaviour?

Monthly rates for each deal were related to the used-vehicle price gap, the unemployment gap and the pandemic-support period, allowing each deal its own level (189 deal-months).

| Effect of a 1% higher used-vehicle price | Estimate | Standard error |
|---|---|---|
| Charge-off rate among delinquent loans | −2.9% | 0.8 |
| Cure rate among delinquent loans | +0.3% | 0.2 |
| Entry into delinquency | −0.4% | 0.2 |
| Prepayment rate | +1.5% | 0.2 |

The signs match the mechanism discussed earlier: higher prices give borrowers a way out, through payoff, and fewer delinquent loans end in charge-off. The charge-off elasticity of about 2.9 compares with the runaway threshold of about 12 found in the stability study, and with the 4.4 from Sri Lanka in the literature.

Severity was related to the price gap across 45 deal-quarters: a 1% higher used price goes with 0.65 points lower severity (standard error 0.16). The model's structural form, in which recovery scales with price, implies about 0.5.

These estimates should be held loosely. The standard errors ignore persistence in the monthly data and are too small. Prices were high in exactly the months when pandemic support was in place, and the support indicator can only partly separate the two. Unemployment has the wrong sign for charge-offs, which is the 2020 pattern the literature review warned about.

## Stability with measured values

Loop parameters are from the aggregate calibration; the borrower block is swapped in by tier.

| Borrower block | Price links | Annual loss rate in balance | Regime | Half-life | Lender reaction as a share of its runaway threshold |
|---|---|---|---|---|---|
| Earlier guesses | off | 1.4% | fading cycle | 33 months | 0.45 |
| Earlier guesses | measured | 1.4% | fading cycle | 38 months | 0.49 |
| Prime, measured | off | 0.9% | fading cycle | 75 months | 0.63 |
| Prime, measured | measured | 0.9% | fading cycle | 99 months | 0.70 |
| Subprime, measured | off | 4.1% | fading cycle | 43 months | 0.47 |
| Subprime, measured | measured | 4.1% | fading cycle | 50 months | 0.52 |

Every case is self-correcting. The margin is thinner than before: with measured prime rates and the price links on, the lender reaction is at 70% of its threshold, against 45% with the guesses, and disturbances take about three times as long to fade. Slower seasoning and slower charge-off lengthen the delay between a lender tightening and losses falling, which is what makes the cycle more persistent.

## Limits

- **The loop parameters were not re-estimated** with the measured borrower block. The aggregate calibration used the guesses, and the two should be fitted together.
- **Four deals, two lenders.** CarMax and Santander are not the prime and subprime markets.
- **Public deals only**, and loans appear two to four months after origination, so the earliest months of each loan's life are missing.
- **The model's seasoning shape was fitted to ages up to 60 months.** Entry rates rise sharply beyond that, on the few loans that run past their original term.
- **One price-link number serves two effects.** The model applies the cure elasticity to prepayment as well; the measured prepayment response is five times larger.
- **A reported charge-off amount is unreliable on some loans** (reported more than once), so losses are measured as balance before charge-off less recoveries, and charge-offs within twelve months of a deal's last report are excluded because their recoveries are incomplete.

## Files

`autoloop/loan_level.py` (download and reduce), `autoloop/loan_transitions.py` (rates and charge-off accounting), `run_autoloop_loan_level.py`, `tests/test_autoloop_loan_level.py`, and results in `outputs/autoloop_loan_level/`.
