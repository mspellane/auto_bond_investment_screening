# Auto credit loop: channel strengths from evidence, and the repossession equation from supply events

**Result.** Both pieces of work produced clear answers, and both answers are smaller than hoped.

- **Channel strengths, measured instead of fitted.** Holding the strengths at values measured from loan-level filings cured the forecast breakdown of the previous round. It also showed the loan-size story mostly cancels: at the 2021–22 price peak loans got larger and payments heavier, but loans got smaller against the vehicle, and the two effects on delinquency offset. The channels now change the model's fit very little, and they do not explain why serious delinquency kept rising in 2025–26.
- **One part of the channel is confirmed.** Recoveries on charged-off loans follow today's price relative to the price when the loan was made, at close to the one-for-one rate the model assumes.
- **The repossession equation is now pinned to a range, and the effect is small.** Used-vehicle supply that was fixed years earlier by new-vehicle sales shows prices fall about 2% when supply is 10% larger. With repossessions at 10% to 18% of auction supply, a doubling of repossessions lowers prices by about 2% (range about 1% to 5%) and adds about one point to loss severity.
- **Even at an upper bound the loop does not run away.** The raw correlation of prices with repossessions would put the effect of a doubling at 17%. That figure mixes cause with common cause, so it is a ceiling. With the auction made that inelastic, the loop is still a fading cycle.
- **The loop is self-correcting in every configuration.** Across four configurations, 198 to 200 of 200 sampled parameter sets were self-correcting.

## 1. What was measured outside the model

| Quantity | Value | Uncertainty | Source |
|---|---|---|---|
| Delinquency response to payment-to-income | 0.27 | 0.17 to 0.32 across the four deals | 5.9 million loan-months, four deals |
| Delinquency response to loan-to-value | 0.74 | 0.55 to 0.94 across the four deals | Same |
| Loan amount response to used-vehicle prices | 0.51 | standard error 0.04 | 4.2 million loans at origination, 65 lender-quarters, 2016–2025 |
| Loan-to-value response to used-vehicle prices | −0.18 | standard error 0.02 | Same |
| Payment-to-income response to used-vehicle prices | 0.38 | standard error 0.04 | Same |
| Loan amount response to lending standards | −0.70 | standard error 0.07 | Same |
| Change in exit rates from delinquency, 2022 deals against 2018 deals | −10.5% | −4% to −16% across lenders and exits | Four deals, deal ages 6 to 24 months |
| Used-vehicle price response to supply | −0.20 | −0.13 to −0.26 across nine specifications | Quarterly, 1994–2026 |
| Repossessions as a share of auction supply | 14% | 10% to 18% | Published counts, from press reports, not checked at source |

All responses are elasticities: 0.27 means a 10% higher payment-to-income goes with 2.7% more entries into delinquency. Payment-to-income is the monthly payment as a share of the borrower's income; loan-to-value is the loan amount divided by the vehicle's value.

The first two rows compare loans within the same month, the same 20-point credit score band and the same six-month age band, and each is measured holding the other fixed. Values are blended across prime (CarMax) and subprime (Santander Drive) with the weights used for the borrower block, 79% and 21%.

## 2. Loan terms at the price peak

![Origination terms by lender](../outputs/autoloop_evidence/origination_terms.png)

The first loan-level file of 80 deals (40 CarMax Auto Owner Trust, 40 Santander Drive) gives a 2016–2025 record of what was lent against what. When used-vehicle prices were 10% further above trend:

- loans were 5.1% larger,
- vehicles were valued 7.1% higher, so loan-to-value was 1.8% lower,
- payment-to-income was 3.8% higher.

**The two effects on delinquency nearly cancel.** Higher payment-to-income raises a cohort's delinquency by 0.27 × 3.8% = 1.0%. Lower loan-to-value reduces it by 0.74 × 1.8% = 1.3%. The net is close to zero. On these two terms, loans made at the peak were not riskier than loans made before it.

The lenders differ. CarMax loan-to-value fell from 1.00 to about 0.91 through the price spike (response −0.20), while Santander Drive's barely moved (−0.07).

The response of terms to lending standards is less certain. Standards here are the model's own series, and they moved closely with prices over this short window. Loan amount falls when standards tighten (−0.70). The responses of loan-to-value and payment-to-income to standards are within two standard errors of zero, and are set to zero in the model.

Two sample choices: lender-quarters with fewer than 15,000 loans are dropped as the thin edges of a lender's first and last deals, and CarMax is dropped from mid-2023, when its deals stopped including lower-score borrowers.

## 3. The part that holds up: recoveries

The model assumes the share of the balance recovered on a charged-off loan moves one for one with the vehicle's price today, relative to what was owed against it at origination. That can be checked directly on the four deals followed month by month, because two were made before the price spike and two at its height.

| Driver of the share recovered | Measured | Standard error | Model's form |
|---|---|---|---|
| Used-price gap in the quarter of charge-off | 0.92 | 0.18 | 1.00 |
| Used-price gap when the loans were made | −0.76 | 0.13 | −0.82 |

Both are close to what the model assumes. For a deal made when prices were about 20% above trend, the share recovered is about 14% lower at any given price level afterwards: for example 42% of the balance instead of 49%.

This rests on 45 deal-quarters from four deals, with one pre-spike and one peak deal per lender. The second row is in effect a comparison of the 2022 deals with the 2018 deals, so anything else that differs between those vintages is mixed in. The standard errors ignore correlation within a deal.

A separate comparison across individual loans gives a weaker response of severity to loan-to-value than the model's form implies (0.30 measured against about 0.45). The form is kept unchanged.

## 4. Exits from delinquency

At the same deal age, delinquent loans in the 2022 deals left delinquency more slowly than in the 2018 deals: cures were 8% (CarMax) and 16% (Santander Drive) less frequent, and charge-offs 13% and 4% less frequent. The average is 10.5%.

The explanation proposed last round, that lenders defer charge-offs when losses run above normal, does not fit: in 2022–23 the model's losses were below normal. That link is switched off. The slowdown enters as a measured 10.5% reduction in both exit rates from January 2022, with no cause claimed.

## 5. Refit with strengths held fixed

Four configurations were fitted to six quarterly series. None fits loan size, which was dropped as a target because the public series covers new cars.

- **Baseline:** the preferred configuration from before, with the new channels off.
- **Measured channels:** the loan-term responses, delinquency responses and exit shift above, all held fixed.
- **Supply driver:** used-vehicle supply fixed by earlier new-vehicle sales enters the auction one for one (section 6).
- **Both.**

### Fit to 2004–2026 (share of variation explained)

| Series | Baseline | Measured channels | Supply driver | Both |
|---|---|---|---|---|
| Used-vehicle prices | 81% | 81% | 87% | 87% |
| New 30+ day delinquency | 44% | 46% | 42% | 44% |
| New 90+ day delinquency | 59% | 59% | 57% | 57% |
| Real originations | 24% | 20% | 21% | 14% |
| Subprime share of originations | 25% | 23% | 25% | 21% |
| Balance 90+ days delinquent | 19% | 21% | 20% | 22% |

### Forecast for 2020–2026 from a fit that stops in 2019

| Series | Baseline | Measured channels | Supply driver | Both |
|---|---|---|---|---|
| Used-vehicle prices | 65% | 66% | 53% | 56% |
| New 90+ day delinquency | 74% | 63% | 64% | 60% |
| New 30+ day delinquency | below zero | below zero | 6% | below zero |
| Real originations | below zero | below zero | below zero | below zero |
| Subprime share of originations | below zero | below zero | below zero | below zero |
| Balance 90+ days delinquent | below zero | below zero | below zero | below zero |

"Below zero" means worse than predicting no change. In the fit that stops in 2019, the supply driver raises the share of 2004–2019 price variation explained from 38% to 78%.

### Reading

- **The forecast breakdown is cured.** Last round, with the strengths fitted freely, every series forecast worse than a flat line. With the strengths held at measured values, prices and serious delinquency forecast about as well as the baseline.
- **The measured channels add little.** Fit and forecast move by a few points in either direction. The delinquency series have very persistent errors, worth only one to six independent observations each, so differences of this size between configurations are not meaningful.
- **The 2025–26 miss remains.** Every configuration has serious delinquency turning down in 2025–26 while it kept rising. Over 2024–2026 the model's new 90+ day delinquency is 13% to 15% too low. The exit slowdown closes about two thirds of the gap in the delinquent balance (10 log points too low down to 3 to 4), but it is imposed from measurement, not explained.
- **The supply driver clearly helps explain prices before 2020,** at some cost elsewhere. The 2020–2026 price forecast falls from 65% to 53%, and in the fit that stops in 2019 serious delinquency is explained less well (47% down to 38%).

![Delinquency since 2015](../outputs/autoloop_config_summary/delinquency_since_2015.png)

### Stability

| | Baseline | Measured channels | Supply driver | Both |
|---|---|---|---|---|
| Lender reaction, best fit | 0.40 | 0.31 | 0.37 | 0.49 |
| Runaway threshold at the best fit | 0.77 | 0.59 | 0.75 | 0.97 |
| Lender reaction as a share of threshold, median | 37% | 38% | 33% | 30% |
| Same, 95th percentile | 59% | 56% | 55% | 53% |
| Sampled sets self-correcting, of 200 | 199 | 200 | 198 | 200 |
| Correlation with the Fed loan officer survey | 0.71 | 0.70 | 0.71 | 0.68 |

In all four the loop is a fading cycle of about seven years with a half-life of 42 to 48 months.

## 6. The repossession equation from supply events

### The idea

The equation says repossessions lower used-vehicle prices in proportion to their share of auction supply and to how steeply the auction price falls when supply rises. The aggregate fit could not separate that steepness from other things. Supply events can: the number of one- to five-year-old vehicles in existence is fixed by new-vehicle sales one to five years earlier, so it moves for reasons unrelated to today's demand.

### What the supply events show

![Supply and price](../outputs/autoloop_evidence/supply_and_price.png)

| Specification | Quarters | Price response to supply | Standard error |
|---|---|---|---|
| Levels, 1994–2026 | 131 | −0.15 | 0.05 |
| Levels, 1994–2019 | 104 | −0.15 | 0.05 |
| Levels, 2004–2026 | 91 | −0.21 | 0.03 |
| 4-quarter changes, 1994–2026 | 127 | −0.21 | 0.08 |
| 4-quarter changes, 1994–2019 | 100 | −0.26 | 0.12 |
| 8-quarter changes, 1994–2026 | 123 | −0.15 | 0.05 |
| 8-quarter changes, 1994–2019 | 96 | −0.22 | 0.07 |
| 12-quarter changes, 1994–2026 | 119 | −0.13 | 0.04 |
| 12-quarter changes, 1994–2019 | 92 | −0.20 | 0.06 |

The price is used vehicles relative to new. Controls are new-vehicle inventories, unemployment, loan rates, and (in levels) pandemic support and a trend. Standard errors allow for persistence. The response is negative in every specification and holds before 2020.

### In the model

With this supply series entering the auction one for one, the fitted buyers' price elasticity rises from 3.0 to 6.5 (5th to 95th percentile 2.9 to 13.2). The model's long-run price response to supply is then −0.14 (range −0.29 to −0.07), which matches the direct regressions.

### What it implies for repossessions

| Repossession share of auction supply | Price change if repossessions double | Range | Added loss severity | Repossession multiple needed for a 5% price fall |
|---|---|---|---|---|
| 10% | −1.4% | −0.7% to −2.8% | 0.7 points | 5.2 times |
| 14% | −1.9% | −1.0% to −3.8% | 0.9 points | 4.0 times |
| 18% | −2.4% | −1.2% to −4.8% | 1.1 points | 3.3 times |

Ranges use the 5th and 95th percentiles of the buyers' elasticity. For scale, published estimates put the 2022–2024 rise in repossessions at about 43%.

![Recession with and without the repossession term](../outputs/autoloop_repo_effect/recession_with_and_without.png)

In a recession scenario (unemployment up five points over a year, held a year, recovering over three), repossessions peak at 1.37 times normal. Switching the repossession term on deepens the price trough from 0.5 to 1.2 log points and raises peak loss severity by 0.2 points. The peak annual loss rate is 2.59% against 2.57%. The scenario shocks unemployment only, so the price fall is much smaller than in 2008–09, when new-vehicle inventories and credit also moved.

The term barely affects stability. The lender reaction at which the cycle starts to grow is 0.77 with the term off, 0.75 at a 14% share and 0.73 at 38%.

### Does the aggregate fit now identify the share?

No. The repossession share was held at seven values, with everything else refitted each time under the supply-driver configuration.

| Repossession share of auction supply | Log-likelihood against the best | Price variation explained | Fitted buyers' elasticity | Implied price response to repossessions |
|---|---|---|---|---|
| 0.5% | 0.0 | 87% | 6.3 | −0.001 |
| 5% | 0.0 | 87% | 6.3 | −0.007 |
| 10% | −0.1 | 87% | 6.4 | −0.014 |
| 14% | −0.2 | 87% | 6.4 | −0.020 |
| 20% | −0.5 | 87% | 6.6 | −0.028 |
| 30% | −1.0 | 87% | 6.9 | −0.040 |
| 38% | −1.6 | 87% | 7.2 | −0.049 |

The fit leans slightly towards smaller shares, but far too weakly to choose. A drop of about 2 is the usual threshold for ruling a value out, and these figures are before any discount for persistent errors, which would shrink them several-fold. The 10% to 18% range from published counts costs 0.1 to 0.4 and is fully consistent with the data. Unlike last round the profile is smooth, so the fits have converged; the data simply contain little information on this share. It stays set from published counts.

### An upper bound, and a stress test

Last round's direct regression of price changes on a repossession proxy gave a response of −0.17 over three quarters, almost nine times the −0.02 implied by supply events. The two are not measuring the same thing. A weak economy raises repossessions and lowers used-vehicle prices at the same time, so the raw correlation includes common cause and overstates the effect of repossessions themselves. It is best read as a ceiling.

| | Supply events (fitted) | Half the raw correlation | Raw correlation |
|---|---|---|---|
| Price response to repossessions | −0.02 | −0.09 | −0.17 |
| Price change if repossessions double | −1.9% | −8.1% | −16.7% |
| Added loss severity | 0.9 points | 4.0 points | 8.1 points |
| Regime | fading cycle | fading cycle | fading cycle |
| Half-life of a disturbance | 42 months | 47 months | 56 months |
| Lender reaction as a share of its runaway threshold | 49% | 53% | 59% |
| Added to the price trough in the recession scenario | 0.7 log points | 3.2 log points | 6.7 log points |
| Added to the peak annual loss rate in that scenario | 0.01 points | 0.06 points | 0.12 points |

To reach the raw correlation the buyers' elasticity has to be cut from 6.5 to 0.2, which also makes prices far more sensitive to every other driver than the fit supports. Even so the loop remains self-correcting, because in this model falling prices raise loss severity but not the number of defaults (the borrower price link is held at zero, as agreed).

### Reading

The equation is well-posed and its one uncertain ingredient is now measured. The answer is that repossessions are too small a part of a fairly elastic market to drive a self-reinforcing fall in prices. The effect has the expected sign and is worth about one point of severity for a doubling of repossessions, with a ceiling of about eight points.

Three reasons the true effect could sit above the central estimate:

- **Stock against flow.** The supply series is the stock of young used vehicles, and the estimate is a response over quarters to years. A repossession surge is a burst of vehicles for sale at once. Dealers' short-run capacity to absorb a burst may be much lower than long-run demand for vehicles, which is the classic fire-sale mechanism and is not measured here.
- **Pass-through.** If a 10% larger stock means less than 10% more auction volume, the auction is less elastic than estimated and the effect is larger in proportion.
- **The share.** It comes from press reports of industry estimates and was not checked at source.

## 7. Where this leaves the model

- **Working configuration: baseline plus the supply driver.** It explains prices better, pins the auction's price response with evidence, and costs no extra fitted parameters.
- **Measured channels: keep in the code, use for vintage questions.** They cost no fitted parameters and the recovery effect is confirmed, so they belong in any question about a specific vintage's severity. They do not improve aggregate forecasts.
- **Unexplained: the 2024–26 rise in serious delinquency.** Loan size, payment burden and loan-to-value at origination do not account for it. The four deals point the same way: monthly entry into delinquency was 0.9% in the 2018 CarMax deal and 1.3% in the 2022 one, and 4.1% against 4.8% at Santander Drive, though the two vintages lived through different conditions. Candidates not yet tested include credit scores inflated during the pandemic and the squeeze on household budgets from higher prices generally.
- **Still poor:** forecasts of originations and of the subprime share.

## 8. Reproducing

```
python -m autoloop.loan_level <folder> --first-months          # first loan-level file of 80 deals (needs SEC_USER_AGENT)
python run_autoloop_evidence.py <monthly panel folder> <first-month folder>
python run_autoloop_calibration.py --config baseline|evidence|supply|both --out outputs/autoloop_config_<name>
python run_autoloop_config_summary.py
python run_autoloop_repo_effect.py --config supply
python run_autoloop_repo_test.py --config supply --out outputs/autoloop_repo_test_supply
```

Results are in `outputs/autoloop_evidence`, `outputs/autoloop_config_*`, `outputs/autoloop_config_summary`, `outputs/autoloop_repo_effect` and `outputs/autoloop_repo_test_supply`. The loan-level files themselves are not in the repository (about 600 MB reduced); the tables derived from them are.
