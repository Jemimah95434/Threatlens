import math

import pandas as pd

from threatlens import analysis as A


def make_df():
    rows = []
    days = [f"2024-01-{d:02d}" for d in range(1, 11)]
    for i in range(30):          # constant attackers
        for d in days:
            rows.append((f"c{i}", d, 8))
    for i in range(30):          # one-day burst, then quiet
        rows.append((f"b{i}", days[1], 60))
    for i in range(40):          # noise: small random failures early only
        rows.append((f"n{i}", days[i % 5], 1))
    return pd.DataFrame(rows, columns=["ip", "win", "fail"])


def test_decay_formula():
    df = pd.DataFrame([("a", "2024-01-01", 10), ("a", "2024-01-03", 10)], columns=["ip", "win", "fail"])
    s = A.decayed_scores(df, ["2024-01-01", "2024-01-02", "2024-01-03"], 0.5)
    assert math.isclose(s["a"], 10 * math.exp(-1.0) + 10, rel_tol=1e-9)


def test_decay_zero_is_plain_sum():
    df = make_df()
    days = sorted(df["win"].unique())
    s = A.decayed_scores(df, days[:6], 0.0)
    assert s["c0"] == 8 * 6


def test_auc_values():
    assert A.auc([1, 2, 3, 4], [0, 0, 1, 1]) == 1.0
    assert A.auc([4, 3, 2, 1], [0, 0, 1, 1]) == 0.0
    assert A.auc([1, 1, 1, 1], [0, 0, 1, 1]) == 0.5
    assert math.isnan(A.auc([1, 2], [1, 1]))


def test_precision_at_k():
    assert A.precision_at_k([9, 8, 1, 0], [1, 0, 1, 0], 2) == 0.5


def test_split_needs_5_days():
    try:
        A.split_days(["a", "b", "c"])
        assert False
    except ValueError:
        pass
    tr, te = A.split_days([f"d{i}" for i in range(10)])
    assert len(tr) == 6 and len(te) == 4


def test_classify_types():
    df = make_df()
    train, _ = A.split_days(sorted(df["win"].unique()))
    t = A.classify(df, train)
    assert t["c0"] == "constant" and t["b0"] == "burst"


def test_evaluate_runs_and_is_sane():
    df = make_df()
    res = A.evaluate(df, threshold=10)
    m = res["metrics"]
    assert set(m) == {"no_decay", "global_decay", "per_type_decay", "baseline_last_window"}
    for v in m.values():
        assert 0.0 <= v["auc"] <= 1.0
    assert res["meta"]["bad_ips"] == 30  # only the constant attackers continue
    # old one-day bursts outscore steady attackers without decay; decay fixes that
    assert m["per_type_decay"]["auc"] > m["no_decay"]["auc"]
    assert (res["scores"]["score_per_type_decay"].diff().dropna() <= 1e-9).all()


def test_no_leakage_scores_use_train_only():
    df = make_df()
    res = A.evaluate(df, threshold=10)
    train = res["meta"]["train_windows"]
    for ip, tf in zip(res["scores"]["ip"], res["scores"]["train_failures"]):
        assert tf == df[(df.ip == ip) & df.win.isin(train)]["fail"].sum()
