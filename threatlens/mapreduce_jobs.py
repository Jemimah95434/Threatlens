"""Three MapReduce jobs, run inside MongoDB with the mapReduce command.

PyMongo 4 removed collection.map_reduce(), so we call db.command() directly.
Reduce output must have the same shape as map output values.
"""
import json
import os
import time

from bson.code import Code

HUMAN_ONLY = {"is_bot": False}


def _mr(db, map_js, reduce_js, out, query=None):
    cmd = {
        "mapReduce": "clean",
        "map": Code(map_js),
        "reduce": Code(reduce_js),
        "out": {"replace": out},
    }
    if query:
        cmd["query"] = query
    t = time.perf_counter()
    db.command(cmd)
    return time.perf_counter() - t


REDUCE_NF = """function(k, v) {
  var o = {n: 0, fail: 0};
  v.forEach(function(x) { o.n += x.n; o.fail += x.fail; });
  return o;
}"""


def job_ip_totals(db):
    """Job 1: per-IP request total and failed-request total (non-bot traffic)."""
    m = "function(){ emit(this.ip, {n:1, fail:(this.status>=400?1:0)}); }"
    return _mr(db, m, REDUCE_NF, "mr_ip_totals", HUMAN_ONLY)


def job_ip_day(db):
    """Job 2: per-IP per 6-hour window totals and failures (non-bot traffic)."""
    m = ("function(){ emit(this.ip + '|' + this.bucket, "
         "{n:1, fail:(this.status>=400?1:0)}); }")
    return _mr(db, m, REDUCE_NF, "mr_ip_day", HUMAN_ONLY)


def job_status_paths(db):
    """Job 3: status-code counts, failing paths, bot vs human (all traffic)."""
    m = """function(){
      emit('status:' + this.status, {n:1});
      emit('bot:' + this.is_bot, {n:1});
      if (this.status >= 400) {
        var p = (this.path || '').split('?')[0].substring(0, 200);
        emit('path:' + p, {n:1});
      }
    }"""
    r = """function(k, v) {
      var o = {n: 0};
      v.forEach(function(x) { o.n += x.n; });
      return o;
    }"""
    return _mr(db, m, r, "mr_status_paths")


def export_summary(db, out_dir="outputs"):
    status, paths, bots = {}, [], {}
    for d in db["mr_status_paths"].find():
        k, n = d["_id"], int(d["value"]["n"])
        if k.startswith("status:"):
            status[k[7:]] = n
        elif k.startswith("path:"):
            paths.append((k[5:], n))
        elif k.startswith("bot:"):
            bots[k[4:]] = n
    paths.sort(key=lambda x: -x[1])
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "summary.json"), "w") as f:
        json.dump({"status": status, "top_failing_paths": paths[:20], "bots": bots}, f, indent=2)


def run(db, out_dir="outputs"):
    t1 = job_ip_totals(db)
    t2 = job_ip_day(db)
    t3 = job_status_paths(db)
    export_summary(db, out_dir)
    print(f"MapReduce done: job1 {t1:.1f}s, job2 {t2:.1f}s, job3 {t3:.1f}s")
