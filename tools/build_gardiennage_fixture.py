"""Build tests/fixtures/gardiennage_punches.csv from docs/checks.txt.

checks.txt lists, per employee and server (+08) day, the first and last punch and the
punch count. Guards 223 and 227 never have more than 2 punches a day, so first/last are
all their punches. Raw +08 timestamps are kept so the tests exercise the conversion.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "checks.txt"
DST = ROOT / "tests" / "fixtures" / "gardiennage_punches.csv"
ROW = re.compile(r"^\s*(223|227)\s*\|[^|]+\|\s*(\d{4}-\d\d-\d\d)\s*\|\s*([\d:]+)\s*\|"
                 r"\s*([\d:]+)\s*\|\s*(\d+)")


def main() -> int:
    rows = []
    for line in SRC.read_text(encoding="utf-8").splitlines():
        m = ROW.match(line)
        if not m:
            continue
        code, day, first, last, count = m.groups()
        if int(count) > 2:
            raise SystemExit(f"{code} {day}: {count} punches, first/last are not enough")
        for t in ([first] if count == "1" else [first, last]):
            rows.append((code, f"{day}T{t}+08:00"))
    with DST.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["emp_code", "punch_time"])
        writer.writerows(sorted(rows))
    print(f"{len(rows)} punches written to {DST}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
