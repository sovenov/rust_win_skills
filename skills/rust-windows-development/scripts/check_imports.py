"""Inventory Windows PE imports or compare them with selected DLL directories."""

import argparse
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
        return "unresolved-dll"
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


def run(args):
    files = index_files(args.dll_dir)
    cache = {}
    status = 0
    print("Comparison" if args.dll_dir else "Inventory only", args.label)
    for path in args.images:
        machine, entries = inspect(path)
        print(f"{path.name}  machine=0x{machine:04X}  imports={len(entries)}")
        counts = Counter()
        reported = set()
        if not entries:
            print("No imports found. Inspect the image and its runtime loads manually.")
            status = status or 2
        for entry in entries:
            symbol = entry.symbol if isinstance(entry.symbol, str) else f"#{entry.symbol}"
            kind = "delay" if entry.delayed else "direct"
            if not args.dll_dir:
                print(f"  {kind} {entry.dll}!{symbol}")
                continue
            if entry.dll not in cache and entry.dll in files and not entry.dll.startswith(
                ("api-ms-", "ext-ms-")
            ):
                cache[entry.dll] = inspect(files[entry.dll], exports=True)
            result = compare(entry, machine, cache.get(entry.dll))
            counts[result] += 1
            if result in ("missing-symbol", "wrong-machine"):
                status = 1
            elif result != "matched":
                status = status or 2
            if result == "matched" and not args.verbose:
                continue
            if result in ("api-set", "unresolved-dll", "wrong-machine") and not args.verbose:
                key = (result, kind, entry.dll)
                if key not in reported:
                    print(f"  {result} {kind} {entry.dll}")
                    reported.add(key)
                continue
            detail = ""
            if result == "forwarded":
                detail = " -> " + cache[entry.dll][1][entry.symbol]
            print(f"  {result} {kind} {entry.dll}!{symbol}{detail}")
        if args.dll_dir:
            print("  " + " ".join(f"{key}={counts[key]}" for key in sorted(counts)))
    if args.dll_dir:
        for dll in sorted(cache):
            print(f"  {dll} from {files[dll]}")
    print("Static evidence only. Test the shipping configuration on the target OS.")
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path, nargs="+", help="shipping EXE/DLL files")
    parser.add_argument("--dll-dir", type=Path, action="append", default=[],
                        help="reference DLL directory, repeat in desired priority order")
    parser.add_argument("--label", default="", help="reference OS build and architecture")
    parser.add_argument("--verbose", action="store_true", help="print every symbol")
    args = parser.parse_args()
    try:
        return run(args)
    except (OSError, ValueError, pefile.PEFormatError) as exc:
        print(f"Cannot complete analysis: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
