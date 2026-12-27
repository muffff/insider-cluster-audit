"""Ticker match rate: cluster episodes vs AlphaPilot price bars.
No returns. Per PREREGISTRATION.md.
"""
from pathlib import Path
import duckdb

feat = [f for f in sorted(Path("data/_hf").rglob("*.parquet"))
        if "features" in f.as_posix()]
feat_sql = ", ".join("'" + f.as_posix() + "'" for f in feat)
price_files = sorted(Path("data/prices").glob("us_*.parquet"))
print("price files:", [p.name for p in price_files])
price_sql = ", ".join("'" + p.as_posix() + "'" for p in price_files)

con = duckdb.connect()

print("\n--- price schema ---")
schema = con.execute(
    f"DESCRIBE SELECT * FROM read_parquet([{price_sql}]) LIMIT 1"
).fetchall()
for row in schema:
    print(row)
cols = [r[0] for r in schema]

# guess ticker/date columns, report if missing instead of crashing
tick_col = next((c for c in ["coin", "symbol", "ticker", "instrument_id", "code"]
                 if c in cols), None)
date_col = next((c for c in ["date", "trade_date", "datetime", "timestamp", "time"]
                 if c in cols), None)
print("guessed ticker col:", tick_col, "| date col:", date_col)
if tick_col is None:
    print("Actual columns:", cols)
    raise SystemExit

print("\n--- price coverage ---")
q = f"""
SELECT COUNT(*) AS rows,
       COUNT(DISTINCT {tick_col}) AS tickers
       {f", MIN({date_col}) AS first_day, MAX({date_col}) AS last_day" if date_col else ""}
FROM read_parquet([{price_sql}])
"""
print(con.execute(q).fetchdf().to_string())

print("\n--- sample price tickers ---")
q = f"SELECT DISTINCT {tick_col} FROM read_parquet([{price_sql}]) LIMIT 10"
print(con.execute(q).fetchdf().to_string())

print("\n--- episode ticker match ---")
q = f"""
WITH flags AS (
  SELECT ticker, issuer_cik, knowledge_day
  FROM read_parquet([{feat_sql}])
  WHERE is_cluster_buy
    AND knowledge_day BETWEEN DATE '2016-01-01' AND DATE '2026-06-30'
),
lagged AS (
  SELECT *,
    LAG(knowledge_day) OVER (PARTITION BY issuer_cik
                             ORDER BY knowledge_day) AS prev_flag_day
  FROM flags
),
episodes AS (
  SELECT * FROM lagged
  WHERE prev_flag_day IS NULL OR knowledge_day - prev_flag_day > 30
),
price_tickers AS (
  SELECT DISTINCT {tick_col} AS pticker
  FROM read_parquet([{price_sql}])
)
SELECT
  COUNT(*) AS episodes,
  SUM(CASE WHEN pticker IS NOT NULL THEN 1 ELSE 0 END) AS matched,
  ROUND(100.0 * AVG(CASE WHEN pticker IS NOT NULL THEN 1 ELSE 0 END), 2)
    AS match_pct
FROM episodes e
LEFT JOIN price_tickers p ON e.ticker = p.pticker
"""
print(con.execute(q).fetchdf().to_string())
print("\nDone -- paste output back. No returns computed.")