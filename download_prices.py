"""Download AlphaPilot US daily price parquet files 2016-2026.
Direct parquet route (apilot package needs Python 3.12+; we are on 3.10).
Skips files already downloaded, so safe to re-run.
"""
import urllib.request
from pathlib import Path

OUT = Path("data/prices")
OUT.mkdir(parents=True, exist_ok=True)

for year in range(2016, 2027):
    url = f"https://data.alphapilot.tech/kline/1d/us/{year}.parquet"
    dest = OUT / f"us_{year}.parquet"
    if dest.exists() and dest.stat().st_size > 0:
        print(year, "already there, skip")
        continue
    print(year, "downloading...", flush=True)
    try:
        urllib.request.urlretrieve(url, dest)
        print(year, "done", round(dest.stat().st_size / 1e6, 1), "MB")
    except Exception as e:
        print(year, "FAILED:", e)
        if dest.exists():
            dest.unlink()
print("All done.")