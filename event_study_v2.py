"""Event study (PRIMARY only): insider cluster episodes, excess vs SPY.
Per PREREGISTRATION.md (46ff671) + deviations: neat-ratio split
detection/correction, sensitivity excluding split-hit episodes.
Fixes vs first version sent 2026-12-27 11:53 HKT:
 1. Stock return starts AFTER entry close (ret[i+1..i+h]), matching SPY.
    First version included entry-day return ret[i] (pre-entry move).
 2. Episodes before the ticker's first price bar are excluded and
    reported (before_first_bar), as are entries >10 calendar days
    after feature_available_at (stale_entry). First version silently
    entered at the first available bar, possibly years later.
 3. SPY return is aligned by calendar dates (entry_day -> exit_day),
    not by counting SPY rows from a possibly different start date.
Note: H2 single-insider comparison and placebo permutation from the
preregistration are NOT in this script; this is the primary result only.
Run: python event_study_fixed.py   (paste whole output back)
"""
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
feat = [f for f in sorted(Path("data/_hf").rglob("*.parquet"))
        if "features" in f.as_posix()]
feat_sql = ", ".join("'" + f.as_posix() + "'" for f in feat)
price_files = sorted(Path("data/prices").glob("us_*.parquet"))
price_sql = ", ".join("'" + p.as_posix() + "'" for p in price_files)
con = duckdb.connect()

print("loading episodes...")
ep = con.execute(f"""
WITH flags AS (
  SELECT ticker, issuer_cik, knowledge_day, feature_available_at
  FROM read_parquet([{feat_sql}])
  WHERE is_cluster_buy
    AND knowledge_day BETWEEN DATE '2016-01-01' AND DATE '2026-06-30'
),
lagged AS (
  SELECT *, LAG(knowledge_day) OVER (PARTITION BY issuer_cik
            ORDER BY knowledge_day) AS prev_flag_day
  FROM flags
)
SELECT ticker, issuer_cik, knowledge_day, feature_available_at
FROM lagged
WHERE prev_flag_day IS NULL OR knowledge_day - prev_flag_day > 30
""").fetchdf()
print("episodes:", len(ep))

print("loading prices...")
px = con.execute(f"""
SELECT coin AS ticker, CAST(datetime AS DATE) AS day, close, volume
FROM read_parquet([{price_sql}])
WHERE close > 0
ORDER BY ticker, day
""").fetchdf()
print("price rows:", len(px), "tickers:", px.ticker.nunique())

# neat-ratio split detection on daily returns (vectorised per ticker)
NEAT = np.array([-0.9, -0.8333, -0.8, -0.75, -2/3, -0.5,
                 1.0, 2.0, 3.0, 4.0, 9.0])
def clean_returns(g):
    closes = g["close"].to_numpy(dtype=float)
    vols = g["volume"].to_numpy(dtype=float) if "volume" in g else None
    vals = g["close"].pct_change().to_numpy(dtype=float)
    hit = np.zeros(len(g), dtype=bool)
    ok = ~np.isnan(vals)
    if ok.any():
        v = vals[ok].copy()
        h = np.zeros(len(v), dtype=bool)
        # --- v2: reverse-split candidates ---
        gross = 1.0 + v
        pre_close = np.concatenate([[np.nan], closes[:-1]])[ok]
        ratio = np.round(gross)
        near_int = (ratio >= 3) & (np.abs(gross / ratio - 1.0) < 0.20)
        low_pre = pre_close < 3.0
        if vols is not None:
            vol_s = pd.Series(vols)
            med = vol_s.shift(1).rolling(20, min_periods=5).median()
            med = med.to_numpy()[ok]
            cur_vol = vols[ok]
            no_vol_spike = ~(cur_vol > 3.0 * med)
            no_vol_spike = np.where(np.isnan(med), True, no_vol_spike)
        else:
            no_vol_spike = np.ones(len(v), dtype=bool)
        rev = (gross >= 3.0) & near_int & low_pre & no_vol_spike
        v = np.where(rev, gross / np.where(rev, ratio, 1.0) - 1.0, v)
        h = h | rev
        # --- original neat-ratio (forward splits etc.) ---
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

print("detecting splits...")
px = pd.concat([clean_returns(g) for _, g in px.groupby("ticker", sort=False)],
               ignore_index=True)
print("split-hit days:", int(px.split_hit.sum()))

spy = px[px.ticker == "SPY"].sort_values("day").reset_index(drop=True)
assert len(spy) > 1000, "SPY not found in prices!"
spy_days = spy["day"].to_numpy()
spy_cum = np.cumprod(1 + spy["ret"].fillna(0).to_numpy())

def spy_ret_between(entry_day, exit_day):
    """SPY return from entry close to exit close, by calendar date."""
    si = np.searchsorted(spy_days, entry_day, side="right") - 1
    sj = np.searchsorted(spy_days, exit_day, side="right") - 1
    if si < 0 or sj <= si:
        return None
    return spy_cum[sj] / spy_cum[si] - 1

by_ticker = {t: g.sort_values("day").reset_index(drop=True)
             for t, g in px.groupby("ticker")}

rows = []
excl = {"no_ticker": 0, "no_price": 0, "before_first_bar": 0,
        "stale_entry": 0, "short_window": 0}
for _, e in ep.iterrows():
    t = e["ticker"]
    if pd.isna(t) or t is None:
        excl["no_ticker"] += 1
        continue
    g = by_ticker.get(t)
    if g is None:
        excl["no_price"] += 1
        continue
    avail = pd.Timestamp(e["feature_available_at"])
    if avail.tz is not None:
        avail = avail.tz_localize(None)
    avail_day = np.datetime64(avail.date())
    days = g["day"].to_numpy()
    if avail_day < days[0]:
        excl["before_first_bar"] += 1
        continue
    # entry: first trading day strictly after feature_available_at
    i = np.searchsorted(days, avail_day, side="right")
    if i >= len(g):
        excl["short_window"] += 1
        continue
    if (days[i] - avail_day).astype("timedelta64[D]").astype(int) > 10:
        excl["stale_entry"] += 1
        continue
    if i + 126 >= len(g):
        excl["short_window"] += 1
        continue
    entry_day = days[i]
    # returns AFTER entry close: ret[i+1 .. i+126]
    rets = g["ret"].fillna(0).to_numpy()[i + 1:i + 127]
    cum = np.cumprod(1 + rets)
    out = {"ticker": t, "issuer_cik": e["issuer_cik"],
           "entry_day": entry_day,
           "split_hit": bool(g["split_hit"].to_numpy()[i + 1:i + 127].any())}
    ok = True
    for h in (21, 63, 126):
        sr = spy_ret_between(entry_day, days[i + h])
        if sr is None:
            ok = False
            break
        out[f"excess_{h}"] = (cum[h - 1] - 1) - sr
    if not ok:
        excl["short_window"] += 1
        continue
    rows.append(out)

res = pd.DataFrame(rows)
print("\nexclusions:", excl)
print("analysed episodes:", len(res),
      "| split-hit episodes:", int(res.split_hit.sum()))

def summarise(df, label):
    print(f"\n--- {label} (n={len(df)}) ---")
    for h in (21, 63, 126):
        x = df[f"excess_{h}"].to_numpy()
        issuers = df["issuer_cik"].unique()
        by_iss = {k: df[df.issuer_cik == k][f"excess_{h}"].to_numpy()
                  for k in issuers}
        boots = []
        for _ in range(2000):
            pick = rng.choice(issuers, size=len(issuers), replace=True)
            boots.append(np.concatenate([by_iss[k] for k in pick]).mean())
        lo, hi = np.percentile(boots, [2.5, 97.5])
        print(f"{h:>3}d excess: mean {x.mean()*100:+.2f}%  "
              f"median {np.median(x)*100:+.2f}%  "
              f"hit {(x>0).mean()*100:.1f}%  "
              f"95% CI [{lo*100:+.2f}%, {hi*100:+.2f}%]")

summarise(res, "PRIMARY: split-corrected, all episodes")
summarise(res[~res.split_hit], "SENSITIVITY: excluding split-hit")
res.to_csv("event_study_results.csv", index=False)
print("\nsaved event_study_results.csv -- paste output back")