"""Audit top episodes: raw price path, entry close, biggest jumps.
Question: real moves, or reverse splits / ticker reuse / vendor errors?
Run: python top_episode_audit.py   (paste whole output back)
"""
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

res = pd.read_csv("event_study_results.csv", parse_dates=["entry_day"])
top = res.nlargest(20, "excess_63")
tickers = sorted(top["ticker"].unique())
print("auditing tickers:", tickers)

price_files = sorted(Path("data/prices").glob("us_*.parquet"))
price_sql = ", ".join("'" + p.as_posix() + "'" for p in price_files)
tick_sql = ", ".join("'" + t.replace("'", "''") + "'" for t in tickers)
con = duckdb.connect()
px = con.execute(f"""
SELECT coin AS ticker, CAST(datetime AS DATE) AS day, close, volume
FROM read_parquet([{price_sql}])
WHERE coin IN ({tick_sql}) AND close > 0
ORDER BY ticker, day
""").fetchdf()
px["day"] = pd.to_datetime(px["day"])

for _, e in top.iterrows():
    g = px[px.ticker == e.ticker].reset_index(drop=True)
    entry = pd.Timestamp(e.entry_day)
    i = g.index[g.day == entry]
    if len(i) == 0:
        print(f"\n{e.ticker} entry {entry.date()}: NO BAR ON ENTRY DAY")
        continue
    i = i[0]
    print(f"\n=== {e.ticker} entry {entry.date()} "
          f"63d excess {e.excess_63*100:+.1f}% ===")
    print(f"price span {g.day.iloc[0].date()} .. {g.day.iloc[-1].date()} "
          f"({len(g)} bars)")
    for label, j in [("entry-5", i-5), ("entry", i), ("entry+21", i+21),
                     ("entry+63", i+63), ("entry+126", i+126)]:
        if 0 <= j < len(g):
            print(f"  {label:>9} {g.day.iloc[j].date()} "
                  f"close={g.close.iloc[j]:.4f} vol={g.volume.iloc[j]:,.0f}")
    window = g.iloc[max(0, i-5):i+127].copy()
    window["ret"] = window["close"].pct_change()
    jumps = window.reindex(window["ret"].abs().sort_values(
        ascending=False).index).head(5)
    print("  biggest daily jumps in window:")
    for _, r in jumps.iterrows():
        print(f"    {r.day.date()} ret {r.ret*100:+.1f}% "
              f"close={r.close:.4f} vol={r.volume:,.0f}")

print("\ndone -- paste output back")