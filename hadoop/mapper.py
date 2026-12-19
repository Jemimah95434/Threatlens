#!/usr/bin/python3
"""Hadoop streaming mapper: emit one request count per IP."""

import sys


for line in sys.stdin:
    fields = line.rstrip("\n").split("\t", 1)
    if len(fields) != 2:
        continue
    ip, status_text = fields
    try:
        status = int(status_text)
    except ValueError:
        continue
    print(f"{ip}\t1\t{1 if status >= 400 else 0}")
