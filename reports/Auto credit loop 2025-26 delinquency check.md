# Auto credit loop: is the 2025–26 delinquency miss an aberration?

**Result.** It is not an aberration. It is the latest stretch of a rise in delinquency that has run every year since 2021, across prime and subprime lenders, and has not turned. The model's miss is still ordinary in size, but it comes from a specific wrong assumption, so it will keep growing if the trend continues.

- **Size: ordinary so far.** Over 2024–2026 the model's serious delinquency averaged 13% too low. It has been at least that far off in 41% of earlier periods of the same length. By the third quarter of 2026 the gap was 24% and had widened three quarters running.
- **Cause: a wrong assumption, confirmed in loan-level data.** The model expects delinquency to fall in 2025–26 because lenders tightened after the 2023–24 losses, so newer loans should be better. Loan-level data from six lender programmes show the opposite. The newest deals are running further above the pre-pandemic norm than the 2022–23 deals, at the same age, credit score and season.
- **What is rising is broad.** At a given credit score, about 47% more loans are 30 or more days late than before the pandemic. All six programmes show a rise, and existing deals keep worsening as well as new ones.
- **For scenario probabilities:** this can be covered, but only as an explicit risk that persists. Treated as random noise around the model's central path it would be understated, because the central path assumes a recovery that the loan data do not show.

## 1. How big is the miss against the model's own record

Errors are observed less model, in log points (0.13 is about 13%). The working configuration is the one with the used-vehicle supply series.

| | New 90+ day delinquency | New 30+ day delinquency | Balance 90+ days delinquent |
|---|---|---|---|
| Typical error, 2004–2023 | 0.15 | 0.13 | 0.25 |
| Average error, 2024Q1–2026Q3 | 0.13 | −0.09 | 0.10 |
| Share of earlier 11-quarter stretches at least as far off | 41% | 34% | 69% |
| Largest earlier 11-quarter average | 0.23 | 0.26 | 0.44 |
| Error in 2026Q3 | 0.24 | 0.03 | 0.31 |
| 2026Q3 error against what the 2023Q4 error implied | 1.4 standard deviations | 0.4 | 1.9 |
| Quarters in a row the error has grown | 3 | 4 | 9 |

The model was further off in 2008–09 than it is now. The concern is direction: the gap is widening, and for the delinquent balance it has widened for nine quarters.

## 2. What the loan-level filings show

### Method

For the first deal of each year from six public lender programmes, the loan-level file was read every six months of the deal's life: 52 deals, 311 files, 11.7 million loan observations. Three programmes are subprime (Santander Drive, Drive, AmeriCredit) and three prime (CarMax, GM Financial, World Omni).

The measure is the share of open loans 30 or more days late. Each figure is compared with the same lender's 2017–2019 deals at the same deal age, using reports up to February 2020, with the mix of credit scores held fixed and the seasonal pattern removed. A value of 1.3 means 30% more loans late than that norm.

### By calendar year

![Delinquency by year](../outputs/autoloop_vintage_check/delinquency_index_by_year.png)

| Year | Santander Drive | Drive | AmeriCredit | CarMax | GM Financial | World Omni | Average | Model, same deals |
|---|---|---|---|---|---|---|---|---|
| 2021 | 0.59 | 0.71 | 0.60 | 0.80 | 0.67 | 0.68 | 0.68 | 0.88 |
| 2022 | 0.87 | 0.88 | 0.71 | 1.13 | 0.82 | 0.96 | 0.90 | 1.06 |
| 2023 | 0.98 | 0.93 | 0.79 | 1.40 | 1.10 | 1.18 | 1.06 | 1.13 |
| 2024 | 1.23 | 1.19 | 1.00 | 1.46 | 1.25 | 1.43 | 1.26 | 1.32 |
| 2025 | 1.37 | 1.26 | 1.09 | 1.60 | 1.37 | 1.43 | 1.35 | 1.36 |
| 2026 | 1.45 | 1.27 | 1.18 | 1.77 | 1.49 | 1.65 | 1.47 | 1.30 |

No programme has turned down. The model tracks the average closely through 2025 and then expects a fall. For loans 60 or more days late the 2026 average is higher still, at 1.63.

### Newer deals against the 2022–23 deals

Delinquency at 6 to 18 months after issue, relative to the pre-pandemic norm at the same age.

| Programme | 2022–2023 deals | 2024 deal | 2025–2026 deals | Model, 2025–2026 deals |
|---|---|---|---|---|
| Santander Drive (subprime) | 1.18 | 1.30 | 1.40 | 1.08 |
| Drive (subprime) | none issued | 1.17 | 1.33 | 1.08 |
| AmeriCredit (subprime) | 0.87 | 1.41 | none found | |
| CarMax (prime) | 1.47 | 1.46 | not comparable | |
| GM Financial (prime) | 1.04 | 1.29 | 1.39 | 1.30 |
| World Omni (prime) | 1.24 | 1.40 | 1.67 | 1.12 |

In every programme with newer deals, the newer deals are further above the norm than the older ones. The model expects the 2025–26 deals to be close to normal, because in the model lenders had tightened by the time those loans were made.

![Deals against the norm](../outputs/autoloop_vintage_check/vintages_against_norm.png)

### Is it the loans or the times?

Splitting the figures since 2022 into a part common to every deal in a given year and a part that belongs to each deal:

- **The times:** holding the deal fixed, delinquency rose 9% from 2022 to 2023, and stood 18%, 21% and 27% above 2022 in 2024, 2025 and 2026.
- **The loans:** newer deals are no better than older ones. The deal-specific part is flat or rising in every programme.

So both are at work: existing loans keep getting worse, and new loans are not arriving better.

### Did lenders tighten?

Not visibly in these pools. The share of loans in the lowest score band or with no score rose at Santander Drive, from 21% in its 2022 deal to 29% in its 2026 deal. It was flat at AmeriCredit, GM Financial and World Omni. Drive and CarMax pools are somewhat tighter than before the pandemic.

### Charge-offs

Charge-offs can be counted from a single file only where the lender keeps charged-off loans in its files. That is CarMax throughout, and Santander Drive for about a deal's first year.

- **CarMax:** loans charged off are 1.3 to 1.5 times the norm in its 2023 and 2024 deals, in line with its delinquency.
- **Santander Drive:** loans charged off in the first 6 to 12 months are 0.94 to 1.07 times the norm in its 2024 to 2026 deals, even though delinquency is 1.3 to 1.45 times. More borrowers are late, but early losses are close to normal.

The Santander Drive result fits the slower exits from delinquency measured earlier. It matters for bonds, where losses count and lateness does not. It rests on one lender and the first year of each deal.

## 3. What this means

- **The model's self-correction is too quick on this evidence.** Its stabilising step is that losses make lenders tighten and tighter lending produces better loans. In 2024–26 that improvement does not appear in loan-level data. The finding that the loop corrects itself stands, but its speed (a half-life of about three and a half years) is probably overstated.
- **Something outside the model is driving borrower performance.** Loan size, payment burden and loan-to-value were ruled out earlier. Candidates not yet tested are credit scores inflated during the pandemic, the general squeeze on household budgets, and the return of student loan payments.
- **For scenario probabilities, treat it as a state of the world.** The simplest fix is one more outside driver, alongside unemployment: borrower performance at a given credit score, measured by the index above. Its current level is known, and its future path becomes a scenario dimension: it persists, worsens, or returns to normal.

## 4. Limits

- Six securitisation programmes are not the whole market. Banks and credit unions, which hold a large share of auto loans, are not in these data.
- One deal per programme per year. A single deal can differ from the lender's other deals that year.
- The measure is the share of loans late, not losses. Slower exits from delinquency raise that share for a given inflow. The measured slowdown is about 10%, which is small against a 47% rise.
- The norm for deal ages beyond 24 months rests on one or two deals per programme.
- CarMax deals from 2025 are set aside. CarMax moved riskier loans at every score into a separate series, so those deals hold a different selection of borrowers.
- No first deal of 2023 was found for Santander Drive under that name, and no AmeriCredit deal after 2024.
- Credit scores are held fixed, but a score may not mean what it did. That is one of the candidate explanations, not a flaw in the comparison.

## 5. Reproducing

```
python -m autoloop.loan_level <snapshot folder> --snapshots <first-month folder>     # needs SEC_USER_AGENT
python run_autoloop_vintage_check.py <snapshot folder> <first-month folder>
```

Results are in `outputs/autoloop_vintage_check`. The deal list is `autoloop/vintage_deals.json`.
