"""Sample description only -- no returns. Per PREREGISTRATION.md (46ff671).

Counts cluster episodes 2016-01-01..2026-06-30, excluded future-dated
rows, episodes by year, distinct tickers/issuers.
Episode = first day is_cluster_buy turns true after >=30 days false
for that issuer.
"""
from pathlib import Path
import duckdb

files = sorted(Path("data/_hf").rglob("*.parquet"))
files = [f for f in files if "features" in f.as_posix()]
print("feature files:", len(files))
files_sql = ", ".join("'" + f.as_posix() + "'" for f in files)

con = duckdb.connect()
q = f"""
WITH f AS (
  SELECT ticker, issuer_cik, knowledge_day, is_cluster_buy
  FROM read_parquet([{files_sql}])
),
future AS (
  SELECT COUNT(*) AS future_rows FROM f
  WHERE knowledge_day > DATE '2026-06-30'
),
sample AS (
  SELECT * FROM f
  WHERE knowledge_day BETWEEN DATE '2016-01-01' AND DATE '2026-06-30'
),
flags AS (
  SELECT * FROM sample WHERE is_cluster_buy
),
lagged AS (
  SELECT *,
    LAG(knowledge_day) OVER (PARTITION BY issuer_cik
                             ORDER BY knowledge_day) AS prev_flag_day
  FROM flags
),
episodes AS (
  SELECT * FROM lagged
  WHERE prev_flag_day IS NULL
     OR knowledge_day - prev_flag_day > 30
)
SELECT
  (SELECT future_rows FROM future) AS excluded_future_rows,
  (SELECT COUNT(*) FROM sample) AS sample_rows,
  (SELECT COUNT(*) FROM flags) AS flag_rows_in_sample,
  (SELECT COUNT(*) FROM episodes) AS episodes,
  (SELECT COUNT(DISTINCT ticker) FROM episodes) AS episode_tickers,
  (SELECT COUNT(DISTINCT issuer_cik) FROM episodes) AS episode_issuers
"""
print(con.execute(q).fetchdf().to_string())

q2 = f"""
WITH flags AS (
  SELECT ticker, issuer_cik, knowledge_day
  FROM read_parquet([{files_sql}])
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
  WHERE prev_flag_day IS NULL
     OR knowledge_day - prev_flag_day > 30
)
SELECT EXTRACT(YEAR FROM knowledge_day) AS year, COUNT(*) AS episodes
FROM episodes GROUP BY year ORDER BY year
"""
print(con.execute(q2).fetchdf().to_string())
print("Done -- paste output back. No returns computed.")