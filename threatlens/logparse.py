import re
from datetime import timezone, datetime

LOG_RE = re.compile(
    r'^(\S+) \S+ \S+ \[([^\]]+)\] "(.*?)" (\d{3}) (\S+) "(.*?)" "(.*?)"'
)
TIME_FMT = "%d/%b/%Y:%H:%M:%S %z"


def parse_line(line):
    """Parse one Apache/Nginx 'combined' log line. Returns dict or None."""
    line = line.rstrip("\r\n")
    m = LOG_RE.match(line)
    if not m:
        return None
    ip, tstr, req, status, size, ref, ua = m.groups()
    try:
        ts = datetime.strptime(tstr, TIME_FMT)
    except ValueError:
        return None
    parts = req.split(" ")
    if len(parts) >= 2:
        method, path = parts[0], parts[1]
    else:
        method, path = None, req
    return {
        "ip": ip,
        "ts": ts.astimezone(timezone.utc),
        "time_raw": tstr,
        "tz": tstr.split(" ")[-1],
        "method": method,
        "path": path,
        "status": status,
        "size": size,
        "referrer": ref,
        "ua": ua,
    }
