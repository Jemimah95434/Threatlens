#!/usr/bin/python3
"""Hadoop streaming reducer: aggregate requests and failures per IP."""

import sys

current_ip = None
total_requests = 0
failed_requests = 0


def emit() -> None:
    if current_ip is not None:
        print(f"{current_ip}\t{total_requests}\t{failed_requests}")


for line in sys.stdin:
    fields = line.rstrip("\n").split("\t")
    if len(fields) != 3:
        continue
    ip, total_text, failed_text = fields
    try:
        request_count = int(total_text)
        failure_count = int(failed_text)
    except ValueError:
        continue
    if current_ip != ip:
        emit()
        current_ip = ip
        total_requests = failed_requests = 0
    total_requests += request_count
    failed_requests += failure_count

emit()
