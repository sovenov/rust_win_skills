"""Read linked x86/x64 PE metadata and optionally match MSVC MSF 7 PDBs. Never executes input."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import uuid

import pefile


def pdb_identity(path):
    """Read just the directory and start of stream 1, with explicit size limits."""
    with path.open("rb") as f:
        size = f.seek(0, 2)
        f.seek(0)
        header = f.read(56)
        if len(header) != 56 or header[:32] != b"Microsoft C/C++ MSF 7.00\r\n\x1aDS\0\0\0":
            raise ValueError("expected MSF 7")
        block, _, count, length, _, table = struct.unpack_from("<6I", header, 32)
        if block not in (512, 1024, 2048, 4096, 8192, 16384, 32768) or size != block * count:
            raise ValueError("unsupported PDB block layout")

        def page(index):
            if not 0 < index < count:
                raise ValueError("PDB block outside file")
            f.seek(index * block)
            return f.read(block)

        pages = (length + block - 1) // block
        if not 12 <= length <= 16 * 1024 * 1024 or pages * 4 > block:
            raise ValueError("unsupported PDB directory")
        indices = struct.unpack_from(f"<{pages}I", page(table))
        directory = b"".join(page(i) for i in indices)[:length]
        streams, unused, info = struct.unpack_from("<3I", directory)
        if not 2 <= streams <= length // 4 - 1 or not 28 <= info < 0xffffffff:
            raise ValueError("missing PDB information stream")
        skip = 0 if unused == 0xffffffff else (unused + block - 1) // block
        index, = struct.unpack_from("<I", directory, 4 * (streams + 1 + skip))
        data = page(index)
        return identity(data[12:28], struct.unpack_from("<I", data, 8)[0])


def identity(guid, age):
    return f"{uuid.UUID(bytes_le=guid)}:{age}"


def inspect(path, symbols=None):
    with pefile.PE(str(path), fast_load=True) as pe:
        pe.parse_data_directories(directories=[5, 6, 10])
        arch = {0x14c: "x86", 0x8664: "x64"}.get(pe.FILE_HEADER.Machine)
        if not arch:
            raise ValueError("expected an x86/x64 image")
        flags = pe.OPTIONAL_HEADER.DllCharacteristics
        config = getattr(getattr(pe, "DIRECTORY_ENTRY_LOAD_CONFIG", None), "struct", None)
        guard = getattr(config, "GuardFlags", 0)
        functions = getattr(config, "GuardCFFunctionCount", 0)
        protections = {
            "aslr": bool(flags & 0x40 and not pe.FILE_HEADER.Characteristics & 1 and
                         getattr(pe, "DIRECTORY_ENTRY_BASERELOC", [])),
            "nx": bool(flags & 0x100),
            "cfg": bool(flags & 0x4000 and guard & 0x500 == 0x500 and functions and
                        getattr(config, "GuardCFFunctionTable", 0)),
        }
        if arch == "x64":
            protections["high_entropy"] = bool(flags & 0x20)
        records = []
        for entry in getattr(pe, "DIRECTORY_ENTRY_DEBUG", []):
            s = entry.struct
            if s.Type == 2 and 25 <= s.SizeOfData <= 65536:
                data = pe.get_data(s.AddressOfRawData, s.SizeOfData)
                if data[:4] == b"RSDS":
                    records.append((identity(data[4:20], struct.unpack_from("<I", data, 20)[0]),
                                    data[24:].split(b"\0", 1)[0].decode("utf-8")))
        if len(records) > 1:
            raise ValueError("ambiguous CodeView records")
        expected, name = records[0] if records else (None, "")
        portable = bool(name) and not any(c in name for c in "/\\:")
        report = dict(file=path.name, architecture=arch, protections=protections,
                      guard_flags=hex(guard), guard_functions=functions,
                      pdb_id=expected, pdb_basename_only=portable)
        if symbols is not None:
            # Index trusted, explicitly supplied files. Do not follow embedded paths.
            matches = [p for p in symbols.iterdir() if p.is_file() and p.suffix.lower() == ".pdb"
                       and p.name.lower() == name.lower() and not p.is_symlink()]
            report["symbols_match"] = portable and len(matches) == 1 and pdb_identity(matches[0]) == expected
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    report["sha256"] = digest.hexdigest()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path, nargs="+")
    parser.add_argument("--symbols", type=Path, help="require basename-only RSDS and matching local PDB GUID and age")
    parser.add_argument("--require-hardening", action="store_true")
    args = parser.parse_args()
    status = 0
    for path in args.images:
        try:
            row = inspect(path, args.symbols)
            if (args.require_hardening and not all(row["protections"].values())) or not row.get("symbols_match", True):
                status = max(status, 1)
        except (OSError, ValueError, struct.error, pefile.PEFormatError) as exc:
            row = dict(file=path.name, error=str(exc))
            status = 2
        print(json.dumps(row))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
