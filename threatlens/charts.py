import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

COLORS = {"burst": "#e4572e", "constant": "#2e86ab", "intermittent": "#f3a712"}


def make_charts(res, fail_df, out_dir="outputs"):
    d = os.path.join(out_dir, "charts")
    os.makedirs(d, exist_ok=True)
    sc, met, meta = res["scores"], res["metrics"], res["meta"]

    # 1. Top suspicious IPs
    top = sc.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(top["ip"], top["score_per_type_decay"], color=[COLORS[t] for t in top["type"]])
    ax.set_xlabel("Decay-weighted failure score (training days)")
    ax.set_title("Top 15 suspicious IPs (colour = behaviour type)")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in COLORS.values()]
    ax.legend(handles, COLORS.keys(), loc="lower right")
    fig.tight_layout(); fig.savefig(os.path.join(d, "1_top_suspicious_ips.png"), dpi=130); plt.close(fig)

    # 2. precision@k by method
    names = list(met.keys())
    ks = [10, 50, 100]
    x = np.arange(len(ks)); w = 0.8 / len(names)
    fig, ax = plt.subplots(figsize=(9, 5))
    for i, n in enumerate(names):
        vals = [met[n][f"precision@{k}"] for k in ks]
        ax.bar(x + i * w, vals, w, label=n)
    ax.axhline(meta["base_rate"], color="gray", ls="--", label="random (base rate)")
    ax.set_xticks(x + w * (len(names) - 1) / 2)
    ax.set_xticklabels([f"top {k}" for k in ks])
    ax.set_ylabel("Precision"); ax.set_ylim(0, 1.05)
    ax.set_title("Precision@k on held-out later days"); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(d, "2_precision_at_k.png"), dpi=130); plt.close(fig)

    # 3. behaviour-type timelines
    days = sorted(fail_df["win"].unique())
    tmap = sc.set_index("ip")["type"]
    sub = fail_df[fail_df["ip"].isin(tmap.index)].copy()
    sub["type"] = sub["ip"].map(tmap)
    fig, ax = plt.subplots(figsize=(10, 5))
    for t, c in COLORS.items():
        n_ips = max(1, int((tmap == t).sum()))
        s = sub[sub["type"] == t].groupby("win")["fail"].sum().reindex(days).fillna(0) / n_ips
        ax.plot(range(len(days)), s.values, marker="o", color=c, label=f"{t} ({n_ips} IPs)")
    split = days.index(meta["test_windows"][0])
    ax.axvline(split - 0.5, color="gray", ls="--"); ax.text(split - 0.4, ax.get_ylim()[1] * 0.95, "test →", color="gray")
    ax.set_xticks(range(len(days))); ax.set_xticklabels([x[5:] for x in days], rotation=60, fontsize=8)
    ax.set_ylabel("Mean failed requests per IP"); ax.set_title("Behaviour-type timelines")
    ax.legend()
    fig.tight_layout(); fig.savefig(os.path.join(d, "3_behaviour_timelines.png"), dpi=130); plt.close(fig)
