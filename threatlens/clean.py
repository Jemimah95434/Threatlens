import hashlib
import json
import os
import re
from datetime import timezone

BOT_RE = re.compile(
    r"bot|crawler|spider|slurp|facebookexternalhit|mediapartners|bingpreview|yandex|baiduspider",
    re.I,
)


def clean_record(d):
    """Turn a parsed raw document into a clean document."""
    ts = d["ts"]
    if ts.tzinfo is not None:
        ts = ts.astimezone(timezone.utc).replace(tzinfo=None)  # naive UTC
    try:
        status = int(d["status"])
    except (ValueError, TypeError):
        status = 0
    size = d.get("size", "-")
    try:
        nbytes = 0 if size in ("-", "", None) else int(size)
    except ValueError:
        nbytes = 0
    ua = d.get("ua") or ""
    return {
        "ip": d["ip"],
        "ts": ts,
        "day": ts.strftime("%Y-%m-%d"),
        "bucket": ts.strftime("%Y-%m-%d ") + f"{(ts.hour // 6) * 6:02d}:00",  # 6-hour window (UTC)
        "method": d.get("method"),
        "path": d.get("path"),
        "status": status,
        "bytes": nbytes,
        "referrer": d.get("referrer"),
        "ua": ua,
        "is_bot": bool(BOT_RE.search(ua)),
        "is_fail": status >= 400,
    }


def run(db, out_dir="outputs", batch=10000):
    raw, clean = db["raw"], db["clean"]
    clean.drop()
    total = bad = dups = bots = kept = 0
    seen, buf = set(), []
    for d in raw.find({}, batch_size=batch):
        total += 1
        if not d.get("ok"):
            bad += 1
            continue
        h = hashlib.md5(d["line"].encode("utf-8", "replace")).digest()
        if h in seen:
            dups += 1
            continue
        seen.add(h)
        rec = clean_record(d)
        bots += rec["is_bot"]
        kept += 1
        buf.append(rec)
        if len(buf) >= batch:
            clean.insert_many(buf, ordered=False)
            buf = []
    if buf:
        clean.insert_many(buf, ordered=False)
    clean.create_index("is_bot")
    clean.create_index("day")
    report = {
        "raw_total": total,
        "unparsable_dropped": bad,
        "duplicates_dropped": dups,
        "clean_total": kept,
        "bot_requests": bots,
        "bot_share_pct": round(100 * bots / kept, 2) if kept else 0,
    }
    db["cleaning_report"].drop()
    db["cleaning_report"].insert_one(dict(report))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "cleaning_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print("Cleaning report:", report)
    return report
