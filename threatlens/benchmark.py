import json
import os
import time

from . import mapreduce_jobs


def run(db, out_dir="outputs"):
    mr_s = mapreduce_jobs.job_ip_totals(db)
    mr = {d["_id"]: (int(d["value"]["n"]), int(d["value"]["fail"]))
          for d in db["mr_ip_totals"].find()}
    t = time.perf_counter()
    rows = db["clean"].aggregate(
        [{"$match": {"is_bot": False}},
         {"$group": {"_id": "$ip", "n": {"$sum": 1},
                     "fail": {"$sum": {"$cond": ["$is_fail", 1, 0]}}}}],
        allowDiskUse=True)
    agg = {r["_id"]: (r["n"], r["fail"]) for r in rows}
    agg_s = time.perf_counter() - t
    res = {
        "mapreduce_seconds": round(mr_s, 3),
        "aggregation_seconds": round(agg_s, 3),
        "results_identical": mr == agg,
        "ips": len(agg),
        "note": "MapReduce is deprecated since MongoDB 5.0; $group is the recommended replacement.",
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "benchmark.json"), "w") as f:
        json.dump(res, f, indent=2)
    print("Benchmark:", res)
    return res
