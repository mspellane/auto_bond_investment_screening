# Auto bond investment screening

Screens every class of notes in a US auto loan securitisation and says whether to buy it. For each class it gives the chance of losing principal, a price and yield, and whether the class is a good use of capital next to corporate bonds with the same expected loss.

Everything is built from public filings. Two transactions are reviewed in full: Exeter Automobile Receivables Trust 2026-5, at issue, and Santander Drive Auto Receivables Trust 2026-1, ten months old.

This is an analytical exercise on public data. It is not investment advice.

## Main result

**Waiting a year removes four fifths of the risk of a large loss overshoot in a subprime auto pool, and costs a sixth of the spread.**

- **At issue, the loss on a pool is not known well.** A projection from the lender's earlier deals missed the loss at three years by a typical 54%, and losses came in more than 40% above it in 20% of subprime deals.
- **A year later it is.** After twelve monthly reports the typical miss is 24%, and 4% of deals went on to overshoot by more than 40%.
- **What stays unknown is shared.** 76% of the uncertainty at issue, and 86% after a year, is common to every lender's deals in the market at the time.
- **Spreads move far less than the risk.** Funds value a subprime Class D of twelve to eighteen months 25 basis points inside a new deal's 151.

The first three come from the histories of 444 deals of 12 lending programmes issued from 2005 to 2026. The fourth comes from 42,591 monthly valuations that registered funds reported to the SEC, which are valuations and not trades.

### The two reviews

| Deal | Buy | Neutral | Not recommended | Avoid |
|---|---|---|---|---|
| Exeter 2026-5, at issue | A-2, A-3, B, C | A-1 | D | E, N |
| Santander Drive 2026-1, ten months old | A-2, B, C, D | A-3 | | |

Santander's Class E was not offered publicly and has no market price of its own, so it is reviewed for information only.

The BBB class shows the main result at work:

| | Exeter 2026-5 Class D, at issue | Santander Drive 2026-1 Class D, ten months old |
|---|---|---|
| Scenarios with a loss of principal | 7.8% | 0.3% |
| Spread over Treasuries | 145 bp | 101 bp |
| Corporate bonds with the same expected loss | BB, paying 251 bp | single-A or better, paying 53 bp |
| Margin over those bonds | -106 bp | +48 bp |
| Recommendation | Not recommended | Buy |

## Read first

| File | What it is |
|---|---|
| `reports/Auto ABS research summary.pdf` | One page: the findings, what they mean for choosing between classes, and what was tested and dropped |
| `reports/Auto ABS investment review of Exeter 2026-5.pdf` | Review of a new issue, class by class |
| `reports/Auto ABS investment review of Santander Drive 2026-1.pdf` | Review of a seasoned transaction, class by class |
| `reports/Auto ABS what can be known about a pool and when.md` | The evidence behind the main result, test by test |

## How a class is screened

1. **Terms and payment waterfall.** Each deal's terms are entered from its prospectus (`autoabs/deals/`) and the waterfall (`autoabs/waterfall.py`) is checked against the prospectus's own tables (`run_autoabs_tieout.py`).
2. **Loan pool.** The deal's loan-level file is projected month by month (`autoabs/pool.py`), calibrated to the lender's earlier deals (`autoabs/shelf.py`).
3. **Record of past misses.** The histories of 444 earlier deals, read from prospectuses (`autoabs/static_pools.py`), show how far a projection made at each age has missed (`autoabs/learning.py`).
4. **Scenarios.** 3,000 per deal. Each draws an economic path and one past deal's miss at the same age, and runs the pool through the waterfall (`autoabs/today.py`, `run_autoabs_scenarios.py`).
5. **Price and yield.** Each class is priced at the Treasury yield for its life plus a spread, from fund valuations or its own offering (`autoabs/pricing.py`, `autoabs/marks.py`).
6. **Use of capital.** Three tests (`autoabs/capital.py`): the class earns more over its life than it loses in the worst one scenario in twenty; it pays at least 10 basis points more than corporate bonds with the same expected loss at the same life; and it yields more than it costs to finance.
7. **Recommendation.** Fixed rules turn the results into a view (`run_autoabs_review.py`).

| Credit view | Scenarios with a loss of principal |
|---|---|
| Very strong | Under 1%, and the class can absorb twice the expected loss |
| Strong | Under 5% |
| Adequate | 5% to 15% |
| Weak | Over 15% |

A class is a **Buy** only if its credit view is Very strong or Strong, it has a market price of its own, and it passes all three tests of use of capital. A safe class that fails a test is **Neutral**. Adequate is **Not recommended** and Weak is **Avoid**.

## Run it

```bash
pip install -r requirements.txt
python3 -m pytest -q          # 75 tests, about two minutes, no network needed
```

The tests run against the saved results in `outputs/`. To rebuild the reviews from the source filings, download the loan-level files first. The SEC asks for a contact string with automated requests.

```bash
SEC_USER_AGENT="<your name and email>" python3 run_autoabs_fetch_tapes.py loan_files --as-of 2026-12-28
```

It prints the path of each file. Then, for the seasoned deal (`LATEST` and `FIRST` are its two files):

```bash
python3 run_autoabs_scenarios.py "$LATEST" "$FIRST" --deal sdart_2026_1 --n 3000
python3 run_autoabs_pricing.py   "$LATEST" "$FIRST" --deal sdart_2026_1 --n 3000
python3 run_autoabs_review.py    "$LATEST" "$FIRST"
```

And for the new issue (`TAPE` is its one file):

```bash
python3 run_autoabs_scenarios.py "$TAPE" --deal eart_2026_5 --new-issue exeter --n 3000
python3 run_autoabs_pricing.py   "$TAPE" --deal eart_2026_5 --new-issue exeter --reference own --n 3000
python3 run_autoabs_review_new_issue.py "$TAPE" --deal eart_2026_5 --lender exeter
```

Scenarios and pricing take about fifteen minutes a deal. The review scripts write the PDFs through `autoabs/render_pdf.js`, which needs Node with Playwright and its Chromium (`npm install playwright && npx playwright install chromium`).

The evidence and the summary rebuild from data kept in the repository:

```bash
python3 run_autoabs_learning.py        # the record of past deals
python3 run_autoabs_market_marks.py    # what the market pays as a deal ages
python3 run_autoabs_memo.py            # the one-page summary
```

## Layout

| Path | Contents |
|---|---|
| `autoabs/` | The screening code: deal terms, waterfall, loan pool, record of past deals, scenarios, pricing, use of capital |
| `autoloop/` | A model of the auto credit market as a loop of borrowers, the used-vehicle auction and lenders. The scenarios take their economic paths from it. See "What was tested and dropped" |
| `run_autoabs_*.py` | One script for each step, each with its usage at the top |
| `run_autoloop_*.py` | Calibration and tests of the market model |
| `data/` | The public data the code reads. Each folder has a `SOURCE.txt` with where and when each file was obtained |
| `outputs/` | Saved results of every script. The tests check them |
| `reports/` | The summary, the two reviews, and the notes written along the way |
| `research_notes/` | The literature review behind the market model |
| `tests/` | Tie-outs to prospectuses and servicer reports, and checks on every rule and saved result |

## Data

| Source | Used for |
|---|---|
| SEC EDGAR: prospectuses and term sheets | Deal terms, the histories of earlier deals, spreads at issue |
| SEC EDGAR: Form ABS-EE and Form 10-D | Loan-level files and monthly servicer reports |
| SEC Form N-PORT data sets | How registered funds value each class |
| US Treasury | The Treasury curve and the high-quality corporate bond curve |
| Federal Reserve Bank of New York | SOFR, haircuts on asset-backed securities in tri-party repo, household debt |
| Federal Reserve Bank of St. Louis (FRED) | Unemployment, vehicle prices and sales, lending standards, corporate index spreads |
| S&P Global Ratings, Form NRSRO filed with the SEC | How often each rating has defaulted |

Loan-level files are large and are not kept here. The tables measured from them are.

## What was tested and dropped

- **The market model as a driver of results.** With its price feedback switched off, the expected loss on the new deal moved from 24.0% to 24.1% of the pool, against a range of 11% to 36% across scenarios. The scenarios still take their economic paths from it, but the range of outcomes comes from the record of past deals.
- **Used-vehicle prices as a forecaster.** They track the conditions shared by all deals looking back. Even with future prices handed to it, a forecast built on them was no better at issue than a simple projection.
- **A first way of carrying past misses onto a new pool.** It produced pool losses above 50%. No pool among the 444 has lost more than 34%, so it was replaced.

The reports whose titles begin "Auto credit loop" record the market model's calibration and tests. Two earlier notes on Santander Drive 2026-1 carry a notice at the top: later work changed their ranges.

## Limits

- Prices are fund valuations, mostly from pricing services, not trades. A seasoned junior class may be hard to buy in size.
- Two transactions are reviewed in full.
- Corporate spreads are index levels of late 2026 moved to each class's life. The rate at which the notes can be financed is an assumption. An investor's own alternatives and funding terms should replace both.
- Ratings are as at issue.
