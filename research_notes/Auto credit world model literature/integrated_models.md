# Integrated, dynamic, causal-loop models of the US auto credit market: does one already exist?

Research date: 2026-12-22.

**Method and limits (read first).**
- Round 1 used web search summaries only (all page fetches were refused).
- Round 2 read full text with curl from the hosts that were opened: www.federalreserve.gov, www.clevelandfed.org, www.philadelphiafed.org, www.aeaweb.org, arxiv.org, and NBER abstract pages.
- **Read in full text this session:** Fritsch and Prescott (Cleveland Fed WP 26-18); Federal Reserve Board "Credit Risk Models" documentation for the 2026 Supervisory Stress Test (Auto Model section); An, Cordell and Tang (Philadelphia Fed WP 20-18); Garmaise, Jansen and Winegar "Collateral Damage" (AEA 2024 version, dated December 2023).
- **Abstract only:** Gillingham et al. (NBER page); Gavazza, Lizzeri and Roketskiy (AEA page); Adams, Einav and Levin (AEA page); NBER citation pages for Benmelech et al., Argyle et al., Hortacsu et al., Assuncao et al.
- **Still not readable:** NBER working-paper PDFs (the NBER server returned HTTP 403 for every PDF URL, though abstract pages loaded); files.consumerfinance.gov (blocked by proxy); and every host not on the allowed list, which includes the only places I know of that host Gavazza-Lanteri (Review of Economic Studies / CEPR / LSE / Atlanta Fed), Einav-Jenkins-Levin (Econometrica / Stanford), Sterman's Business Dynamics, and the System Dynamics Society archive.

**Status labels on equations.**
- **[as published]**: transcribed from the source PDF read this session, with the source's equation number.
- **[paraphrased from description]**: my formalisation of what a search summary or abstract says; not the source's formula.
- **[recollection, unverified]**: general form I recall for the paper or model class; notation and functional forms not checked.

Equations that are "as published" are placed under Cited Findings; the others under Inferences.

## 1. System dynamics literature: stock-and-flow models of the auto market, leasing, used cars, or auto/consumer credit

### Takeaway
System dynamics (SD) models of the vehicle side exist (GM's leasing / used-car model described in Sterman's Business Dynamics ch. 2; GM's North American Enterprise Model; Jost and Franke's residual-value model). They model vehicle stocks, lease returns, used prices and new sales. I found no SD model in which loan delinquency, default and repossession are stocks/flows feeding auction supply and used prices. SD credit-crisis work found is about subprime mortgages. None of these sources could be opened in either round.

### Cited Findings
- Keenan and Paich (GM Strategic Initiatives; System Dynamics Society conference paper, year not confirmed) describe GM's "North American Enterprise Model", an SD model of the whole North American automobile market, and say a detailed model of the impact of leasing on the new and used vehicle markets was built for GM's Ron Zarrella, described in detail in ch. 2 of Sterman's Business Dynamics. — [Univ. at Albany SD Society archive](https://archives.albany.edu/downloads/zg64v446v?locale=en) (search summary)
- Sterman, J. (2000), Business Dynamics: Systems Thinking and Modeling for a Complex World, ch. 2: contains a "simple model of the automobile market", a bathtub (stock-flow) diagram of the impact of leasing, and a chart of used car prices 1989-1999 (BLS). — [Scribd copy of ch. 2, list of figures](https://www.scribd.com/document/502596364/BD-02-Modeling-complex-world); [Wikipedia: Business Dynamics](https://en.wikipedia.org/wiki/Business_Dynamics) (search summary)
- Loop structure of the leasing case per a secondary popular article ("Car Leasing: Are Automakers Gambling Away Their Future?"): more aggressive lease offers raise cars leased and, after a delay, used-car supply; expanding used supply lowers used-car prices, hurting lease profitability, and "can also dampen new-car sales". — [The Systems Thinker](https://thesystemsthinker.com/car-leasing-are-automakers-gambling-away-their-future/) (search summary)
- Jost, A. with Franke, A. (2005), "Residual Value Analysis", International System Dynamics Conference, July 17-21, 2005: SD model of lease residual values; residual values tied to supply and demand for younger used cars; cites Barabba and Pudar (1997; "Barraba" in the excerpt) on SD applied to the used car market and leasing strategy with GM. — [Albany archive record](https://archives.albany.edu/description/catalog/ua435aspace_0c6a3e1e41d046ebf58241a246b5d97e) (search summary)
- A 2013 SD conference paper (P1130) models vehicle volume flows "similar to Sterman (2002)" from production to recycling. — [SD Society proceedings 2013](https://proceedings.systemdynamics.org/2013/proceed/papers/P1130.pdf) (search summary)
- SD credit-crisis models found are mortgage models: Lianjun An and colleagues (2009), "On modeling some essential dynamics of the subprime mortgage crisis" (banking, housing, economy subsystems); Oet and Pavlov (2014) on financial feedback mechanisms; Stephens, Atwater and Kannan causal-loop analysis of the subprime collapse. — [SD Society 2009](https://proceedings.systemdynamics.org/2009/proceed/abstracts/1232.html); [SD Society 2014](https://proceedings.systemdynamics.org/2014/proceed/papers/P1441.pdf); [USU Digital Commons](https://digitalcommons.usu.edu/manage_facpub/251/) (search summaries)
- A search for SD + "auto loan" / "consumer credit" / "subprime" + delinquency returned no System Dynamics Review article on auto loans or consumer credit (searched and found nothing). — result set headed by [SD Society 2009](https://proceedings.systemdynamics.org/2009/proceed/abstracts/1232.html)

### Inferences
- The SD tradition has the vehicle half of the system but not the credit half. In the GM leasing model the supply shock to the used market is lease terminations, a scheduled flow; a repossession flow would be the analogous but state-dependent inflow. I found no published version of that substitution.
- Recollection, unverified: Sterman's ch. 2 case rests on work by Pudar and colleagues at GM in the mid-1990s; I recall no loan default or repossession sector, and I recall the chapter presenting the case mainly through diagrams, not an equation listing.

#### Equations: GM leasing / used-car model **[paraphrased from description]**
Stock-flow rendering of the loop in the Systems Thinker excerpt. Functional forms f, g are unspecified in anything I saw. L = cars on lease; U = late-model used supply; P_u = used price; S_n = new sales; λ = lease share; τ_L = lease term; RV_set = contractual residual.
```
dL/dt  = λ·S_n − L/τ_L                         lease starts − terminations
dU/dt  = L/τ_L + trade-ins − D_u(P_u, P_n)     off-lease returns + trade-ins − used sales
P_u    = f(D_u / U),  f' > 0
S_n    = g(P_n, P_u, lease payment),  ∂g/∂P_u > 0
lease profit at termination ∝ P_u(t+τ_L) − RV_set
```
No parameter values seen.

#### Equations: Jost and Franke (2005) **[paraphrased from description]**
RV(t) = h(demand for young used cars / supply of young used cars). Nothing else visible.

### Gaps
- Sterman ch. 2, Keenan-Paich, Jost-Franke and the Systems Thinker article remain unopened in both rounds (hosts not on the allowed list). No SD equation is verified and no SD parameter values were seen.
- Wiley's System Dynamics Review site not searched directly.

## 2. Macroeconomic and structural models: which close the loop from credit conditions to vehicle prices to default?

### Takeaway
The closest published structural model is Gavazza and Lanteri (2021, Review of Economic Studies): credit tightening -> lower used-car prices -> lower new-car sales in general equilibrium. On available evidence it does not include default, repossession or lender losses, but I could not open it to confirm (it is not hosted on any allowed host). Default is modeled at the lender level elsewhere (Adams-Einav-Levin 2009; Einav-Jenkins-Levin 2012) with prices given. The vehicle-market equilibrium models read at abstract level (Gillingham et al.; Gavazza-Lizzeri-Roketskiy) contain no credit. No paper found joins the pieces.

### Cited Findings
- Gavazza, A. and Lanteri, A. (2021), "Credit Shocks and Equilibrium Dynamics in Consumer Durable Goods Markets", Review of Economic Studies 88(6): 2935-2969, DOI 10.1093/restud/rdab004 (CEPR DP 13229, 2018). General equilibrium, heterogeneous households, borrowing constraints, discrete choice over car quality, secondary market; after a credit tightening indebted households delay replacing older cars, lowering used-car prices and then new-car sales; also lower scrappage; credit shock calibrated to CFPB auto-loan data; evaluates Cash for Clunkers. — [EconPapers](https://econpapers.repec.org/RePEc:oup:restud:v:88:y:2021:i:6:p:2935-2969.); [LSE Research Online](https://researchonline.lse.ac.uk/id/eprint/107605); [Atlanta Fed seminar draft](https://www.atlantafed.org/~/media/Documents/research/seminars/2019/lanteri-022819.pdf) (search summaries)
- Gillingham, K., Iskhakov, F., Munk-Nielsen, A., Rust, J. and Schjerning, B. (2019), "Equilibrium Trade in Automobile Markets", NBER WP 25840. Abstract read this session: "a computationally tractable dynamic equilibrium model of the automobile market where new and used cars of multiple types ... are traded by heterogeneous consumers. Prices and quantities are determined endogenously to equate supply and demand for all car types and vintages, along with the ages at which cars are scrapped. The model allows for transactions costs, taxes, flexible specifications of car characteristics, consumer preferences, and heterogeneity." Applications are a Danish-style registration-tax/fuel-tax swap and a merger to monopoly. The abstract contains no credit, loan, default or repossession element. — [NBER WP 25840](https://www.nber.org/papers/w25840)
- Gavazza, A., Lizzeri, A. and Roketskiy, N. (2014), "A Quantitative Analysis of the Used-Car Market", American Economic Review 104(11): 3668-3700. Abstract read: gains from trade come from heterogeneity in willingness to pay for higher-quality (newer) goods; transaction costs impede trade; calibration matches aggregate features of US and French used-car markets; transaction costs have large effects on trade volume, allocations and the primary market. No credit in the abstract. — [AEA](https://www.aeaweb.org/articles?id=10.1257/aer.104.11.3668)
- Adams, W., Einav, L. and Levin, J. (2009), "Liquidity Constraints and Imperfect Information in Subprime Lending", American Economic Review 99(1): 49-84 (NBER WP 13067). Abstract read: data from a large subprime auto sales company; demand rises sharply in tax-rebate season and is highly sensitive to down-payment requirements; "Default rates rise significantly with loan size, providing a rationale for loan caps, and higher-risk borrowers demand larger loans"; adverse selection is mitigated by risk-based pricing. — [AEA](https://www.aeaweb.org/articles?id=10.1257/aer.99.1.49)
- Einav, L., Jenkins, M. and Levin, J. (2012), "Contract Pricing in Consumer Credit Markets", Econometrica: structural model of subprime auto lending at one seller-lender; consumers choose whether to buy and how much to borrow, then repay or default; default leads to repossession; higher car prices substantially raise default probability. — [Stanford-hosted PDF](https://web.stanford.edu/~leinav/pubs/ECMA2012.pdf) (search summary; not opened)
- Benmelech, E., Meisenzahl, R. and Ramcharan, R. (2017), "The Real Effects of Liquidity During the Financial Crisis: Evidence from Automobiles", Quarterly Journal of Economics 132(1): 317-365 (NBER WP 22148, 2016; citation confirmed on the NBER page): the 2008 ABCP collapse cut funding to nonbank (captive) auto lenders; car sales fell sharply in counties dependent on them. — [NBER WP 22148](https://www.nber.org/papers/w22148); [EconPapers](https://econpapers.repec.org/RePEc:oup:qjecon:v:132:y:2017:i:1:p:317-365.)
- Argyle, B., Nadauld, T., Palmer, C. and Pratt, R. (2021), "The Capitalization of Consumer Financing into Durable Goods Prices", Journal of Finance 76(1): 169-210 (NBER WP 24699, 2018; title and citation confirmed on the NBER page). Search summary: loan maturity effects reduce used-car prices in sample by 3.6%. — [NBER WP 24699](https://www.nber.org/papers/w24699)
- Adda, J. and Cooper, R. (2000), "Balladurette and Juppette: A Discrete Analysis of Scrapping Subsidies", Journal of Political Economy 108(4): 778-806 (France; no credit). — [IDEAS listing surfaced in search](https://ideas.repec.org/p/cwl/cwldpp/2197.html) (search summary)
- Attanasio, O., Goldberg, P. and Kyriazidou, E. (2008), "Credit Constraints in the Market for Consumer Durables: Evidence from Micro Data on Car Loans", International Economic Review (NBER WP 7694): CEX 1984-1995; binding credit constraints especially for low-income households. — [UCL Discovery](https://discovery-pp.ucl.ac.uk/15199/1/15199.pdf) (search summary)
- Murfin, J. and Pratt, R. (2019), "Who Finances Durable Goods and Why It Matters: Captive Finance and the Coase Conjecture", Journal of Finance 74(2): 755-793: captive finance commits manufacturers to higher resale values (heavy-equipment data). — [IDEAS](https://ideas.repec.org/a/bla/jfinan/v74y2019i2p755-793.html) (search summary)
- Banco Central do Brasil WP 656, "Asymmetric Information and Search Frictions in Auto Loans": structural used-car lending model for Brazil. — [BCB WP 656](https://www.bcb.gov.br/content/publicacoes/WorkingPaperSeries/WP656.pdf) (search summary)
- An, X., Cordell, L. and Tang, S. (2020), "Extended Loan Terms and Auto Loan Default Risk", Federal Reserve Bank of Philadelphia WP 20-18 (read in full). Default rates on six- and seven-year loans are "multiple times" those of five-year loans, mostly from borrower risk; loan-term choice is endogenous. **Equations [as published, eqs. (1)-(3)]:**
  ```
  y_i = f(α + γ·l_i + X_i β)            (1)   default indicator; l_i = longer-term-loan indicator; f linear, logit or probit
  l_i = δ + W_i φ + ε_i                  (2)   first stage; instruments = loan size and average loan term in borrower's zip code
  l_i = g(μ + σ·y_i + Z_i θ)             (3)   simultaneous term-choice equation; Z includes neighbourhood income, HELOC possession
  ```
  A single-loan reduced-form default model; no vehicle price dynamics and no feedback. — [Philadelphia Fed WP 20-18](https://www.philadelphiafed.org/-/media/FRBP/Assets/working-papers/2020/wp20-18.pdf)
- DSGE work with durable collateral is generic, not auto-specific; a search for an auto-specific DSGE with a used-car market returned only Gavazza-Lanteri. — [Bank of Finland conference paper (Monacelli 2006)](https://www.suomenpankki.fi/globalassets/en/research/seminars-and-conferences/conferences-and-workshops/documents/dsge2006/dsge2006_monacelli_paper1.pdf) (search summary)
- arXiv 2612.10055 (Ndiaye, Dec 2026), "Debt Overhang versus Liquidity: Equilibrium Transitions in Heterogeneous-Agent Economies", checked this session: a continuous-time Huggett-economy theory paper on existence/uniqueness of transition paths; not about autos or durable collateral. Not relevant. — [arXiv](https://arxiv.org/pdf/2612.10055)
- A search combining heterogeneous agents + auto-loan default/repossession + equilibrium used-car price returned no paper with all elements (searched and found nothing). — result set headed by [Gavazza-Lanteri draft](https://www.atlantafed.org/~/media/Documents/research/seminars/2019/lanteri-022819.pdf)

### Inferences
- Loop coverage: credit supply -> new sales (Benmelech et al.); credit supply -> used price -> new sales in equilibrium (Gavazza-Lanteri); loan terms -> used price (Argyle et al.); loan size/price -> default -> repossession at one lender (Adams et al.; Einav et al.); vehicle equilibrium without credit (Gillingham et al.; Gavazza-Lizzeri-Roketskiy; Adda-Cooper). Missing in every one: default/repossession volume -> auction supply -> used price -> negative equity and severity -> further default and tighter standards.
- **Still unverified after round 2:** whether Gavazza-Lanteri has default. My recollection is that households face a borrowing constraint with no default in equilibrium and that the credit shock is exogenous; the search summaries mention borrowing constraints and never default, which is consistent but not proof. The paper has no NBER working-paper version that I found (it circulated as CEPR DP 13229) and is not on any allowed host.
- Recollection, unverified: Gillingham et al. was published in the Journal of Political Economy (2022); the NBER page read this session showed no published-version note.
- "Chen, Michaux and Roussanov" (named in the brief): to my recollection their work is on housing/mortgage refinancing, not autos. Not searched.

#### Equations: Gavazza and Lanteri (2021) **[recollection, unverified; general form of the model class]**
Household state: liquid assets a (negative = debt), income y (Markov), car quality q on a ladder. Used prices p_n clear each quality's market.
```
V(a, y, q) = max over q', c, a'  u(c, q') + β·E[V(a', y', δ(q')) | y]
s.t.  c + a'/(1+r) + p_{q'} = y + a + p_q
      a' ≥ −φ_t · (limit)                     credit shock = fall in φ_t
Market clearing, each used quality n:  mass selling q_n = mass buying q_n  →  p_n
Scrappage at the bottom rung; new sales = scrappage + net change in car-owning households
```
Feedback per the abstract: φ down -> constrained households postpone upgrading -> used prices fall -> trade-in equity falls -> new sales fall. Calibration not seen.

#### Equations: Gillingham et al. **[paraphrased from abstract; value-function form is recollection, unverified]**
```
V(τ, a) = max{ keep: u(τ,a) + β·E V(τ,a+1);  trade to a': u(τ,a') − [P(a') − P(a)] − T + β·E V(τ,a'+1);  no car }
Equilibrium: P(type, age) such that supply = demand for every car type and vintage; scrap ages endogenous
```
τ = consumer type, a = car age, T = transaction cost. No credit variables. Estimates not seen (PDF returned 403).

#### Equations: Gavazza, Lizzeri and Roketskiy (2014) **[paraphrased from abstract]**
Households heterogeneous in willingness to pay for quality; cars depreciate with age; per-trade transaction cost; steady-state prices by vintage clear each vintage market. No credit. Calibration not seen.

#### Equations: Adda and Cooper (2000) **[recollection, unverified]**
```
V_i(z) = max{ u(s_i, y, ε) + β·E V_{i+1}(z');   u(s_1, y − p + subsidy_i, ε) + β·E V_2(z') }
sales_t = Σ_i H_i(z_t)·f_t(i)        H_i = replacement hazard at age i; f_t = cross-sectional age distribution
```

#### Equations: Einav, Jenkins and Levin (2012) **[paraphrased from description; latent-utility form is recollection, unverified]**
```
Purchase:      buy if U_buy(x, price p, minimum down d_min, ξ) ≥ 0
Down payment:  D* = max{ d_min, D_desired(x, p, ε_D) };   loan B = p − D
Default time S driven by latent repayment propensity; hazard rising in payment m(B, r, T)
Lender payoff: Π = D + Σ_{t ≤ min(S,T)} m/(1+ρ)^t + 1{S<T}·Recovery/(1+ρ)^S − cost of car
```
Estimates not seen.

#### Equations: reduced-form papers **[paraphrased from description]**
- Benmelech et al.: Δlog(car sales)_county = α + β·(pre-crisis dependence on nonbank/captive financing)_county + controls + ε, β < 0. Specification and coefficient not seen.
- Argyle et al.: transaction price responds to exogenous variation in loan maturity; reported effect −3.6% of price. Specification not seen.

### Gaps
- Gavazza-Lanteri equations, calibration and the default question: not verifiable from allowed hosts. Needs academic.oup.com, cepr.org, researchonline.lse.ac.uk, par.nsf.gov or www.atlantafed.org.
- Einav-Jenkins-Levin equations and estimates: needs web.stanford.edu or the Econometrica site.
- NBER working-paper PDFs (w25840, w22148, w13067, w24699, w16197, w17858, w6048, w7694) all returned HTTP 403 from the NBER server; only abstract pages could be read, so no equations from those papers are "as published".
- A Cambridge Core article (id 2E41D4C53B288FA3DDC9F3E485EA527B) that surfaced for auto-loan/collateral queries remains unidentified (host not allowed).
- SSRN and Google Scholar not searched directly.

## 3. Fire-sale / feedback evidence: do repossession volumes depress auction prices and raise loss severity and further default?

### Takeaway
There is evidence for individual links (collateral value -> recovery and contract terms; used prices -> LGD/deficiency; distressed manufacturers -> lower auction prices) but I found no study measuring the repossession-volume -> wholesale-price spillover for US autos, and none estimating the full amplification loop. The one paper with repossession-recovery data read in full (Garmaise, Jansen and Winegar) treats wholesale prices as the outcome of a durability shock, not of repossession supply.

### Cited Findings
- **The previously unidentified AEA 2024 paper (program id 9HABKntb) is Garmaise, M., Jansen, M. and Winegar, A., "Collateral Damage: Low-Income Borrowers Depend on Income-Based Lending" (December 2023 version)**, i.e. the same project as the "Collateral Damage" paper found in round 1 (which I had attributed to Garmaise alone; it has three authors). Read in full. — [AEA 2024 program paper](https://www.aeaweb.org/conference/2024/program/paper/9HABKntb)
  - Design: vehicle-model discontinuations as negative durability shocks; Black Book wholesale auction values (5,085 make-model-year observations, model years 2001-2020, values May 2001-Oct 2020) plus a loan-origination and default-recovery dataset.
  - Results (Dec 2023 version): annual depreciation is 1.2 percentage points per year higher for discontinued vehicles, rising to 3.3 pp six years after discontinuation; values fall about $1,068 after the announcement against a mean wholesale value of $13,636; default recoveries (vehicle liquidation proceeds over wholesale value at origination) fall roughly 1.5 pp; average proceeds from sale of repossessed vehicles $3,490; average cash recovery from the borrower $1,207; physical collateral supplies 74% of default recoveries; vehicle recoveries are $368 lower for borrowers who bought after discontinuation and $164 lower for those who bought before and defaulted after.
  - Version differences: the November 2025 version summarised in search reports 1.4 pp, $3,483, $1,171 and 75%. — [UCLA Anderson PDF (2025 version, search summary)](https://anderson-review.ucla.edu/wp-content/uploads/2025/11/Collateral-Damage-Garmaise.pdf)
  - **Equation [as published, eq. (1), section 3.3]:**
    ```
    Y_{i,j,d,t,v,p} = τ_t + ι_{j,v} + ξ_d + π_{p,t} + β·X_{i,j,d} + φ_{j,t}·Treated_{j,t} + ε_{i,j,d,t}      (1)
    ```
    Y = outcome (vehicle price or financing term) for transaction i of model j, vintage v, parent p, dealer d, period t; τ = transaction-year FE; ι = model x vintage FE; ξ = dealer FE; π = parent x year FE; Treated = 1 if the make of model j was discontinued before t.
  - Definitions as published: depreciation rate = (this year's wholesale value − last year's) / last year's; LTV = loan balance / wholesale value at origination; default recovery = liquidation proceeds / wholesale value at origination.
  - No repossession-volume or auction-supply variable appears; there is no feedback from defaults to prices.
- Federal Reserve Board stress-test Auto LGD model (read in full; see section 5): LGD falls 0.0021 for each 1-percentage-point year-over-year rise in a vendor used-vehicle price index. This is a published estimate of the used price -> loss severity link. — [Fed, Credit Risk Models (Oct 2025, updated Jan 2026), Table F3](https://www.federalreserve.gov/supervisionreg/files/credit-risk-models.pdf)
- CFPB (January 2025), "Repossession in Auto Finance": repossession assignments rose above pre-pandemic levels in 2022; deficiency balances fell in 2021 with rising used prices and rose in 2022 as values declined. — [CFPB report](https://files.consumerfinance.gov/f/documents/cfpb_report-repossession-in-auto-finance_2025-01.pdf) (search summary; host blocked)
- Ratnadiwakara, D. (2021), "Collateral Value and Strategic Default: Evidence from Auto Loans", Journal of Financial Services Research 59(3): 209-240: Sri Lanka; a 10% drop in collateral value corresponds to a 44% increase in the default rate (thesis/working-paper figure). — [IDEAS](https://ideas.repec.Org/a/kap/jfsres/v59y2021i3d10.1007_s10693-021-00350-3.html) (search summary)
- Hortacsu, A., Matvos, G., Syverson, C. and Venkataraman, S. (2013), "Indirect Costs of Financial Distress in Durable Goods Industries: The Case of Auto Manufacturers", Review of Financial Studies 26(5): 1248-1290 (NBER WP 16197, 2010, titled "Are Consumers Affected by Durable Goods Makers' Financial Distress? The Case of Auto Manufacturers"; citation confirmed on NBER page): manufacturer distress lowers wholesale auction prices of its cars. — [NBER WP 16197](https://www.nber.org/papers/w16197)
- Assuncao, J., Benmelech, E. and Silva, F., "Repossession and the Democratization of Credit", Review of Financial Studies (NBER WP 17858, 2012): Brazilian 2004 reform easing resale of repossessed cars changed contracts and borrower composition. — [NBER WP 17858](https://www.nber.org/papers/w17858)
- Press claims, without estimates, that an influx of repossessed vehicles could push down used/auction prices. — [CBS News](https://www.cbsnews.com/amp/news/used-car-bubble-market-repossessions-are-surging/) (search summary)
- Two searches for a paper estimating repossession spillovers onto wholesale used-car prices returned none (searched and found nothing). — result set headed by [CFPB report](https://files.consumerfinance.gov/f/documents/cfpb_report-repossession-in-auto-finance_2025-01.pdf)

### Inferences
- The auto analogue of the housing foreclosure-externality literature appears unwritten or not prominent. A plausible reason is magnitude: repossessions may be a small share of wholesale volume next to off-lease, rental and dealer flows. I have no sourced figure for that share.
- Garmaise et al. add a link a world model should carry: depreciation is partly borrower-dependent (the $368 vs $164 gap), so recovery value depends on who holds the car, not only on the market price index.
- Collateral elasticity of default implied by Ratnadiwakara **[paraphrased from description]**: about 44% / (−10%) ≈ −4.4 (Sri Lanka; not US).
- Deficiency identity **[accounting identity, mine, not from a source]**: Deficiency_i = max(0, Balance_i + repossession and sale costs_i − AuctionPrice_i).
- Missing equation: no source gives P_u = f(repossession volume) or an elasticity ∂ln P_u / ∂ln(repossession supply).

### Gaps
- No sourced estimate of the elasticity of wholesale prices to repossession (or total auction) supply; no sourced share of repossessions in auction volume.
- CFPB repossession report not opened (files.consumerfinance.gov blocked; www.consumerfinance.gov is allowed but I did not find the report hosted there).
- Ratnadiwakara and Hortacsu et al. specifications not seen.

## 4. Agent-based or simulation models of auto lending / consumer credit cycles

### Takeaway
I found no agent-based model of the US auto loan market from academia, the Fed, OFR or BIS.

### Cited Findings
- A Journal of the Transportation Research Forum paper simulates new and used vehicle purchase and resale decisions and fleet evolution; no auto loans or defaults (title/authors not shown in the result). — [AgEcon Search](https://ageconsearch.umn.edu/record/207319/files/2916-5641-1-PB.pdf) (search summary)
- Agent-based / heterogeneous-agent items that surfaced concern other markets (mortgage servicing; general macro ABM). — [arXiv 2402.17932](https://arxiv.org/pdf/2402.17932); [arXiv 2405.02161](https://arxiv.org/pdf/2405.02161) (search summaries)
- A search for "agent-based model auto loan market used car prices default simulation working paper" returned no agent-based auto-credit model (searched and found nothing). — result set headed by [NBER WP 13067](https://www.nber.org/papers/w13067)

### Inferences
- Autos appear to be treated as a satellite loss-forecasting problem rather than a systemic-feedback problem. Equations: none to report.

### Gaps
- No searches restricted to OFR, BIS or individual Fed sites; the null is from general searches.

## 5. Commercial and central-bank models that jointly forecast auto credit performance and used-vehicle prices

### Takeaway
Confirmed from the Fed's own documentation: the supervisory Auto Model is a one-directional satellite. Unemployment and house prices drive PD; unemployment, house prices and a vendor used-vehicle price index drive LGD; and the used-vehicle price path is an assumed exogenous scenario input (a 10% decline spread over 13 quarters), not an output of projected defaults. The Cleveland Fed's transition model likewise has no used-price term (the authors tried one and dropped it). Nothing found documents a two-way loop.

### Cited Findings
- **Federal Reserve Board, "Credit Risk Models" (October 2025, updated January 2026), documentation for the 2026 Supervisory Stress Test, section F "Auto Model"** (read in full). Expected-loss framework at loan/segment level with PD, LGD and EAD components; estimated on Credit Bureau Data (PD, EAD) and FR Y-14Q Schedule A.2 (LGD). Default = vehicle in repossession or loan 120+ days past due (or bankruptcy); current = up to 29 days past due; delinquent = 30-119 days. — [Fed, Credit Risk Models](https://www.federalreserve.gov/supervisionreg/files/credit-risk-models.pdf)
  - **Equations [as published]:**
    ```
    Equation F1 (Auto PD):      PD_{i,t} = f(X_{i,t}, Z_t)
    Equation F4 (PD hazard):    P_{i,t} = Pr(T_i = t | T_i ≥ t, X_{i,t}, Z_t)       specified as a logistic function; separate
                                                                                   equations for current and delinquent loans; semi-annual
    Equation F2 (Auto LGD):     LGD_{k,t} = f(X_k, Z_t)                             linear (weighted least squares), segment k, quarterly
    Equation F3 (Auto EAD):     EAD_{s,k,t} = UPB_{s,k,0} · PR_{s,k,t}              PR = paydown ratio by delinquency status s and loan age k
    ```
    X = loan/borrower characteristics; Z = macro variables; T_i = default time; UPB = unpaid principal balance at start of projection.
  - **Table F1, PD coefficients [as published; logit; estimate (std. error); current segment | delinquent segment]:**
    - Intercept: −3.3221 (0.0080) | −0.6257 (0.0175)
    - Origination risk score (base ≤560): 561-620 −0.5153 | −0.2147; 621-660 −1.0713 | −0.4338; 661-720 −1.7555 | −0.6736; 720+ −3.1801 | −1.0270
    - Loan age (base <1 yr): 1-2 yrs −0.0478 | −0.4665; 2-3 yrs −0.1534 | −0.6655; >3 yrs −0.4053 | −0.9642
    - Ever 30+ DPD in past 12 months: 0.9497 | n/a. Delinquency bucket (base 30-59): 60-89 DPD 0.7028; 90-119 DPD 1.1712
    - Joint application −0.1583 | −0.1517; first-half-of-year seasonality −0.0919 | −0.1058
    - **State unemployment rate, level: 0.0317 (0.0006) | 0.0171 (0.0012)**
    - **YoY change in state unemployment rate: 0.0399 (0.0011) | 0.0260 (0.0020)**; interaction with score 661-720: 0.0530 (0.0023); with score >720: 0.0614 (0.0032) (current segment only)
    - **YoY % change in state house price index: −0.0048 (0.0002)** (current segment only)
    - No used-vehicle price variable and no interest-rate variable in the PD model.
  - **Table F3, LGD coefficients [as published; linear; estimate (std. error)]:**
    - Intercept 0.4906 (0.0014); new vehicle −0.0527 (base used)
    - Loan age (base >4 yrs): <1 yr 0.1038; 1-2 yrs 0.0466; 2-3 yrs 0.0320; 3-4 yrs 0.0103
    - Origination LTV (base >120): ≤90 −0.1063; 91-120 −0.0605; missing 0.2301
    - Origination score (base 720+): ≤620 0.0791; 621-660 0.0313; 661-720 0.0215; missing 0.1000
    - Calendar quarter (base Q4): Q1 −0.0440; Q2 −0.0893; Q3 −0.0247
    - **YoY change, US unemployment rate: 0.0168 (0.0003); YoY % change, regional HPI: −0.0016 (0.0001); YoY % change, US used vehicle price index (vendor): −0.0021 (0.0001)**
  - Scenario treatment of used prices, as published: "the Board assumes that used auto prices (as measured by the auto price index) will decline by 10 percent ... distributed over all thirteen quarters of the scenario using a modified exponential decay function with a parameter of 0.7, to front-load the decline"; the decline "is similar to that experienced during the 2008 financial crisis". The used-price path is therefore an assumption layered on the scenario, not generated by the model.
  - Alternatives the Board says it considered to the expected-loss framework: a scalar loss-rate approach and a net charge-off approach. No structural or feedback alternative is discussed.
- **Fritsch, N. and Prescott, E. (2026), "Macroeconomic Parameter Instability in Auto Loan Loss Models", Federal Reserve Bank of Cleveland WP 26-18 (dated July 8, 2026), DOI 10.26509/frbc-wp-202618** (read in full). NY Fed Consumer Credit Panel/Equifax data, semiannual, 296,388 loans and 1,668,736 observations, 2000-2025. Four states: current (c, <30 days), delinquent (dq, 30-89 days), default (df, 90+ days, repossessed, bankrupt or charged off; absorbing), non-default exit (e; absorbing). — [Cleveland Fed WP 26-18](https://www.clevelandfed.org/-/media/project/clevelandfedtenant/clevelandfedsite/publications/working-papers/2026/wp2618.pdf)
  - **Equations [as published, eqs. (1)-(5)]:**
    ```
    Markov property:  prob(y_{t+1}=k | y_t=j, history; x_it, z_t) = prob(y_{t+1}=k | y_t=j; x_it, z_t) = p_jk(x_it, z_t)

                      | p_c,c   p_c,dq   p_c,df   p_c,e  |
    P(x_it, z_t)  =   | p_dq,c  p_dq,dq  p_dq,df  p_dq,e |                                   (1)
                      |   0       0        1        0    |
                      |   0       0        0        1    |

    ln( p_i,jk(x_it,z_t) / p_i,jj(x_it,z_t) ) = x_it β_jk + z_t γ_jk          for k ≠ j        (2)

    p_i,jk = exp(x_it β_jk)·exp(z_t γ_jk) / (1 + Σ_{k≠j} exp(x_it β_jk)·exp(z_t γ_jk))         (3)
    p_i,jj = 1 / (1 + Σ_{k≠j} exp(x_it β_jk)·exp(z_t γ_jk))                                    (4)

    π_{0+h} = π_0 · P(x_i0, z_0) · P(x̃_i1, z̃_1) ··· P(x̃_ih, z̃_h)                             (5)
    ```
    (In the PDF the denominator of eq. (3) prints x_{i,t−1}; that looks like a typo for x_it and is rendered as x_it above.) x = borrower age, origination Equifax Risk Score group, mortgage indicator, loan age (quadratic), real balance, joint flag, lender type; z = year-over-year change in state unemployment rate and in the FHFA state house price index.
  - Estimates as published: a 1-percentage-point rise in the YoY unemployment change is associated with a 9% increase in the relative risk of current -> default (2000-2019 sample); in rolling estimates the effect fell "from 16 percent in 2006 to 3 percent post-2020"; two-year cumulative default forecasts for 2020-2021 using pre-pandemic parameters overstate actual defaults by 100 basis points (25%).
  - On used prices, as published: "we tried several other potentially relevant macroeconomic variables such as Treasury rates, the prime rate, and used car price indices, but these were not statistically significant or meaningful in our estimation results, so we leave them out."
  - The paper also describes the Fed stress-test PD model as using YoY changes in unemployment and house prices plus the unemployment level and credit-score interactions, which matches Table F1 above.
- Moody's Analytics AutoCycle: wholesale/residual price forecasts driven by Moody's macro forecasts plus gasoline prices, supply-demand conditions and seasonality; baseline and stressed scenarios; used for residual risk, reserves, CECL/IFRS 9. — [Moody's AutoCycle product page](https://www.economy.com/products/data/autocycle) (search summary)
- S&P Global's auto ABS stress approach measured losses from three factors: national unemployment rate, household debt service ratio, used vehicle values (Manheim index). — [Auto Finance News](https://www.autofinancenews.net/allposts/risk-management/sp-stress-tests-show-rising-subprime-auto-losses/) (search summary)
- Cox Automotive / Manheim: the Manheim Used Vehicle Value Index is a mix-, mileage- and seasonally-adjusted wholesale price index; Cox publishes and often revises forecasts and cites supply as a key driver; no forecast-model specification found. — [Manheim index page](https://site.manheim.com/en/services/consulting/used-vehicle-value-index.html) (search summary)
- Fed descriptive work links payments, prices and delinquency without a structural model (FEDS Note, 26 Sept 2024; Liberty Street Economics, Feb 2025). — [FEDS Note](https://www.federalreserve.gov/econres/notes/feds-notes/rising-auto-loan-delinquencies-and-high-monthly-payments-20240926.html); [Liberty Street Economics](https://libertystreeteconomics.newyorkfed.org/2025/02/breaking-down-auto-loan-performance) (search summaries)

### Inferences
- The supervisory architecture, now confirmed from the source, in one line: (unemployment, HPI) -> PD; (unemployment, HPI, used-price index) -> LGD; used-price index path = assumed. Credit outcomes never enter the price equation because there is no price equation.
- Sizing the used-price channel in the Fed model: the 10% assumed decline, if it showed up as a −10% YoY change in a quarter, would add 0.0021 × 10 = 0.021 to LGD, about 2 percentage points on an intercept of 0.49 (my arithmetic from Table F3; the actual quarterly YoY path under the decay function is smaller in most quarters). By comparison a 4-point rise in unemployment adds 0.0168 × 4 = 0.067. In the Fed's specification, unemployment moves severity about three times as much as the assumed used-price shock.
- Two published results cut against a strong price -> default link in US data: the Fed PD model has no used-price term, and Fritsch-Prescott found used-car price indices not significant for transitions. Used prices matter for severity (LGD), much less clearly for incidence. A world model should therefore expect the price feedback to run mainly through loss severity, lender losses and lending standards, rather than through borrower default decisions; that second half (losses -> standards) is not in any model I found.
- The Fritsch-Prescott instability (16% -> 3%) is an argument for structure: reduced-form unemployment coefficients are regime-dependent.
- S&P and AutoCycle forms **[paraphrased from description]**: Loss_t = f(unemployment_t, debt service ratio_t, Manheim_t); P_{v,t} = f(macro scenario_t, gasoline_t, supply-demand_t, seasonality_t, vehicle attributes_v). Functional forms not public.
- Recollection, unverified: Cox Automotive also publishes the Dealertrack Credit Availability Index as a separate indicator.

### Gaps
- Vendor model documentation (Moody's, Cox, J.D. Power, Black Book, S&P Global Mobility) is proprietary; absence of feedback there cannot be confirmed (could not search).
- I did not transcribe the Fed's EAD remaining-balance equations (F5, F6) or the new-originations assumptions; they are in the same document (pp. ~550-566) if needed.
- The Fed document's name for the vendor of the used vehicle price index was not stated in the passages I read.

## 6. Conclusion on the gap

### Takeaway
After reading the supervisory and Fed-research sources in full and the academic ones at abstract or summary level, I still find no published stock-flow, system-dynamics or structural model covering the whole US auto credit market in one closed system driven by unemployment and rates. The pieces exist separately. The repossession -> auction price -> severity -> lender response arc appears to be an open gap. The conclusion is firm for the supervisory/Fed side (read in full) and qualified for the academic structural side, where Gavazza-Lanteri and Einav-Jenkins-Levin could not be opened.

### Cited Findings
- Exists, one-directional supervisory model with published equations and coefficients; used prices exogenous: Fed Auto Model. — [Fed, Credit Risk Models](https://www.federalreserve.gov/supervisionreg/files/credit-risk-models.pdf)
- Exists, loan-state Markov transition model on macro covariates; no used-price term: Fritsch and Prescott (2026). — [Cleveland Fed WP 26-18](https://www.clevelandfed.org/-/media/project/clevelandfedtenant/clevelandfedsite/publications/working-papers/2026/wp2618.pdf)
- Exists, collateral durability -> wholesale value -> recovery and contract terms; no supply feedback: Garmaise, Jansen and Winegar (2023). — [AEA 2024 program paper](https://www.aeaweb.org/conference/2024/program/paper/9HABKntb)
- Exists, vehicle-market equilibrium with endogenous used prices and scrappage, no credit: Gillingham et al. (2019); Gavazza, Lizzeri and Roketskiy (2014). — [NBER WP 25840](https://www.nber.org/papers/w25840); [AEA](https://www.aeaweb.org/articles?id=10.1257/aer.104.11.3668)
- Exists, equilibrium credit -> used price -> new sales: Gavazza and Lanteri (2021). — [EconPapers](https://econpapers.repec.org/RePEc:oup:restud:v:88:y:2021:i:6:p:2935-2969.) (search summary)
- Exists, lender-level default behaviour with prices given: Adams, Einav and Levin (2009); Einav, Jenkins and Levin (2012). — [AEA](https://www.aeaweb.org/articles?id=10.1257/aer.99.1.49); [Econometrica PDF](https://web.stanford.edu/~leinav/pubs/ECMA2012.pdf) (latter: search summary)
- Exists, vehicle-side stock-flow with used-price feedback, no credit: GM leasing model in Sterman (2000) ch. 2; Jost and Franke (2005). — [Albany archive](https://archives.albany.edu/downloads/zg64v446v?locale=en) (search summary)

### Inferences
- Searched and found nothing: (a) an SD or stock-flow model of auto credit with default/repossession; (b) an equilibrium or heterogeneous-agent model with auto-loan default feeding used prices; (c) an empirical estimate of repossession-supply spillovers on US wholesale prices; (d) an agent-based model of auto lending; (e) a vendor or central-bank model documented as having a two-way credit-price loop. For (e), the Fed's own documentation positively confirms the absence in its model.
- Equations the literature supplies, by verification status:
  - as published, read this session: loan-state transitions on macro covariates (Fritsch-Prescott eqs. 1-5); PD hazard, LGD regression with used-price coefficient, EAD (Fed F1-F4, Tables F1, F3); default on loan term (An-Cordell-Tang eqs. 1-3); durability-shock difference-in-differences (Garmaise et al. eq. 1).
  - known to exist but not seen: used-price market clearing by quality/age (Gavazza-Lanteri; Gillingham et al.; Gavazza-Lizzeri-Roketskiy); replacement hazard (Adda-Cooper); purchase/down-payment/default system (Einav et al.); fleet/lease stock-flow (Sterman/GM).
  - not supplied by any source found: repossession inflow as a term in a used-price equation; lending standards as a function of realised losses; the closed-loop gain of price -> equity/severity -> default/loss -> repossession/standards -> price.
- A DiPasquale-Wheaton-style framing for autos would, on this evidence, be a new synthesis. Word novelty claims as "we are not aware of", and check Gavazza-Lanteri's full text first.

### Gaps
- Not opened in either round: Gavazza-Lanteri; Einav-Jenkins-Levin; Sterman ch. 2 and the SD Society papers; all NBER PDFs (server 403); CFPB repossession report (files.consumerfinance.gov blocked); Cambridge Core article id 2E41D4C53B288FA3DDC9F3E485EA527B (unidentified).
- Not searched: SSRN, Google Scholar, Wiley (System Dynamics Review), OFR/BIS site searches, non-English literature, practitioner journals, dissertations.
- Proprietary lender and vendor models may contain feedback overlays that are not public.
