"""Figures for README. Run: python figures.py"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

cluster = pd.read_csv("event_study_results_v2.csv", parse_dates=["entry_day"])
single = pd.read_csv("h2_single_results.csv", parse_dates=["entry_day"])
rng = np.random.default_rng(42)

def boot_ci(df, col):
    issuers = df["issuer_cik"].unique()
    by_iss = {k: df[df.issuer_cik == k][col].to_numpy() for k in issuers}
    boots = []
    for _ in range(2000):
        pick = rng.choice(issuers, size=len(issuers), replace=True)
        boots.append(np.concatenate([by_iss[k] for k in pick]).mean())
    return np.percentile(boots, [2.5, 97.5]) * 100

# Fig 1: cluster vs single by horizon
horizons = [21, 63, 126]
fig, ax = plt.subplots(figsize=(7, 4.2))
for j, (df, label, color) in enumerate([
        (cluster, "Cluster (>=3 insiders)", "#c0392b"),
        (single, "Single insider", "#7f8c8d")]):
    means, los, his = [], [], []
    for h in horizons:
        m = df[f"excess_{h}"].mean() * 100
        lo, hi = boot_ci(df, f"excess_{h}")
        means.append(m); los.append(m - lo); his.append(hi - m)
    x = np.arange(len(horizons)) + (j - 0.5) * 0.22
    ax.errorbar(x, means, yerr=[los, his], fmt="o", capsize=4,
                label=label, color=color)
ax.axhline(0, color="black", lw=0.8)
ax.set_xticks(range(len(horizons)))
ax.set_xticklabels(["21d", "63d (primary)", "126d"])
ax.set_ylabel("Mean excess return vs SPY (%)")
ax.set_title("Cluster buying vs single-insider buying")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig("fig1_cluster_vs_single.png", dpi=200)
plt.close(fig)

# Fig 2: distribution of 63d excess, clipped for readability
x = cluster["excess_63"].to_numpy() * 100
fig, ax = plt.subplots(figsize=(7, 4.2))
ax.hist(np.clip(x, -80, 150), bins=80, color="#c0392b", alpha=0.75)
ax.axvline(0, color="black", lw=0.8)
ax.axvline(np.median(x), color="#2c3e50", ls="--",
           label=f"Median {np.median(x):.1f}%")
ax.axvline(x.mean(), color="#e67e22", ls="-",
           label=f"Mean {x.mean():.1f}%")
ax.set_xlabel("63d excess return vs SPY (%, clipped at -80/+150)")
ax.set_ylabel("Episodes")
ax.set_title("Most episodes underperform; the mean lives in the right tail")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig("fig2_distribution.png", dpi=200)
plt.close(fig)

# Fig 3: by entry year
g = cluster.groupby(cluster.entry_day.dt.year)["excess_63"]
years = g.mean().index.to_numpy()
fig, ax = plt.subplots(figsize=(7, 4.2))
ax.bar(years - 0.2, g.mean().to_numpy() * 100, width=0.4,
       label="Mean", color="#c0392b")
ax.bar(years + 0.2, g.median().to_numpy() * 100, width=0.4,
       label="Median", color="#2c3e50")
ax.axhline(0, color="black", lw=0.8)
ax.set_xlabel("Entry year")
ax.set_ylabel("63d excess return (%)")
ax.set_title("63d excess by entry year: mean positive in 6 of 11 years")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig("fig3_by_year.png", dpi=200)
plt.close(fig)

print("saved fig1_cluster_vs_single.png, fig2_distribution.png, "
      "fig3_by_year.png -- paste output back")