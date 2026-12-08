"""Normalise the raw /traffic capture: every `ts` in seconds, reports sorted by time.

Usage: python -I scripts/normalize.py data/traffic.raw.json data/traffic.norm.json

- `ts` values with 13 digits are milliseconds and are divided by 1000 (kept as float to preserve
  sub-second precision); 10-digit values are already seconds and stay ints.
- Sorted by (ts, hex). Duplicates are kept. No other field is touched.
Downstream scripts should read traffic.norm.json, not the raw file.
"""
import json
import sys

MS_THRESHOLD = 10**11   # 10-digit Unix seconds < 1e11 <= 13-digit Unix milliseconds


def to_seconds(ts: int) -> int | float:
    return ts / 1000 if ts >= MS_THRESHOLD else ts


def main(src: str, dst: str) -> None:
    reports = json.load(open(src, encoding="utf-8"))
    converted = sum(r["ts"] >= MS_THRESHOLD for r in reports)
    norm = sorted((dict(r, ts=to_seconds(r["ts"])) for r in reports), key=lambda r: (r["ts"], r["hex"]))
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write("[\n" + ",\n".join("  " + json.dumps(r, separators=(", ", ": ")) for r in norm) + "\n]\n")
    print(f"{len(norm)} reports, {converted} converted ms -> s, sorted by time -> {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
