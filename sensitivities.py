"""Preregistered sensitivities:
A) first episode per issuer per year only
B) delisting substitute: episodes whose price series ends within
   63 trading days of entry (and not due to data truncation)
   assigned -30% excess and added back.
Run: python sensitivities.py   (paste whole output back)
"""
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
res = pd.read_csv("event_study_results_v2.csv", parse_dates=["entry_day"])

def summarise(df, label, col="excess_63"):
    x = df[col].to_numpy()
    print(f"{label}: n={len(df)}  mean {x.mean()*100:+.2f}%  "
          f"median {np.median(x)*100:+.2f}%  hit {(x>0).mean()*100:.1f}%")

print("=== A) first episode per issuer per year ===")
summarise(res, "primary all episodes")
first = (res.sort_values("entry_day")
            .groupby([res.issuer_cik, res.entry_day.dt.year], as_index=False)
            .first())
summarise(first, "first per issuer-year")
summarise(first[~first.split_hit], "first per issuer-year, excl split-hit")

print("\n=== B) delisting -30% substitute ===")
feat = [f for f in sorted(Path("data/_hf").rglob("*.parquet"))
        if "features" in f.as_posix()]
feat_sql = ", ".join("'" + f.as_posix() + "'" for f in feat)
price_files = sorted(Path("data/prices").glob("us_*.parquet"))
price_sql = ", ".join("'" + p.as_posix() + "'" for p in price_files)
con = duckdb.connect()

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

px = con.execute(f"""
SELECT coin AS ticker, CAST(datetime AS DATE) AS day
FROM read_parquet([{price_sql}])
ORDER BY ticker, day
""").fetchdf()
days_by_ticker = {t: g["day"].to_numpy()
                  for t, g in px.groupby("ticker")}
data_end = px["day"].max()
print("price data ends:", data_end)

delisted = 0
truncated = 0
for _, e in ep.iterrows():
    t = e["ticker"]
    if pd.isna(t) or t is None or t not in days_by_ticker:
        continue
    days = days_by_ticker[t]
    avail = pd.Timestamp(e["feature_available_at"])
    if avail.tz is not None:
        avail = avail.tz_localize(None)
    avail_day = np.datetime64(avail.date())
    if avail_day < days[0]:
        continue
    i = np.searchsorted(days, avail_day, side="right")
    if i >= len(days):
        continue
    if (days[i] - avail_day).astype("timedelta64[D]").astype(int) > 10:
        continue
    if i + 63 < len(days):
        continue  # full 63d window exists
    # series ends within 63 trading days of entry
    if days[-1] >= np.datetime64("2026-11-01"):
        truncated += 1  # probably just data end, not delisting
    else:
        delisted += 1

print("episodes stopping within 63d, likely delisted:", delisted)
print("episodes stopping near data end (truncation):", truncated)

base = res["excess_63"].to_numpy()
combined = np.concatenate([base, np.full(delisted, -0.30)])
print(f"primary 63d mean: {base.mean()*100:+.2f}% (n={len(base)})")
print(f"with -30% delisting substitute: {combined.mean()*100:+.2f}% "
      f"(n={len(combined)})")
print("\ndone -- paste output back")