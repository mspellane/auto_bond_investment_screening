# US Auto Loan ABS: Modeling Practice and Public Calibration Data

**Read this first: how these notes were verified.** Network access was partial. Each finding carries one label:

- **[OPENED]** the document was downloaded and read in this session. This covers: the Fed's "Credit Risk Models" supervisory model documentation (October 2025, updated January 2026), the Fed's proposed 2026 scenarios document, the G.19 release page (dated 7 December 2026), the New York Fed Household Debt and Credit report 2026Q3, Cleveland Fed WP 26-18, FEDS 2024-056, arXiv 2211.09176v3, the Philadelphia Fed CFI report of April 2026, and the `absee_schemas.py` file in the `dgunning/edgartools` repo (machine-generated from the SEC's EDGAR ABS XML Technical Specification 1.8).
- **[SEARCH]** taken from a web-search summary of the linked page; the page itself was not opened. This covers all rating-agency, presale, trade-press, vendor and SEC material. Hosts that stayed blocked include spglobal.com, maalot.co.il, moodys.com, fitchratings.com, kbra.com, dbrs.morningstar.com, ecfr.gov, bls.gov, coxautoinc.com and, contrary to the brief, fred.stlouisfed.org (connection failed twice). sec.gov was not attempted, as instructed.
- **[MEMORY]** recalled from background knowledge and not confirmed by any source in this session. Treat as a lead to verify.

Equations are labelled **"as published"** (seen in the source), **"paraphrased from description"** (source describes it in words, or the formula was garbled in extraction), or **"standard form, not sourced"** (textbook algebra no source in this session was seen to print).

---

## 1. Rating agency methodologies: base-case CNL, timing curves, multiples, recoveries, macro inputs

### Takeaway
Agencies anchor on a base-case lifetime cumulative net loss (CNL) built from the sponsor's static-pool vintage curves and scale it by a rating-specific multiple; only S&P's numbers were recovered, all from search summaries. Recent S&P base cases run roughly 0.55-1.35% for prime, about 2.85-9% for near-prime/"select" shelves, and 12.5-22% for subprime.

### Cited Findings

**S&P** (all [SEARCH])
- S&P's global auto ABS criteria build base-case and stressed assumptions for defaults and recoveries, or directly for net losses, and state that the net loss rate is the product of the default rate and the loss severity rate. — [S&P Global Auto ABS Methodology and Assumptions, 2022 copy](https://maalot.co.il/Publications/MT20220405091436.PDF)
- Rating-level stressed losses are multiples of the base case: AAA multiples of 3.5x-5.0x for pools with low to modest expected losses, and 2.0x-3.5x for subprime pools with expected CNL above roughly 13%. The search summary attributed this to the S&P criteria but did not quote it; verify against the document. — [S&P criteria copy](https://www.maalot.co.il/Publications/MT20220405091436.PDF)
- Prime loss floor: when expected CNL is below 80 bps, S&P applies its stress multiples to a minimum CNL of 80 bps. — [S&P, April 2025](https://spglobal.com/ratings/en/research/articles/250422-reduced-affordability-contribute-to-deteriorating-prime-auto-loan-abs-performance-13475608)
- S&P's tracker defines prime as pools with initial expected CNL of 3.25% or less and average FICO of 700 or higher. — [S&P U.S. Auto Loan ABS Tracker, April 2026](https://www.spglobal.com/ratings/en/regulatory/article/us-auto-loan-abs-tracker-april-2026-performance-s101688741)
- Loss projections come from sponsor origination vintages (CarMax: quarterly vintages 2015-2024 for CAOT 2026-1). — [S&P presale, CarMax Auto Owner Trust 2026-1](https://spratings.spglobal.com/ratings/en/regulatory/article/-/view/type/HTML/id/3502792)
- "Seasoning credit": for Credit Acceptance 2026-3, sponsor data with no seasoning credit implied a weighted average net loss of about 25.96% versus S&P's 20.50% expected loss. — [S&P presale, CAALT 2026-3](https://www.spglobal.com/ratings/en/regulatory/article/-/view/sourceId/101714657)
- S&P raised expected CNLs on most 2023 and early-2024 prime transactions that were performing worse than its initial expectations, with no downgrades because of deleveraging. — [S&P, April 2025](https://spglobal.com/ratings/en/research/articles/250422-reduced-affordability-contribute-to-deteriorating-prime-auto-loan-abs-performance-13475608)

**Moody's** [SEARCH]
- Expected-loss approach: starts from the pool's expected cumulative credit loss, with an Aaa loss level and variability analysis on top. The document found was "Moody's Global Approach to Rating Auto Loan- and Lease-Backed ABS" (a March 2015 version was cited; a later proposal would add econometric analysis to the expected-loss estimate). Current version and whether the proposal was adopted are unconfirmed. — [Moody's proposal notice via Yahoo Finance](https://finance.yahoo.com/news/moodys-proposes-methodology-rating-auto-122305566.html); [outdated Moody's methodology PDF](https://ratings.moodys.com/api/rmc-documents/391531)

**Fitch** [SEARCH]
- Fitch derives a base-case CNL and applies loss multiples under its "U.S. Auto Loan ABS Rating Criteria" (March 2019 version cited); a 2019 surveillance report showed rating sensitivities at 1.5x and 2.0x base case. Multiple ranges not recovered. — [Fitch report, May 2019](https://your.fitch.group/rs/732-CKH-767/images/FR_10076261.pdf)

**Tier convention** [SEARCH]
- The Structured Finance Association snapshot defines subprime auto ABS as pools with expected CNL of at least 7.50% and prime at 3%. — [SFA Market Snapshot, May 2023](https://structuredfinance.org/wp-content/uploads/2023/05/SFA-Market-Snapshot-5.4.23.pdf)

**Base-case CNL by named deal (S&P unless noted; all [SEARCH])**

| Tier | Deal | Expected lifetime CNL | Source |
|---|---|---|---|
| Prime | Porsche Financial Auto Securitization Trust 2026-1 | 0.55% | [S&P presale](https://www.spglobal.com/ratings/en/regulatory/article/-/view/type/HTML/id/3629093) |
| Prime | Capital One Prime Auto Receivables Trust 2026-1 | 0.55% (0.60% on 2025-1) | [S&P presale](https://www.spglobal.com/ratings/en/regulatory/article/-/view/sourceId/101703513) |
| Prime | USAA Auto Owner Trust 2026-A | 0.75% | [S&P presale](https://www.spglobal.com/ratings/en/regulatory/article/-/view/sourceId/101708087) |
| Prime | World Omni Auto Receivables Trust 2026-B | 1.20% | [S&P presale](https://www.spglobal.com/ratings/en/regulatory/article/-/view/type/HTML/id/3555402) |
| Prime | CarMax Auto Owner Trust 2026-1 | 1.25% | [S&P presale](https://spratings.spglobal.com/ratings/en/regulatory/article/-/view/type/HTML/id/3502792) |
| Prime | CarMax Auto Owner Trust 2025-4 | 1.30% | [S&P presale](https://www.spglobal.com/ratings/en/regulatory/article/-/view/type/HTML/id/3455502) |
| Prime | Hyundai Auto Receivables Trust 2025-C | 1.35% | [S&P presale](https://www.spglobal.com/ratings/en/regulatory/article/-/view/type/HTML/id/3435260) |
| Near-prime | Carvana CRVNA 2026-P2 | 2.85% (third-party report of S&P figure) | [Asset Securitization Report](https://asreport.americanbanker.com/news/carvanas-latest-auto-abs-raises-1-1-billion) |
| Near-prime | World Omni Select Auto Trust 2025-A | 5.25% (5.75% on 2024-A) | [S&P presale](https://www.spglobal.com/ratings/en/regulatory/article/-/view/type/HTML/id/3438478) |
| Near/sub | CarMax Select Receivables Trust 2025-B | 9.00% | [S&P presale](https://www.spglobal.com/ratings/en/regulatory/article/-/view/sourceId/101644297) |
| Subprime | First Investors Auto Owner Trust 2025-1 | 12.50% | [S&P presale](https://www.spglobal.com/ratings/en/regulatory/article/-/view/type/HTML/id/3469401) |
| Subprime | Flagship Auto Securitization Trust 2026-1 | 15.00% | [S&P presale](https://www.spglobal.com/ratings/en/regulatory/article/-/view/sourceId/101708888) |
| Subprime | GLS Auto Receivables Issuer Trust 2026-4 | 17.50% | [S&P presale](https://www.spglobal.com/ratings/en/regulatory/article/-/view/sourceId/101711582) |
| Subprime | CPS Auto Receivables Trust 2026-C | 20.25% (19.75% on 2026-A) | [S&P presale](https://www.spglobal.com/ratings/en/regulatory/article/-/view/sourceId/101694705) |
| Subprime | Credit Acceptance Auto Loan Trust 2026-3 | 20.50% | [S&P presale](https://www.spglobal.com/ratings/en/regulatory/article/-/view/sourceId/101714657) |
| Deep subprime | Drive Auto Receivables Trust 2024-1 (Santander) | 22.00% | [S&P presale](https://www.spglobal.com/ratings/en/regulatory/article/-/view/type/HTML/id/3122459) |

- Ambiguous, do not use unchecked: a trade article reported a Moody's expected CNL of 1.30% for Toyota "TALNT 2025-1" while also saying shelf loss expectations since 2016 ranged 0.50%-0.85% at issuance; the two statements conflict as summarized. [SEARCH] — [Asset Securitization Report](https://asreport.americanbanker.com/news/toyota-in-1-billion-abs-from-prime-auto-loans)

### Equations

**(E1) Net loss decomposition** — as published in words by S&P ("the net loss rate is the product of the default rate and the loss severity rate") [SEARCH] — [S&P criteria copy](https://maalot.co.il/Publications/MT20220405091436.PDF):

    CNL = CDR_cum × Severity,   Severity = 1 − RecoveryRate
    (CDR_cum = cumulative gross defaults as a share of original pool balance)

**(E2) Stress multiple arithmetic** — paraphrased from description (multiples and floor as reported above; formula layout is mine):

    StressLoss(rating) = m(rating) × max(CNL_base, Floor)
    S&P prime:     Floor = 0.80%;  m(AAA) in [3.5, 5.0] for low/modest expected losses
    S&P subprime (CNL_base above ~13%):  m(AAA) in [2.0, 3.5]
    Examples: CNL_base 1.25%, m 5.0  -> 6.25%
              CNL_base 0.55%, m 5.0  -> 5.0 × max(0.55%, 0.80%) = 4.00%
              CNL_base 20.5%, m 2.3  -> 47.2%

  A class passes at a rating if it receives timely interest and full principal by legal final when the pool takes StressLoss(rating) spread over a loss-timing curve (paraphrased; test wording not seen).

**(E3) Loss-timing curve and vintage extrapolation** — standard form, not sourced (no agency curve recovered):

    L(t) = CNL_total × F(t),   F(0)=0, F(T)=1, F non-decreasing
    l(t) = CNL_total × [F(t) − F(t−1)]
    Seasoned pool at month s:   CNL_proj = CNL_observed(s) / F(s)
    F(t) = average over paid-off sponsor vintages v of CNL_v(t) / CNL_v(T)

### Inferences
- Base CNL spans about 40x across tiers while the AAA multiple falls as base CNL rises, so AAA stress losses span roughly 4% (prime, floored) to 45-50% (deep subprime). A simulated loss distribution should show a tail-to-mean ratio near 4-5x for prime and 2-2.5x for subprime.
- From the limited evidence recovered, macro variables enter agency analysis through judgment on the base case and through the multiple, not an explicit regression; Moody's "econometric analysis" proposal is the only explicit macro link found.

### Gaps
- No criteria document from Moody's, Fitch, KBRA or Morningstar DBRS was opened; their multiple ranges, loss-timing curves, recovery lags and stressed prepayment speeds are absent here. KBRA's auto loan ABS methodology was not found in search at all. S&P's own timing curves and recovery assumptions were not recovered.
- No 2025-2026 presale CNL found for Santander Drive (SDART), Exeter, Westlake, AmeriCredit/GM Financial, Ally or Honda. A [Westlake 2026-2 Morningstar DBRS presale](https://dbrs.morningstar.com/research/480206/westlake-automobile-receivables-trust-2026-2-presale-report) (4 May 2026) exists behind a registration wall.

---

## 2. Deal structures an auto ABS model must represent

### Takeaway
The standard structure is sequential-pay notes with subordination, overcollateralization that builds from an initial level to a target using excess spread, a cash reserve, and (for captives with subvented loans) yield supplement overcollateralization; prepayments are quoted in the ABS convention and deals are priced to a clean-up call. Shelf-specific parameters for the issuers named in the brief were not recovered.

### Cited Findings (all [SEARCH])
- Auto ABS are sequential pay: principal goes to the most senior class first; subordinate classes enhance seniors. — [Corvid Partners field guide](https://www.corvidpartners.com/field-guide/asset-backed-securities); [American Securitization Forum paper, 2009, on FDIC site](https://www.fdic.gov/regulations/laws/federal/2009/09c24ad48no1.pdf)
- OC is pool balance less notes; deals commonly close below target and build. Lendbuzz: initial OC 4.75% building to 9.7%, reserve 1.0% of initial pool. SAFCO debut: initial OC 5.00% building to 14.7%. — [ASR, Lendbuzz](https://asreport.americanbanker.com/news/lendbuzz-raises-261-9-million-in-new-and-used-auto-abs); [ASR, SAFCO](https://asreport.americanbanker.com/news/safco-makes-auto-abs-debut-raising-118-8-million)
- A reserve fixed as a share of the initial pool grows as a share of the amortizing pool and so absorbs back-ended loss variance better than a declining reserve. — [Auto Remarketing on DBRS](https://www.autoremarketing.com/subprime/dbrs-auto-abs-performance-outshines-other-investment-segments-during-recession/)
- Captives lend at below-market subvented rates, the reason for yield-supplement mechanisms. — [ASF paper on FDIC site](https://www.fdic.gov/regulations/laws/federal/2009/09c24ad48no1.pdf). Illustration from a non-US S&P-rated Mercedes deal: YSOC about 1.14% of the pool at close, clean-up call at 10%. — [S&P presale, Silver Arrow China 2020-2](https://www.spglobal.com/ratings/en/regulatory/article/-/view/sourceId/11527343)
- The auto convention is absolute prepayment speed (ABS), measured against the original number of receivables. — [Eagle accounting documentation](https://eagledocs.atlassian.net/wiki/spaces/Accounting2017/pages/111968726/Understand+the+Prepayment+Assumption+Option); [excelace.com](https://www.excelace.com/abs.shtml)
- Pricing example: Toyota Auto Receivables 2016-B "priced at a 1.3% ABS prepayment speed to a 5% clean up call". — [Toyota 2016-B FWP on EDGAR](https://www.sec.gov/Archives/edgar/data/1131131/000092963816001421/afwp.htm)
- Many issuers have cut clean-up call thresholds to 5% or less; 10% is the older standard. — [NAIC consumer ABS primer](https://content.naic.org/sites/default/files/capital-markets-primer-consumer-abs.pdf)
- A neutral "generic auto ABS transaction" assumption set (note coupon 1.297%) appears in risk-retention staff material. — [FDIC staff supplement](https://www.fdic.gov/system/files/2024-07/2013-credit_risk_retention-staff_18-supp_2.pdf)
- Santander posts prospectuses outside EDGAR; the SDART 2026-1 final prospectus is the place to read subprime OC targets, reserve and triggers (not opened). — [SDART 2026-1 prospectus](https://s22.q4cdn.com/451161776/files/doc_downloads/prospectus/SDART-2026-1/SDART-2026-1-Final-Prospectus-As-Printed.pdf)
- Public vs private: publicly registered deals were over 50% of auto loan ABS issuance in 2017-2023; Rule 144A deals are exempt from loan-level reporting. [OPENED] — [FEDS 2024-056](https://www.federalreserve.gov/econres/feds/files/2024056pap.pdf)

### Equations

**(E4) ABS prepayment convention** — as published [SEARCH]. ABS form in the Wiley text *Modeling Structured Finance Cash Flows with Microsoft Excel* (n = periods since origination); SMM form at [excelace.com](https://www.excelace.com/abs.shtml):

    ABS = 100 × SMM / (100 + SMM × (n − 1))        (percent units)
    SMM = ABS / (1 − ABS × (n − 1))                (decimal units)

  n = 1 gives SMM = ABS. At 1.3% ABS: month 12 SMM = 0.013/(1 − 0.143) = 1.517%; month 24 SMM = 0.013/(1 − 0.299) = 1.855%. SMM rises with age because ABS is a constant share of the original count.

**(E5) SMM/CPR link** — standard form, not sourced:

    CPR = 1 − (1 − SMM)^12,    SMM = 1 − (1 − CPR)^(1/12)

  One web page gives "ABS = 1 − (1 − CPR)^(1/12)"; that is SMM, not ABS. Do not use. — [HL Hunt page](https://www.hlhunt.org/uncategorized/structured-finance-asset-backed-securities-hl-hunt-financial/)

**(E6) Credit enhancement, OC target and build** — standard form, not sourced (definitions vary by indenture):

    OC_t           = PoolBal_t − NoteBal_t            (with YSOC: use AdjPoolBal_t = PoolBal_t − YSOC_t)
    TargetOC_t     = max( a × PoolBal_t , b × PoolBal_0 )
    PrincipalDue_t = max( 0, NoteBal_{t−1} − (PoolBal_t − TargetOC_t) )
    CE_k,t         = [ Subordination_k,t + OC_t + Reserve_t ] / PoolBal_t
    ExcessSpread_t ≈ WAC_pool − ServicingFee − WtdAvgNoteCoupon      (annualized, before losses)
    Reserve_req,t  = r × PoolBal_0  (non-declining)  or  max(r × PoolBal_t, floor)

**(E7) Triggers** — standard form, not sourced:

    CNL trigger: breach if CumNetLoss_t / PoolBal_0 > Threshold(t)
    DQ trigger:  breach if Bal(60+ DPD)_t / PoolBal_t > Threshold
    Typical consequence: TargetOC steps up or excess cash turbos the notes; in revolving deals, early amortization.

**(E8) Yield supplement OC** — [MEMORY], not seen in any source; verify in a Toyota or Honda prospectus:

    YSOC_t = Σ_i max( 0, Bal_i,t − PV(scheduled payments of loan i at required rate r*) ),  over loans with APR_i < r*

### Inferences
- Minimum waterfall state per period: pool balance, YSOC-adjusted balance, class balances, reserve, cumulative net loss, 60+ delinquent balance, trigger flags, revolving flag.
- Because principal is sequential and reserves are often fixed in dollars, CE as a percent of the current pool rises as the deal amortizes, which matches S&P's "no downgrades because of deleveraging" observation.
- Subprime shelves differ from prime mainly in parameter size (higher OC, reserve, coupon, excess spread, more subordinate classes); Credit Acceptance adds a revolving period [MEMORY; shelf numbers not recovered].

### Gaps
- OC targets, reserve sizes, trigger schedules, YSOC discount rates, revolving terms and typical pricing speeds for Toyota, Honda, Ford, Ally, CarMax, SDART, AMCAR, Exeter, Westlake and Credit Acceptance. Source of record: each deal's 424B5 on EDGAR (not fetched).
- Whether any current prime shelf switches to pro rata pay was not confirmed. The prospectus wording of the ABS definition was not seen in a filing.

---

## 3. Loan-level modeling in practice and in the literature

### Takeaway
Two specifications dominate: a discrete-time hazard/competing-risk logit for default (and prepayment), and a discrete-time Markov transition model with multinomial-logit transition probabilities. Both are now estimated on credit-bureau panels and on Reg AB II data. Vendor model documentation was not reachable.

### Cited Findings
- Fritsch and Prescott (2026), "Macroeconomic Parameter Instability in Auto Loan Loss Models", Cleveland Fed WP 26-18, DOI 10.26509/frbc-wp-202618 [OPENED]: discrete-time Markov transition model with multinomial logit, NY Fed CCP/Equifax 5% sample, June 2000-June 2025, 296,388 loans and 1,668,736 observations. Four states: current (under 30 days), delinquent (30-89 days), default (90+ days, repossessed, bankrupt or charged off), non-default exit. Covariates: borrower age, Equifax Risk Score band at origination (deep subprime under 560 to super prime over 760), mortgage holder flag, loan age, CPI-deflated balance, joint flag, lender type; macro: year-over-year change in state unemployment (BLS) and state FHFA all-transactions HPI. Treasury rates, prime rate and used-car price indices were tried and dropped as not significant. — [Cleveland Fed WP 26-18](https://www.clevelandfed.org/-/media/project/clevelandfedtenant/clevelandfedsite/publications/working-papers/2026/wp2618.pdf)
- Same paper, results [OPENED]: the estimated effect of a 1 percentage point rise in unemployment on default risk fell from 16% in 2006 to 3% after 2020; two-year cumulative default forecasts for 2020-2021 using pre-pandemic parameters overstate actual defaults by 100 bp (25%); errors are largest in absolute terms for subprime and in relative terms for prime; instability persists after controlling for forbearance and pandemic dummies and is driven by macro relationships, not borrower mix. — [Cleveland Fed WP 26-18](https://www.clevelandfed.org/-/media/project/clevelandfedtenant/clevelandfedsite/publications/working-papers/2026/wp2618.pdf)
- Katcher, Li, Mezza and Ramos (2024), "One Month Longer, One Month Later? Prepayments in the Auto Loan Market", FEDS 2024-056, DOI 10.17016/FEDS.2024.056 [OPENED]: uses ABS-EE (over 20 million auto loans in more than 330 public pools issued 2017-2023) alongside Experian AutoCount (nearly 200 million loans, about 55% of the market); estimates a multinomial logit of eventual prepayment / default versus maturity (base outcome) with 50-point credit score bins plus lender and vehicle make-model-year fixed effects. — [FEDS 2024-056](https://www.federalreserve.gov/econres/feds/files/2024056pap.pdf)
- Lautier, Pozdnyakov and Yan, "On the Convergence of Credit Risk in Current Consumer Automobile Loans", arXiv 2211.09176v3 (10 Jan 2024) [OPENED]: competing-risks framework with a cause-specific hazard (CSH) rate for default, plus a large-sample test of whether CSH rates differ between risk bands; loan-level data from four 2017 public deals: CarMax Auto Owner Trust 2017-2 (55,000 loans), Ally Auto Receivables Trust 2017-3 (67,797), Santander Drive Auto Receivables Trust 2017-2 (80,636), Drive Auto Receivables Trust 2017-1 (72,515). Finding: borrowers who stay current converge to super-prime risk while still underwater, forgoing $1,153-$2,327 in potential savings; bands defined with deep subprime below 580 and subprime 580-619. — [arXiv 2211.09176](https://arxiv.org/abs/2211.09176)
- The Fed's supervisory documentation cites Agarwal, Ambrose and Chomsisengphet (2005), "Asymmetric Information and the Automobile Loan Market", as an application of multinomial logit to auto loans [OPENED; citation seen in the Fed document, paper itself not read]. — [Fed Credit Risk Models](https://www.federalreserve.gov/supervisionreg/files/credit-risk-models.pdf)
- Heitfield and Sabarwal (2004), "What Drives Default and Prepayment on Subprime Auto Loans?": competing-risks model on ABS pool data; default far more sensitive to aggregate shocks than prepayment. [SEARCH; year confirmed by citation in Cleveland Fed WP 26-18] — [ResearchGate listing](https://www.researchgate.net/publication/5151751_What_Drives_Default_and_Prepayment_on_Subprime_Auto_Loans)
- OCC working paper, "A Puzzle in the Relation Between Risk and Pricing of Long-Term Auto Loans": multinomial logit for delinquency and prepayment on a loan-year panel, 2005-2015. [SEARCH] — [OCC working paper](https://www.comptrollerofthecurrency.gov/publications-and-resources/publications/economics/working-papers-banking-perf-reg/pub-econ-working-paper-puzzle-long-term-auto-loans.pdf)
- Yang, Zhang and Zhang (MSCI; Journal of Structured Finance, winter 2022): loan-level drivers substantially improve default forecasts for auto ABS. [SEARCH] — [MSCI paper page](https://www.msci.com/research-and-insights/paper/auto-abs-loan-level-data-improved-risk-analysis)
- Other auto-credit references cited by Fritsch-Prescott for covariate choice: Agarwal (2008), An et al. (2020), Guo et al. (2022), Wu et al. (2018). [OPENED as citations only] — [Cleveland Fed WP 26-18](https://www.clevelandfed.org/-/media/project/clevelandfedtenant/clevelandfedsite/publications/working-papers/2026/wp2618.pdf)

### Equations

**(E9) Discrete-time hazard for default** — as published (Fed Equation F4; see section 4 for coefficients) [OPENED] — [Fed Credit Risk Models](https://www.federalreserve.gov/supervisionreg/files/credit-risk-models.pdf):

    P_i,t = Pr( T_i = t | T_i ≥ t, X_i,t, Z_t ),   specified as a logistic function

**(E10) Competing-risk multinomial logit** — standard form, not copied from a paper (FEDS 2024-056 and Fritsch-Prescott describe using it; their printed equations were not transcribed):

    Pr(y_it = j | x_it) = exp(x_it'β_j) / (1 + Σ_{m≠base} exp(x_it'β_m))
    Cumulative default to T:  CIF_D,i(T) = Σ_{t=1..T} S_i(t−1) × Pr(y_it = D),   S_i(t) = Π_{s≤t} Pr(y_is = continue)

**(E11) Markov transition (roll-rate) model** — structure as described by Fritsch-Prescott [OPENED]; matrix algebra is standard form:

    States {Current, Delinquent (30-89), Default (90+/repo/bankrupt/charged off), Non-default exit}; last two absorbing.
    P_t[a,b] = Pr(state b at t+1 | state a at t, x_it, z_t), each origin row a multinomial logit
    n_{t+1} = n_t P_t ;  multi-period cumulative default = product of period transition matrices

  Industry roll-rate tables use finer buckets (30/60/90/120+) with balance-weighted rolls (standard form, not sourced).

### Inferences
- ABS-EE supports both specifications directly: `zeroBalanceCode` separates prepaid/matured (1) from charged-off (4), and `currentDelinquencyStatus` gives the delinquency state (section 5).
- The Fritsch-Prescott result is a direct warning for a macro-conditioned simulator: an unemployment coefficient estimated on any single window is unreliable, and ABS-EE (2017 onward) contains only the 2020 episode, when defaults fell as unemployment spiked. Scenario stress should be run with a range of unemployment sensitivities, e.g. spanning the paper's 3% to 16% per point.
- Fritsch-Prescott found used-car price indices insignificant for default transitions, consistent with the Fed placing used-vehicle prices in LGD rather than PD.

### Gaps
- Vendor models (Moody's Analytics, Intex, Bloomberg, dv01, KBRA KCP): no documentation reachable; inputs not described. All are commercial products [MEMORY].
- No peer-reviewed machine-learning study on ABS-EE auto data was found beyond the MSCI paper; GitHub hobby projects exist (section 5).
- Klee et al. (2024) and Bena et al. (2024) are cited in FEDS 2024-056 as ABS-EE users but were not located.

---

## 4. Bank stress testing: the Federal Reserve's supervisory Auto Model and scenarios

### Takeaway
The Fed now publishes its Auto Model in full, including coefficients. Loss = PD x LGD x EAD: PD is a discrete-time logistic hazard estimated on credit-bureau data 2000-2019, separately for current and delinquent loans, driven by state unemployment (level and change) and state house prices; LGD is a weighted-least-squares regression on FR Y-14Q segment data 2007-2019 driven by changes in national unemployment, regional house prices and a vendor used-vehicle price index; EAD is a remaining-balance-share lookup table.

### Cited Findings (all [OPENED] unless marked) — [Fed, Credit Risk Models, October 2025, updated January 2026](https://www.federalreserve.gov/supervisionreg/files/credit-risk-models.pdf)
- Scope: domestic consumer auto loans held for investment at amortized cost; results sit in the "other consumer" loss category. Described as the models the Board "intends to use in the 2026 Supervisory Stress Test".
- Input data: FR Y-14Q Schedule A.2 (U.S. Auto Loan), which is segment-level, not loan-level; segments are defined by origination credit score, loan age, delinquency status, product type, LTV and region (state data aggregated into six regions).
- Default definition: vehicle in repossession, or loan 120+ days past due, in bankruptcy, or charged off. Current = no more than 29 days past due; delinquent = 30-119 days.
- PD estimation data: "Credit Bureau Data", a nationally representative consumer sample; a random 10% sub-sample is used; sample 2000-2019; semi-annual frequency, so PD is a six-month default probability, with five performance periods (projection quarters 2, 4, 6, 8, 10).
- LGD estimation data: FR Y-14Q Schedule A.2 segments, 2007Q1-2019Q4, weighted least squares with weights equal to unpaid principal balance at charge-off (Field B.32). LGD in quarter t = net dollars charged off (Field B.14) / unpaid principal balance at charge-off (Field B.32). Auto leases are excluded from the LGD model.
- Macro inputs: PD uses state unemployment rate level, its year-over-year change, and year-over-year percent change in state HPI (HPI from a third-party vendor). LGD uses year-over-year change in the national unemployment rate, year-over-year percent change in regional HPI, and year-over-year percent change in a national used vehicle price index "obtained from a vendor" (vendor not named in the passages read). Calendar-quarter dummies capture used-car price seasonality.
- New originations: balance sheet held constant; new loans take the existing portfolio's risk mix with loan age reset to 0 and status current.
- A credit-score threshold of 540 is used in the Auto Model for an assumption about recently defaulted borrowers (mentioned in a cross-reference; detail not read).

**Scenario variables** [OPENED] — [Fed, proposed 2026 supervisory scenarios, October 2025](https://www.federalreserve.gov/aboutthefed/boardmeetings/2026-proposed-supervisory-stress-test-scenarios-20251024.pdf)
- 28 variables, same set as 2025, 2026Q1-2029Q1. Sixteen domestic: real and nominal GDP growth, real and nominal disposable income growth, CPI inflation, unemployment rate; house price index, commercial real estate price index, equity prices (Dow Jones Total Stock Market Index), market volatility index; 3-month, 5-year and 10-year Treasury, 10-year BBB corporate yield, 30-year mortgage rate, prime rate. Twelve international: real GDP growth, inflation and USD exchange rate for the euro area, UK, developing Asia and Japan.
- **No used-vehicle price variable is in the published scenario set**; the used-vehicle index path feeding LGD is therefore an auxiliary projection.
- Severely adverse 2026 (as reported): unemployment up about 5.5 points to a 10% peak; house prices down about 30%. [SEARCH] — [BPI summary](https://bpi.com/federal-reserve-proposes-2026-stress-test-scenarios/)
- Industry critique (advocacy): BPI questions the used-vehicle seasonality variable in LGD and argues early payoff should be a termination event in the PD model. [SEARCH] — [BPI comment letter, 20 Feb 2026](https://bpi.com/wp-content/uploads/2026/02/Stress-Test-NPR-2.20.26-Comment-Letter.pdf)

### Equations (as published by the Fed; source as above)

**(E12) Equation F1, Auto PD Model Specification** — as published:

    PD_i,t = f( X_i,t , Z_t )
    i = loan, t = time (six-month periods), X = loan and borrower characteristics, Z = macroeconomic variables.
    Functional form: binomial logistic regression, separate models for current and delinquent loans.

**(E13) Equation F4, Auto PD Hazard Model** — as published:

    P_i,t = Pr( T_i = t | T_i ≥ t, X_i,t, Z_t )

**(E14) Table F1, PD Model Specification** — as published (logit coefficients; "--" = reference category or not in model):

| Parameter | Level | Current segment | Delinquent segment |
|---|---|---|---|
| Intercept | | -3.3221 | -0.6257 |
| Performance period | 1-6 months | ref | ref |
| | 7-12 months | 0.4671 | -0.5188 |
| | 13-18 months | 0.5380 | -0.7142 |
| | 19-24 months | 0.5673 | -0.8738 |
| | 25-30 months | 0.5634 | -1.1005 |
| Loan age | under 1 yr | ref | ref |
| | 1-2 yrs | -0.0478 | -0.4665 |
| | 2-3 yrs | -0.1534 | -0.6655 |
| | over 3 yrs | -0.4053 | -0.9642 |
| Origination risk score | 560 or below | ref | ref |
| | 561-620 | -0.5153 | -0.2147 |
| | 621-660 | -1.0713 | -0.4338 |
| | 661-720 | -1.7555 | -0.6736 |
| | 720+ | -3.1801 | -1.0270 |
| Joint application | | -0.1583 | -0.1517 |
| Seasonality (period in Jan-Jun) | | -0.0919 | -0.1058 |
| Ever 30+ DPD in past 12 months | | 0.9497 | -- |
| Delinquency bucket | 30-59 DPD | -- | ref |
| | 60-89 DPD | -- | 0.7028 |
| | 90-119 DPD | -- | 1.1712 |
| State unemployment rate (level) | | 0.0317 | 0.0171 |
| YoY change in state UR | | 0.0399 | 0.0260 |
| YoY change in UR x score 661-720 | | 0.0530 | -- |
| YoY change in UR x score over 720 | | 0.0614 | -- |
| YoY % change in state HPI | | -0.0048 | -- (blank in source) |

  Reading: six-month PD = 1/(1+exp(−xβ)). Worked check (my arithmetic): a current loan, first performance period, under 1 year old, score 560 or below, not joint, Jul-Dec, never 30+ DPD, UR 4%, no change in UR or HPI: xβ = −3.3221 + 0.0317×4 = −3.195, PD ≈ 3.9% per six months. Same loan at score 720+: xβ = −6.375, PD ≈ 0.17%.

**(E15) Equation F2 and Table F3, Auto LGD Model** — as published:

    LGD_k,t = f( X_k , Z_t )      (linear regression, weighted least squares; k = segment, t = default quarter)

| Parameter | Level | Estimate |
|---|---|---|
| Intercept | | 0.4906 |
| Product type | New vehicle | -0.0527 |
| | Used vehicle | ref |
| Loan age | under 1 yr | 0.1038 |
| | 1-2 yrs | 0.0466 |
| | 2-3 yrs | 0.0320 |
| | 3-4 yrs | 0.0103 |
| | over 4 yrs | ref |
| Origination LTV | Missing | 0.2301 |
| | 90 or below | -0.1063 |
| | 91-120 | -0.0605 |
| | over 120 | ref |
| Origination risk score | Missing | 0.1000 |
| | 620 or below | 0.0791 |
| | 621-660 | 0.0313 |
| | 661-720 | 0.0215 |
| | 720+ | ref |
| Performance quarter | Q1 | -0.0440 |
| | Q2 | -0.0893 |
| | Q3 | -0.0247 |
| | Q4 | ref |
| YoY change, unemployment rate (US, points) | | 0.0168 |
| YoY % change, HPI (region) | | -0.0016 |
| YoY % change, used vehicle price index (US) | | -0.0021 |

  Reading (my arithmetic): baseline used-vehicle, over-4-year, LTV over 120, score 720+, Q4 loan has LGD 49.1%; a 10% fall in used vehicle prices adds 2.1 points; a 5-point rise in unemployment adds 8.4 points; a 30% house price fall adds 4.8 points.

**(E16) Equation F3, Auto EAD Model, and Equation F5, Remaining Balance Share** — as published:

    EAD_s,k,t = UPB_s,k,0 × PR_s,k,t
    RB^s_k,t  = Σ_{i=1..n} UPB^s_i,k,t / Σ_{i=1..n} UPB^s_i,k,0
    s = status at start (current/delinquent), k = loan age at start, t = semi-annual periods to default;
    estimated on loans that ultimately defaulted, 2000-2019.

  Table F4 (EAD matrix), as published, remaining balance share by time to default:

| Start status / age | 0-6m | 7-12m | 13-18m | 19-24m | 25-30m | 31-36m | 37-42m |
|---|---|---|---|---|---|---|---|
| Current 0-11m | 100% | 92.2% | 84.8% | 78.4% | 70.1% | 61.9% | 54.8% |
| Current 12-23m | 100% | 91.8% | 83.4% | 73.4% | 64.9% | 56.5% | 49.1% |
| Current 24-35m | 100% | 89.1% | 78.1% | 67.8% | 58.3% | 47.8% | 38.4% |
| Current 36-47m | 100% | 86.7% | 73.1% | 60.1% | 47.6% | 36.9% | 29.5% |
| Current 48m+ | 100% | 79.5% | 61.5% | 48.3% | 39.3% | 34.3% | 31.6% |
| Delinquent 0-11m | 100% | 92.2% | 86.7% | 80.6% | 71.2% | 64.4% | 56.9% |
| Delinquent 12-23m | 100% | 91.9% | 85.1% | 77.3% | 68.6% | 60.0% | 53.7% |
| Delinquent 24-35m | 100% | 90.4% | 81.7% | 71.9% | 61.7% | 50.8% | 41.6% |
| Delinquent 36-47m | 100% | 88.3% | 76.6% | 63.0% | 53.2% | 38.5% | 30.8% |
| Delinquent 48m+ | 100% | 79.4% | 62.4% | 48.2% | 36.8% | 30.5% | 29.7% |

**(E17) Equation F6, semi-annual to quarterly paydown** — paraphrased: the exponent was lost in text extraction. The source prints "Paydown_3m = 1 − (1 − Paydown_6m)" with a missing power and states the conversion assumes exponential decay with a constant percentage paid each period, which implies

    Paydown_3m = 1 − (1 − Paydown_6m)^(1/2)

  Table F5 (as published) gives existing-portfolio quarterly paydown rates of 0.1157, 0.1019, 0.0898, 0.0789, 0.0693, 0.0608, 0.0533, 0.0468, 0.0411, 0.0361, 0.0317, 0.0278, 0.0244 for projection quarters 1-13.

**(E18) Loss identity** — the document states loss rates come from "applying the PD, LGD, and EAD equations" to segments; the product form Loss_t = PD_t × LGD_t × EAD_t is as published in the Fed's 2018 Appendix B per a search summary [SEARCH] — [Fed DFAST 2018 Appendix B](https://federalreserve.gov/publications/2018-june-dodd-frank-act-stress-test-appendix-b-models-to-project-net-income-and-stressed-capital.htm)

### Inferences
- The Fed tables are a ready, citable prior for a simulator: PD score gradient, seasoning, delinquency-bucket effects and macro sensitivities for default; LTV, score, age, new/used and used-price sensitivity for severity. They can be mapped onto ABS-EE fields (score, loan age, co-obligor flag, delinquency status, new/used, computed LTV, state).
- Caveats for transfer to ABS pools: the Fed's default is 120+ days or repossession on bank portfolios, estimated only through 2019; LGD is on bank segments, which skew more prime than subprime ABS; and the model has no prepayment hazard (the BPI point), whereas ABS cash flows need one.
- The PD unemployment sensitivities are small (0.03-0.06 per point in log-odds), in line with Fritsch-Prescott's finding of weak and declining macro sensitivity.

### Gaps
- The used vehicle price index vendor is not named in the passages read; whether it is Manheim is unconfirmed. Sections F.ii.a.(3)-(4), F.ii.d (loss integration) and F.iii (assumptions, lease treatment) were not read in full.
- Whether the January 2026 version reflects the final 2026 test models or still a proposal was not confirmed. The regional weight table (Table F2) was not transcribed.

---

## 5. Public loan-level data under SEC Regulation AB II (Form ABS-EE)

### Takeaway
SEC-registered auto loan and lease ABS have filed monthly loan-level XML (Form ABS-EE, Exhibit 102) since the 23 November 2016 compliance date: 72 data points per auto loan and 66 per auto lease. The tag names below were read from a schema file generated from the SEC's ABS XML Technical Specification 1.8 and match those counts exactly. **Corrections to the brief: auto loans are Schedule AL Item 3 and auto leases Item 4 (Items 1 and 2 are RMBS and CMBS); the charge-off tag is `chargedoffPrincipalAmount` (lower-case "o"); the subvention tag is `subvented`.**

### Cited Findings

**Rule and mechanics**
- Adopting release 33-9638 (79 FR 57184, 24 Sept 2014) requires asset-level disclosure for auto loan and auto lease ABS: 72 data points for loans, 66 for leases. [SEARCH] — [Federal Register 2014-21375](https://www.federalregister.gov/documents/2014/09/24/2014-21375/asset-backed-securities-disclosure-and-registration)
- Schedule AL is 17 CFR 229.1125; Item 3 is automobile loans and Item 4 automobile leases. [SEARCH] — [eCFR 17 CFR 229.1125](https://www.ecfr.gov/current/title-17/chapter-II/part-229/subpart-229.1100/section-229.1125)
- Compliance date 23 November 2016. [SEARCH] — [SEC announcement](https://www.sec.gov/oit/announcement/regabii-asset-level-requirements-compliance.html)
- Form ABS-EE carries EX-102 (Asset Data File, XML) and EX-103 (Asset Related Document). [SEARCH] — [SEC, Information for Form ABS-EE Filings](https://www.sec.gov/divisions/corpfin/guidance/form-abs-ee-interps)
- Namespaces `http://www.sec.gov/edgar/document/absee/autoloan/assetdata` and `http://www.sec.gov/edgar/document/absee/autolease/assetdata`; specification file `https://www.sec.gov/info/edgar/specifications/absxml-1.8_d.zip`. [OPENED via generated file] — [edgartools absee_schemas.py](https://raw.githubusercontent.com/dgunning/edgartools/main/edgar/abs/absee_schemas.py)
- Coverage per the Fed: loan-level records of all auto loans in publicly issued ABS pools since 2017; over 20 million loans in more than 330 pools issued 2017-2023; loans tracked monthly until paid off or charged off; Rule 144A deals exempt. [OPENED] — [FEDS 2024-056](https://www.federalreserve.gov/econres/feds/files/2024056pap.pdf)

**Auto loan: all 72 XML tags, in schema order [OPENED]** — [edgartools absee_schemas.py](https://raw.githubusercontent.com/dgunning/edgartools/main/edgar/abs/absee_schemas.py)
- Identification and period: `assetTypeNumber`, `assetNumber`, `reportingPeriodBeginningDate`, `reportingPeriodEndingDate`
- Origination terms: `originatorName`, `originationDate` (MM/YYYY), `originalLoanAmount`, `originalLoanTerm`, `loanMaturityDate` (MM/YYYY), `originalInterestRatePercentage`, `interestCalculationTypeCode`, `originalInterestRateTypeCode`, `originalInterestOnlyTermNumber`, `originalFirstPaymentDate`, `underwritingIndicator`, `gracePeriodNumber`, `paymentTypeCode`, `subvented`
- Vehicle: `vehicleManufacturerName`, `vehicleModelName`, `vehicleNewUsedCode`, `vehicleModelYear`, `vehicleTypeCode`, `vehicleValueAmount`, `vehicleValueSourceCode`
- Obligor: `obligorCreditScoreType`, `obligorCreditScore`, `obligorIncomeVerificationLevelCode`, `obligorEmploymentVerificationCode`, `coObligorIndicator`, `paymentToIncomePercentage`, `obligorGeographicLocation`
- Pool status: `assetAddedIndicator`, `remainingTermToMaturityNumber`, `reportingPeriodModificationIndicator`, `servicingAdvanceMethodCode`
- Period balances and cash: `reportingPeriodBeginningLoanBalanceAmount`, `nextReportingPeriodPaymentAmountDue`, `reportingPeriodInterestRatePercentage`, `nextInterestRatePercentage`, `servicingFeePercentage`, `servicingFlatFeeAmount`, `otherServicerFeeRetainedByServicer`, `otherAssessedUncollectedServicerFeeAmount`, `scheduledInterestAmount`, `scheduledPrincipalAmount`, `otherPrincipalAdjustmentAmount`, `reportingPeriodActualEndBalanceAmount`, `reportingPeriodScheduledPaymentAmount`, `totalActualAmountPaid`, `actualInterestCollectedAmount`, `actualPrincipalCollectedAmount`, `actualOtherCollectedAmount`, `servicerAdvancedAmount`, `interestPaidThroughDate`
- Termination and delinquency: `zeroBalanceEffectiveDate` (MM/YYYY), `zeroBalanceCode`, `currentDelinquencyStatus` (integer)
- Servicer and repurchase: `primaryLoanServicerName`, `mostRecentServicingTransferReceivedDate`, `assetSubjectDemandIndicator`, `assetSubjectDemandStatusCode`, `repurchaseAmount`, `demandResolutionDate`, `repurchaserName`, `repurchaseReplacementReasonCode`
- Loss, modification, repossession: `chargedoffPrincipalAmount`, `recoveredAmount`, `modificationTypeCode`, `paymentExtendedNumber`, `repossessedIndicator`, `repossessedProceedsAmount`

**Auto loan code lists [OPENED]** — same source
- `zeroBalanceCode`: 1 Prepaid or Matured; 2 Third-party Sale; 3 Repurchased or Replaced; 4 Charged-off; 5 Servicing Transfer; 99 Unavailable (may repeat within a record).
- `modificationTypeCode`: 1 APR; 2 Principal; 3 Term; 4 Extension; 98 Other (may repeat).
- `vehicleNewUsedCode`: 1 New; 2 Used. `vehicleTypeCode`: 1 Car; 2 Truck; 3 SUV; 4 Motorcycle; 98 Other; 99 Unknown.
- `vehicleValueSourceCode`: 1 Invoice Price; 2 MSRP; 3 Kelly Blue Book; 98 Other.
- `subvented`: 0 No; 1 Yes - Rate Subvention; 2 Yes - Cash Rebate; 98 Yes - Other.
- `paymentTypeCode`: 1 Bi-Weekly; 2 Monthly; 3 Quarterly; 4 Balloon; 98 Other.
- `interestCalculationTypeCode`: 1 Simple; 98 Other. `originalInterestRateTypeCode`: 1 Fixed; 2 Adjustable; 98 Other.
- `obligorIncomeVerificationLevelCode`: 1 Not stated, not verified; 2 Stated, not verified; 3 Stated, verified but not to level 4 or 5; 4 level 4 verified; 5 level 5 verified.
- `obligorEmploymentVerificationCode`: 1 Not stated, not verified; 2 Stated, not verified; 3 Stated, level 3 verified.
- `servicingAdvanceMethodCode`: 1 No advancing; 2 Interest only; 3 Principal only; 4 Principal and Interest; 99 Unavailable.
- `repurchaseReplacementReasonCode`: 1 Fraud; 2 Early Payment Default; 3 Other Recourse Obligation; 4 Reps/Warrants Breach; 5 Servicer Breach; 98 Other; 99 Unknown.

**Auto lease: all 66 XML tags [OPENED]** — same source
- `assetTypeNumber`, `assetNumber`, `reportingPeriodBeginDate`, `reportingPeriodEndDate`, `originatorName`, `originationDate`, `acquisitionCost`, `originalLeaseTermNumber`, `scheduledTerminationDate`, `originalFirstPaymentDate`, `underwritingIndicator`, `gracePeriod`, `paymentTypeCode`, `subvented`, `vehicleManufacturerName`, `vehicleModelName`, `vehicleNewUsedCode`, `vehicleModelYear`, `vehicleTypeCode`, `vehicleValueAmount`, `vehicleValueSourceCode`, `baseResidualValue`, `baseResidualSourceCode`, `contractResidualValue`, `lesseeCreditScoreType`, `lesseeCreditScore`, `lesseeIncomeVerificationLevelCode`, `lesseeEmploymentVerificationCode`, `coLesseePresentIndicator`, `paymentToIncomePercentage`, `lesseeGeographicLocation`, `assetAddedIndicator`, `remainingTermNumber`, `reportingPeriodModificationIndicator`, `servicingAdvanceMethodCode`, `reportingPeriodSecuritizationValueAmount`, `securitizationDiscountRate`, `nextReportingPeriodPaymentAmountDue`, `servicingFeePercentage`, `servicingFlatFeeAmount`, `otherLeaseLevelServicingFeesRetainedAmount`, `otherAssessedUncollectedServicerFeeAmount`, `reportingPeriodEndingActualBalanceAmount`, `reportingPeriodScheduledPaymentAmount`, `totalActualAmountPaid`, `actualOtherCollectedAmount`, `reportingPeriodEndActualSecuritizationAmount`, `servicerAdvancedAmount`, `paidThroughDate`, `zeroBalanceEffectiveDate`, `zeroBalanceCode`, `currentDelinquencyStatus`, `primaryLeaseServicerName`, `mostRecentServicingTransferReceivedDate`, `assetSubjectDemandIndicator`, `assetSubjectDemandStatusCode`, `repurchaseAmount`, `DemandResolutionDate` (capital D in schema), `repurchaserName`, `repurchaseOrReplacementReasonCode`, `chargedOffAmount`, `modificationTypeCode`, `leaseExtended`, `terminationIndicator`, `excessFeeAmount`, `liquidationProceedsAmount`
- Lease codes: `baseResidualSourceCode` 1 Black Book; 2 Automotive Lease Guide; 98 Other. `subvented` 0 No; 1 Rate or Finance Charge Subvention; 2 Residual Subvention; 98 Other. The lease `zeroBalanceCode` and `terminationIndicator` enumerations were not transcribed; a 2021 Daimler filing treats charge-off as lease code "3" and "99" as Unavailable, so do not reuse the loan code list for leases. [SEARCH for the Daimler note] — [Daimler Trust Leasing ABS-EE 2021](https://sec.report/Document/0000950131-21-001393/)

**Scale (vendor claims, not checked against EDGAR) [SEARCH]**
- 42.2 million ingested auto assets as of 31 July 2026 across 20 issuer families, from November 2016. — [LoanTape ABS-EE page](https://loantapedata.com/abs-ee-data/)
- A second source refers to 25 issuers and notes some early issuers no longer issue publicly; the 20 vs 25 counts are inconsistent. — [consumercreditmatters.com methodology](https://consumercreditmatters.com/abs/methodology)
- EX-102 auto files run from tens of MB to about 500 MB. — [sec-api.io dataset page](https://sec-api.io/datasets/form-absee-files)

**Data-quality issues**
- Only public pools; short history; loans enter only after a warehousing period of several months, so early-life performance is unobserved (left truncation). [OPENED] — [FEDS 2024-056](https://www.federalreserve.gov/econres/feds/files/2024056pap.pdf)
- Loan term coding in ABS-EE is right-shifted by one or two months relative to Experian. [OPENED] — [FEDS 2024-056](https://www.federalreserve.gov/econres/feds/files/2024056pap.pdf)
- Loan data sampled from securitization pools are incomplete (left-truncated and right-censored), requiring a purpose-built hazard estimator. [OPENED] — [arXiv 2211.09176](https://arxiv.org/abs/2211.09176)
- Placeholder days-past-due values on charged-off loans; repossession flag quality varies by issuer; 18 of 25 issuers label score type generically ("bureau"); covenants and triggers are not in ABS-EE. [SEARCH] — [consumercreditmatters.com methodology](https://consumercreditmatters.com/abs/methodology)
- Charge-off amount reported only in the period of loss; back-dated events appear as code 99 (lease example). [SEARCH] — [Daimler ABS-EE 2021](https://sec.report/Document/0000950131-21-001393/)

**Papers using the dataset**
- Katcher, Li, Mezza, Ramos (FEDS 2024-056) and Lautier, Pozdnyakov, Yan (arXiv 2211.09176): see section 3. [OPENED]
- Klee and Shin, "Post-crisis Signals in Securitization: Evidence from Auto ABS", FEDS 2020-042 (issuer private information, warehousing period). [SEARCH; cited in FEDS 2024-056] — [archived FEDS PDF](https://webarchive.library.unt.edu/web/20201218043822/https://www.federalreserve.gov/econres/feds/files/2020042pap.pdf)
- "Asset-Level Transparency and the (E)valuation of Asset-Backed Securities", Journal of Accounting Research, DOI 10.1111/1475-679X.12389; authors recalled as Neilson, Ryan, Wang and Xie [MEMORY for names]. [SEARCH] — [NYU Stern copy](https://www.stern.nyu.edu/sites/default/files/assets/documents/asset-level%20transparency%20jar%202021.pdf)
- Yang, Zhang, Zhang (MSCI), Journal of Structured Finance, winter 2022. [SEARCH] — [MSCI](https://www.msci.com/research-and-insights/paper/auto-abs-loan-level-data-improved-risk-analysis)

**Open-source projects (GitHub search; only edgartools was opened)**
- `dgunning/edgartools`: EDGAR library with generated ABS-EE schemas. [OPENED] — [file](https://raw.githubusercontent.com/dgunning/edgartools/main/edgar/abs/absee_schemas.py)
- `wardera/auto-abs-benchmarks` (20-issuer benchmarks through September 2026, loans only); `Ruojieli/abs-waterfall-risk` (collateral model and sequential waterfall calibrated to ABS-EE; its 1.40% ABS and 0.5% reserve are illustrative); `ByteBoss123/Subprime-Auto-Loan-Charge-Off-Risk` (logit and competing-risks Cox on 72,665 subprime loans); `SamuelJWebber/abs-risk`. [SEARCH; descriptions only] — [auto-abs-benchmarks](https://github.com/wardera/auto-abs-benchmarks); [abs-waterfall-risk](https://github.com/Ruojieli/abs-waterfall-risk); [Subprime-Auto-Loan-Charge-Off-Risk](https://github.com/ByteBoss123/Subprime-Auto-Loan-Charge-Off-Risk); [abs-risk](https://github.com/SamuelJWebber/abs-risk)

### Inferences
- LTV is not reported; compute `originalLoanAmount / vehicleValueAmount`, noting `vehicleValueSourceCode` makes it non-comparable across issuers.
- Net loss per loan needs `recoveredAmount` summed over periods after charge-off.
- Because loans enter after warehousing and public deals are about half of issuance, hazards estimated on ABS-EE must handle left truncation and will under-represent 144A subprime issuers.

### Gaps
- Tag names were verified against a generated copy of the SEC schema, not the SEC zip or the Schedule AL item text; no item-number-to-tag map was built. No authoritative list or count of filing issuers and deals as of 2026. Format of `obligorGeographicLocation` unconfirmed.

---

## 6. Public aggregate data

### Takeaway
The free core is the New York Fed quarterly Household Debt and Credit report, the Fed's G.19 and bank charge-off/delinquency releases, and KBRA's web-readable monthly ABS indices; Manheim is free to view but proprietary. FRED was unreachable, so most series IDs are unverified.

### Cited Findings
- NY Fed Household Debt and Credit report, 2026Q3 [OPENED]: auto loan balances up $21 billion (1.2%) in the quarter; $208 billion of new auto loans appeared on credit reports; credit quality of new auto loans largely steady; 5.0% of all debt in some stage of delinquency; transition into early delinquency ticked up for auto loans; transition into serious delinquency flat for auto loans. Report tables include "Auto Loan Originations by Credit Score", "Credit Score at Origination: Auto Loans", "Auto Loan Originations by Age" and "Quarterly Transition into Serious Delinquency (90+) for Auto Loans by Age". Auto loans include leases; originations are inferred from balance and account-count increases on credit reports. — [HHDC 2026Q3](https://www.newyorkfed.org/medialibrary/interactives/householdcredit/data/pdf/HHDC_2026Q3.pdf)
- Auto balance level $1.73 trillion. [SEARCH] — [NY Fed press release, 10 Nov 2026](https://www.newyorkfed.org/newsevents/news/research/2026/20261110)
- G.19 Consumer Credit, release of 7 December 2026 [OPENED]: "Terms of Credit" block (not seasonally adjusted) reports commercial bank interest rates on 60-month and 72-month new car loans (latest shown 7.54% and 7.17%), and for finance companies' new car loans the interest rate (6.4%), maturity (67 months) and amount financed ($42,734). Outstanding levels by holder include finance companies (about $700 billion total consumer credit) and credit unions. — [G.19 current release](https://www.federalreserve.gov/releases/g19/current/default.htm)
- Philadelphia Fed CFI (April 2026), Cheney, Hunt, Lambie-Hanson, Santucci and Zhou [OPENED]: from NY Fed CCP/Equifax auto tradelines (10% sample; semiannual until 2016Q4, quarterly after), the seasonally adjusted share of auto loans 60+ days past due peaked at 1.68% in 2025Q3, the highest since 2008; borrowers with origination scores below 620 hold 17% of active auto accounts but nearly two-thirds of delinquent loans; the subprime delinquency rate hovered around 6% from mid-2024 to late 2025, the highest in over 20 years; the stock of severe delinquencies is rising while the flow into that stage is fairly stable, possibly reflecting changed forbearance/account-management practice. — [Philadelphia Fed CFI report](https://www.philadelphiafed.org/-/media/FRBP/Assets/Consumer-Finance/Reports/cfi-report-april-2026-do-recent-auto-loan-delinquency-rates-overstate-borrower-distress.pdf)
- Bank charge-off and delinquency (all consumer loans, no auto-only series found): FRED `DRCLACBS` / `DRCLACBN` (delinquency rate, SA/NSA; 2.64 in 2026Q1) and `CORCACBS` / `CORCACBN` (charge-off rate; 2.81 in 2025Q4). Charge-offs annualized net of recoveries; delinquent = 30+ days and accruing, plus nonaccrual. [SEARCH] — [FRED DRCLACBN](https://fred.stlouisfed.org/series/DRCLACBN); [FRED CORCACBS](https://fred.stlouisfed.org/series/CORCACBS); [Fed release](https://www.federalreserve.gov/releases/chargeoff/)
- Macro series used by Fritsch-Prescott: BLS seasonally adjusted state unemployment and the FHFA all-transactions state house price index. [OPENED] — [Cleveland Fed WP 26-18](https://www.clevelandfed.org/-/media/project/clevelandfedtenant/clevelandfedsite/publications/working-papers/2026/wp2618.pdf)
- Manheim Used Vehicle Value Index (Cox Automotive): monthly, around the seventh; January 1997 = 100; 20 market classes excluding heavy trucks and motorcycles; outliers beyond 2.6 standard deviations removed; mileage-adjusted by class regression; 24-month rolling sales weights; seasonally adjusted; June 2026 reported at 212.9. [SEARCH] — [Manheim summary methodology](https://site.manheim.com/wp-content/uploads/sites/2/2023/07/Used-Vehicle-Summary-Methodology.pdf); [economy.com](https://www.economy.com/united-states/manheim-used-vehicle-value-index); [secondary report of June 2026 value](https://www.craigandlandrethauto.com/2026/07/16/used-car-values-normalize-retail-prices/)
- KBRA monthly "U.S. Auto Loan ABS Indices", readable on the web: October 2026 prime annualized net loss 0.64%, 60+ delinquency 0.58%; non-prime 10.28% and 6.7%. [SEARCH] — [KBRA, October 2026](https://www.kbra.com/publications/dqwpXFhK/u-s-auto-loan-abs-indices-october-2026?format=web)
- S&P monthly "U.S. Auto Loan ABS Tracker" on its regulatory site (access terms unconfirmed); Fitch monthly indices are reported via trade press, and Fitch restated index history from its July 2026 index. [SEARCH] — [S&P tracker, April 2026](https://www.spglobal.com/ratings/en/regulatory/article/us-auto-loan-abs-tracker-april-2026-performance-s101688741); [Auto Remarketing](https://www.autoremarketing.com/subprime/fitch-watches-tax-refund-boost-on-securitizations-fade-during-half-of-the-year/)

**Series IDs recalled but NOT verified [MEMORY]; check on FRED before use**
- `CUSR0000SETA02` / `CUUR0000SETA02` (CPI used cars and trucks, SA/NSA); `CUSR0000SETA01` (CPI new vehicles); `TOTALSA` (total vehicle sales, SAAR); `ALTSALES` (light vehicle sales, SAAR); `UNRATE`; `TERMCBAUTO48NS`, `RIFLPBCIANM60NM`, `RIFLPBCIANM72NM` (bank new car loan rates, 48/60/72-month); `DTCTLVENANM` (finance company new car amount financed); `MVLOAS` (motor vehicle loans owned and securitized).

### Inferences
- A free monthly macro state for the simulator: state unemployment (BLS), FHFA state HPI, CPI used cars as a public stand-in for Manheim, and G.19 rates/terms; NY Fed quarterly transition rates serve as a population check on ABS-EE roll rates.
- The Philadelphia Fed stock-versus-flow finding means 60+ delinquency levels in 2025-26 are not comparable one-for-one with 2008-09 as a loss predictor; roll rates into delinquency are the cleaner calibration target.

### Gaps
- FRED unreachable: [MEMORY] IDs unverified; no FRED Manheim series confirmed. Manheim licensing terms not found; treat redistribution as restricted.
- Not researched: S&P/Experian Auto Default Index, Experian State of the Automotive Finance Market, SIFMA issuance tables, BLS series detail, G.19 historical file layout, NY Fed data download file names.

---

## 7. Historical loss experience and stress events

### Takeaway
Subprime auto delinquency in 2025-2026 is at record levels (Fitch 60+ index 6.90% in January 2026; credit-bureau subprime rate around 6%), while prime net losses stay near 0.5-0.8%. Verified 2008-09 peak and 2020-21 trough index values were not recovered.

### Cited Findings (Fitch, S&P, KBRA and issuer items all [SEARCH]; Fitch restated its history in July 2026)
- Fitch subprime 60+ delinquency: 6.90% January 2026 (highest since the series began in 1994); 6.80% February; 6.11% March; 5.80% mid-2026 (5.60% a year earlier); 6.13% July 2026; December 2025 6.74%. — [Auto Remarketing](https://www.autoremarketing.com/subprime/fitch-stress-in-subprime-surfaces-through-auto-abs-trends/); [Auto Remarketing, mid-2026](https://www.autoremarketing.com/subprime/fitch-watches-tax-refund-boost-on-securitizations-fade-during-half-of-the-year/)
- Conflict: October 2025 subprime 60+ reported as 6.65% by one outlet and 6.3% by another. — [Bloomberg Government](https://news.bgov.com/banking-law/auto-loan-delinquencies-hit-record-for-riskiest-borrowers); contradicted by [Auto Remarketing](https://www.autoremarketing.com/subprime/fitch-details-how-much-affordability-pressures-are-weighing-on-auto-abs-performance/)
- Fitch subprime annualized net loss: 9.81% January 2026 (9.51% a year earlier), trailing-12-month 9.00%; 8.80% March; 8.42% mid-2026. Year-end 2025 appears as 9.63% in one article and 10.00% in a later one, probably the restatement. — [Auto Remarketing](https://www.autoremarketing.com/subprime/fitch-stress-in-subprime-surfaces-through-auto-abs-trends/); contradicted by [Auto Remarketing, mid-2026](https://www.autoremarketing.com/subprime/fitch-watches-tax-refund-boost-on-securitizations-fade-during-half-of-the-year/)
- Fitch subprime recovery rate index 32.86% in December 2025 (35.25% a year earlier). Prime annualized net loss 0.68% at end-2025, 0.49% at mid-2026. — same two sources
- 2008: Fitch prime annualized net loss a then-record 1.73% in August 2008; subprime 60+ delinquency 3.85% in August 2008. — [Auto Remarketing, 2008](https://www.autoremarketing.com/subprime/fitch-prime-auto-abs-show-record-annualized-net-losses/)
- Prior subprime 60+ records of 6.0% (October 1996) and 5.9% (August 2019) were passed by 6.1% in September 2025. — [Wolf Street](https://wolfstreet.com/2023/10/22/subprime-auto-loan-delinquencies-hit-record-prime-loans-are-pristine-after-easy-money-ends-the-high-risk-high-profit-business-of-subprime-auto-lending/)
- S&P subprime 60+ reference points: 4.35% March 2019; 5.48% January 2020; 4.64% March 2023. — [S&P, January 2024 tracker](https://spglobal.com/ratings/en/research/articles/240307-u-s-auto-loan-abs-tracker-january-2024-performance-13030332); [S&P, March 2024 tracker](https://spglobal.com/ratings/en/research/articles/240517-u-s-auto-loan-abs-tracker-march-2024-performance-13104163)
- KBRA prime net loss 0.82% in January 2026, its highest since February 2018. — [KBRA, January 2026](https://www.kbra.com/publications/BXZnpGPB/u-s-auto-loan-abs-indices-january-2026?format=web)
- Population benchmark [OPENED]: all auto loans 60+ days past due peaked at 1.68% (seasonally adjusted) in 2025Q3, highest since 2008. — [Philadelphia Fed CFI report](https://www.philadelphiafed.org/-/media/FRBP/Assets/Consumer-Finance/Reports/cfi-report-april-2026-do-recent-auto-loan-delinquency-rates-overstate-borrower-distress.pdf)
- 2020-21 [OPENED]: auto default rates fell despite the unemployment spike; pre-pandemic models over-forecast two-year cumulative defaults by 100 bp (25%). — [Cleveland Fed WP 26-18](https://www.clevelandfed.org/-/media/project/clevelandfedtenant/clevelandfedsite/publications/working-papers/2026/wp2618.pdf)

**Issuer failures**
- Tricolor: Chapter 7 around 10 September 2025, about 100,000 accounts. SEC charged former executives in 2026, alleging over $1.9 billion raised through ABS since at least 2020 with deliberate double-pledging; more than $945 million principal outstanding at bankruptcy; backup servicer Vervent took over most loans; seven Tricolor trusts downgraded; noteholders allege notes fell below 10% of face. — [SEC press release 2026-77](https://www.sec.gov/newsroom/press-releases/2026-77-sec-charges-former-executives-fraud-connection-19-billion-collapse-subprime-auto-lender-tricolor); [ASR](https://asreport.americanbanker.com/news/tricolors-bankruptcy-raises-questions-about-underwriting-and-recovery); [Octus](https://octus.com/resources/articles/tricolor-implosion-creates-first-of-its-kind-auto-loan-securitization-litigation-with-industrywide-implications/)
- Disputed market reading: one analytics firm said Tricolor is not a "canary in the coal mine" for subprime ABS. — [Auto Finance News](https://www.autofinancenews.net/allposts/capital-funding/sfa-tricolor-collapse-not-canary-in-the-coal-mine-for-subprime-abs/)
- U.S. Auto: entities filed for bankruptcy in 2023 after a 2022 subprime ABS deal; noteholders sued underwriter Credit Suisse. — [Mondaq](https://www.mondaq.com/unitedstates/insolvencybankruptcy/1507308/subprime-auto-abs-litigation-revs-up)
- America's Car-Mart reportedly filed a prepackaged Chapter 11 in November 2026 (single blog source; confirm before citing). — [Wolf Street, 24 Nov 2026](https://wolfstreet.com/2026/11/24/another-subprime-auto-dealer-lender-americas-car-mart-files-for-bankruptcy-sells-its-assets-wipes-out-stockholders/)

### Inferences
- Near-total noteholder losses arose from fraud and servicer failure, not collateral credit. A simulator should carry a separate servicer-disruption/data-integrity scenario rather than push CNL higher.
- Record subprime delinquency with net losses of roughly 8.4-10.3% annualized fits the Philadelphia Fed stock-versus-flow explanation (loans sit longer in delinquency).

### Gaps
- No verified Fitch/S&P index values for the 2009 peak (prime or subprime net loss, 60+ delinquency), the spring-2020 spike or the 2021 trough. Figures I used as search terms (prime about 2.2%, subprime about 13%) were NOT confirmed and must not be used.
- American Car Center (2023) and PrimaLend (2025) were searched and not found. Realized lifetime CNL by vintage versus initial expectations was not recovered.
