"""Build the anonymized follow-up CSVs from private results or validate published rows offline."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from functools import lru_cache

from activation import PROBES, PREFIX, observed, requested
from blind import batches, query, scores, WRITTEN
from cases import HERE, ROOT, prompt, read
from extended import MODEL, bank, schedule

FIELDS = ("id", "task", "arm", "repeat", "method", "checks_a", "checks_b", "model",
          "input_tokens", "cached_input_tokens", "output_tokens", "prompt_sha256", "answer_sha256")
DISCOVERY = ("id", "language", "expected", "requested", "confirmed", "model", "prompt_sha256")


def digest(s):
    return sha256(s.encode()).hexdigest()


def generate(raw, ref=None):
    @lru_cache(maxsize=None)
    def reader(path):
        if ref is None:
            return read(path)
        if not re.fullmatch("[0-9a-f]{40}", ref):
            raise ValueError("use the full evaluated commit ID")
        spec = ref + ":" + path.relative_to(ROOT).as_posix()
        return subprocess.check_output(["git", "-C", str(ROOT), "cat-file", "blob", spec]).decode().replace("\r\n", "\n")

    data = bank()
    practical = json.loads(read(raw / "practical.json"))
    panels = {"A": {}, "B": {}}
    for key, aliases in batches().items():
        if digest(query(raw, aliases)) != json.loads(read(raw / (key + ".json")))["prompt_sha256"]:
            raise ValueError("grading inputs changed")
        panels[key[-2]].update(scores(raw, key, aliases))
    rows = []
    for idx, (task, repeat, arm) in schedule().items():
        trial = json.loads(read(raw / (idx + ".json")))
        if (idx, task, digest(prompt(task, arm, bank=data, reader=reader))) != (trial["id"], trial["task"], trial["prompt_sha256"]):
            raise ValueError(f"prompt or input mismatch at {idx}. Use the evaluated revision.")
        if task[:2] in WRITTEN:
            method, a, b = "blind", panels["A"][idx], panels["B"][idx]
        else:
            method, a, b = "artifact", practical[idx], ""
        values = [idx, task, "skill" if arm else "control", repeat, method, a, b, trial["model"],
                  *(trial["usage"][key] for key in FIELDS[8:11]), trial["prompt_sha256"], digest(trial["answer"])]
        rows.append(dict(zip(FIELDS, map(str, values), strict=True)))
    discovery = []
    for n, (expected, question) in enumerate(PROBES, 1):
        idx = f"select{n:02}"
        record = json.loads(read(raw / (idx + ".json")))
        if record["id"] != idx or digest(PREFIX + question) != record["prompt_sha256"]:
            raise ValueError(idx)
        attempt = requested(record["events"])
        found = observed(record["events"], record["markers"])
        values = [idx, "en" if n % 2 else "ru", expected, attempt, found, record["model"], record["prompt_sha256"]]
        discovery.append(dict(zip(DISCOVERY, values, strict=True)))
    return rows, discovery


def validate(rows, probes):
    jobs = schedule()
    if [r["id"] for r in rows] != list(jobs) or len(probes) != len(PROBES):
        raise ValueError("missing, duplicate or unordered trials")
    for r in rows:
        task, repeat, arm = jobs[r["id"]]
        written = task[:2] in WRITTEN
        if (r["task"], r["repeat"], r["arm"], r["model"], r["method"]) != (
                task, str(repeat), "skill" if arm else "control", MODEL, "blind" if written else "artifact"):
            raise ValueError("bad trial metadata")
        if not re.fullmatch("[01]{4}", r["checks_a"]) or not re.fullmatch("[01]{4}" if written else "", r["checks_b"]):
            raise ValueError("bad marks")
        if not all(re.fullmatch("[0-9a-f]{64}", r[k]) for k in FIELDS[-2:]):
            raise ValueError("bad hash")
        if not (0 <= int(r["cached_input_tokens"]) <= int(r["input_tokens"]) and int(r["output_tokens"]) > 0):
            raise ValueError("bad usage")
    for n, (r, (expected, question)) in enumerate(zip(probes, PROBES), 1):
        if (r["id"], r["language"], r["expected"], r["model"], r["prompt_sha256"]) != (
                f"select{n:02}", "en" if n % 2 else "ru", expected, MODEL, digest(PREFIX + question)):
            raise ValueError("bad probe")
        if any(r[field] not in {"", "D", "U", "DU"} for field in ("requested", "confirmed")):
            raise ValueError("bad selection")


def summary(rows, probes):
    def totals(group):
        totals = []
        for arm in ("control", "skill"):
            sample = [r for r in group if r["arm"] == arm]
            a = sum(r["checks_a"].count("1") for r in sample)
            b = sum((r["checks_b"] or r["checks_a"]).count("1") for r in sample)
            totals.append(f"{a}/{b} (mean {(a+b)/2:g} of {len(sample)*4})")
        return " vs ".join(totals)
    for task in bank():
        print(task, totals([r for r in rows if r["task"] == task]))
    for name, group in (("original", rows[:60]), ("new", rows[60:]), ("all", rows),
                        ("blind", [r for r in rows if r["method"] == "blind"]),
                        ("artifact", [r for r in rows if r["method"] == "artifact"])):
        print(name, totals(group))
    disagreements = sum(x != y for r in rows for x, y in zip(r["checks_a"], r["checks_b"]))
    print("Disagreements", disagreements, "out of", sum(len(r["checks_b"]) for r in rows))
    for arm in ("control", "skill"):
        print(arm, "input tokens", sum(int(r["input_tokens"]) for r in rows if r["arm"] == arm))
    for field in ("requested", "confirmed"):
        print(field, sum(r["expected"] == r[field] for r in probes), "of", len(probes))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, help="recompute and compare using private records")
    parser.add_argument("--export", type=Path, help="write two new CSVs from --private")
    parser.add_argument("--skill-ref", help="Git SHA of historical skill text for private verification")
    a = parser.parse_args()
    files = [("followup.csv", FIELDS), ("discovery.csv", DISCOVERY)]
    if a.export:
        if not a.private:
            parser.error("--export needs --private")
        groups = generate(a.private, a.skill_ref)
        validate(*groups)
        for (file, fields), records in zip(files, groups):
            with (a.export / file).open("x", encoding="utf-8", newline="") as output:
                writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
                writer.writeheader()
                writer.writerows(records)
    else:
        groups = tuple(list(csv.DictReader(read(HERE / file).splitlines())) for file, _ in files)
        validate(*groups)
        if a.private and generate(a.private, a.skill_ref) != groups:
            raise ValueError("private records do not match CSV")
    summary(*groups)


if __name__ == "__main__":
    main()
