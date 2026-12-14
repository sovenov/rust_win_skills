"""Inventory Windows PE imports or compare them with selected DLL directories."""

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re
import struct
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


class Contracts(dict):
    """Keep v6 hashed-name families separate from exact contract names."""

    def __init__(self):
        super().__init__()
        self.families = {}

    def lookup(self, key):
        if key in self:
            return key
        prefix, _, number = key.rpartition("-")
        names = self.families.get(prefix, [])
        if len(names) == 1 and re.fullmatch(r"[0-9]{1,5}", number):
            candidate = names[0]
            if int(number) <= int(candidate.rsplit("-", 1)[1]):
                return candidate
        return None


def parse_schema(raw):
    """Read a bounded v6 .apiset namespace. Preserve importer-specific aliases."""
    if len(raw) < 28:
        raise ValueError("truncated API schema")
    version, size, _, count, offset, _, _ = struct.unpack_from("<7I", raw)
    if version != 6 or not 28 <= size <= len(raw) or not 1 <= count <= 65536:
        raise ValueError("expected a complete version 6 API schema")

    def text(at, length):
        if length % 2 or length > 2048 or at + length > size:
            raise ValueError("invalid API schema string")
        value = raw[at:at + length].decode("utf-16-le").lower()
        if value and not re.fullmatch(r"[a-z0-9_.+-]+", value):
            raise ValueError("invalid API schema identifier")
        return value

    mapping = Contracts()
    budget = 131072
    for pos in range(offset, offset + 24 * count, 24):
        if pos + 24 > size:
            raise ValueError("truncated API namespace entry")
        _, key_at, key_len, hashed_len, base, n = struct.unpack_from("<6I", raw, pos)
        key = text(key_at, key_len).removesuffix(".dll")
        budget -= n
        if not key or key in mapping or base + 20 * n > size or budget < 0:
            raise ValueError("ambiguous or invalid API namespace")
        hosts = {}
        for at in range(base, base + 20 * n, 20):
            _, name_at, name_len, host_at, host_len = struct.unpack_from("<5I", raw, at)
            importer = text(name_at, name_len)
            if importer in hosts:
                raise ValueError("duplicate API host rule")
            hosts[importer] = text(host_at, host_len)
        if hashed_len > key_len or hashed_len % 2:
            raise ValueError("bad schema key length")
        prefix = text(key_at, hashed_len)
        if prefix and re.fullmatch(r"-[0-9]{1,5}", key[len(prefix):]):
            mapping.families.setdefault(prefix, []).append(key)
        mapping[key] = hosts
    return mapping


def load_schema(path):
    with pefile.PE(str(path), fast_load=True) as pe:
        tables = [s for s in pe.sections if s.Name.rstrip(b"\0") == b".apiset"]
        if len(tables) != 1 or tables[0].SizeOfRawData > 16 * 1024 * 1024:
            raise ValueError("expected one API schema section")
        return parse_schema(tables[0].get_data())


def is_contract(module):
    return module.startswith(("api-ms-", "ext-ms-"))


def compare(entry, machine, candidate):
    """Keep direct mismatches distinct from loader-dependent decisions."""
    if is_contract(entry.dll):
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


def resolve(entry, importer, machine, files, cache, mapping):
    """Follow only indexed files. Report a finite trace even for cycles or bad inputs."""
    module, symbol = entry.dll, entry.symbol
    chain, seen = [], set()
    for _ in range(32):
        key = module, symbol, importer
        hop = dict(module=module, symbol=symbol)
        chain.append(hop)
        if key in seen:
            return "cycle", chain
        seen.add(key)
        if is_contract(module):
            contract = module.removesuffix(".dll")
            key_name = mapping.lookup(contract) if isinstance(mapping, Contracts) else contract
            hosts = mapping.get(key_name, {})
            if key_name:
                hop["contract"] = key_name
            host = hosts.get(importer, hosts.get(""))
            if not host:
                return "unresolved-contract", chain
            hop["host"] = module = host
            continue
        path = files.get(module)
        if not path:
            return "unresolved-dll", chain
        hop["source"] = str(path)
        if path not in cache:
            cache[path] = inspect(path, exports=True)
        candidate = cache[path]
        result = compare(Entry(module, symbol), machine, candidate)
        if result != "forwarded":
            return result, chain
        forward = candidate[1][symbol]
        hop["forward"] = forward
        # PE forwarders normally omit .dll. Preserve case and dots in the export.
        match = re.fullmatch(r"([A-Za-z0-9_+-]+)(?:\.[dD][lL][lL])?\.(.+)", forward)
        if not match:
            return "bad-forward", chain
        importer, module, symbol = module, match[1].lower() + ".dll", match[2]
        if symbol.startswith("#"):
            if not re.fullmatch(r"#[0-9]{1,5}", symbol) or int(symbol[1:]) > 65535:
                return "bad-forward", chain
            symbol = int(symbol[1:])
    return "depth-limit", chain


def severity(result, strict, delayed=False):
    if result == "matched":
        return "ok"
    if delayed:
        return "review"
    if result in {"wrong-machine", "missing-symbol"} or (strict and result == "unresolved-dll"):
        return "error"
    # An unproven contract or ambiguous chain must never certify a build.
    return "review"


def analyze(images, directories, *, bundle=None, strict=False, label="", schema=None):
    """Audit each explicitly selected image. Never follow a path supplied by a PE."""
    if strict and not directories:
        raise ValueError("--strict needs --dll-dir for a complete reference set")
    if schema and not directories:
        raise ValueError("--api-set-schema requires --dll-dir")
    mapping = load_schema(schema) if schema else {}
    local = index_files([bundle]) if bundle else {}
    files = {**index_files(directories), **local}
    comparing = bool(directories or bundle)
    cache = {}
    totals = Counter()
    report = dict(mode="strict" if strict else "compare" if comparing else "inventory",
                  label=label, schema=str(schema) if schema else None, contracts=len(mapping),
                  directories=[str(d) for d in directories],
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
                result, hops = resolve(entry, path.name.lower(), machine, files, cache, mapping)
                row["chain"] = hops
                for key in ("source", "forward"):
                    if key in hops[0]:
                        row[key] = hops[0][key]
                level = severity(result, strict, entry.delayed)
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
            if result in {"unresolved-contract", "unresolved-dll", "wrong-machine"} and not verbose and len(row.get("chain", [])) == 1:
                key = (kind, module)
                if key in reported:
                    continue
                reported.add(key)
                print(f"  {prefix}{kind} {module}")
                continue
            suffix = "".join(f" -> {h['module']}!{h['symbol']}" for h in row.get("chain", [])[1:])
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
    parser.add_argument("--api-set-schema", type=Path, help="target System32/apisetschema.dll, v6 only")
    parser.add_argument("--strict", action="store_true",
                        help="fail on missing required DLLs in a complete baseline, review unresolved contracts")
    parser.add_argument("--label", default="", help="reference OS build and architecture")
    parser.add_argument("--verbose", action="store_true", help="print every symbol and selected path")
    parser.add_argument("--json", action="store_true", help="write all findings as one JSON document")
    args = parser.parse_args(argv)
    try:
        report = analyze(args.images, args.dll_dir, bundle=args.bundle_dir,
                         strict=args.strict, label=args.label, schema=args.api_set_schema)
    except (OSError, ValueError, AttributeError, struct.error, pefile.PEFormatError) as exc:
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
