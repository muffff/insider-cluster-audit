\# Insider cluster buying audit



\*\*Question:\*\* when several company insiders buy their own stock within

14 days (cluster buying), does the stock subsequently outperform — or

is the apparent signal an artefact of look-ahead, survivorship, and

unadjusted prices?



\*\*Short answer:\*\* after removing a large artefact (unadjusted reverse

splits), a modest effect remains. Cluster episodes earn a mean 63-day

excess return vs SPY of \*\*+1.53%\*\* (95% CI +0.64% to +2.45%), while

single-insider episodes earn +0.09% (CI -0.29% to +0.48%). But the

median cluster episode \*underperforms\* (-2.56%, hit rate 44.1%): the

mean lives in the right tail. This is a timing signal, not a

money machine.



This project was preregistered before any return analysis

(`PREREGISTRATION.md`, root commit). Departures are logged in

`DEVIATIONS.md`.



\## Headline results (entry = first trading day after disclosure)



| Horizon | Cluster mean | Cluster median | Hit rate | 95% CI | Single-insider mean |

|---|---|---|---|---|---|

| 21d | +0.40% | -1.09% | 45.3% | \[-0.03%, +0.84%] | +0.02% |

| \*\*63d (primary)\*\* | \*\*+1.53%\*\* | \*\*-2.56%\*\* | \*\*44.1%\*\* | \*\*\[+0.64%, +2.45%]\*\* | \*\*+0.09%\*\* |

| 126d | +0.68% | -6.08% | 40.4% | \[-0.59%, +2.06%] | -0.29% |



Cluster minus single at 63d: \*\*+1.43pp\*\* (95% CI +0.50pp to +2.40pp).

CIs are cluster-bootstrap by issuer.



!\[Cluster vs single](fig1\_cluster\_vs\_single.png)

!\[Distribution](fig2\_distribution.png)

!\[By year](fig3\_by\_year.png)



\## The artefact: reverse splits in unadjusted prices



The first event study gave a 63d mean of \*\*+6.99%\*\*. The median was

\-2.46% and only 44.4% of episodes beat SPY — a warning sign. A

distribution audit showed the top 10 episodes contributed 61% of the

total gain. Inspecting those episodes: sub-$1 entry prices, single-day

jumps of +585% to +3,055%, no volume surge. These are unadjusted

reverse splits (e.g. 25-for-1), not returns. The v1 split detector

missed them because it only covered ratios up to +900%.



A v2 detector (gross jump >= 3x, pre-close < $3, near-integer ratio,

no volume spike) was designed after seeing this — logged as a

post-hoc deviation, with the v1 result retained here rather than

deleted. Correcting reverse splits collapses the 63d mean from

+6.99% to +1.53%. The correction is an inference, not confirmation

from corporate-actions records; excluding all 161 split-hit episodes

instead gives +1.60%, so the conclusion does not depend on trusting

the detector. The detector was not retuned to chase remaining

outliers (AUID is a likely missed reverse split).



\## Two independent checks



\*\*Placebo.\*\* Random entry dates in the same ticker and calendar year

(excluding +-10 trading days around the real entry), 10,000

permutations, seed 42: placebo mean excess is \*\*-0.88%\*\* — these

mostly weak small-caps normally lag SPY. No placebo draw reached the

observed +1.52%; p <= 0.0001. Cluster timing adds roughly +2.4pp

over random entry in the same stocks.



\*\*H2.\*\* Single-insider episodes (one buyer in 14 days, n=30,407)

earn +0.09% at 63d, indistinguishable from zero. Three insiders

buying together carry information one insider does not. The

difference is right-tail driven: medians are nearly identical.



\## Sensitivity analyses



| Variant | 63d mean |

|---|---|

| Primary | +1.53% |

| Excluding split-hit episodes (n=8,311) | +1.60% |

| First episode per issuer-year (n=6,428) | +1.45% |

| Adding 45 delisted-within-63d episodes at -30% | +1.36% |

| Winsorised (1%/99%) | +0.49% |

| Trimmed (1%) | -0.22% |

| Excluding top 1% of episodes | -0.90% |



The sign survives design choices; the magnitude depends on the tail.

Mean excess was positive in 6 of 11 entry years; 2020 (+11.20%)

supports much of the result and 2021 (-7.86%) opposes it.



The payoff is regime-dependent: cluster buying after the 2020 crash

was followed by a strong small-cap rebound, while 2021 entries bought

near bubble highs. The timing information is real (placebo, H2); the

payoff is concentrated in particular market conditions and a minority

of stocks.



\## Data and data-quality findings



\- Insider data: ZipLime/insider-trading (SEC Form 4/4A), revision

&#x20; pinned in the preregistration. Signal date is disclosure time

&#x20; (`feature\\\_available\\\_at`), never transaction date.

\- Prices: AlphaPilot US daily bars, 2016-2026, \*\*unadjusted\*\*.

&#x20; Sample starts 2016 because prices do. Rows after 2026-06-30

&#x20; (140,869 future-dated rows) excluded.

\- Cluster definition: dataset `is\\\_cluster\\\_buy`, >= 3 distinct

&#x20; insiders' open-market purchases in a trailing 14-day window.

&#x20; 89,210 flag rows de-duplicated into 11,983 episodes (30-day gap

&#x20; rule; "episode" is my term, not the dataset's).

\- Ticker match rate only \*\*77.57%\*\*, rising from 66.43% (2016) to

&#x20; 83.00% (2026): renamed/delisted tickers are incompletely covered,

&#x20; so the analysed sample tilts toward survivors. 611 episodes have

&#x20; no ticker at all; 605 predate the ticker's first price bar and were

&#x20; excluded to avoid ticker-reuse mismatches. Final analysed sample:

&#x20; 8,472 cluster episodes.

\- Dividends unadjusted for both stocks and SPY; excess returns

&#x20; mostly offset. Transaction costs excluded: this audits a signal,

&#x20; it does not claim a tradable strategy.



\## Limitations



Ticker is not a permanent identifier; a CIK-keyed security-master

mapping could recover renamed tickers and is the obvious next

robustness check. Split correction is inferred, not verified against

corporate-actions records. Placebo dates are uniform within year,

not matched on market conditions. 10b5-1 planned trades are not

separated in the main analysis.



\## Reproducing



Scripts: `download\\\_inspect.py`, `sample\\\_counts.py`,

`download\\\_prices.py`, `match\\\_rate.py`, `unmatched\\\_by\\\_year.py`,

`event\\\_study\\\_v2.py`, `distribution\\\_audit.py`, `top\\\_episode\\\_audit.py`,

`placebo.py`, `h2\\\_single.py`, `sensitivities.py`, `figures.py`.

Python 3.10; pandas, numpy, duckdb, pyarrow, matplotlib, scipy.

Data under `data/` is not committed (see `.gitignore`).

