"""Verify the downloaded log. Usage: python check_log.py data\\access.log"""
import os
import re
import sys
from datetime import datetime

path = sys.argv[1]
pat = re.compile(r'^(\S+) \S+ \S+ \[([^\]]+)\] "(.*?)" (\d{3}) (\S+) "(.*?)" "(.*?)"')
fmt = "%d/%b/%Y:%H:%M:%S %z"
n = ok = 0
first = None
with open(path, encoding="utf-8", errors="replace") as f:
    for line in f:
        n += 1
        m = pat.match(line)
        if m:
            ok += 1
            if first is None:
                first = datetime.strptime(m.group(2), fmt)
with open(path, "rb") as f:
    f.seek(max(0, os.path.getsize(path) - 4000))
    tail = f.read().decode("utf-8", "replace").strip().splitlines()
last = None
for l in tail:
    m = pat.match(l)
    if m:
        t = datetime.strptime(m.group(2), fmt)
        if last is None or t > last:
            last = t
days = round((last - first).total_seconds() / 86400, 2) if (last and first) else None
pct = 100 * ok / n if n else 0
print(f"lines: {n:,} | matching format: {ok:,} ({pct:.1f}%)")
print(f"first: {first} | last: {last} | span: {days} days")
good = n >= 50000 and pct >= 95 and days is not None and days >= 4
print("PASS" if good else "FAIL: need >= 50,000 lines, >= 95% matching, span of at least 4 days. Send me this output.")
