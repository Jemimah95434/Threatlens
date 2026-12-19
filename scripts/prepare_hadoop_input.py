"""Extract the fields needed by the Hadoop streaming job from an access log."""

from __future__ import annotations

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
INPUT_PATH = PROJECT_ROOT / "data" / "access.log"
FALLBACK_PATH = PROJECT_ROOT / "data" / "sample.log"
OUTPUT_PATH = PROJECT_ROOT / "hadoop" / "input" / "access_for_hdfs.log"
LOG_PATTERN = re.compile(r'^(\S+) \S+ \S+ \[[^\]]+\] "(.*?)" (\d{3})\s')


def prepare_input(source: Path, destination: Path) -> tuple[int, int]:
    """Write ``ip<TAB>status`` records and return (read, written) counts."""
    read = written = 0
    destination.parent.mkdir(parents=True, exist_ok=True)
    with source.open("r", encoding="utf-8", errors="replace") as input_file, \
            destination.open("w", encoding="utf-8") as output_file:
        for line in input_file:
            read += 1
            match = LOG_PATTERN.match(line)
            if match is None:
                continue
            output_file.write(f"{match.group(1)}\t{match.group(3)}\n")
            written += 1
    return read, written


def main() -> None:
    source = INPUT_PATH if INPUT_PATH.is_file() else FALLBACK_PATH
    if not source.is_file():
        raise FileNotFoundError(
            f"No access log found at {INPUT_PATH} or fallback {FALLBACK_PATH}"
        )
    read, written = prepare_input(source, OUTPUT_PATH)
    print(f"Read {read:,} lines from {source}")
    print(f"Wrote {written:,} Hadoop records to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
