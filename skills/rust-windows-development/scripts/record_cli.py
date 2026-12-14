"""Record one reviewed CLI invocation as exact bytes in a new directory."""

import argparse
from contextlib import ExitStack
import json
import math
from pathlib import Path
import subprocess
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=30, help="direct child timeout in seconds")
    parser.add_argument("--stdin", type=Path, help="optional input bytes, defaults to closed input")
    parser.add_argument("destination", type=Path, help="new folder under an existing parent")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="-- executable [args ...]")
    args = parser.parse_args(argv)
    command = args.command
    if not command or not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("specify a positive finite timeout and a command")
    if Path(command[0]).suffix.lower() in {".bat", ".cmd"}:
        parser.error("run a reviewed executable directly")
    dest = args.destination
    try:
        dest.mkdir()
        pending = dest / ".record-cli.incomplete"
        with pending.open("x", encoding="ascii", newline="\n") as report, ExitStack() as files:
            stdin = files.enter_context(args.stdin.open("rb")) if args.stdin else subprocess.DEVNULL
            stdout = files.enter_context((dest / "stdout.bin").open("xb"))
            stderr = files.enter_context((dest / "stderr.bin").open("xb"))
            completed = subprocess.run(command, stdin=stdin, stdout=stdout, stderr=stderr,
                                       timeout=args.timeout, shell=False)
            json.dump({"exit": completed.returncode}, report)
        # Publish completion only after all streams closed successfully.
        pending.rename(dest / "exit.json")
        print(f"Recorded exit {completed.returncode}")
        return 0
    except (OSError, ValueError, OverflowError, subprocess.SubprocessError) as exc:
        # Keep partial evidence for local diagnosis. Do not include command arguments.
        print(f"Capture failed ({type(exc).__name__}). Discard incomplete samples.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
