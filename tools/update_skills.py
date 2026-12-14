"""Compare installed skills with one committed Git revision. Dry run unless --apply."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("rust-windows-development", "rust-windows-ui-design")


def git(*args, data=None):
    return subprocess.run(["git", "-C", str(ROOT), *args], input=data, check=True,
                          stdout=subprocess.PIPE).stdout


def tree(commit, name):
    prefix = f"skills/{name}/"
    files = {}
    seen = set()
    for row in git("ls-tree", "-rz", commit, "--", prefix).split(b"\0"):
        if not row:
            continue
        meta, path = row.split(b"\t", 1)
        mode, kind, oid = meta.decode("ascii").split()
        path = path.decode("utf-8")
        key = path[len(prefix):]
        if (mode not in ("100644", "100755") or kind != "blob" or not path.startswith(prefix)
                or not re.fullmatch(r"[A-Za-z0-9_./-]+", key) or key.casefold() in seen
                or any(p in ("", ".", "..") or p.endswith(".") for p in key.split("/"))):
            raise ValueError(f"Unsupported Git entry in {name}")
        files[key] = oid
        seen.add(key.casefold())
    return files


def objects(files):
    ids = "".join(oid + "\n" for oid in files.values()).encode("ascii")
    data = git("cat-file", "--batch", data=ids)
    offset = 0
    for key, oid in files.items():
        end = data.index(b"\n", offset)
        sha, kind, size = data[offset:end].decode("ascii").split()
        offset = end + 1
        raw = data[offset:offset + int(size)]
        if sha != oid or kind != "blob" or len(raw) != int(size):
            raise ValueError("Bad Git object")
        yield key, raw
        offset += int(size) + 1


def check_folder(path):
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError(f"Expected ordinary directory at {path}")


def inventory(folder):
    """Hash raw file bytes. Accept Windows checkouts of LF text without hiding other edits."""
    check_folder(folder)
    hashes = {}
    for item in folder.iterdir():
        info = item.lstat()
        if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Refuse reparse point {item}")
        if stat.S_ISDIR(info.st_mode):
            children = inventory(item)
            if not children:
                raise ValueError(f"Untracked empty directory {item}")
            hashes.update({item.name + "/" + key: value for key, value in children.items()})
        elif stat.S_ISREG(info.st_mode):
            content = item.read_bytes()
            if b"\0" not in content:
                content = content.replace(b"\r\n", b"\n")
            header = f"blob {len(content)}\0".encode("ascii")
            hashes[item.name] = hashlib.sha1(header + content, usedforsecurity=False).hexdigest()
        else:
            raise ValueError(f"Unsupported installed entry {item}")
    return hashes


def version(content, name):
    header = content.decode("utf-8").replace("\r\n", "\n").split("---\n", 2)
    if len(header) != 3 or header[0] or f"name: {name}" not in header[1].splitlines():
        raise ValueError(f"Wrong skill name in {name}")
    match = re.search(r'^metadata:\n  version: "(\d+\.\d+\.\d+)"$', header[1], re.M)
    if not match:
        raise ValueError(f"Unexpected metadata in {name}")
    return match[1]


def plan(skills_dir, names, commit):
    changes = []
    conflicts = []
    for name in names:
        installed = skills_dir / name
        if not os.path.lexists(installed):
            print(name, "not installed, skipped")
            continue
        current = inventory(installed)
        target = tree(commit, name)
        if "SKILL.md" not in target:
            raise ValueError(f"Incomplete target {name}")
        if current == target:
            print(name, "unchanged")
            continue
        history = git("rev-list", commit, "--", f"skills/{name}/").decode("ascii").splitlines()
        base = next((old for old in history if tree(old, name) == current), None)
        if base is None:
            print(name, "local changes or unknown revision. Paths differing from target:")
            for key in sorted(set(current) | set(target)):
                if current.get(key) != target.get(key):
                    print("  ", ascii(key))
            conflicts.append(name)
            continue
        old = version((installed / "SKILL.md").read_bytes(), name)
        new = version(git("cat-file", "blob", target["SKILL.md"]), name)
        print(name, old, "at", base, "->", new, "at", commit)
        changes.append((installed, current, target))
    if conflicts:
        raise ValueError("No folders changed. Review edits or obtain the full Git history.")
    return changes


def apply(skills_dir, changes):
    backup = skills_dir.parent / "skill-backups"
    backup.mkdir(exist_ok=True)
    check_folder(backup)
    run = Path(tempfile.mkdtemp(prefix="rust-", dir=backup))
    print("Private backups and staging", run)
    for installed, _, target in changes:
        staged = run / (installed.name + ".new")
        staged.mkdir()
        for key, content in objects(target):
            file = staged / key
            file.parent.mkdir(exist_ok=True, parents=True)
            with file.open("xb") as out:
                out.write(content)
        if inventory(staged) != target:
            raise ValueError("Staging verification failed")
        version((staged / "SKILL.md").read_bytes(), installed.name)
    moved = []
    try:
        for installed, previous, target in changes:
            if inventory(installed) != previous:
                raise ValueError("Installation changed during staging")
            saved = run / installed.name
            installed.rename(saved)
            moved.append((installed, saved, previous))
            if inventory(saved) != previous:
                raise ValueError("Backup verification failed")
            (run / (installed.name + ".new")).rename(installed)
            if inventory(installed) != target:
                raise ValueError("Installation verification failed")
    except BaseException:
        for installed, saved, previous in reversed(moved):
            if os.path.lexists(installed):
                installed.rename(run / (installed.name + ".failed"))
            saved.rename(installed)
            if inventory(installed) != previous:
                raise RuntimeError(f"Check restored files under {installed}")
        raise
    print("Verified", len(moved), "updates. Open a fresh session.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD", help="commit from this full local checkout")
    parser.add_argument("--skills-dir", type=Path,
                        default=Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "skills")
    parser.add_argument("--skill", choices=NAMES, help="limit to one skill")
    parser.add_argument("--apply", action="store_true", help="update known installations, keeping backups")
    args = parser.parse_args()
    directory = args.skills_dir.expanduser().absolute()
    try:
        if git("rev-parse", "--show-object-format").strip() != b"sha1":
            raise ValueError("Expected a standard SHA-1 checkout")
        commit = git("rev-parse", "--verify", "--end-of-options", args.ref + "^{commit}").decode().strip()
        print("Apply" if args.apply else "Preview", commit)
        if directory.resolve().is_relative_to((ROOT / "skills").resolve()):
            raise ValueError("Refusing to modify the repository skill folders")
        if os.path.lexists(directory):
            check_folder(directory)
        changes = plan(directory, (args.skill,) if args.skill else NAMES, commit)
        if changes and args.apply:
            apply(directory, changes)
    except (OSError, ValueError, subprocess.CalledProcessError, RuntimeError) as exc:
        parser.exit(2, f"Update stopped. {exc}\n")


if __name__ == "__main__":
    main()
