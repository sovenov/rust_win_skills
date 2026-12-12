"""Run the trusted demo and check its portable build and runtime choices."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from check_examples import check

PROJECT = Path(__file__).resolve().parents[1] / "skills/rust-windows-development/assets/cpu-dispatch"


def check_build_modes(target, reference):
    # Exercise a build without global AVX support, then reject a global upgrade.
    with tempfile.TemporaryDirectory() as folder:
        environment = os.environ.copy()
        environment.pop("CARGO_ENCODED_RUSTFLAGS", None)
        environment["RUSTFLAGS"] = "-Ctarget-feature=+crt-static,-avx,-avx2"
        flags = ["--target-dir", folder, "--offline", "--locked", "--target", target]
        subprocess.run(
            ["cargo", "build", "--release", *flags],
            cwd=PROJECT, env=environment, check=True, timeout=120,
        )
        portable = Path(folder) / target / "release/cpu-dispatch.exe"
        result = subprocess.run([portable, "auto", "1"], capture_output=True, check=True, timeout=60)
        row = json.loads(result.stdout)
        if "avx" in row["build_features"] or any(row[k] != reference[k]
                                                 for k in ("arch", "avx2", "path", "count")):
            raise ValueError("Dispatch changed when global AVX was disabled", row)
        # Never run an executable with a forced CPU upgrade.
        environment["RUSTFLAGS"] = "-Ctarget-feature=+avx2"
        failed = subprocess.run(
            ["cargo", "check", *flags],
            cwd=PROJECT, env=environment, capture_output=True, timeout=120,
        )
        if not failed.returncode or b"Unexpected global target feature" not in failed.stderr:
            raise RuntimeError("Whole-program AVX2 guard did not fire", failed.stderr)


def check_demo(exe, target):
    expected_arch = {"i686-pc-windows-msvc": "x86", "x86_64-pc-windows-msvc": "x86_64"}[target]
    check(exe, console=True)
    rows = []
    for mode, threads in (("base", "1"), ("sse2", "1"), ("auto", "1"), ("auto", "parallel")):
        result = subprocess.run([exe, mode, threads], check=True, capture_output=True, timeout=60)
        row = json.loads(result.stdout)
        expected_path = ("avx2" if row["avx2"] else "sse2") if mode == "auto" else mode
        workers = min(row["available"], 8) if threads == "parallel" else 1
        if (row["arch"] != expected_arch or row["bytes"] != 16777229 or row["count"] != 212370
                or row["path"] != expected_path or row["workers"] != workers or workers < 1
                or row["samples"] != 31 or not 0 < row["median_ns"] <= row["p95_ns"]
                or "avx" in row["build_features"]):
            raise ValueError(row)
        rows.append(dict(mode=mode, threads=threads, **row))
    for args in (["avx2"], ["auto", "99"], ["auto", "1", "unexpected"]):
        if subprocess.run([exe, *args], capture_output=True, timeout=10).returncode != 2:
            raise ValueError(f"Did not reject {args}")
    check_build_modes(target, next(row for row in rows if row["mode"] == "auto"))
    return rows


if __name__ == "__main__":
    print(json.dumps(check_demo(Path(sys.argv[1]), sys.argv[2]), indent=2))
