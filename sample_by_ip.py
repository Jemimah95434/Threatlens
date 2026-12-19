"""Keep ALL lines of 1 in 10 IPs (keeps each IP's behaviour intact).
Usage: python sample_by_ip.py data\\access.log data\\sample.log"""
import hashlib
import sys

src, dst = sys.argv[1], sys.argv[2]
kept = 0
with open(src, encoding="utf-8", errors="replace") as f, open(dst, "w", encoding="utf-8") as out:
    for line in f:
        ip = line.split(" ", 1)[0]
        if int(hashlib.md5(ip.encode()).hexdigest(), 16) % 10 == 0:
            out.write(line)
            kept += 1
print(f"kept {kept:,} lines. Now run: python check_log.py {dst}")
