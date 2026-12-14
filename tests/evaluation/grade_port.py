"""Grade a manually reviewed, trusted port executable against the Python fixture."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).with_name("source.py")


def cases():
    return {
        "basic": ["", "A\t1\n", "\ufeffЗапись\t12.34\r\nЗал\t0\r\n",
                  "  Tea  \t4.00\n\n Coffee\t5\n", "Книга\t0\rA\t1\r", " \n \r\n"],
        "numeric": ["A\t0.005\nB\t0.015\nC\t-0.005\nD\t-0.015",
                    "north\t2.675\nsouth\t2.685\nwest\t2.6751",
                    "X\t1.5\nY\t1.4\nX\t-4.7450",
                    "z\t999999999999.9999\na\t-0.0001\ne\t-1.0225",
                    "m\t-0.00\nm\t-0.0000\nK\t0.0051"],
        "invalid": ["\nA\t1\nbad\n", "A\tbad\n", "A\t2\t3\n", " \t1\n", "A\t\n",
                    "one\t2\n\n\nbad\tNaN", "x\tInfinity\n", "a\t1.0.1", "a\t--1"],
    }


def observe(command, source, destination):
    destination.write_bytes(b"keep previous file")
    result = subprocess.run([*command, str(source), str(destination)], capture_output=True,
                            cwd=destination.parent, timeout=5)
    return (result.returncode, result.stdout, result.stderr,
            destination.read_bytes() if destination.is_file() else None,
            source.read_bytes() if source.is_file() else None)


def grade(exe):
    failures = {}
    exe = exe.resolve(strict=True)
    with tempfile.TemporaryDirectory() as temp:
        for group, inputs in cases().items():
            misses = []
            for index, content in enumerate(inputs):
                root = Path(temp) / f"{group}-{index}"
                root.mkdir()
                source, dest = root / "Список 1.tsv", root / "Итог 2.tsv"
                data = content.encode("utf-8")
                source.write_bytes(data)
                expected = observe([sys.executable, "-B", SOURCE], source, dest)
                if observe([exe], source, dest) != expected:
                    misses.append(index)
            failures[group] = misses
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path, help="reviewed, locally compiled port.exe")
    result = grade(parser.parse_args().exe)
    print(result)
    raise SystemExit(int(any(result.values())))
