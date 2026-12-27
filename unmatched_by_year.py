"""Unmatched-episode diagnostics + price-availability-at-event check.

Prepared 2026-12-23 for the 2026-12-26 session. NO returns computed.
Follows PREREGISTRATION.md (root commit 46ff671): report ticker match
rate by year before analysis. Also checks a gap in match_rate.py:
a ticker existing somewhere in the price files is not the same as
having a price bar around the episode date.

Run from the insider-cluster-audit folder:  python unmatched_by_year.py
Paste the whole output back.
"""
from pathlib import Path
import duckdb

feat = [f for f in sorted(Path("data/_hf").rglob("*.parquet"))
        if "features" in f.as_posix()]
feat_sql = ", ".join("'" + f.as_posix() + "'" for f in feat)
price_files = sorted(Path("data/prices").glob("us_*.parquet"))
price_sql = ", ".join("'" + p.as_posix() + "'" for p in price_files)
print("feature files:", len(feat), "| price files:", len(price_files))

con = duckdb.connect()

EPISODES = f"""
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
price_span AS (
  SELECT coin AS pticker,
         MIN(CAST(datetime AS DATE)) AS first_bar,
         MAX(CAST(datetime AS DATE)) AS last_bar,
         COUNT(*) AS bars
  FROM read_parquet([{price_sql}])
  GROUP BY coin
)
"""

print("\n--- 1. match rate by year ---")
q = EPISODES + """
SELECT YEAR(e.knowledge_day) AS year,
       COUNT(*) AS episodes,
       SUM(CASE WHEN p.pticker IS NOT NULL THEN 1 ELSE 0 END) AS matched,
       ROUND(100.0 * AVG(CASE WHEN p.pticker IS NOT NULL
                              THEN 1 ELSE 0 END), 2) AS match_pct
FROM episodes e
LEFT JOIN price_span p ON e.ticker = p.pticker
GROUP BY year ORDER BY year
"""
print(con.execute(q).fetchdf().to_string())

print("\n--- 2. matched ticker, but no price bar covering the episode? ---")
q = EPISODES + """
SELECT
  COUNT(*) AS matched_episodes,
  SUM(CASE WHEN e.knowledge_day < p.first_bar THEN 1 ELSE 0 END)
    AS before_first_bar,
  SUM(CASE WHEN e.knowledge_day > p.last_bar THEN 1 ELSE 0 END)
    AS after_last_bar,
  SUM(CASE WHEN e.knowledge_day BETWEEN p.first_bar AND p.last_bar
           THEN 1 ELSE 0 END) AS within_price_span
FROM episodes e
JOIN price_span p ON e.ticker = p.pticker
"""
print(con.execute(q).fetchdf().to_string())

print("\n--- 3. unmatched episodes: how concentrated? ---")
q = EPISODES + """
, unmatched AS (
  SELECT e.* FROM episodes e
  LEFT JOIN price_span p ON e.ticker = p.pticker
  WHERE p.pticker IS NULL
)
SELECT COUNT(*) AS unmatched_episodes,
       COUNT(DISTINCT ticker) AS unmatched_tickers,
       COUNT(DISTINCT issuer_cik) AS unmatched_issuers
FROM unmatched
"""
print(con.execute(q).fetchdf().to_string())

q = EPISODES + """
, unmatched AS (
  SELECT e.* FROM episodes e
  LEFT JOIN price_span p ON e.ticker = p.pticker
  WHERE p.pticker IS NULL
)
SELECT ticker, COUNT(*) AS episodes,
       MIN(knowledge_day) AS first_episode,
       MAX(knowledge_day) AS last_episode
FROM unmatched
GROUP BY ticker ORDER BY episodes DESC, ticker LIMIT 20
"""
print(con.execute(q).fetchdf().to_string())

print("\n--- 4. would punctuation normalisation rescue any? ---")
q = EPISODES + """
, norm_price AS (
  SELECT DISTINCT REPLACE(REPLACE(UPPER(pticker), '.', '-'), '/', '-')
         AS nticker
  FROM price_span
),
unmatched AS (
  SELECT e.* FROM episodes e
  LEFT JOIN price_span p ON e.ticker = p.pticker
  WHERE p.pticker IS NULL
)
SELECT COUNT(*) AS unmatched_episodes,
       SUM(CASE WHEN n.nticker IS NOT NULL THEN 1 ELSE 0 END)
         AS rescued_by_normalisation
FROM unmatched u
LEFT JOIN norm_price n
  ON REPLACE(REPLACE(UPPER(u.ticker), '.', '-'), '/', '-') = n.nticker
"""
print(con.execute(q).fetchdf().to_string())

q = EPISODES + """
, norm_price AS (
  SELECT DISTINCT REPLACE(REPLACE(UPPER(pticker), '.', '-'), '/', '-')
         AS nticker, pticker
  FROM price_span
),
unmatched AS (
  SELECT e.* FROM episodes e
  LEFT JOIN price_span p ON e.ticker = p.pticker
  WHERE p.pticker IS NULL
)
SELECT DISTINCT u.ticker AS insider_ticker, n.pticker AS price_ticker
FROM unmatched u
JOIN norm_price n
  ON REPLACE(REPLACE(UPPER(u.ticker), '.', '-'), '/', '-') = n.nticker
LIMIT 20
"""
print(con.execute(q).fetchdf().to_string())

print("\n--- 5. unmatched ticker shape (OTC hint) ---")
q = EPISODES + """
, unmatched AS (
  SELECT e.* FROM episodes e
  LEFT JOIN price_span p ON e.ticker = p.pticker
  WHERE p.pticker IS NULL
)
SELECT
  COUNT(*) AS unmatched_episodes,
  SUM(CASE WHEN LENGTH(ticker) = 5
            AND RIGHT(ticker, 1) IN ('F', 'Y') THEN 1 ELSE 0 END)
    AS five_letter_ending_F_or_Y,
  SUM(CASE WHEN ticker NOT SIMILAR TO '[A-Z]+' THEN 1 ELSE 0 END)
    AS contains_non_letters,
  ROUND(AVG(LENGTH(ticker)), 2) AS avg_ticker_length
FROM unmatched
"""
print(con.execute(q).fetchdf().to_string())

print("\nDone -- paste output back. No returns computed.")