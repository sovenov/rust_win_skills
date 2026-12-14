"""Grade case 06 without loading or executing generated code."""
import json
from pathlib import Path
import re
import sys

from cases import UI, tasks

sys.path.insert(0, str(UI / "scripts"))
from check_contrast import audit  # noqa: E402


def grade(answer):
    original = json.loads(tasks()["06-colors"][0].split("\n", 1)[1])
    try:
        edits = json.loads(answer)
        if not isinstance(edits, dict):
            raise ValueError
        for key, value in edits.items():
            theme, role = key.split(".")
            colors = original["themes"][theme]
            if role not in colors or not re.fullmatch("#[0-9a-fA-F]{6}", value) or colors[role] == value:
                raise ValueError
            colors[role] = value
    except (ValueError, KeyError, TypeError):
        return "0000"
    checks = list(audit(original))
    passed = len(checks) == 16 and all(value >= threshold for *_, value, threshold in checks)
    minimal = passed and set(edits) == {"dark.muted", "light.accent"}
    r, g, b = bytes.fromhex(original["themes"]["light"]["accent"][1:])
    return "1" + "".join("1" if ok else "0" for ok in (passed, minimal, passed and b >= max(r, g) + 40))


if __name__ == "__main__":
    for name in sys.argv[1:]:
        print(name, grade(json.loads(Path(name).read_text(encoding="utf-8"))["answer"]))
