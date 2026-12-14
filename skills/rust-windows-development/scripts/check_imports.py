"""Inventory Windows PE imports or compare them with selected DLL directories."""

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import sys

try:
    import pefile
except ImportError:
    print("Install pefile in the analysis environment (see compatibility.md).", file=sys.stderr)
    sys.exit(2)


@dataclass(frozen=True)
class Entry:
    dll: str
    symbol: str | int
    delayed: bool = False


def name(data):
    """PE names are byte strings. Preserve case and reject undecodable inputs."""
    return data.decode("ascii")


def inspect(path, *, exports=False):
    """Parse only relevant directories and close pefile's mapping immediately."""
    tables = ["EXPORT"] if exports else ["IMPORT", "DELAY_IMPORT"]
    with pefile.PE(str(path), fast_load=True) as pe:
        directories = [pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_" + t] for t in tables]
        pe.parse_data_directories(directories=directories)
        for table, index in zip(tables, directories):
            headers = pe.OPTIONAL_HEADER.DATA_DIRECTORY
            if index < len(headers) and headers[index].VirtualAddress and not hasattr(
                pe, "DIRECTORY_ENTRY_" + table
            ):
                raise ValueError(f"unreadable {table} table in {path}")
        machine = pe.FILE_HEADER.Machine
        if exports:
            symbols = {}
            for sym in getattr(getattr(pe, "DIRECTORY_ENTRY_EXPORT", None), "symbols", ()):
                if not sym.address:
                    continue
                forward = name(sym.forwarder) if sym.forwarder else None
                symbols[sym.ordinal] = forward
                if sym.name:
                    symbols[name(sym.name)] = forward
            return machine, symbols

        entries = []
        for table in tables:
            for library in getattr(pe, "DIRECTORY_ENTRY_" + table, ()):
                module = name(library.dll).lower()
                for item in library.imports:
                    symbol = item.ordinal if item.import_by_ordinal else name(item.name)
                    entries.append(Entry(module, symbol, table == "DELAY_IMPORT"))
        return machine, entries


def compare(entry, machine, candidate):
    """Keep direct mismatches distinct from loader-dependent decisions."""
    if entry.dll.startswith(("api-ms-", "ext-ms-")):
        return "api-set"
    if candidate is None:
        return "review-delay" if entry.delayed else "unresolved-dll"
    target, exports = candidate
    if target != machine:
        return "review-delay" if entry.delayed else "wrong-machine"
    if entry.symbol not in exports:
        return "review-delay" if entry.delayed else "missing-symbol"
    if exports[entry.symbol]:
        return "forwarded"
    return "matched"


def index_files(directories):
    # Only index explicitly provided directories. Never open a path constructed
    # from a string embedded in the image under analysis.
    files = {}
    for directory in directories:
        seen = set()
        for path in directory.iterdir():
            if path.suffix.lower() != ".dll" or not path.is_file():
                continue
            key = path.name.lower()
            if key in seen:
                raise ValueError(f"ambiguous module {key} in {directory}")
            seen.add(key)
            files.setdefault(key, path)
    return files


def severity(result, strict):
    if result in {"wrong-machine", "missing-symbol"} or (strict and result == "unresolved-dll"):
        return "error"
    if result in {"api-set", "forwarded"}:
        return "info" if strict else "review"
    if result in {"unresolved-dll", "review-delay", "empty"}:
        return "review"
    return "ok"


def analyze(images, directories, *, bundle=None, strict=False, label=""):
    """Audit each explicitly selected image. Never follow a path supplied by a PE."""
    if strict and not directories:
        raise ValueError("--strict needs --dll-dir for a complete reference set")
    local = index_files([bundle]) if bundle else {}
    files = {**index_files(directories), **local}
    comparing = bool(directories or bundle)
    cache = {}
    totals = Counter()
    report = dict(mode="strict" if strict else "compare" if comparing else "inventory",
                  label=label, directories=[str(d) for d in directories],
                  bundle=str(bundle) if bundle else None, images=[])
    # Include bundled libraries even if they are only loaded dynamically.
    for path in dict.fromkeys([*images, *sorted(local.values())]):
        machine, entries = inspect(path)
        rows = []
        counts = Counter()
        if not entries:
            totals["review"] += 1
            counts["empty"] += 1
        for entry in entries:
            row = dict(module=entry.dll, symbol=entry.symbol,
                       kind="delay" if entry.delayed else "direct")
            if comparing:
                candidate = None if entry.dll.startswith(("api-ms-", "ext-ms-")) else files.get(entry.dll)
                if candidate is not None:
                    if candidate not in cache:
                        cache[candidate] = inspect(candidate, exports=True)
                    row["source"] = str(candidate)
                result = compare(entry, machine, cache.get(candidate))
                if result == "forwarded":
                    row["forward"] = cache[candidate][1][entry.symbol]
                level = severity(result, strict)
                totals[level] += 1
                counts[result] += 1
                row.update(result=result, severity=level)
            rows.append(row)
        report["images"].append(dict(path=str(path), machine=f"0x{machine:04X}",
                                     counts=dict(counts), imports=rows))
    code = 1 if totals["error"] else 2 if totals["review"] else 0
    report.update(exit_code=code, totals=dict(totals), status=("complete", "mismatch", "review")[code])
    return report


def display(report, verbose):
    print(report["mode"], report["label"])
    for image in report["images"]:
        print(f"{Path(image['path']).name}  machine={image['machine']}  imports={len(image['imports'])}")
        reported = set()
        for row in image["imports"]:
            result = row.get("result", "")
            if result == "matched" and not verbose:
                continue
            module, kind, symbol = row["module"], row["kind"], row["symbol"]
            prefix = f"{row['severity']} {result} " if result else ""
            if result in {"api-set", "unresolved-dll", "wrong-machine"} and not verbose:
                key = (kind, module)
                if key in reported:
                    continue
                reported.add(key)
                print(f"  {prefix}{kind} {module}")
                continue
            suffix = " -> " + row["forward"] if "forward" in row else ""
            if verbose and "source" in row:
                suffix += " from " + row["source"]
            print(f"  {prefix}{kind} {module}!{'#' if isinstance(symbol, int) else ''}{symbol}{suffix}")
        if image["counts"]:
            print("  " + "  ".join(f"{k}={v}" for k, v in sorted(image["counts"].items())))
    print(f"{report['status']}. Static evidence only. Test the shipping configuration on the target OS.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path, nargs="+", help="shipping EXE/DLL files")
    parser.add_argument("--dll-dir", type=Path, action="append", default=[],
                        help="reference DLL directory, repeat in desired priority order")
    parser.add_argument("--bundle-dir", type=Path,
                        help="also inspect every DLL directly in this directory and prefer those copies")
    parser.add_argument("--strict", action="store_true",
                        help="assume a complete baseline, fail on missing required DLLs, report contracts and forwards as info")
    parser.add_argument("--label", default="", help="reference OS build and architecture")
    parser.add_argument("--verbose", action="store_true", help="print every symbol and selected path")
    parser.add_argument("--json", action="store_true", help="write all findings as one JSON document")
    args = parser.parse_args(argv)
    try:
        report = analyze(args.images, args.dll_dir, bundle=args.bundle_dir,
                         strict=args.strict, label=args.label)
    except (OSError, ValueError, pefile.PEFormatError) as exc:
        if args.json:
            print(json.dumps(dict(status="invalid", exit_code=2, error=str(exc))))
        else:
            print(f"Cannot complete analysis: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        display(report, args.verbose)
    return report["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
