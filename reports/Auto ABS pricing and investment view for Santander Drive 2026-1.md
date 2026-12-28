# Auto ABS: pricing each class of Santander Drive 2026-1, and a view on investing

> **Later work changed the ranges in this report.** The spread of outcomes here came from the scenario engine's own assumptions. It has since been replaced by the record of how far earlier deals ended up from projection at the same age, which widens it: see `Auto ABS what can be known about a pool and when.md` and the investment review of this deal. The figures below are as first reported.

**Result.** Every class can now be priced from its scenario cash flows. On Treasury yields of 22 December 2026 and the spreads at which the latest subprime deal priced, the notes are worth 99.8 (Class A-2) down to 92.8 (Class E) per 100, yielding 5.05% to 8.70%. The discount to par is almost all the rise in Treasury yields since February; credit takes nothing off any class in the scenarios.

**My view.** On this evidence I would buy Classes C and D. I would hold the senior classes only as a place to park cash, and I would not buy Class E on this evidence alone. The reasoning and the reservations are in section 6.

**Cross-check against the market.** Funds that own these notes report their valuations to the SEC. At their latest reports they carried Classes A-3 to D at spreads 15 to 45 basis points tighter than a new deal, which puts today's prices 0.1 to 1.2 points above the ones here. The market already pays for the protection Class D has gained, so D is a sound holding at a fair price and not the bargain the new-issue spread suggested. The notes traded only lightly. Section 8 has the detail. Fund valuations are not trades, and I have not seen trade prices.

## 1. How a price is built

Auto ABS are quoted as a yield: the Treasury curve read at the class's average life, plus a spread. The price is the class's cash flows discounted at that yield.

The convention was checked against the deal's own issuance. Running the waterfall at the term sheet's pricing speed and discounting at the term sheet's yields reproduces the term sheet's prices to four decimal places for all five classes sold.

| Class | Term-sheet yield | Term-sheet price | Model price at that yield |
|---|---|---|---|
| A-2 | 4.081% | 99.9951 | 99.9951 |
| A-3 | 3.971% | 99.9848 | 99.9848 |
| B | 4.110% | 99.9872 | 99.9872 |
| C | 4.303% | 99.9858 | 99.9858 |
| D | 4.806% | 99.9706 | 99.9706 |

## 2. The two market inputs

**Treasury yields** are from the Federal Reserve's daily series. They have risen by 1.0 to 1.4 points across the relevant maturities since the deal priced.

| | 6 months | 1 year | 2 years | 3 years | 5 years |
|---|---|---|---|---|---|
| 18 February 2026 | 3.60% | 3.49% | 3.47% | 3.50% | 3.66% |
| 22 December 2026 | 4.65% | 4.74% | 4.85% | 4.85% | 4.86% |

**Spreads** are from pricing term sheets filed with the SEC: 100 priced classes from 15 subprime deals of four lenders in 2025 and 2026.

![New-issue spreads](../outputs/autoabs_pricing/new_issue_spreads.png)

| Deal | Priced | A-2 | A-3 | B | C | D | E |
|---|---|---|---|---|---|---|---|
| Exeter 2026-1 | Jan 2026 | 49 | 51 | 65 | 80 | 135 | 300 |
| Santander Drive 2026-1 | Feb 2026 | 53 | 51 | 63 | 80 | 125 | not sold |
| Exeter 2026-3 | Jun 2026 | 60 | 59 | 70 | 90 | 140 | 340 |
| CarMax Select 2026-C | Sep 2026 | 48 | 50 | 63 | 100 | 130 | 300 |
| Bridgecrest 2026-4 | Oct 2026 | 59 | 62 | 75 | 110 | 165 | 360 |
| Exeter 2026-5 | Dec 2026 | 64 | 61 | 75 | 105 | 145 | 385 |

Spreads are in basis points over Treasuries. Santander Drive has not issued since February, so the reference is the most recent subprime deal, Exeter 2026-5, priced on 9 December. The two lenders priced within 10 basis points of each other at the start of 2026. Since then Exeter's spreads have widened by 10 to 25 basis points on Classes A to D and by 85 on Class E.

## 3. Prices by class

Settlement 28 December 2026. Prices exclude accrued interest.

| Class | Rating at issue | Balance | Coupon | Average life | Treasury | Spread | Yield | Price | Range across 3,000 scenarios |
|---|---|---|---|---|---|---|---|---|---|
| A-2 | AAA | $217m | 4.04% | 0.2 years | 4.41% | 64 | 5.05% | 99.82 | 99.82 to 99.83 |
| A-3 | AAA | $420m | 3.93% | 0.8 years | 4.71% | 61 | 5.32% | 98.94 | 98.85 to 98.96 |
| B | AA | $170m | 4.07% | 1.6 years | 4.81% | 75 | 5.56% | 97.84 | 97.59 to 97.89 |
| C | A | $178m | 4.26% | 2.2 years | 4.85% | 105 | 5.90% | 96.76 | 96.44 to 96.85 |
| D | BBB | $197m | 4.75% | 3.1 years | 4.85% | 145 | 6.30% | 95.91 | 95.42 to 96.01 |
| E | BB | $111m | 6.41% | 4.0 years | 4.85% | 385 | 8.70% | 92.79 | 92.29 to 92.91 |

The range is from the lowest scenario to the 95th percentile. It is narrow because no scenario produces a loss, so scenarios differ only in when principal arrives.

**What moves the price**

| Class | Price | Spread 50 bp wider | Spread 50 bp tighter | On February's Treasury curve |
|---|---|---|---|---|
| A-3 | 98.94 | 98.55 | 99.33 | 99.86 |
| B | 97.84 | 97.10 | 98.57 | 99.81 |
| C | 96.76 | 95.78 | 97.76 | 99.53 |
| D | 95.91 | 94.60 | 97.25 | 99.56 |
| E | 92.79 | 91.23 | 94.36 | 96.87 |

The last column prices the same cash flows at the same spread on February's Treasury curve. Classes A to D would be within half a point of par, so the discount today is interest rates, not credit. Class E was kept by the sponsor and its 6.41% coupon was never set by a sale, which is why it sits further below par.

## 4. The residual

The residual holder receives what is left each month after the notes, plus the overcollateralisation and reserve when the deal ends.

| Discount rate | Value | 5th to 95th percentile | Lowest scenario | Share of original pool |
|---|---|---|---|---|
| 10% | $130m | $80m to $172m | $18m | 6.7% |
| 15% | $118m | $71m to $157m | $17m | 6.1% |
| 18% | $111m | $66m to $149m | $17m | 5.7% |
| 25% | $98m | $58m to $133m | $16m | 5.1% |

The sponsor's own disclosure discounts this piece at 18%. This is where the scenarios matter most: the value more than doubles between the 5th and 95th percentile.

## 5. If the engine is too optimistic

On earlier deals, projections started part-way through a deal missed the losses still to come by 17% typically. The scenarios were rerun with every loan falling late 17% and then 35% more often.

| | As modelled | Falling late 17% more often | Falling late 35% more often |
|---|---|---|---|
| Mean lifetime pool loss | 11.7% | 12.7% | 13.7% |
| 99th percentile pool loss | 15.6% | 16.9% | 18.1% |
| Class C: scenarios with a loss | none | none | none |
| Class D: scenarios with a loss | none | none | none |
| Class E: scenarios with a loss | none | 0.3% | 1.9% |
| Class E: average loss of principal | 0 | 0.04% | 0.36% |
| Class E: price in the worst 1% of scenarios | 92.5 | 92.4 | 84.2 |

Classes C and D are untouched even in the harsher test. Class E starts to take losses.

## 6. Would I invest?

This is a judgement from the analysis above. I do not know your mandate, funding cost or constraints, and it is not advice.

| Class | Yield at new-issue spread | Yield at funds' valuation | Pool loss it can take, as a multiple of expected | View |
|---|---|---|---|---|
| A-2, A-3, B | 5.05% to 5.56% | 4.95% to 5.37% | more than 2.6 | A place to park cash |
| C | 5.90% | 5.63% | 2.4 | Yes, at a fair price |
| D | 6.30% | 5.86% | 1.8 | Yes, at a fair price |
| E | 8.70% | no fund holds it | 1.5 | Not on this evidence alone |

**Senior classes (A-2, A-3, B).** They pay 61 to 75 basis points over Treasuries for two to nineteen months and carry no credit risk I can find. The model adds nothing here beyond confirming that. They suit a cash-like allocation.

**Class C.** It pays 105 basis points for two years. The pool would have to lose 28.5% before it is touched, against 11.7% expected, and it is untouched in every test.

**Class D.** It pays 145 basis points for three years, 40 more than C. It is untouched in all 3,000 scenarios and in both optimism tests, and the pool would have to lose 21.0% to reach it, against a worst scenario of 17.6%. Three things stand in front of it: Class E, the overcollateralisation and reserve, and excess interest of roughly ten points a year on the pool. It has also gained protection since issue: 14.5% of the pool now sits below it, against 8% at issue.

The market has noticed. Funds value Class D at about 100 basis points over Treasuries, not the 145 of a new deal (section 8). At that level it pays about 23 basis points more than Class C for ten months' longer life and a thinner cushion. It is still the highest-yielding class that is untouched in every test, but it is fairly priced, and the choice between C and D is close.

That points somewhere else. A new deal's Class D pays about 45 basis points more than this one. If the model gave a new deal's Class D a similarly clean result, the new issue would be the better purchase. That needs the model run on a new deal, which has not been done.

**Class E.** The model says it is repaid in full in every scenario, and 385 basis points is a large payment for that. I would still not buy it on this evidence alone, for three reasons:

- **The margin is inside the model's own error.** Class E first loses principal at a 17.3% pool loss. The 99th percentile scenario is 15.6% and the worst is 17.6%. One typical miss by the engine puts it into loss in a few scenarios.
- **When it is hit, it is hit hard.** It is a thin class, so each extra point of pool loss beyond its limit takes about 17% of its principal.
- **The open questions land on it.** Lateness is 15.8% of the pool and the model expects about 24% within a year. Whether those loans cure or default in a downturn was not testable in 2022–2026 data.

In expectation Class E is still well paid, since even the harsher test costs 0.36% of principal against a spread of 3.85 points a year. It is a reasonable small position for an investor who can hold it for four years and absorb a bad outcome. I would want a second lender's recession-era data first.

**What would change the view**

- **Trade prices.** Fund valuations already put Class D about 45 basis points tighter than a new issue (section 8). Trade prices would confirm or correct that.
- **Losses running ahead of the reference path.** With today's conditions held, cumulative net loss should be about 5.5% in May 2027, 7.3% in November 2027 and 8.7% in May 2028. A run more than about a point above that would move Class E's risk materially and begin to matter for D.
- **A change in how late loans are handled.** If charge-offs start to follow lateness, losses come sooner.

Interest-rate risk is separate from all of this. Class D's price moves about 2.6 points for a one-point move in yields.

## 7. Does it make sense that no class is touched?

Yes. Three checks, none of which uses the scenarios.

**The layers in front of the notes are larger than the losses expected.** From today, with conditions held as they are:

| | $ million | Share of original pool |
|---|---|---|
| Excess interest still to come, before losses | 218 | 11.3% |
| Net losses still to come | 154 | 7.9% |
| Overcollateralisation today | 89 | 4.6% |
| Reserve account | 19 | 1.0% |
| Class E | 111 | 5.7% |
| Class D | 197 | 10.1% |

Excess interest alone is larger than the expected losses. The overcollateralisation and reserve come next, and only then Class E. More defaults also mean less interest, which is why Class E's limit is 17.3% of the pool and not higher.

**The deal is built to survive the sponsor's own loss assumption.** The prospectus values the residual on an assumed lifetime net loss of 16.0%. Class E's limit of 17.3% sits just above that, and Class D's 21.0% well above.

**Earlier deals from this lender were repaid in full.** The 2022-1 deal ended in October 2025 with every class repaid and a net loss of 10.1%. Its prospectus had assumed 18.0%. At ten months this deal's net loss is 3.28%, against 3.23%, 3.20% and 2.94% at the same age on the 2022, 2024 and 2025 deals.

One thing this check sharpens. The model's expected loss of 11.7% is well below the sponsor's 16.0%. Realised losses on earlier deals support the lower figure, but if the sponsor's figure proved right, Class E would have 1.3 points of room instead of 5.6, while Class D would still have 5. Only 0.5% of the scenarios exceed 16%. That is a further reason for the view on Class E in section 6.

## 8. Cross-check: how the funds that own the notes value them

Registered funds report every holding's face amount and value to the SEC. Value over face is the price the fund carries the note at. 152 funds from 97 fund companies reported holdings of this deal in 417 reports, for month-ends from February to October 2026. Later months are not yet public. The reporting funds hold about half of Classes A-3, B and D and an eighth of Class C. No fund holds Class E.

These are valuations supplied by pricing services. They are not trades.

The value is a market valuation, not face or cost. Face and value are separate fields in the report. In all 227 cases where a fund reported the same face three months apart, the value had changed, and after February only 2 of 423 holdings sat at the issue price. Funds holding the same class in the same month agree to within about 0.1 point.

**What happened to the price**

| Month-end | A-3 | B | C | D | 3-year Treasury |
|---|---|---|---|---|---|
| Issue, 18 February | 99.98 | 99.99 | 99.99 | 99.97 | 3.50% |
| February | 100.21 | 100.31 | 100.35 | 100.43 | 3.39% |
| March | 99.34 | 98.94 | 98.70 | 98.51 | 3.81% |
| June | 99.08 | 98.80 | 98.55 | 98.57 | 4.15% |
| September | 99.04 | 97.87 | 97.23 | 96.96 | 5.00% |
| October | 99.30 | 98.45 | 97.60 | 97.29 | 4.65% |

Prices are the median across funds. They fell as Treasury yields rose, and by less than the rise in yields alone would imply.

**The spread those valuations imply**

Each valuation was turned into a spread using what the class has paid since and the model's projection from today.

![Fund valuations against new issues](../outputs/autoabs_fund_marks/fund_valuations_against_new_issues.png)

| Month-end | A-3 | B | C | D |
|---|---|---|---|---|
| At issue | 51 | 63 | 80 | 125 |
| February | 41 | 58 | 78 | 123 |
| March | 67 | 79 | 97 | 138 |
| April | 55 | 74 | 93 | 129 |
| May | 63 | 61 | 72 | 116 |
| June | 67 | 58 | 74 | 109 |
| July | 46 | 46 | 78 | 112 |
| August | 42 | 49 | 62 | 99 |
| September | 35 | 52 | 60 | 82 |
| October | 36 | 54 | 81 | 109 |
| New deal, December (Exeter 2026-5) | 61 | 75 | 105 | 145 |

- **The method holds at issue.** Ten days after pricing, the valuations imply spreads within 2 to 10 basis points of the term sheet.
- **Spreads widened in March with the market**, then tightened as the deal aged, while new deals of the same class did not tighten.
- **Month-to-month figures are noisy**, by 15 basis points or so. A different third of the funds reports each month, and valuations lag sharp moves in Treasury yields such as September's.

**Today's prices at the funds' spreads**

The seasoned spread is the average of the last three month-ends, moved by the change in new-issue spreads since.

| Class | New-issue spread | Price | Funds' spread | Price | Yield | Difference in price |
|---|---|---|---|---|---|---|
| A-2 | 64 | 99.82 | 54 | 99.84 | 4.95% | +0.02 |
| A-3 | 61 | 98.94 | 46 | 99.05 | 5.17% | +0.11 |
| B | 75 | 97.83 | 56 | 98.11 | 5.37% | +0.27 |
| C | 105 | 96.76 | 78 | 97.30 | 5.63% | +0.54 |
| D | 145 | 95.92 | 101 | 97.08 | 5.86% | +1.16 |

The prices in section 3 were too low by these amounts, most of all for Class D. A buyer would likely pay a little more again, because pricing services usually value at the price a holder could sell at.

**Did it trade?**

A fund reports every three months. For a class that has paid no principal, a change in face amount between two reports is a purchase or a sale.

| Class | Funds holding it | Share of class they hold | Pairs of consecutive reports | Pairs with a changed position | Funds first holding it after issue | Funds that stopped reporting it |
|---|---|---|---|---|---|---|
| A-3 | 59 | 53% | 85 | 1 (added $0.3m) | 4 ($16.9m) | 18 ($25.4m) |
| B | 22 | 48% | 38 | none | 1 ($7.0m) | 1 ($0.1m) |
| C | 22 | 13% | 41 | none | none | none |
| D | 30 | 45% | 50 | 1 (added $2.6m) | 5 ($3.5m) | none |

- **It traded, but lightly.** Of 214 pairs of consecutive reports, two show a changed position. Most funds bought at issue and held.
- **Class D:** six purchases after issue, $6.1 million in all, and no reporting fund sold.
- **Class C:** no change in any fund's position.
- **Class A-3:** the most active. Eighteen funds stopped reporting it, mostly funds run by two managers, and four started.

This covers registered funds only. Insurers, banks and separate accounts hold the rest and do not report.

**Trade prices.** FINRA publishes each reported trade in these notes on its Fixed Income Data site, under asset-backed securities. The lookup requires accepting FINRA's user agreement, so the trades were not pulled here. The classes can be looked up by CUSIP:

| Class | CUSIP |
|---|---|
| A-2 | 80288FAB7 |
| A-3 | 80288FAC5 |
| B | 80288FAD3 |
| C | 80288FAE1 |
| D | 80288FAF8 |

## 9. Limits

- **No trade prices.** Section 3 uses new-issue spreads from another lender's latest deal. Section 8 uses fund valuations, which end in October and come from pricing services. Neither is a trade.
- **Class E and the residual were never sold publicly**, so there is no market reference for this deal's own.
- **Everything in the scenario report's limits applies**: one lender's response measured without a recession, history since 1994 as the source of economic paths, and judgement in the borrower-condition paths.
- **Zero losses in the scenarios is a statement about the scenarios.** The optimism test is the better guide to how much room there is.

## 10. Reproducing

```
python run_autoabs_pricing.py <latest loan file> <cut-off loan file> --n 3000
python run_autoabs_fund_marks.py <latest loan file> <cut-off loan file>
```

Treasury yields are in `data/autoabs_public/treasury`, the new-issue spreads in `data/autoabs_public/new_issue_spreads.csv`, the fund holdings in `data/autoabs_public/sdart_2026_1_fund_holdings.csv`, and results in `outputs/autoabs_pricing` and `outputs/autoabs_fund_marks`.
