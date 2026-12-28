# US Used-Vehicle Prices: Supply, Demand, Price Formation and Time-Series Behaviour

Research date: 22 December 2026. Scope: United States.

**Access note (read first).** Source access in this session was uneven, and each item below is labelled accordingly.

- **Read in full text** (downloaded from allowed hosts): Copeland, Dunn and Hall (2011) author version from newyorkfed.org; Johnson, Pence and Vine (FEDS 2014-82); Dunbar, Kurz, Li and Tito (FEDS 2024-013); Dunn and Vine (FEDS 2016-047, abstract and opening pages); FEDS Notes of 24 June 2022, 26 September 2024 and 28 September 2026; Cleveland Fed Economic Commentary 2021-17; AEA abstract pages for four AER papers. Equations and numbers from these are marked **[as published]**.
- **Not readable**: `www.nber.org` returned HTTP 403 for every working-paper PDF despite being on the allowlist. `www.coxautoinc.com`, `site.manheim.com`, `repec.cepr.org`, `par.nsf.gov`, journal sites and trade-press hosts were blocked. Findings from these come from web-search summaries of the linked pages (abstracts, repository records, trade-press snippets) and are marked **[search summary]**. They should be checked against the primary document before being hard-coded as parameters.
- **Equation labels.** **[as published]** means I copied the equation from the source text and give its equation number. **[paraphrased from description]** means I did not see the original formula and have written the relation the source describes in words; notation is mine, and no coefficient is given unless the source states it. Equations in the Inferences sections are my own modelling suggestions, not from any source.

---

## 1. Structural economics of durable-goods secondary markets for cars

### Takeaway
The literature treats a used-car price as an equilibrium object set jointly by the age/quality distribution of the vehicle stock, heterogeneous households' willingness to pay for quality, transaction costs that slow trading, an endogenous scrappage margin, and the new-car market, which is both the substitute and the source of future used supply. The parameters with the cleanest published values are: used-price depreciation of 9.7% per year of model age and about 0.4% per 1,000 miles (Copeland, Dunn and Hall hedonic), new-vehicle price decline of 9.0% a year within the model year, a scrap elasticity with respect to used price of -0.7, and a gasoline effect of $1,945 between the top and bottom fuel-economy quartiles per $1/gallon.

### Cited Findings

**Depreciation and vintage pricing: Copeland, Dunn and Hall (2011), read in full**
- Citation: Adam Copeland, Wendy Dunn and George Hall, "Inventories and the automobile market," *RAND Journal of Economics* 42(1), 121–149 (author version dated 24 August 2010; earlier FEDS 2005-25 / NBER WP 11257). — [NY Fed author PDF](https://www.newyorkfed.org/medialibrary/media/research/economists/copeland/auto_inv_final.pdf)
- Stylised facts **[as published]**: (i) average retail prices net of rebates and incentives decline at a 9 percent annual rate over the model year; (ii) for about half the calendar year two vintages of the same model are sold at once and the older sells at a 9 percent discount (average vintage premium 8.5%; typically 5–9% by year); (iii) sales and inventories are hump-shaped. The build-to-stock inventory policy accounts for four-tenths of the 9.0% price decline. — [NY Fed author PDF](https://www.newyorkfed.org/medialibrary/media/research/economists/copeland/auto_inv_final.pdf)
- **Used-vehicle hedonic price regression [as published; described in text, no equation number].** On J.D. Power used-vehicle transactions 2001–2003, vehicles aged four years or under, N = 34,685, R² = 0.987:

  ```
  log P_used(i,t) = -0.097 * age_i  +  b_odo * odometer_i  +  model FE  +  month and year dummies  +  characteristics (e.g. engine size)  +  e
  age = calendar year - model year + 1
  ```
  The age coefficient is -0.097: one more year of model age lowers value by 9.7%, controlling for odometer. The odometer coefficient "implies a price decline of about 0.4 percent for each additional 1,000 miles driven". The paper states used prices "are mainly a function of their model year, not their date of production". — [NY Fed author PDF](https://www.newyorkfed.org/medialibrary/media/research/economists/copeland/auto_inv_final.pdf)
- **New-vehicle demand and inventory block [as published, eqs. (1)–(6)].** For vintage j ∈ {this, last} of a model in week t, with s sales, p price, I dealer inventory, q production:

  ```
  (1)  log s_t^j = mu_t^j - eta_t^j log(p_t^j) + phi_t^{ji} log(p_t^i) + zeta_t^j log( I_t^j / I_mean ),   i != j
  (2)  s_t^last = 0  if  p_t^last > p_t^this
  (3)  s_t^j <= I_t^j
  (4)  I_{t+1}^this = I_t^this + q_t - s_t^this
  (5)  I_{t+1}^last = I_t^last - s_t^last
  (6)  I_1^last = I_52^this + q_52 - s_52^this
  ```
  eta is the own-price elasticity, phi the cross-vintage price elasticity, zeta the elasticity of sales to inventory ("variety"). — [NY Fed author PDF](https://www.newyorkfed.org/medialibrary/media/research/economists/copeland/auto_inv_final.pdf)
- **Firm's problem [as published, eqs. (9)–(10)]:**

  ```
  (9)   max  sum_{t=1..52} (1/(1+r))^(t-1) { p_t^last s_t^last + p_t^this s_t^this - c(D_t,S_t,h_t | q_t) }  +  (1/(1+r))^52 V(I_1^last, 0, 1)
  (10)  V(I^last, I^this, t) = max_{p^this, p^last, q} { p^last s^last + p^this s^this - min_{D,S,h} c(D,S,h|q) + (1/(1+r)) V(I^last - s^last, I^this + q - s^this, t+1) }
  ```
  subject to (1)–(3) and the production function (7) q_t = D_t × S_t × h_t × LS. — [NY Fed author PDF](https://www.newyorkfed.org/medialibrary/media/research/economists/copeland/auto_inv_final.pdf)
- Estimated elasticities **[as published]**: own-price elasticities between 1.5 and 3 (a 1% price increase for a typical compact car, about $140, lowers sales 2.6% in the first quarter on sale); cross-price elasticity between vintages of the same model near 0 to 0.02; a 1% increase in inventory "variety" raises sales about 0.5% in the first four quarters of the model's life. The paper cites Schiraldi (2010) for cross-price elasticities between vehicles of the same type of 0.08–0.28. — [NY Fed author PDF](https://www.newyorkfed.org/medialibrary/media/research/economists/copeland/auto_inv_final.pdf)
- Dealer inventory norm: US dealerships hold about 65 days' supply of new vehicles on average, with no low-frequency trend since the early 1970s; days' supply rose to around 90 when sales collapsed in 2008–09. Days' supply is defined as month-end inventory divided by the average daily sales rate **[as published]**. — [Dunn and Vine, FEDS 2016-047](https://www.federalreserve.gov/econresdata/feds/2016/files/2016047pap.pdf)

**Replacement and stopping-problem foundations**
- Rust (1987), "Optimal Replacement of GMC Bus Engines: An Empirical Model of Harold Zurcher," *Econometrica* 55(5), 999–1033. Models replacement as optimal stopping and introduces the nested fixed point (NFXP) estimator **[search summary]**. — [EconPapers](https://econpapers.repec.org/RePEc:ecm:emetrp:v:55:y:1987:i:5:p:999-1033)
  **[paraphrased from description; standard form of this model class, not checked against the paper]**: with state x (accumulated use), per-period operating cost c(x), replacement cost RC, discount β and choice-specific shocks ε,
  ```
  V(x, eps) = max{ -c(x) + eps(keep) + beta E[V(x', eps') | x, keep] ,  -RC - c(0) + eps(replace) + beta E[V(x', eps') | 0, replace] }
  ```
- Adda and Cooper (2000), "Balladurette and Juppette: A Discrete Analysis of Scrapping Subsidies," *Journal of Political Economy* 108(4), 778–806. Dynamic stochastic discrete-choice model of household car ownership estimated on aggregate data. Abstract finding: the policies "stimulate the automobile sector in the short run but, through changes in the cross-sectional distribution of car ages, create the basis for subsequent low activity"; revenue rises in the short run and falls in the long run **[search summary]**. — [EconPapers](https://econpapers.repec.org/RePEc:ucp:jpolec:v:108:y:2000:i:4:p:778-806); [NBER w6048](https://www.nber.org/papers/w6048)
  **[paraphrased from description]**: a household with a car of age a chooses keep or scrap-and-replace, and the aggregate state is the cross-sectional age distribution f_t(a):
  ```
  V(a, z) = max{ u(a, z) + beta E V(a+1, z') ,  u(1, z; price net of scrap value and subsidy) + beta E V(2, z') }
  f_{t+1}(a+1) = f_t(a) * (1 - h_t(a)),      new sales_t = sum_a h_t(a) f_t(a)
  ```
  where h_t(a) is the replacement hazard at age a. A subsidy raises h for eligible ages today and thins those age cells later, which is the "subsequent low activity".
- Schiraldi (2011), "Automobile replacement: a dynamic structural approach," *RAND Journal of Economics* 42(2), 266–291. Random-coefficient discrete choice over new and used cars with an optimal-stopping problem; transaction costs are identified from the share of consumers holding a car type versus the share buying that type each period; Italian scrappage subsidies 1997–98, registry data 1994–2004 **[search summary]**. — [EconPapers](https://econpapers.repec.org/RePEc:bla:randje:v:42:y:2011:i:2:p:266-291); [LSE Research Online](https://researchonline.lse.ac.uk/id/eprint/36893)

**Equilibrium secondary-market models**
- Stolyarov (2002), "Turnover of Used Durables in a Stationary Equilibrium: Are Older Goods Traded More?" *Journal of Political Economy* 110(6), 1390–1413. Dynamic equilibrium with transaction costs; the resale probability is non-monotonic in age, matching variation in US resale rates across model years **[search summary]**. — [EconPapers](https://econpapers.repec.org/RePEc:ucp:jpolec:v:110:y:2002:i:6:p:1390-1413)
- Gavazza, Lizzeri and Roketskiy (2014), "A Quantitative Analysis of the Used-Car Market," *American Economic Review* 104(11), 3668–3700. Abstract **[as published]**: gains from trade come from "heterogeneity in the willingness to pay for higher-quality (newer) goods, but transaction costs are an impediment to instantaneous trade"; calibration matches aggregate features of the US and French markets; "transaction costs have a large effect on volume of trade, allocations, and the primary market. Aggregate effects on consumer surplus and welfare are relatively small, but the effect on lower-valuation households can be large." — [AEA](https://www.aeaweb.org/articles?id=10.1257/aer.104.11.3668)
  **[paraphrased from description; generic form for the Stolyarov / Gavazza–Lizzeri–Roketskiy model class]**: households of type θ value a car of age a at θ·q(a), with q decreasing in a; trading costs τ; prices p(a) clear every age market in a stationary equilibrium:
  ```
  V(theta, a) = theta q(a) + beta * max{ V(theta, a+1) ,  max_{a'} [ V(theta, a') - p(a') + p(a+1) - tau ] }
  for each age a:   mass of households selling age a  =  mass buying age a
  p(A) = scrap value at the terminal age A;   new-car price p(0) set by the primary market
  ```
- Esteban and Shum (2007), "Durable-goods oligopoly with secondary markets: the case of automobiles," *RAND Journal of Economics* 38(2), 332–354. Dynamic oligopoly in a differentiated product market where durability and secondary trade shape production dynamics; a linear-quadratic version is estimated on car data **[search summary]**. — [IDEAS/RePEc](https://ideas.repec.org/a/bla/randje/v38y2007i2p332-354.html)
- Chen, Esteban and Shum (2013), "When Do Secondary Markets Harm Firms?" *American Economic Review* 103(7), 2911–34. Abstract **[as published]**: calibrated to the US automobile industry, "the net effect of opening the secondary market is to decrease new car manufacturers' profits by 35 percent"; scenarios in which the used stock is smaller (less durability, fewer firms, commitment to future production) raise the profitability of opening the secondary market. — [AEA](https://www.aeaweb.org/articles?id=10.1257/aer.103.7.2911)

**Scrappage margin**
- Jacobsen and van Benthem (2015), "Vehicle Scrappage and Gasoline Policy," *American Economic Review* 105(3), 1312–38. Abstract **[as published]**: "We then estimate the scrap elasticity itself, which we find to be -0.7. When applied in a model of fuel economy standards, 13-16 percent of the expected fuel savings leak away through the used vehicle market." The 2013 working paper gave 13–23% **[search summary]**. — [AEA](https://www.aeaweb.org/articles?id=10.1257/aer.20130935); [NBER Digest](https://www.nber.org/digest/aug13/vehicle-scrappage-and-gasoline-policy)
  **[paraphrased from description]**: the abstract describes two steps, first the effect of gasoline prices on used values and scrappage by fuel economy, then the elasticity itself. In my notation, for vehicle type j of age a in year t with scrap rate y and used price p:
  ```
  ln y_{j,a,t} = gamma * ln p_{j,a,t} + fixed effects + e,     gamma = -0.7      (price instrumented by gasoline price x fuel economy)
  ```
  The -0.7 is as published; the functional form and instrument are my reading of the abstract. The NBER Digest's gloss is that a 10% rise in used prices cuts the scrap rate 7%.

**Gasoline prices**
- Busse, Knittel and Zettelmeyer (2013), "Are Consumers Myopic? Evidence from New and Used Car Purchases," *American Economic Review* 103(1), 220–256. Abstract **[as published]**: they "estimate the effect of gasoline prices on short-run equilibrium prices of cars of different fuel economies" and obtain "implicit discount rates similar to the range of interest rates paid by car buyers who borrow", i.e. "little evidence of consumer myopia". — [AEA](https://www.aeaweb.org/articles?id=10.1257/aer.103.1.220)
- Working-paper magnitudes **[search summary]**: a $1 increase in gasoline price is associated with a $1,945 difference in the relative price of used cars in the highest versus lowest fuel-economy quartile, against $354 for new cars; adjustment is mainly in market shares for new cars and mainly in prices for used cars. — [MIT DSpace](https://dspace.mit.edu/handle/1721.1/87769); [Haas WP 201](https://haas.berkeley.edu/wp-content/uploads/archive/WP201.pdf)
  **[paraphrased from description]**: `P_used(i,t) = sum_k beta_k * (GasPrice_t x 1[MPG quartile k]) + controls + FE`, with `beta_top - beta_bottom = $1,945` per $1/gallon.

**New-to-used pass-through and substitution**
- An EPA regulatory support document (NHTSA docket 2023-0022) reviews elasticities of used price to new price; one estimate implies a $1 rise in new-vehicle prices goes with about a $0.91 rise in used prices **[search summary; underlying study not identified]**. — [EPA document](https://downloads.regulations.gov/NHTSA-2023-0022-0017/attachment_29.pdf)
- Allcott and co-authors, "Designing Electric Vehicle Subsidies for Equity and Efficiency": a new-EV subsidy raises the new-EV price and lowers the used-EV price; a used-EV subsidy raises both; diversion ratio from new EVs to used EVs about 0.27 **[search summary]**. — [CEMFI-hosted PDF](https://cemfi.es/ftp/pdf/papers/wshop/UsedEV.pdf)
- A 2026 Becker Friedman Institute working paper (WP 2026-42; title and authors not captured): with elastic new-car supply and an open new-car margin, stimulus mainly raises quantities, not used prices **[search summary]**. — [BFI WP 2026-42](https://bfi.uchicago.edu/wp-content/uploads/2026/03/BFI_WP_2026-42.pdf)
- Contrasting evidence: an RFF workshop presentation (Levin, 2024) reports cross-price elasticities between new and used vehicles near zero **[search summary]**. — [RFF slides](https://media.rff.org/documents/2c_Levin_Simon_-_Transportation_Workshop_Presentation.pdf)
- Moody's Analytics (Tony Hughes): new-vehicle sales are the main driver of used supply and, after controlling for demand shocks, declines in used prices lag increases in new sales by 18 months to two years **[search summary]**. — [Auto Remarketing](https://www.autoremarketing.com/trends/moodys-analytics-non-impact-lease-volume-supply-and-price)

### Inferences
(Equations here are my suggestions for the simulation, built from the cited parameters.)
- Vintage stock accumulation with price-sensitive scrappage:
  ```
  K_{a+1,t+1} = K_{a,t} * (1 - y_{a,t}),     K_{0,t} = new sales_t
  y_{a,t} = ybar_a * (P_{a,t} / Pbar_a)^(-0.7)
  ```
  The -0.7 is Jacobsen–van Benthem. It makes the stock a stabiliser: high used prices cut scrappage and raise future supply.
- Cross-section of prices by age and mileage, from the Copeland–Dunn–Hall hedonic: `ln P(a, m) = ln P(0) - 0.097 a - 0.004 (m / 1,000 miles)`. The sample was vehicles aged four or under in 2001–2003, so extrapolating it to older cars or to other periods is an assumption.
- New prices fall about 9% a year within the model year and the outgoing vintage sells about 9% below the incoming one. This is close to the 9.7% used age coefficient, which the authors read as the used market's model-year pricing feeding back into new prices.
- The new-to-used pass-through parameter has a wide published range (about 0.9 in the EPA-cited estimate; near-zero cross-price elasticities in one discrete-choice study and 0–0.02 between vintages in Copeland–Dunn–Hall). Treat it as an uncertain parameter.
- Gasoline price should move the relative price of segments, not mainly the aggregate index.

### Gaps
- Rust (1985), "Stationary Equilibrium in a Market for Durable Assets," *Econometrica* 53(4), 783–805: nothing was retrieved. The citation and its content are from my background knowledge and unverified in this session.
- The papers by Stolyarov, Gavazza–Lizzeri–Roketskiy, Esteban–Shum, Chen–Esteban–Shum, Schiraldi and Adda–Cooper could not be opened, so their actual equations, equation numbers and calibrated values (transaction costs, depreciation rates, discount factors) are not recorded. The paraphrased forms above are generic statements of the model class.
- Jacobsen–van Benthem's estimating equation and first-stage coefficients were not seen (NBER returned 403).
- No source was found that estimates the effect of manufacturer incentives specifically on used prices.

---

## 2. Supply of used vehicles to the wholesale market

### Takeaway
Auction volume splits roughly half dealer consignment and half commercial consignment (lease, rental, fleet, repossession, factory), and the commercial share is counter-cyclical: fleet/lease/repo was 47.3% of units in 2009 against 30.1% in 2006. Evidence that supply surges move prices is mostly trade commentary and index moves; Moody's Analytics argues off-lease volume has little net price effect because each return also generates replacement demand. No published supply elasticity of the wholesale index was found.

### Cited Findings
All items in this section are **[search summary]**.

**Channel shares (NAAA surveys via trade press)**
- 2006: dealer-consigned 50.9% of units sold, fleet/lease and repo 30.1%, factory 16.4%, other 2.6%. — [Automotive Fleet](https://www.automotive-fleet.com/news/naaa39s-member-auctions-report-869-billion-in-vehicle-sales-for-2006-v2)
- 2009: fleet/lease and repo 47.3%, dealer-consigned 39.3%, factory 10.3%; auction volume down more than 14%. — [Auto Remarketing](https://autoremarketing.com/ar/naaa-2009-auction-volumes-down-more-14-percent)
- 2016: dealer consignment 52%, "Finance & Fleet" (fleet, lease, repo) 40.3%. — [Automotive Fleet](https://www.automotive-fleet.com/articles/state-of-auction-industry-report-sends-positive-signals)
- First two months of 2026: auction sales up 2.1% year on year, commercial share 52% (NAAA). — [Automotive Fleet](https://www.automotive-fleet.com/news/auction-sales-kick-off-2026-in-high-step)
- 2025: wholesale volume was the highest since 2019; commercial sales rose more than 10%, driven by off-rental units up to two years old and higher repossession volume on older vehicles. — [Auto Remarketing](https://www.autoremarketing.com/?p=81537); [Auto Remarketing](https://www.autoremarketing.com/?p=81123)

**Off-lease**
- Lease originations, mostly 36-month, fell sharply in late 2021 and 2022; Cox lowered its 2022 lease-share forecast to 19%. Manheim attributes strong three-year-old values to the resulting gap in returns. — [WardsAuto](https://www.wardsauto.com/news/demand-remains-strong-for-nearly-new-vehicles-manheim/809846/); [Automotive Fleet](https://www.automotive-fleet.com/10185618/what-does-leasing-decline-mean-for-used-auto-supply)
- Lease maturities of 3.1 million projected for 2027, up 21% from 2026 and 51% from 2025. One outlet attributes this to Cox and another to Edmunds. — [Dealership Guy](https://news.dealershipguy.com/p/off-lease-inventory-increases-by-21); [CBT News](https://www.cbtnews.com/used-vehicles-2027/)
- Cox lease penetration: 22.8% in 2026, 23.2% forecast for 2027. — [Dealership Guy](https://news.dealershipguy.com/p/cox-forecasts-modest-growth-in-2027-16-2-million-in-sales)
- Off-lease EV returns: about 123,000 in 2025, more than 300,000 in 2026, about 600,000 in 2027 (Cox). EV share of off-lease units at Manheim projected to rise from about 5% to 15% between September 2025 and September 2026. — [WardsAuto](https://www.wardsauto.com/news/gas-prices-might-help-offset-glut-of-off-lease-evs/824912/)
- Moody's Analytics: a returned off-lease vehicle adds supply but usually also creates demand for a replacement, so the net effect is hard to identify. — [Auto Remarketing](https://www.autoremarketing.com/trends/moodys-analytics-non-impact-lease-volume-supply-and-price)
- Dissent on timing: an Auto Remarketing commentary says the lease shortfall suppresses supply well into 2027; Cox's Jeremy Robb says wholesale supply stays limited "through 2028 and 2029". — [Auto Remarketing](https://www.autoremarketing.com/?p=100377); [Dealership Guy](https://news.dealershipguy.com/p/cox-auto-s-jeremy-robb-used-car-supply-will-change-dramatically-over-next-few-years-2025-06-26)

**Rental de-fleeting**
- Hertz 2020: US fleet about 518,580 vehicles at 31 March 2020; a forced sale of about 150,000 would be a net addition of about 85,000 to the used market (Auto Rental News). Black Book projected more than 250,000 additional rental units reaching wholesale within six months. — [Auto Rental News](https://www.autorentalnews.com/359225/how-hertzs-forced-fleet-sale-could-affect-the-used-car-market); [Auto Remarketing](https://www.autoremarketing.com/ar/analysis/black-book-addresses-3-post-memorial-day-topics/)
- Cox's Zo Rahim: Hertz's holdings were too small against about 40 million annual used transactions to put large downward pressure on prices. — [Star Tribune](https://www.startribune.com/no-windfall-for-consumers-from-shrinking-car-rental-fleets/571492562)
- Hertz 2024: sold 20,000 EVs (later reported as 30,000 by year-end), with a charge of about $245 million (about $12,250 per vehicle) and a later $195 million write-down, attributed by the CEO to 2023 MSRP cuts "driven primarily by Tesla". — [Fortune](https://fortune.com/2024/01/11/hertz-sheds-evs-after-100000-tesla-order-in-2021/); [Fortune](https://fortune.com/2024/04/25/hertz-ev-electric-vehicles-tesla-elon-musk-recall-earnings-rental-cars/)

**Repossessions**
- Cox estimated about 1.73 million repossessions in 2024, up 16% from 2023 and 43% from 2022, comparable to 1.77 million in 2009; repossession rate 2.3%. — [Carscoops](https://www.carscoops.com/2025/03/car-repossessions-return-to-great-recession-levels-just-in-time-for-another-one/); [Bloomberg](https://www.bloomberg.com/news/articles/2025-03-26/car-repossessions-surge-americans-struggle-with-auto-loan-payments)
- A Recovery Database Network figure of more than 2.5 million uses a different method and is not comparable. — [University of Cincinnati](https://www.uc.edu/news/articles/2025/11/n21373036.html)

**Inventory**
- Wholesale days' supply 27.8 days at 15 September 2026, about 2.4 days above a year earlier; below year-ago levels by mid-November 2026. — [GCN](https://gcn.com/used-car-wholesale-prices-dip-below/22032/); [Cox mid-November 2026](https://www.coxautoinc.com/insights/manheim-used-vehicle-value-index-mid-november-2026-trends/)
- A Manheim Q2 2026 call forecast wholesale inventory above 12 million units in 2027, the first time since 2019. Not confirmed against the Q4 update. — [Dealership Guy](https://news.dealershipguy.com/p/wholesale-inventory-to-hit-12m-in-2027)

### Inferences
(My suggested flow equations; lags are from the cited facts, functional forms are mine.)
```
OffLease_t   = LeaseOrig_{t-36m} * (1 - buyout_t),        buyout_t increasing in (P_t - ContractResidual)
RentalSale_t = RentalPurchases_{t-12m..24m} + forced de-fleet in a demand shock
Repo_t       = Defaults_t * repossession rate            (about 1.7m units a year in 2024; rate 2.3%)
TradeIn_t    = k * (new + used retail sales_t)           (dealer consignment share about 50% of auction units)
Supply_t     = OffLease_t + RentalSale_t + Repo_t + dealer-consigned trade-ins + factory
```
- The commercial share moving from 30% (2006) to 47% (2009) shows forced-seller volume rises when dealer demand falls, so supply and demand shocks are positively correlated in a downturn and should not be drawn independently.
- The Hertz 2020 episode is a weak test of supply effects because the automatic stay delayed sales and demand recovered at the same time.

### Gaps
- No current NAAA table splitting commercial volume into lease, rental, fleet and repossession separately; every figure lumps fleet/lease/repo.
- No econometric estimate of the elasticity of the wholesale index to auction units or days' supply was found.
- Full-year 2025 and 2026 Cox repossession counts, and annual off-lease maturities in units for 2019–2026, were not found in a primary source.

---

## 3. Demand side: credit availability and interest rates

### Takeaway
Three channels have published magnitudes. Loan terms are capitalised into the price of a given car (one extra year of maturity is worth 2.8% of price; payment elasticity of price -0.23). Aggregate financing conditions move vehicle spending (a one-standard-deviation shock to the real two-year swap rate lowers real motor-vehicle consumption about 2¼ percentage points after four quarters). In general equilibrium, a tighter borrowing limit makes constrained households keep old cars longer, lowering mid-quality used prices and new-car sales (Gavazza and Lanteri). In 2020–2021, stimulus added about 1¾ million new-vehicle sales in 2020, and the 2021 payments flowed only into used purchases once new supply was constrained.

### Cited Findings

**Gavazza and Lanteri (2021)** — all **[search summary]**; no open copy was reachable
- Citation: Alessandro Gavazza and Andrea Lanteri, "Credit Shocks and Equilibrium Dynamics in Consumer Durable Goods Markets," *Review of Economic Studies* 88(6), 2935–2969, DOI 10.1093/restud/rdab004 (CEPR DP13229). — [EconPapers](https://econpapers.repec.org/RePEc:oup:restud:v:88:y:2021:i:6:p:2935-2969.); [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3261866)
- Model: general equilibrium with heterogeneous households, idiosyncratic income risk and borrowing constraints; durables are indivisible, vertically differentiated in quality, and trade on secondary markets at market-clearing prices; households choose when to trade or scrap. — [LSE Research Online](https://researchonline.lse.ac.uk/id/eprint/107605)
- Mechanism (abstract): after a tightening of the borrowing limit, debt-constrained households postpone scrapping and upgrading their low-quality cars; this depresses mid-quality car prices; that reduces wealthier households' incentive to trade up, so new-car sales fall. The model matches patterns the authors document in US car markets around the Great Recession. — [LSE Research Online](https://researchonline.lse.ac.uk/id/eprint/107605)
- Policy: applied to the 2009 "Cash for Clunkers" programme, general-equilibrium effects dampen the stimulus to new-car demand by depressing trading and prices in used markets. — [NSF PAR copy (snippet)](https://par.nsf.gov/servlets/purl/10352442); [Duke Scholars](https://scholars.duke.edu/publication/1368793)
- **[paraphrased from description; notation mine, not the paper's]**: a household with assets b, income z and a car of quality q_i (i = 0 none, …, N new) solves
  ```
  V(b, z, i) = max_{c, b', i'} u(c, q_{i'}) + beta E[ V(b', z', i'') | z ]
  s.t.  c + b' + p_{i'} = z + (1+r) b + p_i          (trade i -> i' at market prices; scrap if selling the lowest tier)
        b' >= -phi_t                                 (borrowing limit; the "credit shock" is a fall in phi_t)
        quality depreciates stochastically from tier i' to i''
  Market clearing for each used tier i:   households selling tier i = households buying tier i,  solved for p_{i,t}
  New cars supplied at price p_N;  scrappage = households exiting the lowest tier
  ```
  I could not see how the collateral value of the car enters the constraint or how new-car supply is specified.

**Loan terms capitalised into price** — **[search summary]**
- Argyle, Nadauld, Palmer and Pratt (2021), "The Capitalization of Consumer Financing into Durable Goods Prices," *Journal of Finance* 76(1), 169–210. One additional year of loan maturity is worth 2.8% of the car's purchase price, an implied elasticity of price with respect to monthly payment size of -0.23. Borrowers offered shorter maturity mostly shift to lower-quality cars and negotiate lower prices on equivalent cars, offsetting 20–30% of a monthly-payment shock. — [EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:76:y:2021:i:1:p:169-210); [NBER w24699](https://www.nber.org/papers/w24699)
  **[paraphrased from description]**: `d ln P / d (maturity in years) = 0.028`; `d ln P / d ln(monthly payment) = -0.23` for an identical car.

**Aggregate credit conditions and vehicle spending: Johnson, Pence and Vine (2014), read in full**
- Citation: Kathleen Johnson, Karen Pence and Daniel Vine, "Auto Sales and Credit Supply," FEDS 2014-82. Vehicle purchases fell more than 20% in the 2007–09 recession and auto loan originations fell by a third **[as published]**. — [FEDS 2014-82](https://www.federalreserve.gov/econresdata/feds/2014/files/201482pap.pdf)
- **VAR [as published, eq. (1)]:**
  ```
  (1)  Y_t = C + A(L) Y_{t-1} + U_t
  ```
  Y contains real PCE for motor vehicles, the real 2-year swap rate, the spread between captive-finance and bank auto-loan rates (interest subvention proxy), a Michigan-survey index of consumer assessments of auto credit conditions, the unemployment rate and real disposable personal income. Real variables in log differences, rates and index in differences, three lags, quarterly 1978:Q3–2007:Q4, recursive (Cholesky) identification. — [FEDS 2014-82](https://www.federalreserve.gov/econresdata/feds/2014/files/201482pap.pdf)
- Impulse responses of real motor-vehicle consumption after four quarters to one-standard-deviation shocks **[as published]**: real disposable income +1¾ percent; interest subvention +1½ percent; real 2-year swap rate about -2¼ percentage points; credit-conditions sentiment +2 percent; unemployment rate not different from zero. Gasoline prices, aggregate LTV, wealth and headline confidence were tried and dropped as insignificant. — [FEDS 2014-82](https://www.federalreserve.gov/econresdata/feds/2014/files/201482pap.pdf)
- Household-level logit **[as published]**: households are about 4–5 percentage points more likely to buy a car if they view it as a good time because of favourable credit conditions, and 2 percentage points more likely if they expect rates to rise. — [FEDS 2014-82](https://www.federalreserve.gov/econresdata/feds/2014/files/201482pap.pdf)

**2008–09 credit contraction** — **[search summary]**
- Benmelech, Meisenzahl and Ramcharan (2017), "The Real Effects of Liquidity During the Financial Crisis: Evidence from Automobiles," *Quarterly Journal of Economics* 132(1), 317–365. The collapse of asset-backed commercial paper funding cut captive lenders' capacity; a draft estimates this explains about 31% of the 2009 drop in car sales relative to 2008. — [EconPapers](https://econpapers.repec.org/RePEc:oup:qjecon:v:132:y:2017:i:1:p:317-365.); [NBER w22148](https://www.nber.org/papers/w22148)
- Wholesale prices fell 6.3% in 2008 (mix-, mileage- and seasonally adjusted); October 2008 was a then-record -6% month; Cox later cited a 12.6% fall over three months that took seven months to recover. — [Vehicle Remarketing](https://www.vehicleremarket.com/news/used-vehicle-prices-increase-modestly-after-record-decline); [Automotive Fleet](https://www.automotive-fleet.com/articles/why-used-vehicle-values-will-not-crash)

**2020–2023** — Fed sources read in full
- Dunbar, Kurz, Li and Tito, "In the Driver's Seat: Pandemic Fiscal Stimulus and Light Vehicles," FEDS 2024-013 **[as published]**: Economic Impact Payments and PPP "account for a boost of 1 3/4 million units—or 12 percent—to new car sales in 2020". A 2020 stimulus cheque raised the purchase probability about 40% for new and one-third for used vehicles (4.1% of recipients bought new and 7.8% bought used over 2020q2–q3). In the 2021 waves the effect came only through used purchases, "consistent with the emergence of significant production constraints in early 2021". — [FEDS 2024-013](https://www.federalreserve.gov/econres/feds/files/2024013pap.pdf)
- Hamins-Puertolas and Tito, FEDS Note, 28 September 2026 **[as published]**: US light-vehicle production fell 20 percent below 2020:Q4 levels by 2021:Q3 and did not return to pre-crisis levels until early 2023; "the cumulative production shortfall exceeded 2 million vehicles over 2021-2022, with cascading effects on vehicle prices and the used car market". Automakers shifted chips toward higher-priced models: the share of production with MSRP below the 25th percentile ran below trend from 2021H2 to mid-2023. — [Federal Reserve](https://www.federalreserve.gov/econres/notes/feds-notes/when-the-chips-went-down-motor-vehicle-production-and-the-2021-2022-semiconductor-shortages-20260928.html)
- FEDS Note, 24 June 2022 **[as published]**: "with new vehicles in short supply, prices of used cars have skyrocketed". — [Federal Reserve](https://www.federalreserve.gov/econres/notes/feds-notes/bottlenecks-shortages-and-soaring-prices-in-the-us-economy-20220624.html)
- Cleveland Fed Economic Commentary 2021-17 **[as published]**: CPI used cars and trucks "rose by almost 30 percent over the 12 months ending in May 2021 and accounted for about one-third of the overall monthly CPI increase". — [Cleveland Fed](https://www.clevelandfed.org/publications/economic-commentary/2021/ec-202117-semiconductor-shortages-vehicle-production-prices)
- FEDS Note, 26 September 2024 **[as published]**: "Used auto prices have come down considerably from the highs seen in 2022, and new car prices also began to retract beginning in late 2023." — [Federal Reserve](https://www.federalreserve.gov/econres/notes/feds-notes/rising-auto-loan-delinquencies-and-high-monthly-payments-20240926.html)
- NY Fed Liberty Street Economics (2025) **[as published]**: lower-score borrowers "may have had to opt for higher-price used cars"; "Used car prices have since declined from the peak, potentially leaving some borrowers underwater". — [Liberty Street Economics, "Breaking Down Auto Loan Performance"](https://libertystreeteconomics.newyorkfed.org/2025/02/breaking-down-auto-loan-performance/)
- Size of the episode **[search summary]**: Manheim rose more than 60% from mid-2020 to peak; CPI used vehicles rose about 55% with a lag. — [Wolf Street](https://wolfstreet.com/2024/10/18/used-vehicles-getting-ready-to-turn-into-inflation-headwind-after-historic-plunge-had-powered-the-deceleration-of-core-cpi/)

### Inferences
- Demand should depend on the monthly payment. With `d ln P / d ln(payment) = -0.23`, a rate or term change that raises the payment 10% lowers the transaction price of a given car about 2.3%; most of the remaining adjustment is trading down in quality (Argyle et al.).
- The Johnson–Pence–Vine VAR gives a ready-made macro block for vehicle demand (income, rates, subvention, credit sentiment). It is for real spending on vehicles, not prices, and unemployment was insignificant once the other variables were included; a used-price equation should not assume a large direct unemployment coefficient on that evidence.
- Gavazza–Lanteri implies a credit shock has different signs by tier: fewer old cars are scrapped and fewer mid-quality cars are demanded. At least two or three quality tiers are needed to reproduce this.
- 2008 and 2021 are opposite shocks: demand and credit fell with supply intact, then supply fell with demand and credit strong. The FEDS 2024-013 result that 2021 stimulus flowed only into used purchases is direct evidence that new-vehicle rationing diverts demand to the used market.

### Gaps
- Gavazza–Lanteri's equations, calibration and quantitative results (shock size, falls in new sales and used prices by tier, credit versus income decomposition, Cash-for-Clunkers numbers) were not retrieved. Open copies exist at `par.nsf.gov/servlets/purl/10352442` and `eprints.lse.ac.uk/107605`, both blocked.
- Argyle et al.'s estimating equation was not seen (NBER 403).
- No published semi-elasticity of the Manheim index to auto-loan rates for 2022–2024 was found.
- The Liberty Street URL is inferred from a file another process had saved; I did not confirm the exact address.
- The "about 31%" figure for Benmelech et al. is from a draft.

---

## 4. Price indices and their construction; history and latest levels

### Takeaway
The Manheim Used Vehicle Value Index (January 1997 = 100) is the standard wholesale series. It peaked at 257.7 in December 2021/January 2022, fell a record 14.9% in 2022, and has been at about 204–208 since late 2023; the mid-December 2026 reading is 208.1 (+1.3% year on year). Wholesale leads retail by about six to eight weeks and the CPI by about two to three months. In November 2026 the CPI for used cars and trucks was reported 4.9% below a year earlier while Manheim was up 0.8%, a divergence I could not reconcile.

### Cited Findings
All items in this section are **[search summary]**; the Manheim methodology PDF and Cox pages were blocked.

**Manheim index construction**
- Base January 1997 = 100 (January 1995 = 100 before the January 2023 release). — [Cox rebasing note](https://www.coxautoinc.com/wp-content/uploads/2023/01/MUVVI-Rebasing-Explanation.pdf)
- Outliers: compute average miles and price for each model year/make/body; exclude sales where both price and mileage are outside 2.6 standard deviations. Mileage: per-mile adjustment from "a simple linear regression for price and miles for each market class based on data for the current month", applied to the month's average mileage less the class's 24-month average. Mix: class averages weighted by a 24-month rolling average of sales by market class (originally fixed 1998 unit weights). Seasonal adjustment: current Census X procedure. — [Manheim summary methodology](https://site.manheim.com/wp-content/uploads/sites/2/2023/07/Used-Vehicle-Summary-Methodology.pdf)
- Published on the fifth business day of each month, with a mid-month reading; adjusted and unadjusted series back to January 1997 are downloadable. — [Manheim index page](https://site.manheim.com/en/services/consulting/used-vehicle-value-index.html)
- **Index formula [paraphrased from description; Manheim's own formula was not seen].** For market class c in month t, after outlier removal:
  ```
  Regression within class c, month t:      price_i = a_{c,t} + b_{c,t} * miles_i + e_i
  Mileage-adjusted class price:            Padj_{c,t} = mean price_{c,t} - b_{c,t} * ( mean miles_{c,t} - 24-month average miles_c )
  Mix-adjusted total:                      P_t = sum_c w_{c,t} * Padj_{c,t},    w_{c,t} = class c share of sales over the prior 24 months
  Index:                                   MUVVI_t = 100 * SA(P_t) / SA(P_{Jan 1997})
  ```
  The sign convention of the mileage term and the exact chaining of the rolling weights are my reading of the summary.

**Other indices**
- BLS CPI for used cars and trucks: BLS does not collect prices itself; the sample is built from J.D. Power Information Network dealer transactions and monthly price estimates come from J.D. Power Valuation Services, adjusted for depreciation. Since January 2018 it uses a single-month price change instead of a three-month moving average. — [BLS factsheet](https://www.bls.gov/cpi/factsheets/used-cars-and-trucks.htm); [BLS 2017 notice](https://www.bls.gov/cpi/notices/2017/methodology-changes-2017.htm)
  **[paraphrased from description]**: before 2018, `index change_t = mean(P*_{t}, P*_{t-1}, P*_{t-2}) / mean(P*_{t-1}, P*_{t-2}, P*_{t-3})` with P* the depreciation-adjusted price; from 2018, `P*_t / P*_{t-1}`.
- J.D. Power Used Vehicle Price Index: from J.D. Power Valuation Services' auction-transaction database, filtering abnormal-mileage and extreme-price sales; fixed pool of vehicles up to eight years old; history from 1995; forecasts for the current year and two years ahead from econometric modelling. — [PR Newswire](https://prnewswire.com/news-releases/jd-powers-used-vehicle-price-index-service-forecasts-prices-up-to-two-years-into-the-future-300503779.html)

**Wholesale leads retail**
- Cox: a shift in wholesale prices tends to become a shift in retail prices after about six to eight weeks. — [Cox Automotive](https://www.coxautoinc.com/insights/after-slow-first-quarter-manheim-forecasts-used-vehicle-market-to-accelerate-in-months-ahead/)
- Manheim typically leads the used-vehicle CPI by about two months (some commentary says two to three). — [NPR](https://www.npr.org/2021/07/13/1014697915/inflation-is-still-high-used-car-prices-could-help-explain-what-happens-next); [Wolf Street](https://wolfstreet.com/2023/03/07/used-vehicle-auction-prices-jump-for-third-month-after-last-years-plunge-more-trouble-brewing-for-core-cpi/)

**History of the Manheim index (January 1997 = 100 unless noted)**

| Date | Level / change | Source |
|---|---|---|
| 2008 | -6.3% for the year; October -6% in one month; -12.6% over three months | [Vehicle Remarketing](https://www.vehicleremarket.com/news/used-vehicle-prices-increase-modestly-after-record-decline); [Automotive Fleet](https://www.automotive-fleet.com/articles/why-used-vehicle-values-will-not-crash) |
| April 2020 | 137.2; record monthly fall -11.4% seasonally adjusted (-10.1% unadjusted); another source gives -12.3% February to April | [CEIC](https://www.ceicdata.com/en/united-states/manheim-used-vehicle-value-index); [Wolf Street](https://wolfstreet.com/2020/05/20/used-vehicle-market-begins-to-unfreeze-pent-up-supply-looms/) |
| December 2021 | 236.2 on the old 1995 base, +46.6% year on year | [Cox Automotive](https://www.coxautoinc.com/insights/manheim-forecast-growth-in-used-vehicle-values-expected-to-continue-through-spring-2022/) |
| Dec 2021 / Jan 2022 | Peak 257.7 on the rebased series | [WardsAuto](https://www.wardsauto.com/news/rollercoaster-ride-of-used-car-values-may-be-leveling-out/798452/) |
| December 2022 | 219.3, -14.9% year on year, largest annual decline in the series | [Cox Automotive](https://www.coxautoinc.com/insights/december-2022-muvvi/) |
| December 2023 | 204.0, about 21% below peak | [CarCostBreakdown (low-authority secondary)](https://carcostbreakdown.com/blog/used-car-prices-2026) |
| April 2025 | 208.2, +2.7% on the month, +4.9% on the year, highest since October 2023, attributed to tariff-driven buying; May 2025 -1.5% on the month | [Calculated Risk](https://www.calculatedriskblog.com/2025/05/wholesale-used-car-prices-increased-in.html); [KBB](https://www.kbb.com/car-news/wholesale-used-car-prices-climbing-in-early-tariff-price-sign) |
| December 2025 | 205.5, +0.4% year on year (implies about 204.7 for December 2024) | [Yahoo Autos / Wards](https://autos.yahoo.com/deals-and-buying-guides/articles/demand-remains-strong-nearly-vehicles-114200903.html) |
| September 2026 | 205.9, -0.6% year on year | [Cox Automotive](https://www.coxautoinc.com/insights/manheim-used-vehicle-value-index-september-2026-trends/) |
| November 2026 | 207.0, +0.8% year on year, +0.1% on the month | [Cox Automotive](https://www.coxautoinc.com/insights/manheim-used-vehicle-value-index-november-2026-trends/) |
| Mid-December 2026 | 208.1, +0.5% from November, +1.3% year on year; unadjusted -0.1% on the month, +0.3% on the year | [Cox Automotive](https://www.coxautoinc.com/insights/manheim-used-vehicle-value-index-mid-december-2026-trends/) |

**Latest CPI and forecasts**
- CPI used cars and trucks, November 2026: -4.9% year on year (October -3.3%); -1.6% on the month seasonally adjusted, per Cox citing the BLS release of 10 December 2026. CPI new vehicles +0.2% on the month, +0.8% on the year. — [FRED CUSR0000SETA02](https://fred.stlouisfed.org/graph/?g=1Qqz3); [Cox Automotive](https://www.coxautoinc.com/insights/used-vehicle-inventory-november-2026/)
- Cox Q4 2026 forecast (16 December 2026): Manheim index 205.8 for 2026 (+0.1%) and 209.2 for 2027 (+1.6%); new-vehicle sales 16.2 million in 2027 (+0.8%). — [Cox Automotive](https://www.coxautoinc.com/insights/q4-2026-cox-automotive-forecast-and-2027-outlook/); [Autobody News](https://www.autobodynews.com/news/cox-used-vehicle-values-to-rise-1-6-in-2027-as-hybrid-share-nears-20)

### Inferences
- A two-stage chain fits the published lags (my form): `Retail_t = f(Wholesale_{t-1.5..2 months})`, `CPI_t = g(Wholesale_{t-2..3 months})`. Repossession recoveries key off wholesale; origination LTVs key off retail.
- The index is mix-, mileage- and seasonally adjusted, so a simulation of actual auction proceeds must add back seasonality and the collateral's own age and mileage (for example with the Section 1 hedonic). The index is not a recovery rate.
- The November 2026 gap between Manheim and CPI may reflect methodology, sample ages, or an error in the secondary figures. Treat as unresolved.

### Gaps
- Cox's "205.8 for 2026" is below the mid-December reading of 208.1; whether 205.8 is a December value or an annual average was not established.
- The full-month December 2026 index is not yet published.
- The 2008–09 trough level and date on the rebased series were not found; December 2023 comes from a low-authority site; December 2024 is implied only.
- Manheim's exact formula, sale-type inclusion rules and market-class list were not seen. Black Book's retention index methodology and level were not found.
- No Fed or BLS study with wholesale-to-CPI pass-through coefficients was found; BLS *Monthly Labor Review* pieces on used-car inflation were not found.

---

## 5. Empirical time-series properties and published forecasting models

### Takeaway
Used prices normally depreciate through the year with a tax-refund "spring bounce" peaking around the end of March. Large deviations (2008, 2020, 2021–22, April 2025) reversed in between one month and two years depending on the shock. Commercial forecasting models exist (Moody's Analytics AutoCycle, J.D. Power, Cox/Manheim) but their equations are proprietary, and no peer-reviewed error-correction model of the Manheim index was found. The only estimated equations I could read are for vehicle demand and for cross-sectional depreciation, not for the index.

### Cited Findings

**Seasonality and normal depreciation** — **[search summary]**
- Tax refunds make spring "the most important season of the year for the used-vehicle market"; retail sales jump around week 9; the end of March typically marks the Manheim price peak, followed by "closer to normal price depreciation patterns for the rest of the year". — [Cox Automotive](https://www.coxautoinc.com/insights/after-slow-first-quarter-manheim-forecasts-used-vehicle-market-to-accelerate-in-months-ahead/); [AOL](https://www.aol.com/articles/used-car-prices-hit-highest-181748631.html)
- Black Book (2019) forecast annual depreciation of 15%. Dated. — [Automotive Fleet](https://www.automotive-fleet.com/news/spring-bounce-overrides-slow-tax-season-at-auctions)
- Cross-sectional depreciation of 9.7% per year of age and 0.4% per 1,000 miles **[as published]**. — [Copeland, Dunn and Hall](https://www.newyorkfed.org/medialibrary/media/research/economists/copeland/auto_inv_final.pdf)

**Size and speed of shocks** — **[search summary]**
- Record one-month falls: -6% (October 2008), -11.4% (April 2020). Record annual fall: -14.9% (2022). Peak annual rise: +46.6% (December 2021). — [CEIC](https://www.ceicdata.com/en/united-states/manheim-used-vehicle-value-index); [Cox Automotive](https://www.coxautoinc.com/insights/december-2022-muvvi/)
- 2008: a 12.6% three-month fall took seven months to recover. — [Automotive Fleet](https://www.automotive-fleet.com/articles/why-used-vehicle-values-will-not-crash)

**Documented relationships**
- Income, interest rates, subvention and credit sentiment move vehicle spending; unemployment and gasoline prices were insignificant in the Johnson–Pence–Vine VAR (magnitudes in Section 3) **[as published]**. — [FEDS 2014-82](https://www.federalreserve.gov/econresdata/feds/2014/files/201482pap.pdf)
- New-vehicle production: a 20% fall in output and a shortfall above 2 million units in 2021–22 coincided with the used-price spike **[as published]**. — [FEDS Note, 28 September 2026](https://www.federalreserve.gov/econres/notes/feds-notes/when-the-chips-went-down-motor-vehicle-production-and-the-2021-2022-semiconductor-shortages-20260928.html)
- New-vehicle inventory: the norm is about 65 days' supply; sales respond to inventory with an elasticity of about 0.5 **[as published]**. — [FEDS 2016-047](https://www.federalreserve.gov/econresdata/feds/2016/files/2016047pap.pdf); [Copeland, Dunn and Hall](https://www.newyorkfed.org/medialibrary/media/research/economists/copeland/auto_inv_final.pdf)
- New-vehicle sales: used-price declines lag increases in new sales by 18–24 months (Moody's Analytics) **[search summary]**. — [Auto Remarketing](https://www.autoremarketing.com/trends/moodys-analytics-non-impact-lease-volume-supply-and-price)
- Consumer confidence: Manheim's Tom Webb said used values historically parallel consumer confidence **[search summary]**. — [Automotive Fleet](https://www.automotive-fleet.com/158147/how-long-will-the-slump-in-used-vehicle-values-last)
- Tariffs: the April 2025 announcement produced +2.7% in a month, mostly reversed by -1.5% in May **[search summary]**. A Fed note of 8 April 2026 on tariff effects reportedly puts the theoretical effect on net purchases of used motor vehicles at about 1.6 percentage points **[search summary; I downloaded the note but could not locate this figure in its text]**. — [Calculated Risk](https://www.calculatedriskblog.com/2025/05/wholesale-used-car-prices-increased-in.html); [Federal Reserve](https://www.federalreserve.gov/econres/notes/feds-notes/detecting-tariff-effects-on-consumer-prices-in-real-time-part-II-accessible-20260408.htm)
- New and used sales: a France/US study found US new and used sales cointegrated under Engle–Granger but not under Johansen **[search summary]**. — [ResearchGate](https://www.researchgate.net/publication/46546973_Macroeconomics_of_the_New_and_the_Used_Car_Markets)

**Published forecasting models** — **[search summary]**
- Moody's Analytics AutoCycle: residual-value and used-price forecasts tied to Moody's macro forecasts, with nine economic stress scenarios and NGFS climate scenarios; methodology is gated. A related Moody's paper describes forecasts under varying vehicle usage and values at a given quantile of inferred vehicle quality. — [Moody's AutoCycle](https://www.economy.com/products/data/autocycle); [Auto Remarketing](https://www.autoremarketing.com/ar/financial/moodys-creates-new-model-forecasting-residual-values/)
- A 2018 Moody's release used AutoCycle to forecast a 1.07% used-price decline for 2019. — [Business Wire](https://businesswire.com/news/home/20180312005316/en/Car-Price-Decline-Forecast-Slow-1.07-2019)
- J.D. Power index service: econometric forecasts for the current year and two years ahead by segment. — [PR Newswire](https://prnewswire.com/news-releases/jd-powers-used-vehicle-price-index-service-forecasts-prices-up-to-two-years-into-the-future-300503779.html)
- Cox publishes a point forecast (2027: 209.2); an October 2026 revision lowered the year-end 2026 forecast after September depreciation accelerated (headline only). — [Cox Automotive](https://www.coxautoinc.com/insights/q4-2026-cox-automotive-forecast-and-2027-outlook/); [Automotive Fleet](https://www.automotive-fleet.com/news/wholesale-used-vehicle-prices-rose-in-2025)

### Inferences
- A reduced-form index equation consistent with the evidence (form and symbols are mine; no coefficient below is published):
  ```
  d ln P_t = s_month - lambda * ( ln P_{t-1} - ln P*_{t-1} )
             + b1 * d ln(payment affordability)_t        (rates, terms, income)
             + b2 * (new-vehicle shortfall)_t             (days' supply below about 65; production gap)
             - b3 * d ln(wholesale supply)_t              (new sales lagged 18-36 months; off-lease, rental, repo flows)
             + b4 * d (credit sentiment / confidence)_t
             + jump_t                                     (policy announcements, lockdowns)
  ln P*_t = k + c * ln(new-vehicle price)_t - d * ln(vehicle stock per household)_t
  ```
- Reversion speed varied by shock: demand shocks reversed in about 7–9 months (2008, 2020), an announcement shock in 1–2 months (April 2025), and the 2021 supply shock took from January 2022 to late 2023. One AR(1) speed will not fit all three.
- Monthly changes are fat-tailed: -6%, -11% and +2.7% months occurred within 17 years against typical moves well under 1%. Use a jump or regime component.
- Since 2023 the index has held at 204–208, about 50% above the April 2020 level of 137.2, so the level shift looks persistent.

### Gaps
- No published elasticity of the Manheim index to unemployment, loan rates, new-vehicle days' supply or auction supply was found. All such coefficients in a model would have to be estimated.
- AutoCycle's equations and driver list, and ALG/J.D. Power/Black Book residual methods, are not public or were not found.
- No academic estimate of the index's mean-reversion speed or volatility was found; the half-lives above are my reading of dated levels.

---

## 6. Electric vehicles and segment divergence

### Takeaway
Used EVs depreciated much faster than other powertrains through 2024–2025 (five-year depreciation 58.8% against 45.6% for all vehicles and 40.7% for hybrids), and new-EV list-price cuts passed directly into used values. A partial rebound is reported in 2026, while off-lease EV volume is forecast to rise about fivefold between 2025 and 2027.

### Cited Findings
All items are **[search summary]**.
- iSeeCars (2025): EVs lose 58.8% of value after five years versus 40.7% for hybrids and 45.6% for all vehicles. Another outlet citing an iSeeCars sample of more than 800,000 vehicles says some EVs lose almost 75%. — [AOL](https://www.aol.com/lifestyle/tesla-resale-values-revealed-models-160000121.html); [Auto123](https://www.auto123.com/en/news/depreciation-electric-cars-5-years/72588)
- Average used EV price fell 29.1% ($11,764) from June 2023; used Tesla prices fell 13.6% over 2024 to $32,198. — [Motor1](https://www.motor1.com/news/754140/used-ev-prices-down-15-percent/); [Carscoops](https://www.carscoops.com/2025/06/used-tesla-prices-just-cant-stop-dropping/)
- Hertz's CEO: "The MSRP declines in EVs over the course of 2023, driven primarily by Tesla, have driven the fair market value of our EVs lower". — [Fortune](https://fortune.com/2024/04/25/hertz-ev-electric-vehicles-tesla-elon-musk-recall-earnings-rental-cars/)
- 2026 rebound: average used EV prices up 9.8% from September 2025 to September 2026, after year-on-year falls in early 2026. — [Motor1](https://www.motor1.com/news/814090/used-evs-more-expensive-than-gas-cars-september-2026/)
- Off-lease EVs: 123,000 (2025), more than 300,000 (2026), about 600,000 (2027). — [WardsAuto](https://www.wardsauto.com/news/gas-prices-might-help-offset-glut-of-off-lease-evs/824912/)
- Segment divergence, November 2026: compact cars strongest; luxury, SUVs and pickups below year-ago prices. — [Cox Automotive](https://www.coxautoinc.com/insights/manheim-used-vehicle-value-index-november-2026-trends/)
- Subsidy incidence: a new-EV subsidy lowers used-EV prices; a used-EV subsidy raises both (Allcott et al.). — [CEMFI-hosted PDF](https://cemfi.es/ftp/pdf/papers/wshop/UsedEV.pdf)
- Mix effect of the chip shortage **[as published]**: automakers shifted production away from lower-priced models in 2021H2–mid-2023, which changes the composition of the 2021–2023 vintages now ageing into the used stock. — [FEDS Note, 28 September 2026](https://www.federalreserve.gov/econres/notes/feds-notes/when-the-chips-went-down-motor-vehicle-production-and-the-2021-2022-semiconductor-shortages-20260928.html)

### Inferences
- Model EVs as a separate segment anchored to the current new-EV transaction price net of incentives: `P_usedEV(a,t) = P_newEV,t * retention(a)`, so a new-price cut reprices the whole used stock at once (my form; the 2023 Tesla/Hertz episode is the evidence).
- Five-year retention implied by the iSeeCars figures is 0.412 for EVs, 0.544 for all vehicles and 0.593 for hybrids, equivalent to constant annual rates of about 16%, 11% and 10% (my arithmetic: 1 − retention^(1/5)). These are listing-based and include the 2023–24 price cuts.
- The 2026–2027 off-lease EV wave is a datable, segment-specific supply shock and the cleanest forward test of supply elasticity.

### Gaps
- No peer-reviewed EV-versus-ICE depreciation estimate was found; the two iSeeCars figures were not reconciled.
- Effects of federal EV tax-credit changes on used EV values were not researched.

---

## 7. Residual-value risk in leasing and how lessors model it

### Takeaway
The lessor sets a contract residual at origination from guidebook forecasts of the future used market and bears the gap between that residual and auction proceeds on returned vehicles; returns rise when market value falls below the residual. Rating agencies treat residual loss as a separate stress from credit loss, driven by a turn-in rate and a loss per returned unit. I found no published lessor model with equations.

### Cited Findings
All items are **[search summary]**.
- Federal Reserve Board leasing guide: three principal residual guidebooks independently set residual values from their own projections of the future used-car market; some lessors accept more residual risk and set higher residuals. — [Federal Reserve Board](https://www.federalreserve.gov/pubs/Leasing/resource/consider/ongoing_info4.htm)
- Moody's auto loan and lease ABS methodology: credit loss and residual-value loss are treated as mutually exclusive and evaluated separately; required enhancement for each is summed. — [Moody's](https://ratings.moodys.com/api/rmc-documents/391531)
- S&P: residual stresses are modified for the manufacturer's rating where speculative grade; required enhancement was raised after residual losses spiked in the financial crisis. — [S&P Global](https://www.spglobal.com/ratings/en/research/articles/190215-10-year-retrospective-changes-in-u-s-auto-abs-in-the-decade-since-the-great-recession-10859094)
- DBRS Morningstar: cash-flow inputs are lease defaults, turn-in rates, residual losses, timing of defaults and residual losses, and recoveries. — [DBRS Morningstar](https://dbrs.morningstar.com/research/333373/rating-us-auto-lease-securitizations-archived)
- Realised example: Hertz's 2024 write-down of about $12,250 per EV after new-EV price cuts. — [Fortune](https://fortune.com/2024/04/25/hertz-ev-electric-vehicles-tesla-elon-musk-recall-earnings-rental-cars/)
- **[paraphrased from description of the agency inputs; not a published formula]**:
  ```
  Total enhancement = enhancement for credit loss + enhancement for residual loss        (Moody's: evaluated separately and summed)
  Residual loss_t   = maturing units_t * (1 - default share) * turn-in rate_t * loss per returned unit_t
  ```

### Inferences
- Lessee put option (my form): `loss per returned unit = max(0, ContractResidual - WholesaleValue_t * condition adjustment + remarketing cost)`, with `turn-in rate_t` increasing in `(ContractResidual - MarketValue_t)`. Losses are convex in the price index because units returned and loss per unit rise together.
- The same option explains pro-cyclical auction supply from leases in a price decline and the disappearance of returns in 2021–2022 when vehicles were worth more than their residuals.
- Model-year pricing matters for residuals: with value falling 9.7% per year of model age, a lease that matures just after a model-year changeover returns a car one "age" older than one maturing just before.

### Gaps
- No lessor or guidebook residual-setting model (ALG, J.D. Power, Black Book) and no historical series of turn-in rates or residual gains/losses per unit were found.
- Rating-agency stress haircuts by rating level were not retrieved; Fitch's criteria were not found.
- No academic paper on lease residual setting was found; I cannot confirm that a Federal Reserve Board paper on residuals being set too high exists.
- The turn-in relationship to lessee equity is the standard industry description but is not sourced here with data.
