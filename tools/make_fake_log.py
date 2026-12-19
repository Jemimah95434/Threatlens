"""Generate a SYNTHETIC log for testing the code only.
Never report results from this file as findings.
Usage: python tools/make_fake_log.py data/fake.log [n_normal_ips] [days]"""
import random
import sys
from datetime import datetime, timedelta, timezone

random.seed(7)
out = sys.argv[1]
n_norm = int(sys.argv[2]) if len(sys.argv) > 2 else 600
start = datetime(2024, 1, 1, tzinfo=timezone.utc)
DAYS = int(sys.argv[3]) if len(sys.argv) > 3 else 12
UA = "Mozilla/5.0 (Windows NT 10.0) Chrome/120.0"
BOT = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
lines = []


def add(ip, day, status, ua=UA, path="/"):
    t = start + timedelta(days=day, seconds=random.randint(0, 86399))
    ts = t.strftime("%d/%b/%Y:%H:%M:%S +0000")
    lines.append((t, f'{ip} - - [{ts}] "GET {path} HTTP/1.1" {status} {random.randint(200, 9000)} "-" "{ua}"'))


for i in range(n_norm):
    ip = f"10.1.{i // 250}.{i % 250 + 1}"
    for _ in range(random.randint(10, 60)):
        add(ip, random.randrange(DAYS), 200 if random.random() > 0.04 else 404, path=f"/page{random.randint(1, 50)}")
for i in range(15):   # constant scanners
    for d in range(DAYS):
        for _ in range(random.randint(4, 12)):
            add(f"203.0.113.{i + 1}", d, 404, path=f"/wp-admin/{random.randint(1, 99)}")
for i in range(15):   # burst scanners, some persist
    d0 = random.randrange(0, max(1, DAYS - 3))
    for d in range(d0, min(DAYS, d0 + random.choice([1, 1, 2, 5]))):
        for _ in range(random.randint(30, 80)):
            add(f"198.51.100.{i + 1}", d, random.choice([403, 404]), path="/admin.php")
for i in range(10):   # intermittent
    for d in random.sample(range(DAYS), 5):
        for _ in range(random.randint(3, 10)):
            add(f"192.0.2.{i + 1}", d, 404, path="/login")
for i in range(3):    # crawler with many 404s (must be flagged as bot)
    for d in range(DAYS):
        for _ in range(20):
            add(f"66.249.66.{i + 1}", d, 404, ua=BOT, path=f"/old{random.randint(1, 99)}")
lines.sort(key=lambda x: x[0])
with open(out, "w") as f:
    for _, l in lines:
        f.write(l + "\n")
    f.write("this line is garbage and should be dropped\n")
    f.write(lines[0][1] + "\n")  # exact duplicate
print(f"wrote {len(lines) + 2} lines to {out}")
