\# Deviations from preregistration



Preregistration committed 2026-12-23 (root commit 46ff671) before any

return analysis. Every departure below is dated and explained.

Exploratory analyses are labelled as such.



\## 1. Split adjustment method (2026-12-27, post-hoc)

The preregistration did not specify how unadjusted AlphaPilot prices

would be handled. Method chosen before the event study: neat-ratio

jump detection and correction, with a sensitivity excluding split-hit

episodes. Dividends left unadjusted for both stocks and SPY, so the

excess return mostly offsets; stated as a limitation.



After the first event study (63d mean +6.99%), a distribution audit

showed the mean was driven by a small number of episodes with

single-day jumps of +585% to +3,055% from sub-$1 entry prices without

volume surges: unadjusted reverse splits the v1 detector missed

because it only covered ratios up to +900% with absolute tolerance.

A v2 detector was designed after seeing these results: gross daily

return >= 3x, pre-close < $3, gross ratio within 20% of an integer

>= 3, and jump-day volume not above 3x the prior-20-day median;

corrected by dividing the gross return by the nearest integer.

The v1 result is retained in the README as a contaminated result,

not deleted. The correction is an inference, not confirmation from

corporate-actions records; the split-hit-exclusion sensitivity is

reported alongside every headline number. The detector was not

retuned further to target remaining outliers (e.g. AUID, a likely

missed reverse split where volume did spike).



\## 2. Stale-entry exclusion (2026-12-27)

Episodes whose first trading day after feature\_available\_at was more

than 10 calendar days later were excluded and reported

(stale\_entry, n=4), to avoid entering on stale information after

long trading halts or data gaps. Not in the preregistration.



\## 3. Before-first-bar exclusion (2026-12-27)

Episodes dated before the ticker's first price bar were excluded and

reported (n=605) rather than entered at the first available bar,

which could be years later or a different company after ticker reuse.



\## 4. Episode de-duplication implementation

Implemented as: an episode starts when the gap from the previous

flag day for the same issuer exceeds 30 days. The preregistration

worded this as "first day the flag turns true after >= 30 days

false"; the implementation is equivalent up to boundary cases and

was fixed before returns were computed.



\## 5. H2 single-insider definition operationalised (2026-12-27)

Single-insider episode = cluster\_buyers\_14d == 1 with an open-market

buy disclosed that day, same de-duplication, entry, horizons and v2

split correction as cluster episodes. Episodes that later became

clusters within 14 days were not excluded, because at entry the

public only knew of a single buyer.



\## 6. Placebo implementation (2026-12-27)

As preregistered: same ticker, same calendar year, excluding

+-10 trading days around the real entry, 10,000 permutations,

seed 42. 21 of 8,472 episodes had no candidate dates and were

excluded from the placebo comparison; observed mean on the

remaining 8,451 episodes was +1.52%.



\## 7. Script QA correction before the reported run (2026-12-27)

The first event-study script included the entry-day return in the

stock return but not in SPY, and silently entered before-first-bar

episodes at the first bar. Both were caught and fixed before the

reported primary run; no results from the buggy script are used.

