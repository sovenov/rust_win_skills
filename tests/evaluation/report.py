"""Validate the 60 scores and optionally verify them against private run metadata."""

import argparse
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from statistics import median

from run import schedule


USAGE = ("input_tokens", "cached_input_tokens", "output_tokens")
COLUMNS = ("id", "task", "arm", "repeat", "checks", "points", "elapsed_s", *USAGE, "answer_sha256")


def make_row(folder, index, checks, trial):
    task, repeat, treatment = trial
    entry = json.loads((folder / f"{index}.json").read_text(encoding="utf-8"))
    if (entry["id"], entry["task"]) != (index, task) or not entry["answer"].strip():
        raise ValueError(f"unexpected run {index}")
    return dict(zip(COLUMNS, (
        index, task, "skill" if treatment else "control", str(repeat), checks, str(checks.count("1")),
        str(entry["elapsed_s"]), *(str(entry["usage"][field]) for field in USAGE),
        sha256(entry["answer"].encode("utf-8")).hexdigest()
    ), strict=True))


def validate(rows, answers):
    jobs = schedule()
    if len(rows) != len(jobs) or {r["id"] for r in rows} != set(jobs):
        raise ValueError("expected each scheduled ID exactly once")
    for row in rows:
        index, bits = row["id"], row["checks"]
        task, repeat, treatment = jobs[index]
        if (row["task"], row["repeat"], row["arm"]) != (task, str(repeat), "skill" if treatment else "control"):
            raise ValueError(f"assignment mismatch in {index}")
        if not re.fullmatch(r"[01]{4}", bits) or int(row["points"]) != bits.count("1"):
            raise ValueError(f"bad score in {index}")
        elapsed = float(row["elapsed_s"])
        if not math.isfinite(elapsed) or elapsed <= 0 or not re.fullmatch(r"[0-9a-f]{64}", row["answer_sha256"]):
            raise ValueError(f"bad run metadata in {index}")
        if min(int(row[f]) for f in USAGE) < 0 or int(row["cached_input_tokens"]) > int(row["input_tokens"]):
            raise ValueError(f"bad usage in {index}")
        if answers and row != make_row(answers, index, bits, jobs[index]):
            raise ValueError(f"answer hash or metadata mismatch in {index}")


def report(rows):
    arms = {name: [r for r in rows if r["arm"] == name] for name in ("control", "skill")}
    print("Task                 control    skill")
    for task in sorted({row["task"] for row in rows}):
        scores = [sum(int(r["points"]) for r in group if r["task"] == task) for group in arms.values()]
        print(f"{task:20} {scores[0]:7} {scores[1]:8}")
    for name, group in arms.items():
        print(name, sum(int(r["points"]) for r in group), "/", 4 * len(group))
        for field in (*USAGE, "elapsed_s"):
            print("  median", field, median(float(r[field]) for r in group))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path(__file__).with_name("results.csv"))
    parser.add_argument("--answers", type=Path, help="local run folder for optional hash and metadata verification")
    parser.add_argument("--checks", type=Path, help="create a NEW results CSV from a JSON map of IDs to four bits")
    args = parser.parse_args()
    if args.checks:
        if not args.answers:
            parser.error("--checks requires --answers")
        checks = json.loads(args.checks.read_text(encoding="utf-8"))
        if set(checks) != set(schedule()):
            parser.error("expected checks for all trial IDs")
        data = [make_row(args.answers, i, checks[i], trial) for i, trial in schedule().items()]
        validate(data, None)
        with args.results.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(data)
    else:
        with args.results.open(encoding="utf-8", newline="") as stream:
            data = list(csv.DictReader(stream))
        validate(data, args.answers)
    report(data)
