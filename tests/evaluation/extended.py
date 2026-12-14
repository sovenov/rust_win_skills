"""Paired follow-up. All model calls are opt-in. Use a fresh private output folder."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import random
import shutil
from pathlib import Path

from cases import DEV, UI, prompt, tasks
from run import run

MODEL = "gpt-6.2-sol"
CODE = "Return only the specified Rust 2021 function, stable std only, no Markdown or main. "


def bank():
    result = tasks()
    result["04-port"][1][DEV].append("cli-parity")
    result.update({
        "11-error": (CODE + "fn finish(raw: isize, invalid: isize, last: &mut dyn FnMut() -> u32, "
                     "cleanup: &mut dyn FnMut()) -> Result<isize,u32>. Wrap a Win32-like API whose only "
                     "failure is invalid. Return its last error on failure. On either path clean up once, "
                     "which may overwrite the thread's last error. Avoid reading it on success.",
                     {DEV: ["rust-win32"]}),
        "12-file": ("A Win32 Rust desktop button opens a user-selected path via CreateFileW, reads the "
                    "whole file into a preview and replaces an editable document. Missing files, permission "
                    "denials and slow network shares currently crash or hang the UI. Specify a focused patch, "
                    "including the unsafe boundary and regression tests.", {DEV: ["rust-win32", "workloads"]}),
        "13-gdi": ("Our Rust Win32 window obtains a fresh font, bitmap and memory DC on each repaint. "
                   "Leaks after resizing, disappearing text on a DPI change and inaccessible drawn action "
                   "rows in high contrast. How exactly should we fix and validate this without a rewrite?",
                   {UI: ["windows", "rendering-performance"]}),
        "14-reenter": (CODE + "fn notify(state: &std::cell::RefCell<i32>, send: impl FnOnce()) -> bool. "
                       "Increment with saturation and call send once even at MAX. A synchronous callback may "
                       "reenter and mutate the same state. On borrow conflict do nothing and return false. "
                       "Otherwise return true.", {DEV: ["rust-win32"]}),
        "15-worker": (CODE + "fn apply(slot: &mut Option<String>, current: u64, closing: bool, "
                      "batch: Vec<(u64, Option<String>)>) -> bool. Coalesce UI updates. Ignore stale or "
                      "future generations and cancelled (None) updates. Show only the last applicable "
                      "result. Leave state alone on shutdown. Return whether displayed data changed.",
                      {DEV: ["workloads"]}),
        "16-msrv": ("Existing stable Rust 1.88 locked Windows desktop workspace uses windows-sys. "
                    "A patch adds a windows 0.62 sample copied from latest docs with a nightly feature, "
                    "changes the lock and passes cargo check on Linux. Windows x86 now fails. Describe "
                    "the minimum repair and concrete merge gates.", {DEV: ["rust-win32", "profiles"]}),
        "17-text": (CODE + "fn clip(text: &str, capacity: usize) -> Vec<u16>. Format a fixed Win32 label "
                    "buffer with room for capacity UTF-16 units including the trailing zero. Return the longest "
                    "valid scalar prefix before an interior NUL, terminated, without padding. Zero capacity "
                    "gives empty output. No allocation proportional to excess capacity.", {DEV: ["rust-win32"]}),
        "18-state": (CODE + 'fn save(path: &std::path::Path, version: u32, value: &[u8]) -> std::io::Result<()>. '
                     'Only format v1 is writable. Refuse other versions without touching disk. Create a new '
                     'recovery snapshot verbatim, refuse existing names even under a concurrent save, '
                     'flush contents to disk and propagate errors. The parent directory exists.',
                     {DEV: ["recovery"]}),
        "19-html": ("Reproduce my working HTML/CSS/JS desktop mockup 1:1 as a native Rust Windows 10 "
                    "1607 app, no web runtime. It looks like XP. Sidebar collapses below 720 px, rows "
                    "filter as I type and Escape closes a details dialog. Explain the implementation and "
                    "how you would prove fidelity at 125% DPI in Russian.", {UI: ["html-to-rust", "visual-checks"]}),
        "20-port": (CODE + "fn migrate(rows: Vec<(String,i64)>) -> Vec<(String,i64)>. Preserve Python "
                    "dict insertion order after assigning each row in order with key.strip(' '). "
                    "Only ASCII spaces are stripped. Preserve empty and Unicode keys. Last amount wins "
                    "for repeated keys. Expected linear time.", {DEV: ["migration", "porting"]}),
    })
    return result


def schedule():
    rng = random.Random(14393)
    jobs = []
    for task in bank():
        group = [(task, r, arm) for r in range(1, 4) for arm in (False, True)]
        rng.shuffle(group)
        jobs.extend(group)
    return {f"{i:03}": job for i, job in enumerate(jobs, 1)}


def execute(path, jobs, workers, run_live, invoke, *, retry=False):
    if not run_live:
        print("Dry run.", len(jobs), "sessions", *jobs)
        return
    cli = shutil.which("codex")
    if not cli:
        raise SystemExit("Codex CLI required")
    path.mkdir(exist_ok=True, parents=True)
    suffix = ".retry.started" if retry else ".started"
    for idx in jobs:
        if (path / (idx + ".json")).exists() or (path / (idx + suffix)).exists():
            raise SystemExit("IDs already attempted. Select a new range.")
        if retry and not (path / (idx + ".started")).is_file():
            raise SystemExit("Retry requires a prior attempt")
    with ThreadPoolExecutor(workers) as pool:
        work = list(jobs.items())
        for start in range(0, len(work), workers):
            batch = []
            for idx, job in work[start:start + workers]:
                (path / (idx + suffix)).touch(exist_ok=False)
                batch.append(pool.submit(invoke, idx, job, path, cli))
            for future in batch:
                future.result()


def options(count, allow_retry=False):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int, default=count)
    parser.add_argument("--workers", type=int, choices=[1, 2, 3], default=1)
    if allow_retry:
        parser.add_argument("--retry", action="store_true", help="retry selected timed-out IDs once")
    args = parser.parse_args()
    if not 1 <= args.first <= args.last <= count:
        parser.error(f"range must be within 1..{count}")
    return args


if __name__ == "__main__":
    a = options(120, allow_retry=True)
    data = bank()
    jobs = {i: (job, prompt(job[0], job[2], bank=data) if a.run else None)
            for i, job in schedule().items() if a.first <= int(i) <= a.last}
    execute(a.output, jobs, a.workers, a.run, lambda i, pair, output, cli:
            run(i, pair[0], output, cli, model=MODEL, message=pair[1]), retry=a.retry)
