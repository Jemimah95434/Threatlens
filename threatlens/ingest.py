from .logparse import parse_line


def run(db, path, batch=10000):
    raw = db["raw"]
    raw.drop()
    buf, n, bad = [], 0, 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for i, line in enumerate(f, 1):
            line = line.rstrip("\r\n")
            p = parse_line(line)
            if p is None:
                doc = {"line_no": i, "line": line, "ok": False}
                bad += 1
            else:
                doc = {"line_no": i, "line": line, "ok": True, **p}
            buf.append(doc)
            if len(buf) >= batch:
                raw.insert_many(buf, ordered=False)
                n += len(buf)
                buf = []
                if n % 100000 == 0:
                    print(f"  ingested {n:,} lines...")
    if buf:
        raw.insert_many(buf, ordered=False)
        n += len(buf)
    print(f"Ingest done: {n:,} lines into weblogs.raw ({bad:,} unparsable).")
    return n
