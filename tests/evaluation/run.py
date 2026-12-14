"""Prepare or run paired Codex trials. No model calls without --run."""

import argparse
import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import time

from cases import UI, prompt, tasks


def schedule(seed=14393):
    randomizer = random.Random(seed)
    result = []
    for task in tasks():
        group = [(task, repeat, treatment) for repeat in range(1, 4) for treatment in (False, True)]
        randomizer.shuffle(group)
        result.extend(group)
    return {f"{index:02d}": entry for index, entry in enumerate(result, 1)}


def run(index, trial, output, cli, *, model=None, message=None):
    task, repeat, treatment = trial
    target = output / (index + ".json")
    if target.exists():
        raise ValueError(f"refusing to replace trial {index}")
    with tempfile.TemporaryDirectory(prefix="rust-trial-") as folder:
        args = [cli, "exec", "--ephemeral", "--ignore-user-config", "--skip-git-repo-check",
                "--sandbox", "read-only", "--enable", "skip_host_skill_discovery",
                "-c", "suppress_unstable_features_warning=true",
                "--disable", "memories", "--disable", "shell_tool", "--disable", "skill_search",
                "--disable", "multi_agent", "-c", 'web_search="disabled"',
                "-c", 'model_reasoning_effort="medium"', "--json"]
        if model:
            args.extend(["--model", model])
        if message is None:
            message = prompt(task, treatment)
        if task == "08-reference":
            args.extend(["--image", str(UI / "assets/previews/catalog.png")])
        start = time.monotonic()
        result = subprocess.run([*args, "-"], input=message, cwd=folder,
                                text=True, encoding="utf-8", errors="replace",
                                capture_output=True, timeout=720 if model else 240)
        elapsed = round(time.monotonic() - start, 2)
        if result.returncode:
            raise RuntimeError(f"trial {index} failed, inspect local diagnostics: "
                               + (result.stdout[-460:] or result.stderr[-460:]))
        events = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        done = [item for item in events if item["type"] == "turn.completed"]
        items = [item["item"] for item in events if item["type"] == "item.completed"]
        messages = [e["text"] for e in items if e["type"] == "agent_message"]
        unexpected = {e["type"] for e in items} - {"agent_message", "reasoning"}
        if len(done) != 1 or not messages or unexpected:
            diagnostics = [e for e in items if e["type"] in unexpected]
            (output / (index + ".failed.json")).write_text(json.dumps(events, indent=2), encoding="utf-8")
            raise RuntimeError(f"incomplete trial or unexpected tools: {index}, {str(diagnostics)[:380]}")
        answer = {"id": index, "task": task, "answer": messages[-1],
                  "elapsed_s": elapsed, "usage": done[0]["usage"]}
        if model:
            answer.update(model=model, prompt_sha256=hashlib.sha256(message.encode()).hexdigest())
        with target.open("x", encoding="utf-8") as file:
            json.dump(answer, file, ensure_ascii=False, indent=2)
        print(f"finished {index} {task} {elapsed}s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="spend quota on the selected trials")
    parser.add_argument("--output", type=Path, required=True, help="private local results directory")
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int, default=60)
    parser.add_argument("--workers", type=int, choices=[1, 2, 3], default=1)
    args = parser.parse_args()
    if not 1 <= args.first <= args.last <= 60:
        parser.error("choose an inclusive interval within 1..60")
    jobs = {index: trial for index, trial in schedule().items()
            if args.first <= int(index) <= args.last}
    if not args.run:
        for index, (task, _, _) in jobs.items():
            print(index, task)
        return
    cli = shutil.which("codex")
    if not cli:
        parser.error("install and authenticate the Codex CLI before running trials")
    args.output.mkdir(exist_ok=True, parents=True)
    if any((args.output / (index + ".json")).exists() for index in jobs):
        parser.error("selected results already exist")
    # Bound outstanding sessions and stop scheduling if the backend fails.
    with ThreadPoolExecutor(args.workers) as pool:
        work = list(jobs.items())
        for start in range(0, len(work), args.workers):
            batch = [pool.submit(run, idx, trial, args.output, cli)
                     for idx, trial in work[start:start + args.workers]]
            for future in batch:
                future.result()


if __name__ == "__main__":
    main()
