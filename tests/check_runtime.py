"""Validate host import resolution and a simulated missing runtime without editing any DLLs."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch

DEV = Path(__file__).resolve().parents[1] / "skills/rust-windows-development"
sys.path.insert(0, str(DEV / "scripts"))
import check_imports as pe  # noqa: E402


def run(target, images):
    if sys.platform != "win32" or struct.calcsize("P") != 8:
        raise ValueError("use 64-bit Python on x64 Windows")
    reference = Path(os.environ["SystemRoot"]) / ("SysWOW64" if target.startswith("i686-") else "System32")
    schema = Path(os.environ["SystemRoot"]) / "System32/apisetschema.dll"
    report = pe.analyze(images, [reference], strict=True, label="build host", schema=schema)
    if report["exit_code"] != 0:
        pe.display(report, False)
        raise RuntimeError("unexpected direct import or delay-load issue on the build host")
    print(target, "strict host comparison", report["totals"])

    with tempfile.TemporaryDirectory() as folder:
        # The same executable is used for both checks. Only the in-memory index changes.
        source, exe = Path(folder) / "runtime.rs", Path(folder) / "runtime.exe"
        source.write_text('fn main() { println!("ok"); }\n', encoding="ascii")
        subprocess.run(["rustc", "--target", target, "-Ctarget-feature=-crt-static",
                        str(source), "-o", str(exe)], cwd=folder, check=True, timeout=60)
        index = pe.index_files([reference])
        if "vcruntime140.dll" not in index:
            raise RuntimeError("this controlled test needs the host VC runtime for " + target)
        for missing in (False, True):
            if missing:
                del index["vcruntime140.dll"]
            stream = io.StringIO()
            with patch.object(pe, "index_files", return_value=index), redirect_stdout(stream):
                code = pe.main([str(exe), "--dll-dir", str(reference), "--api-set-schema", str(schema), "--json", "--strict"])
            parsed = json.loads(stream.getvalue())
            rows = [r for r in parsed["images"][0]["imports"] if r["module"] == "vcruntime140.dll"]
            if (not rows or code != int(missing) or code != parsed["exit_code"]
                    or any(r["result"] != ("unresolved-dll" if missing else "matched") for r in rows)):
                raise RuntimeError("expected deterministic direct CRT coverage", code, rows)
            print(target, "VCRUNTIME140.dll excluded:", missing, "exit:", code)


if __name__ == "__main__":
    run(sys.argv[1], [Path(p) for p in sys.argv[2:]])
