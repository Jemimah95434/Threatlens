"""Behaviour types, decay weighting and fair evaluation.

Time split: early days = training, later days = testing. Everything used to
score or to pick decay speeds comes from training days only.
"""
import json
import math
import os

import numpy as np
import pandas as pd

LAMBDAS = [0.0, 0.1, 0.25, 0.5, 1.0, 2.0, 4.0]  # per day of age
TYPES = ("burst", "constant", "intermittent")
KS = (10, 50, 100)


def load_ip_day(db):
    """Read MapReduce job-2 output (_id = 'ip|6-hour window') into a DataFrame."""
    rows = []
    for d in db["mr_ip_day"].find():
        ip, day = d["_id"].rsplit("|", 1)
        rows.append((ip, day, int(d["value"]["n"]), int(d["value"]["fail"])))
    return pd.DataFrame(rows, columns=["ip", "win", "n", "fail"])


def split_days(days, train_fraction=0.6):
    days = sorted(set(days))
    d = len(days)
    if d < 5:
        raise ValueError(f"Need at least 5 distinct 6-hour windows, found {d}.")
    k = int(round(d * train_fraction))
    k = max(3, min(k, d - 2))
    return days[:k], days[k:]


def classify(fail_df, train_days):
    """burst / constant / intermittent, from failures in train_days only."""
    sub = fail_df[fail_df["win"].isin(train_days) & (fail_df["fail"] > 0)]
    g = sub.groupby("ip")["win"].nunique()
    ratio = g / len(train_days)
    types = pd.Series("intermittent", index=g.index, dtype=object)
    types[(g <= 1) | (ratio <= 0.25)] = "burst"
    types[(ratio >= 0.6) & (g > 1)] = "constant"
    return types


def decayed_scores(fail_df, days, lam, types=None):
    """sum of failures * exp(-lam * age_in_days). lam: float or {type: float}."""
    sub = fail_df[fail_df["win"].isin(days) & (fail_df["fail"] > 0)].copy()
    if sub.empty:
        return pd.Series(dtype=float)
    ref = pd.Timestamp(sorted(days)[-1])
    age = (ref - pd.to_datetime(sub["win"])).dt.total_seconds() / 86400.0
    if isinstance(lam, dict):
        l = sub["ip"].map(types).map(lam).fillna(0.0)
    else:
        l = lam
    sub["w"] = sub["fail"] * np.exp(-l * age)
    return sub.groupby("ip")["w"].sum()


def auc(scores, labels):
    s = pd.Series(np.asarray(scores, dtype=float))
    y = np.asarray(labels).astype(bool)
    pos, neg = int(y.sum()), int((~y).sum())
    if pos == 0 or neg == 0:
        return float("nan")
    r = s.rank(method="average").values
    return float((r[y].sum() - pos * (pos + 1) / 2) / (pos * neg))


def precision_at_k(scores, labels, k):
    s = np.asarray(scores, dtype=float)
    y = np.asarray(labels).astype(bool)
    k = min(k, len(s))
    if k == 0:
        return float("nan")
    order = np.argsort(-s, kind="stable")[:k]
    return float(y[order].mean())


def fit_lambdas(fail_df, train_days, threshold, n_test_days):
    """Pick decay speed per type using ONLY the training window.

    Inner split: scores from the early part of training, labels from the last
    part of training. Returns ({type: lam}, global_lam).
    """
    nv = max(1, int(round(len(train_days) * 0.33)))
    early, val = train_days[:-nv], train_days[-nv:]
    types = classify(fail_df, early)
    if types.empty:
        return {t: 0.0 for t in TYPES}, 0.0
    thr = max(1, math.ceil(threshold * len(val) / max(1, n_test_days)))
    vf = (fail_df[fail_df["win"].isin(val)].groupby("ip")["fail"].sum()
          .reindex(types.index).fillna(0))
    labels = (vf >= thr)

    def best(ips, typemap):
        if len(ips) < 5 or labels[ips].nunique() < 2:
            return None
        best_l, best_a = 0.0, -1.0
        for lam in LAMBDAS:
            sc = decayed_scores(fail_df, early, lam).reindex(ips).fillna(0)
            a = auc(sc.values, labels[ips].values)
            if not math.isnan(a) and a > best_a + 1e-12:
                best_l, best_a = lam, a
        return best_l

    glob = best(list(types.index), None)
    glob = 0.0 if glob is None else glob
    per = {}
    for t in TYPES:
        ips = list(types.index[types == t])
        b = best(ips, types)
        per[t] = glob if b is None else b
    return per, glob


def evaluate(fail_df, threshold=10, train_fraction=0.6):
    """Full fair evaluation. fail_df columns: ip, day, fail (per IP per day)."""
    days = sorted(fail_df["win"].unique())
    train, test = split_days(days, train_fraction)
    lam_type, lam_glob = fit_lambdas(fail_df, train, threshold, len(test))
    types = classify(fail_df, train)
    cand = types.index
    test_f = (fail_df[fail_df["win"].isin(test)].groupby("ip")["fail"].sum()
              .reindex(cand).fillna(0))
    labels = (test_f >= threshold)

    methods = {
        "no_decay": decayed_scores(fail_df, train, 0.0),
        "global_decay": decayed_scores(fail_df, train, lam_glob),
        "per_type_decay": decayed_scores(fail_df, train, lam_type, types),
        "baseline_last_window": decayed_scores(fail_df, [train[-1]], 0.0),
    }
    scores = pd.DataFrame({"ip": cand, "type": types.values})
    metrics = {}
    for name, s in methods.items():
        v = s.reindex(cand).fillna(0).values
        scores[f"score_{name}"] = v
        m = {"auc": auc(v, labels.values)}
        for k in KS:
            m[f"precision@{k}"] = precision_at_k(v, labels.values, k)
        metrics[name] = m
    scores["train_failures"] = (fail_df[fail_df["win"].isin(train)]
                                .groupby("ip")["fail"].sum().reindex(cand).fillna(0).astype(int).values)
    scores["test_failures"] = test_f.astype(int).values
    scores["bad"] = labels.values
    pct = scores["score_per_type_decay"].rank(pct=True)
    scores["tier"] = np.where(pct >= 0.9, "High", np.where(pct >= 0.7, "Medium", "Low"))
    scores = scores.sort_values("score_per_type_decay", ascending=False).reset_index(drop=True)
    meta = {
        "train_windows": train, "test_windows": test, "threshold": threshold,
        "lambda_global": lam_glob, "lambda_per_type": lam_type,
        "candidates": int(len(cand)), "bad_ips": int(labels.sum()),
        "base_rate": float(labels.mean()) if len(cand) else float("nan"),
        "type_counts": {t: int((types == t).sum()) for t in TYPES},
    }
    a = {k: (-1 if math.isnan(v["auc"]) else v["auc"]) for k, v in metrics.items()}
    top = max(a.values())
    winners = [k for k, v in a.items() if abs(v - top) < 1e-9]
    meta["best_by_auc"] = winners[0] if len(winners) == 1 else "tie: " + ", ".join(winners)
    return {"scores": scores, "metrics": metrics, "meta": meta}


def save_outputs(res, fail_df, out_dir="outputs"):
    os.makedirs(out_dir, exist_ok=True)
    res["scores"].to_csv(os.path.join(out_dir, "scores.csv"), index=False)
    cand = set(res["scores"]["ip"])
    fail_df[fail_df["ip"].isin(cand) & (fail_df["fail"] > 0)][["ip", "win", "fail"]] \
        .to_csv(os.path.join(out_dir, "ip_day_fail.csv"), index=False)
    with open(os.path.join(out_dir, "metrics.json"), "w") as f:
        json.dump({"metrics": res["metrics"], "meta": res["meta"]}, f, indent=2)


def run(db, out_dir="outputs", threshold=10, train_fraction=0.6):
    from . import charts
    df = load_ip_day(db)
    res = evaluate(df, threshold, train_fraction)
    save_outputs(res, df, out_dir)
    charts.make_charts(res, df, out_dir)
    print(json.dumps({"metrics": res["metrics"], "meta": res["meta"]}, indent=2))
    return res
