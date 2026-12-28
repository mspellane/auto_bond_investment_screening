# Auto ABS: the borrower-condition driver, a deal waterfall, and scenario probabilities by class

> **Later work changed the ranges in this report.** The spread of outcomes here came from the scenario engine's own assumptions. It has since been replaced by the record of how far earlier deals ended up from projection at the same age, which widens it: see `Auto ABS what can be known about a pool and when.md` and the investment review of this deal. The figures below are as first reported.

**Result.** The model now runs end to end, from the national credit picture to cash paid on each class of a real deal. For Santander Drive Auto Receivables Trust 2026-1, as it stands after its December 2026 payment:

- **Expected lifetime net loss on the pool is 11.7% of the original balance.** Across 3,000 scenarios the range is 9.6% to 14.2% (5th to 95th percentile), and the highest is 17.6%. Losses to date are 3.3%.
- **No class lost principal in any scenario.** The lowest class, E, first loses principal at a pool loss of 17.3%, which is 1.5 times the expected loss. Class D can take 21.0% and Class C 28.5%. Classes A and B lost nothing even at a 31% pool loss.
- **The waterfall is exact.** It reproduces all 1,980 cells of the prospectus's paydown tables and matches ten months of servicer reports to within two cents on every figure.
- **The loan-pool engine is good to roughly ±17% on the losses still to come.** That figure is from tests on four earlier deals, and it is built into the scenarios.
- **The new driver fixes the miss it was built for, at a cost.** In the national model it cuts the 2024–2026 error on serious delinquency from 14% to 2%, but worsens the error on early delinquency from 11% to 21%.

The scenario spread rests on choices of mine that you may want to change, above all the equal weights on what borrower condition does next. Section 5 lists them.

## 1. The borrower-condition driver

### What it is

A monthly index built from the loan-level comparison in the previous report: loans 30 or more days late, relative to the 2017–2019 norm for the same lender, deal age, credit-score mix and season, averaged over six lender programmes. It runs from mid-2017. It was 0.61 at the 2021 low and is 1.48 now.

It tracks the national credit-bureau series closely, which it was not built from: its correlation with new early delinquency is 0.92 and with new serious delinquency 0.93.

### In the national model

Where the index is measured, the period part of falling late becomes a blend of the old unemployment rule and the index. The fit chooses the weight on the index. Catching up also slows as the index rises.

| | Without the driver | With the driver |
|---|---|---|
| Weight on the index in falling late | not used | 0.27 (range 0.07 to 0.88) |
| Fit to 2004–2026, serious delinquency | 57% | 56% |
| Fit to 2004–2026, used-vehicle prices | 87% | 87% |

The fit to the whole sample barely changes. The model had already matched 2022–2025 by blaming loose lending; the index offers a second explanation for the same years.

### The test that matters: 2024–2026, unseen

Both versions were fitted to data ending in 2023 and run forward on the realised drivers. Gaps are observed less model in log points, so 0.14 means the model was 14% low.

| Series | Average gap without | Average gap with | Typical gap without | Typical gap with |
|---|---|---|---|---|
| New serious (90+ day) delinquency | 0.14 | 0.02 | 0.15 | 0.06 |
| Balance 90+ days delinquent | 0.12 | −0.01 | 0.16 | 0.12 |
| New early (30+ day) delinquency | −0.11 | −0.21 | 0.12 | 0.22 |
| Used-vehicle prices | 0.01 | 0.02 | 0.02 | 0.02 |
| Real originations | −0.04 | 0.04 | 0.09 | 0.09 |
| Subprime share of originations | 0.03 | 0.08 | 0.07 | 0.11 |

The driver does what it was added for. The price is early delinquency, which the model now overstates by a fifth. The reason is that nationally the rise is in loans staying late and getting worse, more than in loans falling late, and the national model routes most of the index through falling late.

### Stability

With the driver the loop is still a fading cycle (half-life 35 months, cycle 6.7 years). All 200 sampled parameter sets were self-correcting, and the lender reaction sits at 21% of its runaway threshold at the median (range 1% to 39%).

## 2. The waterfall

### The deal

Santander Drive Auto Receivables Trust 2026-1 is a subprime auto loan securitisation issued in February 2026: 86,349 loans with a balance of $1,936 million, an 18.25% average rate and a 604 average credit score. It issued $1,894 million of notes in seven classes, A-1 to E.

Protection for the notes comes from four sources:

- **Order of payment.** Principal goes to the classes in turn, A-1 first and E last.
- **Overcollateralisation.** The pool exceeds the notes. It started at 2.20% of the pool and builds to a target of 3.65% of the current pool plus 2.00% of the original pool.
- **A reserve account** of 1.00% of the original pool.
- **Excess interest.** Loans pay about 18%; notes and fees cost about 7%.

Each month collections pay fees, then interest class by class, with principal steps in between that divert cash to senior classes whenever the pool has fallen below them.

### Checks

| Check | Result |
|---|---|
| Prospectus tables: share of each class outstanding after every payment date, at six prepayment speeds | 1,980 of 1,980 cells match to 0.01 points |
| Prospectus average lives, with and without the clean-up call | 42 of 42 match to 0.01 years |
| Ten monthly servicer reports, March to December 2026: fees, interest by class, principal, class balances, reserve, overcollateralisation, residual | 190 figures, largest difference $0.02 |

### Where the deal stands

After the 15 December 2026 payment the pool is $1,383 million (71.4% of the original), the notes $1,293 million, and overcollateralisation $89 million, which is at its target. Class A-1 is repaid. Net loss to date is 3.28% of the original pool, and 15.8% of the pool is 30 or more days late.

## 3. The loan-pool engine

### How it works

Loans are grouped by age and remaining term. Each month a loan is on time, 30–89 days late or 90+ days late, and moves between those at rates measured from loan-level filings (4.0 million subprime loan-months from two Santander Drive deals followed month by month).

| Measured monthly rate, subprime | Value |
|---|---|
| 30–89 days late: catches up | 27% |
| 30–89 days late: slips to 90+ | 10% |
| 90+ days late: charged off | 63% |
| 90+ days late: catches up | 11% |
| Loss on a charged-off balance, loan under 9 months old | 41% |
| Same, loan 27–36 months old | 55% |
| Recoveries received within 1, 3 and 12 months of charge-off | 42%, 66%, 90% |

The national model moves these rates. Unemployment raises the rate of falling late. Used-vehicle prices set recoveries, relative to prices when the loans were made. The borrower-condition index acts through a response measured on this lender's own reports.

### What borrower condition does at this lender

Fitted to four Santander Drive deals' reports, a rise in the index shows up about half as more loans falling late (0.52) and mostly as loans staying 30–89 days late for longer (0.85). Charge-offs rise much less than lateness. This matches the earlier finding that this lender's early charge-offs were near normal while lateness was 30% to 45% above it.

### Backtests

**From each deal's cut-off date, nothing fitted to the deal.** Model net loss as a share of actual, at the latest report:

| Deal | Months | Normal rates only | With the lender's response |
|---|---|---|---|
| 2022-1 | 44 | 0.97 | 0.99 |
| 2024-1 | 35 | 0.86 | 0.93 |
| 2025-1 | 23 | 0.98 | 1.06 |
| 2026-1 | 10 | 0.92 | 0.96 |

With the response measured on the 2022 and 2024 deals only, the two newer deals come out at 1.13 and 1.03.

**Levels set from a deal's first ten months, then projected.** This is the procedure used for the forecast in section 4.

![Projection test](../outputs/autoabs_backtest/projection_test.png)

| Deal | Months projected | Net loss projected | Actual | Ratio |
|---|---|---|---|---|
| 2022-1 | 34 | 10.76% | 10.12% | 1.06 |
| 2024-1 | 25 | 10.37% | 10.42% | 1.00 |
| 2025-1 | 13 | 7.17% | 7.03% | 1.02 |

**Started part-way through a deal, as a projection made today must be.** Twelve starts at 6, 12, 18 and 24 months, each projecting to the latest report: projected over actual remaining net loss ranged from 0.73 to 1.18, a typical miss of 17%. Starts at six months ran low (0.73 to 0.94). Later starts ranged from 0.86 to 1.18.

## 4. Scenario probabilities

### How scenarios are drawn

Each scenario runs 84 months from December 2026 and combines four things.

- **The economy.** Unemployment, new-vehicle inventories and loan rates move from today's levels as they did after a randomly chosen month since 1994 when unemployment stood within a point of where it is now. There are 209 such months. Used-vehicle prices follow from the national model.
- **Borrower condition.** It fades back to the 2017–2019 norm (halving every 18 months), persists at today's level, or keeps worsening at the 2022–2026 pace for two more years. The three are weighted equally.
- **The deal's own level.** Its rate of falling late is uncertain by 15% and its loss share on charge-off by 3 points, sized to the 17% typical miss above.
- **The national model's parameters.** Scenarios are spread over twelve draws from its fitted range.

The deal's levels are set from its ten reports: loans fall late at 1.08 times the tier's norm, and prepay at 1.31 times.

### Lifetime net loss on the pool

![Loss distribution](../outputs/autoabs_scenarios/sdart_2026_1_loss_distribution.png)

| | % of original pool |
|---|---|
| Lost to date | 3.3 |
| If today's conditions simply continued | 11.3 |
| Mean of 3,000 scenarios | 11.7 |
| 5th to 95th percentile | 9.6 to 14.2 |
| 99th percentile | 15.6 |
| Highest | 17.6 |

| Scenarios in which | Share | Mean loss | 5th to 95th percentile |
|---|---|---|---|
| Borrower condition fades | 33% | 11.3% | 9.4% to 13.7% |
| Borrower condition persists | 34% | 11.7% | 9.7% to 14.1% |
| Borrower condition worsens | 33% | 11.9% | 10.0% to 14.5% |
| Unemployment rises less than 2 points | 29% | 11.2% | 9.4% to 13.0% |
| Unemployment rises 2 to 6 points | 45% | 11.9% | 9.8% to 14.7% |
| Unemployment rises more than 6 points | 26% | 11.7% | 9.8% to 13.8% |

Neither borrower condition nor a recession moves the result much. Two things explain that. The pool is already 29% repaid and shrinks quickly, so trouble that arrives a year or two out lands on a much smaller balance. And at this lender, worse borrower condition mostly lengthens lateness instead of adding charge-offs.

### By class

| Class | Balance now | Coupon | Share of scenarios with any loss | Median months to repayment | Pool loss it can take | Multiple of expected loss |
|---|---|---|---|---|---|---|
| A-2 | $217m | 4.04% | 0 of 3,000 | 5 | more than 31% | more than 2.6 |
| A-3 | $420m | 3.93% | 0 of 3,000 | 16 | more than 31% | more than 2.6 |
| B | $170m | 4.07% | 0 of 3,000 | 23 | more than 31% | more than 2.6 |
| C | $178m | 4.26% | 0 of 3,000 | 31 | 28.5% | 2.4 |
| D | $197m | 4.75% | 0 of 3,000 | 44 | 21.0% | 1.8 |
| E | $111m | 6.41% | 0 of 3,000 | 50 | 17.3% | 1.5 |

"Pool loss it can take" is the lifetime pool loss at which the class first loses principal, found by raising the rate of falling late under today's conditions. Repayment dates vary by only a month or two across scenarios.

In the two scenarios that exceeded Class E's 17.3% figure, Class E still lost nothing, because their losses arrived later than in the test that sets that figure. Holders of the residual receive 8.0% to 9.0% of the original pool on average, depending on what borrower condition does.

## 5. What these numbers rest on

**Choices you may want to change**

- **The three paths for borrower condition and their equal weights.** These are judgement. They can be set on the command line.
- **History as the source of economic scenarios.** A recession worse than any since 1994, or of a different kind, is not in the set.
- **Pandemic windows.** About a quarter of scenarios contain a pandemic-size jump in unemployment. In 2020 that came with income support and lateness fell; here it comes without support.

**Limits of the evidence**

- **One lender's response.** How borrower condition shows up was measured on four deals of one lender over 2022–2026, a period with no recession. Whether loans that stay late longer eventually cure or default in a downturn is untested.
- **Servicer behaviour.** If the servicer stopped carrying late loans, losses would arrive sooner. With the exit slowdown removed and everything else as today, net loss over the next twelve months rises from 4.1% to 4.6% of the original pool and the lifetime figure from 11.2% to 11.5%. A change in practice during a recession could do more.
- **A young deal.** Ten months of history sets the deal's level. Projections started at six months ran low on earlier deals.
- **No class has been tested to failure by history.** Zero losses in 3,000 scenarios means the model's scenarios do not reach Class E's limit. It does not mean a loss is impossible.
- **No prices.** Yields at issuance equal the coupons when nothing is lost. Relative value needs market prices or spreads, which are not in this work.
- **The national model overstates early delinquency by about a fifth with the driver on.** The deal engine does not use that part; it takes unemployment sensitivity and the price path from the national model.

## 6. Reproducing

```
python run_autoloop_vintage_check.py <snapshot folder> <first-month folder>        # writes the borrower-condition index
python run_autoloop_calibration.py --config condition --split 2023Q4 --out outputs/autoloop_config_condition
python run_autoloop_calibration.py --config supply --holdout-only --split 2023Q4 --out outputs/autoloop_config_supply
python run_autoabs_tieout.py                                                       # prospectus tables
python run_autoabs_replay.py                                                       # servicer reports
python run_autoabs_roll_rates.py <monthly panel folder>                            # stage-by-stage rates
python run_autoabs_backtest.py <first-month folder> --snapshots <snapshot folder>
python run_autoabs_scenarios.py <latest loan file> <cut-off loan file> --n 3000 --level-sd 0.15
```

Deal terms are in `autoabs/deals/sdart_2026_1.json`; servicer reports for four deals are in `data/autoabs_public`. The loan-level files are not in the repository.
