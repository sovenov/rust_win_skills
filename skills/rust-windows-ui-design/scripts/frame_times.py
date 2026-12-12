"""Summarize one active frame interval trace. Python 3.10+, standard library only."""

import argparse
import csv
import json
import math
from pathlib import Path


def positive(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError("expected a positive finite number")
    return number


def summarize(stream, hz, warmup=0):
    budget = 1000 / positive(hz)
    if not math.isfinite(budget) or not math.isfinite(budget * 2):
        raise ValueError("invalid frame budget")
    if warmup < 0:
        raise ValueError("warmup cannot be negative")
    rows = csv.reader(stream, strict=True)
    header = next(rows, [])
    if header.count("interval_ms") != 1:
        raise ValueError("expected one interval_ms column")
    column = header.index("interval_ms")
    values = []
    for index, row in enumerate(rows):
        if len(row) != len(header):
            raise ValueError(f"row {rows.line_num}: wrong number of columns")
        try:
            value = positive(row[column])
        except ValueError as exc:
            raise ValueError(f"row {rows.line_num}: invalid interval_ms") from exc
        if index >= warmup:
            values.append(value)
    if not values:
        raise ValueError("no measured intervals after warmup")
    count = len(values)
    peak = values.index(max(values)) + 1
    try:
        mean_hz = 1000 * count / math.fsum(values)
    except OverflowError as exc:
        raise ValueError("interval sum out of range") from exc
    if not math.isfinite(mean_hz):
        raise ValueError("intervals too small to summarize")
    values.sort()

    def percentile(p):
        # Nearest rank. No invented samples between two real observations.
        return values[(count * p + 99) // 100 - 1]

    return {
        "samples": count,
        "warmup": warmup,
        "budget_ms": budget,
        "mean_hz": mean_hz,
        "p50_ms": percentile(50),
        "p95_ms": percentile(95),
        "p99_ms": percentile(99),
        "max_ms": values[-1],
        "first_max_sample": peak,
        "over_budget": sum(x > budget for x in values),
        "over_2x_budget": sum(x > 2 * budget for x in values),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="UTF-8 CSV with one interval_ms column")
    parser.add_argument("--hz", type=positive, required=True, help="target frames per second")
    parser.add_argument("--warmup", type=int, default=0, help="initial intervals to exclude")
    args = parser.parse_args()
    try:
        with args.csv.open(encoding="utf-8-sig", newline="") as stream:
            print(json.dumps(summarize(stream, args.hz, args.warmup), allow_nan=False))
    except (OSError, csv.Error, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
