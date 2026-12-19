from threatlens.logparse import parse_line
from threatlens.clean import clean_record

GOOD = '54.36.149.41 - - [22/Jan/2019:03:56:14 +0330] "GET /filter/p53 HTTP/1.1" 200 30577 "-" "Mozilla/5.0 (compatible; AhrefsBot/6.1)" "-"'


def test_parse_good_line():
    p = parse_line(GOOD)
    assert p["ip"] == "54.36.149.41"
    assert p["method"] == "GET" and p["path"] == "/filter/p53"
    assert p["status"] == "200"
    assert p["tz"] == "+0330"
    assert p["ts"].hour == 0 and p["ts"].minute == 26  # 03:56 +0330 -> 00:26 UTC


def test_parse_garbage_returns_none():
    assert parse_line("garbage") is None
    assert parse_line("") is None


def test_parse_malformed_request():
    p = parse_line('1.2.3.4 - - [01/Jan/2024:00:00:00 +0000] "-" 400 0 "-" "x"')
    assert p["method"] is None and p["path"] == "-"


def test_clean_record_fields():
    c = clean_record(parse_line(GOOD))
    assert c["status"] == 200 and c["bytes"] == 30577
    assert c["day"] == "2019-01-22" and c["is_bot"] is True and c["is_fail"] is False


def test_clean_dash_bytes_and_fail():
    p = parse_line('1.2.3.4 - - [01/Jan/2024:23:59:59 -0500] "GET /x HTTP/1.1" 404 - "-" "Chrome"')
    c = clean_record(p)
    assert c["bytes"] == 0 and c["is_fail"] is True and c["is_bot"] is False
    assert c["day"] == "2024-01-02"  # converted to UTC


def test_bucket_is_6_hour_window_in_utc():
    p = parse_line('1.2.3.4 - - [22/Jan/2019:03:56:14 +0330] "GET / HTTP/1.1" 200 5 "-" "x"')
    assert clean_record(p)["bucket"] == "2019-01-22 00:00"  # 00:26 UTC
    p = parse_line('1.2.3.4 - - [22/Jan/2019:19:30:00 +0330] "GET / HTTP/1.1" 200 5 "-" "x"')
    assert clean_record(p)["bucket"] == "2019-01-22 12:00"  # 16:00 UTC
