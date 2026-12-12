"""Audit named opaque sRGB pairs in a palette JSON using WCAG contrast math."""

import argparse
import json
from pathlib import Path
import re
import sys


def luminance(color):
    if not isinstance(color, str) or not re.fullmatch(r"#[a-fA-F0-9]{6}", color):
        raise ValueError(f"expected opaque #RRGGBB, got {color!r}")

    def linear(channel):
        s = channel / 255
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4

    red, green, blue = map(linear, bytes.fromhex(color[1:]))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(a, b):
    lo, hi = sorted((luminance(a), luminance(b)))
    return (hi + 0.05) / (lo + 0.05)


def audit(data):
    themes, pairs = data["themes"], data["pairs"]
    if not isinstance(themes, dict) or not themes or not isinstance(pairs, list) or not pairs:
        raise ValueError("expected nonempty themes object and pairs list")
    for name, tokens in themes.items():
        if not isinstance(tokens, dict):
            raise ValueError(f"invalid theme {name}")
        for value in tokens.values():
            luminance(value)
        for pair in pairs:
            if not isinstance(pair, list) or len(pair) != 3:
                raise ValueError(f"invalid pair {pair!r}")
            fg, bg, threshold = pair
            if type(threshold) not in (float, int) or not 1 <= threshold <= 21:
                raise ValueError(f"invalid minimum ratio {threshold!r}")
            ratio = contrast(tokens[fg], tokens[bg])
            yield name, fg, bg, ratio, threshold


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("palette", type=Path, help="JSON containing themes and pairs")
    args = parser.parse_args()
    try:
        rows = list(audit(json.loads(args.palette.read_text(encoding="utf-8-sig"))))
    except (OSError, KeyError, ValueError, TypeError) as exc:
        print(f"Invalid palette: {exc}", file=sys.stderr)
        return 2
    passed = True
    for name, fg, bg, ratio, threshold in rows:
        ok = ratio >= threshold  # Round only for display.
        passed &= ok
        result, sign = ("PASS", ">=") if ok else ("FAIL", "<")
        print(f"{result} {name} {fg}/{bg} {ratio:.4f} {sign} {threshold:g}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
