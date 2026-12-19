import argparse

from . import config


def get_db():
    from pymongo import MongoClient
    c = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=5000)
    c.admin.command("ping")
    return c[config.DB_NAME]


def main():
    p = argparse.ArgumentParser(prog="threatlens")
    p.add_argument("command", choices=["ingest", "clean", "mapreduce", "benchmark", "analyze", "all"])
    p.add_argument("--log", help="path to access log (needed for ingest / all)")
    p.add_argument("--out", default=config.OUT_DIR)
    p.add_argument("--threshold", type=int, default=config.BAD_THRESHOLD)
    a = p.parse_args()
    db = get_db()
    from . import ingest, clean, mapreduce_jobs, benchmark, analysis
    cmds = [a.command] if a.command != "all" else ["ingest", "clean", "mapreduce", "benchmark", "analyze"]
    for c in cmds:
        print(f"\n=== {c} ===")
        if c == "ingest":
            if not a.log:
                p.error("--log is required for ingest")
            ingest.run(db, a.log)
        elif c == "clean":
            clean.run(db, a.out)
        elif c == "mapreduce":
            mapreduce_jobs.run(db, a.out)
        elif c == "benchmark":
            benchmark.run(db, a.out)
        elif c == "analyze":
            analysis.run(db, a.out, a.threshold, config.TRAIN_FRACTION)


if __name__ == "__main__":
    main()
