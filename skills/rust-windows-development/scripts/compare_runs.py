"""Compare recorded behavior or regular-file trees. Never execute either application."""

import argparse
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path
import stat
import sys


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def invalid_number(_value):
    raise ValueError("expected a finite JSON number")


def observations(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
                      parse_int=Decimal, parse_float=Decimal, parse_constant=invalid_number)
    if not isinstance(data, dict) or not data:
        raise ValueError("expected a nonempty case map")
    if any(not key.strip() or not isinstance(row, dict) or not row for key, row in data.items()):
        raise ValueError("each case needs an ID and at least one observation")
    return data


def kind(path):
    info = path.lstat()
    # Python 3.10 cannot rely on Path.is_junction().
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("links and reparse points require separate review")
    if stat.S_ISDIR(info.st_mode):
        return "files"
    if stat.S_ISREG(info.st_mode):
        return "cases"
    raise ValueError("expected a regular file or directory")


def files(root):
    result = {}
    pending = [root]
    while pending:
        for child in pending.pop().iterdir():
            if child.name == ".record-cli.incomplete":
                raise ValueError("unfinished CLI recording")
            if kind(child) == "files":
                pending.append(child)
                continue
            digest = sha256()
            with child.open("rb") as data:
                for chunk in iter(lambda: data.read(1024 * 256), b""):
                    digest.update(chunk)
            result[child.relative_to(root).as_posix()] = digest.digest()
    return result


def differences(expected, actual, path=""):
    """Use JSON Pointer paths and avoid printing observation values."""
    if type(expected) is not type(actual):
        yield {"path": path, "change": "type"}
    elif isinstance(expected, dict):
        for key in sorted(expected.keys() | actual.keys()):
            field = path + "/" + key.replace("~", "~0").replace("/", "~1")
            if key not in actual:
                yield {"path": field, "change": "missing"}
            elif key not in expected:
                yield {"path": field, "change": "extra"}
            else:
                yield from differences(expected[key], actual[key], field)
    elif isinstance(expected, list):
        for i, (left, right) in enumerate(zip(expected, actual)):
            yield from differences(left, right, f"{path}/{i}")
        if len(expected) != len(actual):
            yield {"path": path, "change": "length"}
    elif expected != actual:
        yield {"path": path, "change": "value"}


def compare(left, right):
    if left.samefile(right):
        raise ValueError("choose two separate snapshots")
    mode = kind(left)
    if mode != kind(right):
        raise ValueError("choose two JSON files or two output directories")
    read = files if mode == "files" else observations
    baseline, candidate = read(left), read(right)
    if not baseline and not candidate:
        raise ValueError("no files to compare")
    changes = list(differences(baseline, candidate))
    return {"mode": mode, "baseline": len(baseline), "candidate": len(candidate),
            "status": "different" if changes else "equal", "changes": changes}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--json", action="store_true", help="print the full machine-readable report")
    args = parser.parse_args(argv)
    try:
        report = compare(args.baseline, args.candidate)
    except (OSError, ValueError, RecursionError, InvalidOperation) as exc:
        if args.json:
            print(json.dumps({"status": "invalid", "error": str(exc)}))
        else:
            print(f"Cannot compare: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"{report['status']} / {report['mode']} / {report['baseline']} vs {report['candidate']}")
        for change in report["changes"]:
            print(change["change"], json.dumps(change["path"]))
    return int(bool(report["changes"]))


if __name__ == "__main__":
    raise SystemExit(main())
