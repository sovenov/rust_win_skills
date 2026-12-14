"""Exercise only the three trusted example programs built in this checkout."""

from pathlib import Path
import subprocess
import sys
import tempfile

import pefile

from check_examples import check


def run(exe, *args, code=0):
    completed = subprocess.run([exe, *args], timeout=10, capture_output=True)
    if completed.returncode != code:
        raise ValueError(f"{exe.name} {args}: {completed.returncode}, expected {code}", completed.stderr)
    return completed.stdout


def verify(paths):
    if sorted(p.stem for p in paths) != ["console", "desktop", "tray"]:
        raise ValueError("expected console, desktop and tray")
    for path in paths:
        check(path, console=path.stem == "console")
        with pefile.PE(str(path)) as pe:
            kinds = {entry.id for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries}
            if not {3, 14, 16, 24} <= kinds:
                raise ValueError(f"Missing icon, version or manifest in {path}")
        if path.stem == "console":
            with tempfile.TemporaryDirectory() as root:
                fixture = Path(root) / "Данные 1.txt"
                run(path, code=2)
                run(path, fixture, code=1)
                fixture.write_bytes(b"123\x00\r\n")
                if run(path, fixture).strip() != b"6":
                    raise ValueError("unexpected file length")
        else:
            # Exercises message pump and normal destruction without touching the user's tray.
            run(path, "--smoke")
        print(f"{path.name} resource and smoke checks passed")


if __name__ == "__main__":
    verify([Path(path) for path in sys.argv[1:]])
