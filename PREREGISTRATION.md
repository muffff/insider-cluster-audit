\# Insider cluster buying audit — PREREGISTRATION



Date: 2026-12-23

Author: Chan



> Status: committed before any return analysis. Data inspected only for

> schema, row counts and date range (2026-12-23): 6,731,835 feature rows,

> knowledge\_day 2006-01-03 to 2027-03-04, 207,927 cluster-buy flag rows.

> No returns have been computed or seen.



\## Question

After a cluster of insider open-market purchases becomes public, does the

stock earn positive excess returns — or is the apparent signal an artefact

of look-ahead (transaction vs filing date), survivorship in the price data,

or repeated counting of the same event?



\## Data (pinned)

\- Insider: ZipLime/insider-trading (Hugging Face), SEC Form 4/4A.

&#x20; Revision: 6c2a6128eda7f12a4cc906cf4ae3071686c0e960.

&#x20; Use `knowledge\_date` / `feature\_available\_at`, never `transaction\_date`,

&#x20; as the signal date (dataset card warns the latter is look-ahead).

&#x20; Source: https://huggingface.co/datasets/ZipLime/insider-trading

\- Prices: AlphaPilot (apilot) US daily bars, from 2016, claimed to include

&#x20; \~9,600 delisted tickers. Source: https://github.com/AlphaPilotHQ/apilot

&#x20; Consequence: the analysable sample starts 2016, not 2006, even though

&#x20; insider data go back to 2006. State this in the README; do not quietly

&#x20; drop pre-2016 events.

&#x20; Caution: this repo was created 2026-12-16, so its delisted-coverage

&#x20; claim is itself unaudited. Before analysis, report (a) ticker match

&#x20; rate of cluster events to price bars by year, (b) share of events whose

&#x20; ticker later stops trading, (c) any ticker reuse / CIK-vs-ticker

&#x20; mismatch. If match rate is poor, say so — that is a finding.

&#x20; Do NOT use Yahoo-derived prices for the main result: they have no

&#x20; delisted securities, which would reintroduce the survivorship bias

&#x20; this audit is testing.



\## Event definition (decided 2026-12-23)

\- Cluster: dataset's `is\_cluster\_buy` — >=3 distinct insiders,

&#x20; open-market purchases, trailing 14 calendar days. (30-day own-computed

&#x20; definition may be a labelled robustness check only.)

\- Sample window: knowledge\_day in \[2016-01-01, 2026-06-30]. Rows with

&#x20; knowledge\_day after 2026-06-30 (the inspect run found dates up to

&#x20; 2027-03-04) are excluded and their count reported — future-dated rows

&#x20; must not enter the analysis.

\- One event per cluster episode: the flag can stay true for many

&#x20; consecutive days (e.g. ATU 2006-07-06/12/13 in the inspect output).

&#x20; Count only the first day the flag turns true after >=30 days false for

&#x20; that issuer. Report raw flag-days vs episodes.

\- Entry: first trading day strictly after `feature\_available\_at`, buy at

&#x20; that day's close. No same-day entry.

\- Events must have a full 126-trading-day forward window to enter the

&#x20; primary sample; report exclusions at each step.



\## Outcomes

\- Primary: excess return vs SPY (same entry/exit closes) at 63 trading

&#x20; days. Secondary: 21 and 126 days. One primary horizon, fixed now.

\- Missing/delisted during holding window: do not drop silently. Report

&#x20; count; primary rule: carry last available close to horizon, with a

&#x20; -30% delisting substitute as sensitivity.

\- Comparison group (H2): single-insider open-market purchase episodes,

&#x20; defined the same way, same entry rule.



\## Hypotheses

\- H1: mean primary excess return after cluster episodes > 0.

\- H2: cluster episodes outperform single-insider purchase episodes.



\## Null model (the audit's signature)

\- Permutation: for each event, draw a placebo entry date for the same

&#x20; ticker from the same calendar year (excluding +/-10 trading days

&#x20; around the real event), recompute mean primary excess return;

&#x20; 10,000 permutations, fixed seed 42. Two-sided p = share of placebo

&#x20; means at least as extreme as observed.

\- This tests "cluster timing carries information" against "this ticker

&#x20; in this year just drifted up", mirroring the rewiring null in the

&#x20; virtual-fly audit.



\## Inference and reporting

\- Report mean, median, hit rate, and bootstrap 95% CI (cluster bootstrap

&#x20; by issuer) for each horizon.

\- Overlapping episodes from the same issuer are kept but flagged;

&#x20; sensitivity: first episode per issuer per year only.

\- No optional stopping, no horizon/window shopping. Deviations logged

&#x20; with date and reason, exploratory analyses labelled as such.

\- Known limitations stated up front: ticker (not permanent ID) join

&#x20; between insider and price data; AlphaPilot coverage claim unaudited;

&#x20; 10b5-1 planned trades not separable in features unless a flag is found;

&#x20; transaction costs excluded (signal audit, not a tradable strategy).



\## Deviations log

(none yet)

