"""Exercise a local Skill Installer against an in-memory GitHub-shaped archive.

No network request, repository publication or change to installed skills.
"""
import argparse
from contextlib import redirect_stderr
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PATHS = ["skills/rust-windows-development", "skills/rust-windows-ui-design"]


def content(directory):
    files = {}
    for path in directory.rglob("*"):
        parts = path.relative_to(directory).parts
        if any(part in {"__pycache__", "target"} for part in parts):
            continue
        if path.is_symlink():
            raise ValueError(f"unexpected symlink {path}")
        if path.is_file():
            files["/".join(parts)] = path.read_bytes()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("installer", type=Path, help="path to trusted install-skill-from-github.py")
    path = parser.parse_args().installer.resolve(strict=True)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("local_installer", path)
    installer = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = installer
    spec.loader.exec_module(installer)

    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        for item in PATHS:
            for relative, data in content(ROOT / item).items():
                z.writestr(f"rust_win_skills-main/{item}/{relative}", data)

    # Exercise validation, extraction and selection in the real local installer.
    # Only the download response and the temporary directory are substituted.
    with tempfile.TemporaryDirectory() as folder, \
         patch.object(installer, "_request", return_value=archive.getvalue()) as request, \
         patch.object(installer, "_tmp_root", return_value=folder):
        for index, selected in enumerate([[PATHS[0]], [PATHS[1]], PATHS]):
            dest = Path(folder) / str(index)
            args = ["--repo", "sovenov/rust_win_skills", "--path", *selected, "--dest", str(dest), "--method", "download"]
            if installer.main(args) != 0:
                raise RuntimeError(f"installation failed for {selected}")
            request.assert_called_with("https://codeload.github.com/sovenov/rust_win_skills/zip/main")
            if {x.name for x in dest.iterdir()} != {Path(p).name for p in selected}:
                raise RuntimeError("unexpected package selection")
            for item in selected:
                if content(ROOT / item) != content(dest / Path(item).name):
                    raise RuntimeError(f"installed content differs for {item}")
            with redirect_stderr(io.StringIO()):
                if installer.main(args) == 0:
                    raise RuntimeError("existing destination was overwritten")
    print("Both separate installs, joint install and collision checks passed offline.")


if __name__ == "__main__":
    main()
