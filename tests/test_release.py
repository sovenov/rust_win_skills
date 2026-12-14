"""Negative tests use synthetic tables. No system DLLs are required."""
import struct
import tempfile
import unittest
from pathlib import Path

from test_skills import DEV, imports, load_script

release = load_script(DEV / "scripts/inspect_release.py")


def schema():
    key = "api-ms-demo-l1-2-3"
    data = bytearray(92)

    def store(text):
        offset = len(data)
        data.extend(text.encode("utf-16-le"))
        return offset, len(data) - offset

    start, length = store(key)
    struct.pack_into("<6I", data, 28, 0, start, length, length - 4, 52, 2)
    struct.pack_into("<5I", data, 52, 0, 0, 0, *store("Host.dll"))
    struct.pack_into("<5I", data, 72, 0, *store("A.dll"), *store("B.dll"))
    struct.pack_into("<7I", data, 0, 6, len(data), 0, 1, 28, 0, 0)
    return data


class Loader(unittest.TestCase):
    def test_schema(self):
        db = imports.parse_schema(schema())
        key = "api-ms-demo-l1-2-3"
        self.assertEqual(db.lookup(key), key)
        self.assertEqual(db.lookup(key[:-1] + "0"), key)
        self.assertIsNone(db.lookup(key[:-1] + "4"))
        self.assertIsNone(db.lookup("api-ms-demo-l1-1-0"))
        self.assertEqual(db[key], {"": "host.dll", "a.dll": "b.dll"})
        db.families[key[:-2]].append("ambiguous")
        self.assertIsNone(db.lookup(key[:-1] + "1"))

    def test_incomplete(self):
        for offset, value in [(0, 4), (4, 0), (12, 0), (16, 999), (36, 3), (40, 45),
                              (44, 5000), (48, 100000), (68, 99), (80, 0)]:
            raw = schema()
            struct.pack_into("<I", raw, offset, value)
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                imports.parse_schema(raw)
        with self.assertRaises(ValueError):
            imports.parse_schema(b"")

    def trace(self, a, b=None, arch=1, name="a.dll"):
        cache = {"A": (1, {"Go": a}), "B": (arch, {7: b})}
        return imports.resolve(imports.Entry(name, "Go"), "p.exe", 1,
                               {"a.dll": "A", "b.dll": "B"}, cache, imports.parse_schema(schema()))

    def test_forward_alias_ordinal(self):
        status, hops = self.trace("api-ms-demo-l1-2-1.#7")
        self.assertEqual(status, "matched")
        self.assertEqual(hops[1]["host"], "b.dll")
        self.assertEqual(hops[2]["symbol"], 7)
        self.assertEqual(self.trace("b.dll.#7", "a.Go")[0], "cycle")
        self.assertEqual(self.trace("B.#7", arch=2)[0], "wrong-machine")
        self.assertEqual(self.trace("B.Missing")[0], "missing-symbol")
        self.assertEqual(self.trace("bad/path.X")[0], "bad-forward")
        self.assertEqual(self.trace("b.#70000")[0], "bad-forward")
        self.assertEqual(self.trace("other.X")[0], "unresolved-dll")
        self.assertEqual(self.trace("ext-ms-demo-l1-2-0.Go")[0], "unresolved-contract")
        self.assertEqual(self.trace(None, name="api-plugin.dll")[0], "unresolved-dll")
        self.assertEqual(imports.severity("missing-symbol", True, True), "review")
        self.assertEqual(imports.severity("cycle", True), "review")
        self.assertEqual(imports.severity("missing-symbol", True), "error")

    def test_depth_limit(self):
        cache = {n: (1, {"Go": f"d{n+1}.Go"}) for n in range(1, 40)}
        status, hops = imports.resolve(imports.Entry("d1.dll", "Go"), "p.exe", 1,
                                      {f"d{n}.dll": n for n in cache}, cache, {})
        self.assertEqual((status, len(hops)), ("depth-limit", 32))


class Symbols(unittest.TestCase):
    def test_identity_and_invalid_stream(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "a.pdb"
            data = bytearray(512 * 6)
            data[:32] = b"Microsoft C/C++ MSF 7.00\r\n\x1aDS\0\0\0"
            struct.pack_into("<6I", data, 32, 512, 0, 6, 16, 0, 3)
            struct.pack_into("<I", data, 512 * 3, 4)
            struct.pack_into("<4I", data, 512 * 4, 2, 0xffffffff, 28, 5)
            struct.pack_into("<I16s", data, 512 * 5 + 8, 3, bytes(range(16)))
            path.write_bytes(data)
            self.assertEqual(release.pdb_identity(path), "03020100-0504-0706-0809-0a0b0c0d0e0f:3")
            struct.pack_into("<I", data, 512 * 4 + 12, 42)
            for bad in (data, data[:48], b"", data[:-1]):
                path.write_bytes(bad)
                with self.assertRaises(ValueError):
                    release.pdb_identity(path)
