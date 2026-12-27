"""Distribution audit of event_study_results.csv.
Question: is the positive mean broad-based, or driven by a few
extreme winners? No new return computation; reads saved results.
Run: python distribution_audit.py   (paste whole output back)
"""
import numpy as np
import pandas as pd

res = pd.read_csv("event_study_results_v2.csv", parse_dates=["entry_day"])
print("episodes:", len(res))

for h in (21, 63, 126):
    x = res[f"excess_{h}"].to_numpy()
    qs = np.percentile(x, [1, 5, 10, 25, 50, 75, 90, 95, 99])
    print(f"\n=== {h}d excess return distribution ===")
    print("quantiles %: " + "  ".join(
        f"p{int(p)}={q*100:+.1f}" for p, q in
        zip([1, 5, 10, 25, 50, 75, 90, 95, 99], qs)))
    print(f"mean {x.mean()*100:+.2f}%  sd {x.std(ddof=1)*100:.1f}%  "
          f"min {x.min()*100:+.1f}%  max {x.max()*100:+.1f}%")
    # winsorised + trimmed means
    lo, hi = np.percentile(x, [1, 99])
    wins = np.clip(x, lo, hi)
    trim = x[(x >= lo) & (x <= hi)]
    print(f"winsorised(1/99) mean {wins.mean()*100:+.2f}%  "
          f"trimmed(1/99) mean {trim.mean()*100:+.2f}%")
    # contribution concentration
    order = np.sort(x)[::-1]
    total = x.sum()
    for k in (10, 50, 100):
        print(f"top {k} episodes contribute "
              f"{order[:k].sum()/total*100:.0f}% of total excess sum")
    top1 = order[:max(1, len(x)//100)]
    print(f"top 1% ({len(top1)} eps) contribute "
          f"{top1.sum()/total*100:.0f}% of total; "
          f"mean excl. top 1%: {order[len(top1):].mean()*100:+.2f}%")
    print(f"share of episodes > +50%: {(x > 0.5).mean()*100:.1f}%  "
          f"> +100%: {(x > 1.0).mean()*100:.1f}%  "
          f"< -50%: {(x < -0.5).mean()*100:.1f}%")

print("\n=== top 15 episodes by 63d excess ===")
top = res.nlargest(15, "excess_63")[
    ["ticker", "entry_day", "excess_21", "excess_63", "excess_126",
     "split_hit"]]
for _, r in top.iterrows():
    print(f"{r.ticker:>8}  {str(r.entry_day.date())}  "
          f"21d {r.excess_21*100:+8.1f}%  63d {r.excess_63*100:+8.1f}%  "
          f"126d {r.excess_126*100:+8.1f}%  split_hit={r.split_hit}")

print("\n=== bottom 10 episodes by 63d excess ===")
bot = res.nsmallest(10, "excess_63")[
    ["ticker", "entry_day", "excess_63", "split_hit"]]
for _, r in bot.iterrows():
    print(f"{r.ticker:>8}  {str(r.entry_day.date())}  "
          f"63d {r.excess_63*100:+8.1f}%  split_hit={r.split_hit}")

print("\n=== 63d by entry year ===")
res["year"] = res["entry_day"].dt.year
g = res.groupby("year")["excess_63"].agg(
    n="count", mean="mean", median="median",
    hit=lambda s: (s > 0).mean())
for y, r in g.iterrows():
    print(f"{y}: n={int(r.n):>5}  mean {r['mean']*100:+6.2f}%  "
          f"median {r['median']*100:+6.2f}%  hit {r.hit*100:.1f}%")

print("\ndone -- paste output back")