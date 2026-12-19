"""End-to-end test against a real MongoDB. Skipped if no server is running.
Uses a throw-away database 'threatlens_test'."""
import os
import subprocess
import sys

import pytest

pymongo = pytest.importorskip("pymongo")

try:
    client = pymongo.MongoClient(os.environ.get("MONGO_URI", "mongodb://localhost:27017"),
                                 serverSelectionTimeoutMS=1500)
    client.admin.command("ping")
except Exception:  # noqa
    pytest.skip("MongoDB not reachable", allow_module_level=True)

from threatlens import ingest, clean, mapreduce_jobs, benchmark, analysis  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(__file__))


def test_pipeline(tmp_path):
    log = str(tmp_path / "fake.log")
    subprocess.check_call([sys.executable, os.path.join(ROOT, "tools", "make_fake_log.py"), log, "200"])
    db = client["threatlens_test"]
    out = str(tmp_path / "out")
    try:
        ingest.run(db, log)
        rep = clean.run(db, out)
        assert rep["unparsable_dropped"] == 1 and rep["duplicates_dropped"] == 1
        mapreduce_jobs.run(db, out)
        b = benchmark.run(db, out)
        assert b["results_identical"] is True
        res = analysis.run(db, out, threshold=10)
        assert res["metrics"]["per_type_decay"]["auc"] > 0.5
        assert os.path.exists(os.path.join(out, "charts", "1_top_suspicious_ips.png"))
    finally:
        client.drop_database("threatlens_test")
