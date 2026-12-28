# What can be known about an auto ABS pool's losses, and when

*Tests on every deal history printed in the lenders' prospectuses. Analysis, not investment advice.*

## Result

- **A pool's own quality is learned fast.** Once the conditions shared by all deals are taken out, a subprime pool's net loss at three years is known to about ±12% after nine months and ±9% after twelve.
- **Most of the uncertainty is shared, not the pool's own.** For a subprime deal, 76% of what is unknown at issue is common to every deal in the market, and 86% after a year.
- **Losses overshoot in clusters.** A simple projection made at issue was exceeded by more than 40% in 20% of subprime deals, almost all issued in 2013 to 2015 or 2021 to 2022.
- **Used-vehicle prices line up with the shared conditions, but that did not help forecasts made at the time.** The link is strong looking back and gives no gain in a real-time test.

- **The market gives back little spread in the first year.** A subprime Class D is marked about 15 basis points inside a new deal's 151 at nine to twelve months, while the chance of a damaging overshoot has fallen by half to four fifths.

The first three hold across 12 lending programmes and 18 years of issuance. The fourth is a lead, not a result. The fifth rests on fund valuations, not trades.

## The data

| | |
|---|---|
| Deals | 444 |
| Lending programmes | 12, from 8 sponsors (five subprime, five prime, two near prime) |
| Issued | April 2005 to August 2026 |
| Deal-months | 17,037 |
| Source | Static pool tables of 41 prospectuses filed with the SEC |

Each prospectus shows about five years of the programme's earlier deals, so several were joined for each. Santander sponsors two of the programmes (Santander Drive and Drive), as do GM Financial, CarMax and World Omni. Where two prospectuses show the same deal and month they agree: of 5,478 such months, 7 differ by more than 0.02 points. Subprime lenders' crisis-era pools are missing, because before about 2012 they published this history on their own websites.

Every projection below uses only months that had been reported by its date. Errors are in log points: 0.10 is about 10%, and 0.43 means outcomes typically differed from the projection by a factor of about 1.5.

## 1. How good is a simple projection?

The projection is the deal's net loss to date, grown at the pace the lender's finished deals grew from the same age. At issue it is the same projection for the lender's latest earlier deal. The target is cumulative net loss at 36 months.

| Typical error | At issue | 6 months | 9 months | 12 months | 18 months | 24 months | Deals |
|---|---|---|---|---|---|---|---|
| Subprime | 0.43 | 0.38 | 0.28 | 0.22 | 0.15 | 0.10 | 133 |
| Prime | 0.53 | 0.45 | 0.32 | 0.27 | 0.19 | 0.12 | 92 |

The errors come in runs. Projections were too high for deals issued in 2017 to 2020 (by 26% to 74% on average) and too low for 2014, 2015, 2022 and 2023 (by 18% to 49%). The spread among a lender's own finished deals understates the error by about half: only 36% to 48% of outcomes fell within it, against 68% if it were honest.

## 2. Is there an environment shared by all deals?

Monthly net loss was split into three parts: the lender's usual pattern by age, the pool's own quality, and a factor for the calendar month shared by every deal.

- The three parts explain 90% of the month-to-month variation in subprime net loss and 82% in prime.
- Fitted separately for each lender, the shared factor's twelve-month level correlates 0.75 to 0.96 between AmeriCredit, Bridgecrest, Exeter and Santander. Drive, with gaps in its issuance, is lower (0.42 to 0.71).
- It moves a great deal: over three years its log level changed with a standard deviation of 0.51 for subprime and 0.60 for prime.

One caution on reading its level. A trend can be moved between "pools got worse" and "times got worse" without changing any fitted value, so the split of a long drift between the two is a convention. Changes over a few years, and everything in sections 3 and 4, do not depend on it.

## 3. How fast is a pool's own quality learned?

Here the shared factor is taken as known, so the error left is the pool's own.

| Typical error | At issue | 6 months | 9 months | 12 months | 18 months | 24 months | Deals |
|---|---|---|---|---|---|---|---|
| Subprime | 0.23 | 0.21 | 0.12 | 0.09 | 0.05 | 0.03 | 156 |
| Prime | 0.33 | 0.25 | 0.15 | 0.11 | 0.07 | 0.04 | 101 |

At issue, "the pool's own quality" is taken from the lender's latest earlier deal.

## 4. How much of the uncertainty is shared?

| Share common to all deals | At issue | 6 months | 9 months | 12 months | 18 months | 24 months |
|---|---|---|---|---|---|---|
| Subprime | 76% | 68% | 83% | 86% | 88% | 89% |
| Prime | 61% | 67% | 75% | 83% | 86% | 87% |

After the first year, a seasoned pool's remaining risk is almost entirely the market's, not its own.

## 5. How often did losses exceed the projection?

Share of subprime deals (133, issued 2012 to 2023) whose net loss at 36 months exceeded the simple projection by more than:

| | 20% | 40% | 60% | 80% | 110% |
|---|---|---|---|---|---|
| At issue | 32% | 20% | 9% | 5% | 2% |
| After 6 months | 26% | 14% | 8% | 4% | 1% |
| After 9 months | 20% | 10% | 2% | 1% | 0% |
| After 12 months | 19% | 4% | 2% | 0% | 0% |
| After 18 months | 8% | 2% | 0% | 0% | 0% |
| After 24 months | 5% | 0% | 0% | 0% | 0% |

Overshoots of more than 40% at issue, by year issued: 75% of deals in 2013, 67% in 2014, 56% in 2015, 12% in 2016, none in 2017 to 2020, 38% in 2021, 19% in 2022, none in 2023. So this is not a one-in-five chance for each deal. In five of the twelve issue years many deals overshot together, and in the other seven almost none did.

Prime deals overshoot more often in proportion, because their losses are small: 34% exceeded the at-issue projection by more than 40%, nearly all issued in 2022 and 2023.

## 6. Used-vehicle prices

Looking back, the shared factor moves with used-vehicle prices, and pools made when prices were high are worse.

| Regression (log on log) | Coefficient | t | Share explained | Sample |
|---|---|---|---|---|
| Shared factor on used prices, subprime | -3.9 | -3.6 | 53% | 194 months |
| Same, before March 2020 only | -3.7 | -5.3 | 30% | 115 months |
| Shared factor on used prices, prime | -4.7 | -8.9 | 56% | 237 months |
| Same, before March 2020 only | -1.9 | -5.1 | 20% | 158 months |
| Pool quality on prices when its loans were made, subprime | +3.4 | 5.6 | 50% | 218 deals |
| Same, issued before 2020 only | +1.5 | 1.6 | 7% | 128 deals |

A coefficient of -3.9 means a 10% rise in used prices relative to trend goes with about 32% lower net losses. By my arithmetic, higher recoveries alone would give about 7% to 10%. The two signs together are what borrower equity would produce: losses depend on prices now relative to prices when the loan was made.

It failed the test that matters. Projections made in real time, with the sensitivity estimated only on data available at the date:

| Typical error, 225 deals | At issue | 6 months | 12 months | 24 months |
|---|---|---|---|---|
| Simple | 0.48 | 0.41 | 0.24 | 0.11 |
| Three parts, shared factor held where it stands | 0.62 | 0.49 | 0.24 | 0.08 |
| Three parts, used prices drifting back to trend | 0.64 | 0.45 | 0.23 | 0.08 |
| Three parts, used prices known in advance | 0.58 | 0.42 | 0.23 | 0.08 |

Even perfect foresight of prices barely helps. The sensitivity could not be estimated until prices had moved: it read about -1 in 2015, -2.5 in 2017 to 2019 and -5 in 2021. The three-part projection does beat the simple one for subprime deals from six months on (0.20 against 0.22 at twelve months, 0.07 against 0.10 at twenty-four), without any help from prices.

## 7. What the market pays as a deal ages

Prices come from the valuations registered funds report to the SEC each quarter: 255,372 holdings by 1,821 funds, giving 42,591 monthly marks on 2,018 securities of 474 deals from September 2019 to July 2026. Each mark was turned into a spread over Treasuries. As a check, the spreads of new subprime classes come out at market levels: Class D at 86 basis points in 2021, 275 in 2022 and 142 in 2025.

Each seasoned class is compared with the same shelf's newest deals of the same class in the same quarter.

| Spread against new deals (bp) | New deals | 3-6 months | 6-9 | 9-12 | 12-18 | 18-24 | 24-30 |
|---|---|---|---|---|---|---|---|
| Class C | 111 | -4 | -12 | -19 | -31 | -51 | -59 |
| Class D | 151 | -2 | -8 | -15 | -25 | -43 | -68 |
| Class E | 335 | -2 | -19 | -26 | -62 | -126 | -174 |

Set against how fast the risk goes (section 5):

| Subprime Class D | At issue | 6-9 months | 9-12 | 12-18 | 18-24 |
|---|---|---|---|---|---|
| Spread still paid, share of a new deal's | 100% | 95% | 90% | 83% | 71% |
| Deals that went on to overshoot by more than 40% | 20% | 14% | 10% | 4% | 2% |

A Class D that is twelve to eighteen months old pays more than four fifths of a new deal's spread, with about a fifth of the chance of a damaging overshoot. On this evidence the junior classes are better value a year in than at issue.

Three cautions. These are valuations, mostly from pricing services, not trades, and a seasoned junior class may be hard to buy in size. The result is not sensitive to how each class's remaining life was estimated (on bonds priced within 1.5 points of par, Class D is 9 to 13 basis points inside new deals through eighteen months), and the fade is smaller still in 2024 to 2026 alone (4 to 8). And a spread is not only pay for credit loss, so "better value" here means more spread for each unit of this one risk.

## 8. Do marks reflect a pool's own results?

For the subprime shelves in the panel (126 deals), each pool's loss to date was compared with the shelf's eight previous deals at the same age, and that was set against its classes' marks within the same shelf, class, quarter and age band.

| Classes C to E | Extra spread for a pool one standard deviation worse than its shelf | t |
|---|---|---|
| Deal 4 to 9 months old | 5 bp | 1.0 |
| 9 to 15 months | 28 bp | 4.1 |
| 15 to 24 months | 29 bp | 3.6 |

The marks start to tell pools apart at about nine months, which is when section 3 says a pool's quality becomes known. There is no sign that they lag: a pool's results did not predict its later spread changes in any class or age band. So there is no edge here from reading the reports before the market does. The result is uneven by class (clear for A, B, C and E, absent for D taken alone).

## What this did to the two reviews

Both reviews have been redone on this record. Each scenario now takes one earlier deal at the same age, and the pool's loans go bad as many times as often as projected as that deal's did. Credit views follow the share of scenarios in which a class loses principal: under 1 in 100, with twice the expected loss in hand, is Very strong; under 5 is Strong; under 15 is Adequate; above that is Weak.

| Class | Chance of loss before | Now | Recommendation before | Now |
|---|---|---|---|---|
| Santander 2026-1 A-3, ten months old | none | none | Buy | Neutral |
| Santander 2026-1 D | none | 0.3% | Buy | Buy |
| Santander 2026-1 E | none | 3.9% | Not recommended | Review only |
| Exeter 2026-5 A-1, at issue | none | none | Buy | Neutral |
| Exeter 2026-5 B | none | none | Buy | Buy |
| Exeter 2026-5 C | none | 0.4% | Not recommended | Buy |
| Exeter 2026-5 D | 4.6% | 7.8% | Avoid | Not recommended |
| Exeter 2026-5 E | 21.6% | 26.7% | Avoid | Avoid |
| Exeter 2026-5 N | 17.8% | 27.3% | Avoid | Avoid |

Every chance of loss rose, which is what the record implied. Two recommendations became more favourable all the same, because the old rule failed a class on any loss at all, even under a stress test, and the new one states how much is tolerated. Santander's Class E now passes on credit but has no market price of its own, so it is reviewed for information only.

A Buy now also has to be a good use of capital. A class that is safe enough is bought only if it earns more over its life than it loses in a bad case, pays more than corporate bonds with the same expected loss pay at the same life, and yields more than it costs to finance. Two cash-like classes fail the second test and are Neutral: they pay no more than a prime AAA auto note. Exeter's Class D, rated BBB, carries the expected loss of a BB corporate bond and pays 106 basis points less than one. The benchmarks are public and dated, and the cost of financing is an assumption.

An earlier version of this note put Exeter's Class D at about 20% and Class C at about 5%. That was wrong. It carried past misses over as plain multiples of losses, and a pool expected to lose 23% of its balance cannot lose two and a half times that: a loan can default only once, and the highest loss among the 444 pools is 34%. Carried over as how many times as often loans went bad, the same record gives the figures above.

## Limits

- **One horizon.** Net loss at 36 months, not lifetime loss or tranche cash flows.
- **Carrying a miss to another pool.** The reviews turn each past miss into a multiple of the rate at which loans went bad, using a ceiling of 55% on what a pool can lose. With a ceiling of 50% to 70% Exeter's Class D loses in 4% to 6% of the record's cases; as a plain multiple of losses, in 13%.
- **Two bad stretches.** The record holds two episodes of overshooting for subprime and one for prime. The 2008 crisis is covered only by one prime lender.
- **Net loss only.** Default frequency and recovery are not separated, so the used-price result cannot say which one prices move.
- **Dating.** A deal's first month is the month its prospectus was filed, which can be a month off.
- **Valuations, not trades.** The market sections use funds' reported values. Trade records would be the proper test.

## Reproduce

```
python3 run_autoabs_static_panel.py FOLDER --download     # rebuilds the panel from the SEC (needs SEC_USER_AGENT)
python3 run_autoabs_learning.py                           # sections 1 to 6, under a minute
python3 run_autoabs_market_marks.py                       # sections 7 and 8; add --download FOLDER to rebuild the marks from the SEC
```
