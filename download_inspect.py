"""Step 4 (tonight): download + inspect the insider dataset. No analysis yet.

Run from the insider-cluster-audit folder with the venv active:
    python download_inspect.py

What it does:
1. Lists the files in ZipLime/insider-trading with sizes (so nothing huge
   downloads by surprise).
2. Downloads ONLY the `features` config parquet files into data/features/
   (daily aggregates incl. cluster-buying inputs -- much smaller than the
   9.87M-row transactions table, which we do not need tonight).
3. Prints the columns, row count, date range, and how many rows have
   is_cluster_buy = True, so we can sanity-check before preregistration.

Paste the full output back to Muse.
"""

from pathlib import Path

from huggingface_hub import HfApi, hf_hub_download

REPO = "ZipLime/insider-trading"
DATA_DIR = Path("data/features")
DATA_DIR.mkdir(parents=True, exist_ok=True)

api = HfApi()
info = api.dataset_info(REPO, files_metadata=True)

print(f"Dataset: {REPO}")
print(f"Revision (pin this in preregistration): {info.sha}")
print("\nFiles (parquet only):")
parquet_files = []
for f in info.siblings:
    if f.rfilename.endswith(".parquet"):
        size_mb = (f.size or 0) / 1e6
        print(f"  {f.rfilename}  ({size_mb:.1f} MB)")
        parquet_files.append(f.rfilename)

feature_files = [f for f in parquet_files if "/features/" in f or f.startswith("data/features")]
if not feature_files:
    print("\nNo features parquet found -- paste this output to Muse before downloading anything else.")
    raise SystemExit

total_mb = sum(
    (f.size or 0) for f in info.siblings if f.rfilename in feature_files
) / 1e6
print(f"\nDownloading {len(feature_files)} features file(s), {total_mb:.1f} MB total...")
local_paths = []
for fname in feature_files:
    path = hf_hub_download(REPO, fname, repo_type="dataset", local_dir="data/_hf")
    local_paths.append(path)
    print(f"  done: {fname}")

import duckdb

con = duckdb.connect()
# Windows paths contain backslashes; use POSIX form inside SQL strings.
files_sql = ", ".join(
    "'" + Path(p).as_posix().replace("'", "''") + "'" for p in local_paths
)
print("\n--- Schema ---")
schema = con.execute(
    f"DESCRIBE SELECT * FROM read_parquet([{files_sql}])"
).fetchall()
for row in schema:
    print(row)
cols = [r[0] for r in schema]

print("\n--- Row count / date range / cluster rows ---")
# Do not assume column names: report what is actually there instead of crashing.
date_col = next(
    (c for c in ["knowledge_day", "knowledge_date", "feature_available_at", "date"]
     if c in cols),
    None,
)
selects = ["COUNT(*) AS rows"]
if date_col:
    selects += [f"MIN({date_col}) AS first_day", f"MAX({date_col}) AS last_day"]
if "is_cluster_buy" in cols:
    selects.append(
        "SUM(CASE WHEN is_cluster_buy THEN 1 ELSE 0 END) AS cluster_buy_rows"
    )
q = f"SELECT {', '.join(selects)} FROM read_parquet([{files_sql}])"
print(con.execute(q).fetchdf().to_string())
if date_col is None or "is_cluster_buy" not in cols:
    print("Note: expected date/is_cluster_buy column missing; actual columns:", cols)

print("\n--- First 5 cluster-buy rows (key columns if present) ---")
wanted = [c for c in ["ticker", "issuer_cik", "knowledge_day", "feature_available_at",
                      "is_cluster_buy"] if c in cols]
if wanted and "is_cluster_buy" in cols:
    q2 = f"SELECT {', '.join(wanted)} FROM read_parquet([{files_sql}]) WHERE is_cluster_buy LIMIT 5"
    print(con.execute(q2).fetchdf().to_string())
else:
    print("Expected columns not found; actual columns:", cols)

print("\nDone. Paste everything above back to Muse -- no analysis run yet.")