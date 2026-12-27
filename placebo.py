"""Placebo permutation (preregistered): same ticker, same calendar
year, random entry excluding +-10 trading days around real entry.
10,000 permutations, seed 42. Uses v2 split correction.
Also prints features schema for H2 column identification.
Run: python placebo.py   (paste whole output back)
"""
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

rng = np.random.default_rng(42)

feat = [f for f in sorted(Path("data/_hf").rglob("*.parquet"))
        if "features" in f.as_posix()]
print("=== features columns ===")
print(pq.read_schema(feat[0]).names)

res = pd.read_csv("event_study_results_v2.csv", parse_dates=["entry_day"])
print("\nanalysed episodes:", len(res),
      "| observed 63d mean:", f"{res.excess_63.mean()*100:+.2f}%")

price_files = sorted(Path("data/prices").glob("us_*.parquet"))
price_sql = ", ".join("'" + p.as_posix() + "'" for p in price_files)
con = duckdb.connect()
px = con.execute(f"""
SELECT coin AS ticker, CAST(datetime AS DATE) AS day, close, volume
FROM read_parquet([{price_sql}])
WHERE close > 0
ORDER BY ticker, day
""").fetchdf()

NEAT = np.array([-0.9, -0.8333, -0.8, -0.75, -2/3, -0.5,
                 1.0, 2.0, 3.0, 4.0, 9.0])
def clean_returns(g):
    closes = g["close"].to_numpy(dtype=float)
    vols = g["volume"].to_numpy(dtype=float)
    vals = g["close"].pct_change().to_numpy(dtype=float)
    hit = np.zeros(len(g), dtype=bool)
    ok = ~np.isnan(vals)
    if ok.any():
        v = vals[ok].copy()
        h = np.zeros(len(v), dtype=bool)
        gross = 1.0 + v
        pre_close = np.concatenate([[np.nan], closes[:-1]])[ok]
        ratio = np.round(gross)
        near_int = (ratio >= 3) & (np.abs(gross / ratio - 1.0) < 0.20)
        low_pre = pre_close < 3.0
        vol_s = pd.Series(vols)
        med = vol_s.shift(1).rolling(20, min_periods=5).median()
        med = med.to_numpy()[ok]
        no_vol_spike = ~(vols[ok] > 3.0 * med)
        no_vol_spike = np.where(np.isnan(med), True, no_vol_spike)
        rev = (gross >= 3.0) & near_int & low_pre & no_vol_spike
        v = np.where(rev, gross / np.where(rev, ratio, 1.0) - 1.0, v)
        h = h | rev
        rest = ~rev
        if rest.any():
            vv = v[rest]
            j = np.searchsorted(NEAT, vv)
            j = np.clip(j, 0, len(NEAT) - 1)
            j_lo = np.clip(j - 1, 0, len(NEAT) - 1)
            pick_lo = np.abs(vv - NEAT[j_lo]) < np.abs(vv - NEAT[j])
            j = np.where(pick_lo, j_lo, j)
            is_hit = np.abs(vv - NEAT[j]) < 0.03
            r_ = 1.0 / (1.0 + NEAT[j])
            vv = np.where(is_hit, (1.0 + vv) * r_ - 1.0, vv)
            v[rest] = vv
            h[np.where(rest)[0][is_hit]] = True
        vals[ok] = v
        hit[ok] = h
    return g.assign(ret=vals, split_hit=hit)

print("detecting splits (v2)...")
px = pd.concat([clean_returns(g) for _, g in px.groupby("ticker", sort=False)],
               ignore_index=True)

spy = px[px.ticker == "SPY"].sort_values("day").reset_index(drop=True)
spy_days = spy["day"].to_numpy()
spy_cum = np.concatenate([[1.0],
    np.cumprod(1 + spy["ret"].fillna(0).to_numpy())])
def spy_ret(entry_days, exit_days):
    si = np.searchsorted(spy_days, entry_days, side="right") - 1
    sj = np.searchsorted(spy_days, exit_days, side="right") - 1
    return spy_cum[sj + 1] / spy_cum[si + 1] - 1

# per-ticker 63d excess for every possible entry index
store = {}
for t, g in px.groupby("ticker"):
    g = g.sort_values("day").reset_index(drop=True)
    days = g["day"].to_numpy()
    n = len(g)
    if n < 70:
        continue
    cum = np.concatenate([[1.0],
        np.cumprod(1 + g["ret"].fillna(0).to_numpy())])
    idx = np.arange(0, n - 63)
    stock = cum[idx + 64] / cum[idx + 1] - 1
    excess = stock - spy_ret(days[idx], days[idx + 63])
    years = pd.DatetimeIndex(days).year.to_numpy()
    store[t] = (days, years, excess)

cand_values, lengths, observed = [], [], []
no_cand = 0
for _, e in res.iterrows():
    if e.ticker not in store:
        no_cand += 1
        continue
    days, years, excess = store[e.ticker]
    entry = np.datetime64(pd.Timestamp(e.entry_day).date())
    real_i = np.searchsorted(days, entry)
    if real_i >= len(days) or days[real_i] != entry:
        no_cand += 1
        continue
    yr = pd.Timestamp(e.entry_day).year
    idx = np.arange(len(excess))
    ok = (years[:len(excess)] == yr) & (np.abs(idx - real_i) > 10)
    vals = excess[ok]
    if len(vals) == 0:
        no_cand += 1
        continue
    cand_values.append(vals)
    lengths.append(len(vals))
    observed.append(e.excess_63)

observed = np.array(observed)
lengths = np.array(lengths)
flat = np.concatenate(cand_values)
offsets = np.concatenate([[0], np.cumsum(lengths)[:-1]])
print(f"episodes with placebo candidates: {len(observed)} "
      f"(excluded {no_cand})")
print(f"observed mean (these episodes): {observed.mean()*100:+.2f}%")

NPERM = 10000
placebo_means = np.empty(NPERM)
for start in range(0, NPERM, 250):
    chunk = min(250, NPERM - start)
    rand = rng.random((chunk, len(observed)))
    pick = offsets + (rand * lengths).astype(int)
    placebo_means[start:start + chunk] = flat[pick].mean(axis=1)

obs = observed.mean()
p_one = (1 + (placebo_means >= obs).sum()) / (NPERM + 1)
print(f"\nplacebo mean of means: {placebo_means.mean()*100:+.2f}%")
print(f"placebo median: {np.median(placebo_means)*100:+.2f}%")
print("placebo quantiles %: " + "  ".join(
    f"p{int(q)}={np.percentile(placebo_means, q)*100:+.2f}"
    for q in [5, 25, 50, 75, 95, 99]))
print(f"observed {obs*100:+.2f}%  one-sided p = {p_one:.4f}")
print("\ndone -- paste output back (including features columns)")