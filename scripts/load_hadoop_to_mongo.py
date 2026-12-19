"""Load Hadoop streaming output into the dedicated MongoDB summary collection."""

from __future__ import annotations

import argparse
from pathlib import Path

from pymongo import MongoClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = PROJECT_ROOT / "hadoop" / "output_local" / "ip_summary"


def load_output(output_dir: Path, mongo_uri: str, database: str) -> int:
    files = sorted(output_dir.glob("part-*"))
    if not files:
        raise FileNotFoundError(f"No Hadoop part-* files found in {output_dir}")

    documents = []
    for path in files:
        with path.open("r", encoding="utf-8") as output_file:
            for line_number, line in enumerate(output_file, 1):
                fields = line.rstrip("\n").split("\t")
                if len(fields) != 3:
                    raise ValueError(f"Invalid Hadoop record at {path}:{line_number}")
                ip, total, failed = fields
                documents.append({
                    "_id": ip,
                    "ip": ip,
                    "total_requests": int(total),
                    "failed_requests": int(failed),
                    "source": "hadoop",
                })

    with MongoClient(mongo_uri) as client:
        collection = client[database]["hadoop_ip_summary"]
        collection.drop()
        if documents:
            collection.insert_many(documents, ordered=False)
        collection.create_index("ip", unique=True)
    return len(documents)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--mongo-uri", default="mongodb://localhost:27017")
    parser.add_argument("--database", default="weblogs")
    args = parser.parse_args()
    count = load_output(args.output_dir, args.mongo_uri, args.database)
    print(f"Loaded {count:,} IP summaries into {args.database}.hadoop_ip_summary")


if __name__ == "__main__":
    main()
