"""Offline checks for the installed content and executable skill helpers."""

import csv
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

import yaml

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "skills/rust-windows-development"
UI = ROOT / "skills/rust-windows-ui-design"
DEMO = UI / "assets/transfer-queue"


def load_script(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    return module


colors = load_script(UI / "scripts/check_contrast.py")
frames = load_script(UI / "scripts/frame_times.py")
imports = load_script(DEV / "scripts/check_imports.py")


class Packages(unittest.TestCase):
    def test_independent_packages(self):
        for skill in (DEV, UI):
            with self.subTest(skill=skill.name):
                raw = (skill / "SKILL.md").read_text(encoding="utf-8")
                self.assertTrue(raw.startswith("---\n"))
                meta = yaml.safe_load(raw.split("---\n", 2)[1])
                self.assertEqual(meta["name"], skill.name)
                self.assertEqual(meta["metadata"]["version"], "1.0.0")
                self.assertTrue(0 < len(meta["description"]) <= 1024)
                interface = yaml.safe_load((skill / "agents/openai.yaml").read_text(encoding="utf-8"))["interface"]
                self.assertIn("$" + skill.name, interface["default_prompt"])
                for key in ("icon_small", "icon_large"):
                    icon = (skill / interface[key]).resolve()
                    self.assertTrue(icon.is_relative_to(skill / "assets"))
                    self.assertEqual(ElementTree.parse(icon).getroot().tag, "{http://www.w3.org/2000/svg}svg")
                self.assertRegex(interface["brand_color"], r"^#[a-fA-F0-9]{6}$")
                self.assertTrue(25 <= len(interface["short_description"]) <= 64)
                # Traverse only local documentation links, as an isolated install would.
                seen = set()
                pending = [skill / "SKILL.md"]
                while pending:
                    doc = pending.pop()
                    if doc in seen:
                        continue
                    seen.add(doc)
                    for href in re.findall(r"\]\(([^)\n]+)\)", doc.read_text(encoding="utf-8")):
                        if href.startswith("https://"):
                            continue
                        path = (doc.parent / href).resolve()
                        self.assertTrue(path.is_relative_to(skill), href)
                        self.assertTrue(path.is_file(), path)
                        if path.suffix == ".md":
                            pending.append(path)
                        else:
                            seen.add(path)
                for directory in ["references", "scripts"]:
                    for file in (skill / directory).iterdir():
                        if file.is_file():
                            self.assertIn(file, seen)

    def test_documentation_and_license(self):
        license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("Copyright (c) 2026 sovenov", license_text)
        for skill in (UI, DEV):
            self.assertEqual((skill / "LICENSE").read_text(encoding="utf-8"), license_text)
        for doc in (ROOT / "README.md", ROOT / "README.ru.md", ROOT / "tests/README.md",
                    ROOT / "tests/evaluation/README.md", ROOT / "tests/evaluation/RUBRIC.md",
                    ROOT / "tests/evaluation/FOLLOWUP.md", ROOT / "tests/evaluation/RUBRIC-2.md",
                    ROOT / "CHANGELOG.md", ROOT / "CHANGELOG.ru.md"):
            body = doc.read_text(encoding="utf-8")
            if doc.parent == ROOT and doc.name.startswith("README"):
                self.assertIn("sovenov/rust_win_skills", body)
                self.assertNotIn("OWNER/REPO", body)
                other = "README.ru.md" if doc.name == "README.md" else "README.md"
                self.assertIn(f"]({other})", body)
            for link in re.findall(r"\]\(([^)\n]+)\)", body):
                if not link.startswith("https://"):
                    self.assertTrue((doc.parent / link).is_file(), link)

    def test_published_evaluation(self):
        # Read the checked-in CSV only. Running model sessions always requires a separate opt-in.
        report = ROOT / "tests/evaluation/report.py"
        result = subprocess.run([sys.executable, "-B", report], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        for arm, total in (("control", 105), ("skill", 111)):
            self.assertIn(f"{arm} {total} / 120", result.stdout)
            self.assertIn(f"{total}/120", (report.parent / "README.md").read_text(encoding="utf-8"))

    def test_followup(self):
        report = ROOT / "tests/evaluation/followup.py"
        result = subprocess.run([sys.executable, "-B", report], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        for token in ("mean 192 of 240", "mean 212.5 of 240", "11 out of 288", "confirmed 16 of 16"):
            self.assertIn(token, result.stdout)

    def test_gallery_resources(self):
        gallery = UI / "assets/gallery"
        for name in ("index.html", "examples.html"):
            html = (gallery / name).read_text(encoding="utf-8")
            for resource in re.findall(r'(?:href|src)="([^"]+)"', html):
                if resource.startswith("#"):
                    self.assertIn(f'id="{resource[1:]}"', html)
                    continue
                path = (gallery / resource).resolve()
                self.assertTrue(path.is_relative_to(UI / "assets") and path.is_file(), path)
        previews = UI / "assets/previews"
        required = {"catalog", "catalog-menu", "system-colors"}
        required.update("study-" + name for name in ["fluent", "professional", "studio", "compact", "dashboard"])
        for layout in ("wide", "compact"):
            required.update(layout + "-" + state for state in ["light", "dark", "paused", "dark-paused"])
        data = json.loads((DEMO / "profiles.json").read_text(encoding="utf-8"))
        for profile in data["profiles"]:
            required.update(f'lab-{profile["id"]}-{theme}' for theme in ("light", "dark"))
        for name in required:
            png = (previews / (name + ".png")).read_bytes()
            self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"), name)
            self.assertIn(b"IEND", png[-12:])

    def test_demo_manifest_and_variants(self):
        root = ElementTree.parse(DEMO / "app.manifest")
        self.assertEqual(root.find(".//{*}dpiAwareness").text, "PerMonitorV2, PerMonitor")
        control = root.find(".//{*}dependency//{*}assemblyIdentity")
        self.assertEqual(control.attrib["name"], "Microsoft.Windows.Common-Controls")
        self.assertEqual(control.attrib["version"], "6.0.0.0")
        config = (DEMO / ".cargo/config.toml").read_text(encoding="utf-8")
        for arch in ("x86_64", "i686"):
            self.assertIn(f"[target.{arch}-pc-windows-msvc]", config)
        for path in ("src/bin/catalog.rs", "src/bin/style-lab.rs", "src/main.rs", "src/lib.rs", "Cargo.lock"):
            self.assertTrue((DEMO / path).is_file())


class StyleProfiles(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run([sys.executable, "-B", UI / "scripts/style_profiles.py", *args],
                              capture_output=True, encoding="utf-8")

    def test_offline_bundle_matches_sources(self):
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        bundle = (UI / "assets/gallery/data.js").read_text(encoding="utf-8")
        data = json.loads(bundle.split("const DESIGN = ", 1)[1].strip().removesuffix(";"))
        self.assertEqual(len(data["components"]), 56)
        self.assertEqual(len({c["group"] for c in data["components"]}), 7)
        self.assertEqual({p["id"] for p in data["profiles"]},
                         {"classic", "xp", "win7", "win10", "win11", "macos", "bootstrap",
                          "tailwind", "material", "minimal", "studio", "paper"})
        for profile in data["profiles"]:
            themes = {mode: profile[mode] for mode in ("light", "dark")}
            rows = list(colors.audit({"themes": themes, "pairs": data["pairs"]}))
            self.assertEqual(len(rows), 34)
            self.assertTrue(all(ratio >= minimum for *_, ratio, minimum in rows), profile["id"])

    def test_export_validation_and_round_trip(self):
        data = self.invoke("--export", "win7")
        self.assertEqual(data.returncode, 0, data.stderr)
        parsed = json.loads(data.stdout)
        self.assertEqual([p["id"] for p in parsed["profiles"]], ["win7"])
        self.assertEqual(self.invoke("--export", "unknown").returncode, 2)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "theme.json"

            def verify(obj, code):
                path.write_text(json.dumps(obj), encoding="utf-8")
                result = self.invoke("--input", path)
                self.assertEqual(result.returncode, code, result.stderr)

            verify(parsed, 0)
            self.assertEqual(self.invoke("--input", path, "--write-gallery").returncode, 2)
            verify({**parsed, "pairs": parsed["pairs"][:-1]}, 2)
            verify({**parsed, "profiles": parsed["profiles"] * 2}, 2)
            malformed = json.loads(data.stdout)
            malformed["profiles"][0]["metrics"]["control"] = 2
            verify(malformed, 2)
            theme = parsed["profiles"][0]["dark"]
            theme["ink"] = theme["surface"]
            verify(parsed, 1)
            del theme["ink"]
            verify(parsed, 2)


class Contrast(unittest.TestCase):
    def test_review_fixture(self):
        data = json.loads((DEMO / "palette.json").read_text())
        data["themes"]["light"]["accent"] = "#577AEB"
        data["themes"]["dark"]["muted"] = "#596175"
        rows = list(colors.audit(data))
        self.assertEqual(len(rows), 16)
        self.assertEqual(sum(ratio < minimum for *_, ratio, minimum in rows), 5)

    def test_endpoints_and_order(self):
        self.assertEqual(colors.contrast("#FFFFFF", "#000000"), 21)
        self.assertEqual(colors.contrast("#abcdef", "#ABCDEF"), 1)
        self.assertAlmostEqual(colors.contrast("#777777", "#ffffff"), 4.47809, places=4)

    def test_shipped_palette(self):
        data = json.loads((DEMO / "palette.json").read_text())
        rows = list(colors.audit(data))
        self.assertEqual({row[0] for row in rows}, {"light", "dark"})
        for theme, fg, bg, ratio, minimum in rows:
            self.assertGreaterEqual(ratio, minimum, (theme, fg, bg))

    def test_failure_and_input_codes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "palette.json"
            for value, code in [("#000000", 0), ("#777777", 1), ("#12345678", 2), ("red", 2)]:
                data = {"themes": {"a": {"fg": value, "bg": "#ffffff"}}, "pairs": [["fg", "bg", 4.5]]}
                path.write_text(json.dumps(data), encoding="utf-8")
                run = subprocess.run([sys.executable, colors.__file__, path], capture_output=True)
                self.assertEqual(run.returncode, code, run)

    def test_rejects_no_checks(self):
        with self.assertRaises(ValueError):
            list(colors.audit({"themes": {"a": {}}, "pairs": []}))
        with self.assertRaises(ValueError):
            list(colors.audit({"themes": {"a": {}}, "pairs": [["a", "b", float("nan")]]}))


class FrameTimes(unittest.TestCase):
    def test_budget_and_nearest_rank(self):
        data = "interval_ms\n" + "".join(f"{x}\n" for x in range(1, 101))
        stats = frames.summarize(io.StringIO(data), 50)
        self.assertEqual([stats[k] for k in ("p50_ms", "p95_ms", "p99_ms", "max_ms")],
                         [50, 95, 99, 100])
        self.assertEqual((stats["over_budget"], stats["over_2x_budget"]), (80, 60))

    def test_reject_invalid_traces(self):
        for row in ("nan", "inf", "-1", "0", "", "data", "3,2", '"missing'):
            with self.subTest(row=row), self.assertRaises((ValueError, csv.Error)):
                frames.summarize(io.StringIO(f"interval_ms\n{row}\n12\n"), 60, 1)
        for header in ("frame_time", "interval_ms,interval_ms"):
            with self.assertRaises(ValueError):
                frames.summarize(io.StringIO(header + "\n12\n"), 60)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "frames.csv"
            path.write_text("id,interval_ms\n1,43\n2,15.5\n3,16.1\n4,18\n5,36\n",
                            encoding="utf-8-sig")
            cmd = [sys.executable, "-B", frames.__file__, path]
            result = subprocess.run([*cmd, "--hz", "60", "--warmup", "1"],
                                    capture_output=True, check=True)
            row = json.loads(result.stdout)
            self.assertEqual((row["samples"], row["over_budget"], row["over_2x_budget"]),
                             (4, 2, 1))
            self.assertEqual(row["p50_ms"], 16.1)
            self.assertEqual(row["max_ms"], 36)
            self.assertEqual(row["first_max_sample"], 4)
            self.assertAlmostEqual(row["mean_hz"], 4000 / 85.6)
            for hz, warmup in [("0", "0"), ("NaN", "1"), ("60", "-1"), ("120", "5")]:
                result = subprocess.run([*cmd, "--hz", hz, "--warmup", warmup],
                                        capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn(b"Traceback", result.stderr)


class Parity(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.left, self.right = (Path(temp.name) / name for name in ("old", "rust"))

    def check_report(self, code):
        run = subprocess.run([sys.executable, "-B", DEV / "scripts/compare_runs.py",
                              self.left, self.right, "--json"], capture_output=True)
        self.assertEqual(run.returncode, code, run.stderr)
        return json.loads(run.stdout)

    def test_decimal_order_and_duplicate_keys(self):
        self.left.write_text('{"case":{"y":true,"x":1.0}}', encoding="utf-8-sig")
        self.right.write_text('{"case":{"x":1,"y":true}}')
        self.assertEqual(self.check_report(0)["changes"], [])
        for invalid in ['{}', '{"a":{}}', '{"x":{"a":1,"a":2}}', '{"x":{"a":NaN}}']:
            self.right.write_text(invalid)
            self.assertEqual(self.check_report(2)["status"], "invalid")

    def test_changes_and_redaction(self):
        self.left.write_text('{"a":{"a/b":[1,true],"v":"PRIVATE"},"b":{"x":null}}')
        self.right.write_text('{"a":{"a/b":[1,1,2],"v":"changed"},"c":{"x":null}}')
        report = self.check_report(1)
        self.assertNotIn("PRIVATE", str(report))
        self.assertIn({"path": "/a/a~1b/1", "change": "type"}, report["changes"])
        self.assertEqual([r["change"] for r in report["changes"]],
                         ["type", "length", "value", "missing", "extra"])

    def test_file_tree(self):
        for folder in (self.left, self.right):
            (folder / "путь").mkdir(parents=True)
        self.assertEqual(self.check_report(2)["status"], "invalid")
        for folder in (self.left, self.right):
            (folder / "путь/data").write_bytes(b"\xff\r\n")
        self.assertEqual(self.check_report(0)["mode"], "files")
        (self.right / "путь/data").write_bytes(b"\xff\n")
        self.assertEqual(self.check_report(1)["changes"][0]["change"], "value")

    def test_record_cli_preserves_streams_and_failed_exit(self):
        recorder = DEV / "scripts/record_cli.py"
        stdin = self.left.parent / "input"
        stdin.write_bytes(b"\x00\xff\r\n")
        for path, tail in ((self.left, "13,10"), (self.right, "10")):
            cmd = ("import sys; sys.stdout.buffer.write(sys.stdin.buffer.read()); "
                   f"sys.stderr.buffer.write(bytes([69,{tail}])); sys.exit(2)")
            args = [sys.executable, "-B", recorder, "--stdin", stdin, path, "--", sys.executable, "-c", cmd]
            result = subprocess.run(args, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)
            self.assertEqual((path / "stdout.bin").read_bytes(), stdin.read_bytes())
            self.assertEqual(json.loads((path / "exit.json").read_text()), {"exit": 2})
        self.assertEqual((self.left / "stderr.bin").read_bytes(), b"E\r\n")
        self.assertEqual(self.check_report(1)["changes"], [{"path": "/stderr.bin", "change": "value"}])

    def test_failed_capture_has_no_completion_record(self):
        recorder = DEV / "scripts/record_cli.py"
        for path, command in ((self.left, ["missing-record-cli-2c73295a.exe"]),
                              (self.right, [sys.executable, "-c", "import time; time.sleep(2)"])):
            run = subprocess.run([sys.executable, "-B", recorder, "--timeout", "0.2", path, "--", *command],
                                 capture_output=True)
            self.assertEqual(run.returncode, 2)
            self.assertFalse((path / "exit.json").exists())
            self.assertTrue((path / ".record-cli.incomplete").is_file())
        self.assertEqual(self.check_report(2)["status"], "invalid")

    def test_reject_links(self):
        for folder in (self.left, self.right):
            folder.mkdir()
        try:
            (self.left / "back").symlink_to(self.left, target_is_directory=True)
        except OSError:
            self.skipTest("symbolic link permission unavailable")
        self.assertEqual(self.check_report(2)["status"], "invalid")


class Imports(unittest.TestCase):
    def test_windows_loader_distinctions(self):
        arch = 0x8664
        baseline = (arch, {31: None, "Run": None, "Alias": "OTHER.Run"})
        cases = [
            ("Run", False, "matched"),
            ("run", False, "missing-symbol"),
            (31, False, "matched"),
            ("#31", False, "missing-symbol"),
            ("Alias", False, "forwarded"),
            ("NewApi", True, "review-delay"),
        ]
        for symbol, delay, expected in cases:
            entry = imports.Entry("component.dll", symbol, delay)
            self.assertEqual(imports.compare(entry, arch, baseline), expected)
        direct = imports.Entry("component.dll", 31)
        self.assertEqual(imports.compare(direct, arch, None), "unresolved-dll")
        self.assertEqual(imports.compare(direct, 0x14C, baseline), "wrong-machine")
        api = imports.Entry("api-ms-win-test.dll", "Run")
        self.assertEqual(imports.compare(api, arch, None), "api-set")

    def test_order_and_scope(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b = Path(folder) / "a", Path(folder) / "b"
            a.mkdir()
            b.mkdir()
            (a / "TEST.dll").touch()
            (b / "test.DLL").touch()
            self.assertEqual(imports.index_files([a, b]), {"test.dll": a / "TEST.dll"})
            self.assertFalse(imports.index_files([Path(folder)]))

    def test_import_modes_and_coverage(self):
        arch = 0x8664
        image = Path("app.exe")
        rows = [imports.Entry("api-ms-win-test.dll", "Call"),
                imports.Entry("kernel32.dll", "Move")]
        def inspect(path, *, exports=False):
            if exports:
                return arch, {"Move": "KernelBase.Move"}
            return arch, rows

        with tempfile.TemporaryDirectory() as temp, patch.object(imports, "inspect", inspect):
            base = Path(temp)
            (base / "kernel32.dll").touch()
            report = imports.analyze([image], [base])
            self.assertEqual((report["exit_code"], report["status"]), (2, "review"))
            def strict():
                return imports.analyze([image], [base], strict=True)
            self.assertEqual(strict()["totals"], {"review": 1, "error": 1})
            self.assertEqual(strict()["exit_code"], 1)
            rows.pop()  # The remaining contract needs a matching API set mapping.
            self.assertEqual(strict()["exit_code"], 2)
            rows.append(imports.Entry("optional.dll", 1, True))
            self.assertEqual(strict()["exit_code"], 2)
            rows.append(imports.Entry("vcruntime140.dll", "memcpy"))
            report = strict()
            self.assertEqual(report["exit_code"], 1)
            self.assertEqual(report["images"][0]["counts"]["unresolved-dll"], 2)
            self.assertEqual(report["totals"], {"review": 2, "error": 1})
            self.assertEqual(imports.analyze([image], [base])["exit_code"], 2)
            rows.append(imports.Entry("kernel32.dll", "Missing"))
            self.assertEqual(imports.analyze([image], [base])["exit_code"], 1)

    def test_bundle_dependency_and_priority(self):
        arch = 0x14c
        def inspect(path, *, exports=False):
            if exports:
                return arch, {"Run": None}
            if path.suffix == ".dll":
                return arch, [imports.Entry("vcruntime140.dll", 3)]
            return arch, [imports.Entry("plugin.dll", "Run")]

        with tempfile.TemporaryDirectory() as temp, patch.object(imports, "inspect", inspect):
            base, local = Path(temp), Path(temp) / "pkg"
            local.mkdir()
            for path in (base, local):
                (path / "plugin.dll").touch()
            report = imports.analyze([local / "app.exe"], [base], bundle=local, strict=True)
            image, plugin = report["images"]
            self.assertEqual(report["exit_code"], 1)
            self.assertEqual(image["imports"][0]["source"], str(local / "plugin.dll"))
            self.assertEqual(plugin["counts"], {"unresolved-dll": 1})

    def test_json_invalid(self):
        for args in ([], ["--strict"]):
            run = subprocess.run([sys.executable, imports.__file__, "--json", *args, DEV / "SKILL.md"],
                                 capture_output=True)
            self.assertEqual(run.returncode, 2)
            self.assertEqual(json.loads(run.stdout)["status"], "invalid")

    def test_invalid_image(self):
        result = subprocess.run([sys.executable, imports.__file__, DEV / "SKILL.md"], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn(b"Traceback", result.stderr)

    @unittest.skipUnless(sys.platform == "win32", "needs a local Windows PE")
    def test_real_image(self):
        arch, entries = imports.inspect(Path(sys.executable))
        self.assertNotEqual(arch, 0)
        self.assertTrue(any(item.dll == "kernel32.dll" for item in entries))
        result = subprocess.run([sys.executable, imports.__file__, sys.executable], capture_output=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"kernel32.dll!", result.stdout)


if __name__ == "__main__":
    unittest.main()
