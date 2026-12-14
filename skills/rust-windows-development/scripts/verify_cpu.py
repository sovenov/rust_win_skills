"""Check the trusted cpu-dispatch example on native CPUs or QEMU user mode."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

# Probe observed CPUID and the executed implementation separately.
MODELS = {"core2duo": (False, False), "SandyBridge": (True, False), "Haswell": (True, True)}


def verify(binary, qemu=None, require_no_avx2=False):
    if qemu and require_no_avx2:
        raise ValueError("use --require-no-avx2 only on a native test system")
    digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    for model, expected in (MODELS.items() if qemu else [("native", None)]):
        cmd = [str(qemu), "-cpu", model] if qemu else []
        for mode, workers in [("auto", "1"), ("auto", "parallel"), ("base", "1"), ("sse2", "1")]:
            result = subprocess.run([*cmd, str(binary), mode, workers], check=True,
                                    capture_output=True, timeout=120)
            row = json.loads(result.stdout)
            detected = (row["avx"], row["avx2"])
            if any(type(bit) is not bool for bit in detected) or (expected and detected != expected):
                raise ValueError(f"{model} unexpected feature combination {detected}")
            if require_no_avx2 and detected[1]:
                raise ValueError("native CPU exposes AVX2")
            path = ("avx2" if detected[1] else "sse2") if mode == "auto" else mode
            if (row["path"] != path or row["bytes"] != 16777229 or row["count"] != 212370
                    or row["workers"] != (1 if workers == "1" else min(8, row["available"]))):
                raise ValueError(f"{model} inconsistent dispatch or output")
            print(json.dumps(dict(model=model, mode=mode, path=path, avx=row["avx"],
                                  avx2=row["avx2"], workers=row["workers"], sha256=digest)))
    if hashlib.sha256(binary.read_bytes()).hexdigest() != digest:
        raise ValueError("sample changed during the run")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, help="trusted demo executable")
    parser.add_argument("--qemu", type=Path, help="qemu-x86_64 executable for an x64 Linux build")
    parser.add_argument("--require-no-avx2", action="store_true")
    args = parser.parse_args()
    try:
        verify(args.binary.resolve(strict=True), args.qemu.resolve(strict=True) if args.qemu else None,
               args.require_no_avx2)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        print(f"CPU check failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
