"""Compare matched client PNGs and optional CSS and native geometry. No resampling or automatic masks."""
import argparse
import base64
import io
import json
import math
from pathlib import Path
import sys

from PIL import Image, ImageChops


def difference(reference, actual, tolerance=0):
    if reference.size != actual.size:
        raise ValueError(f"client dimensions differ {reference.size} vs {actual.size}")
    if not 0 <= tolerance <= 255:
        raise ValueError("channel tolerance must be in 0..255")
    delta = ImageChops.difference(reference.convert("RGBA"), actual.convert("RGBA"))
    red, green, blue, alpha = delta.split()
    maximum = ImageChops.lighter(ImageChops.lighter(red, green), ImageChops.lighter(blue, alpha))
    mask = maximum.point(lambda value: 255 if value > tolerance else 0)
    changed = mask.histogram()[255]
    return dict(size=reference.size, pixels=changed, ratio=changed / (reference.width * reference.height),
                peak=maximum.getextrema()[1], bounds=mask.getbbox()), mask


def layout(reference, actual, slack=0):
    """Expected bounds in CSS px. Actual in client physical px. Independent checks per named element."""
    if not math.isfinite(slack) or slack < 0:
        raise ValueError("expected finite non-negative geometry tolerance")
    scale = reference["scale"]
    if scale != actual["scale"] or not math.isfinite(scale) or scale <= 0:
        raise ValueError("scale mismatch")
    if not reference["elements"]:
        raise ValueError("no reference elements")
    issues = {}
    for key, expected in reference["elements"].items():
        found = actual["elements"].get(key)
        if found is None or type(expected["visible"]) is not bool or found["visible"] is not expected["visible"]:
            issues[key] = "absent or visibility mismatch"
            continue
        if not expected["visible"]:
            continue
        css, px = expected["bounds"], found["bounds"]
        if len(css) != 4 or len(px) != 4 or not all(math.isfinite(x) for x in [*css, *px]):
            raise ValueError("invalid bounds")
        delta = [round(v - u * scale, 5) for u, v in zip(css, px)]
        if any(abs(v) > slack for v in delta):
            issues[key] = delta
        for field in ("focused", "text", "overflow"):
            if field in found and field in expected and found[field] != expected[field]:
                issues.setdefault(key + "." + field, "mismatch")
    return issues


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_report(path, result, pair, mask):
    template = (Path(__file__).resolve().parents[1] / "assets/comparison.html").read_text(encoding="utf-8")
    for key, image in zip(("REFERENCE", "ACTUAL", "CHANGES"), [*pair, mask]):
        data = io.BytesIO()
        # Encode only visible pixels in the measured region, never paths or file metadata.
        copy = image.convert("RGBA")
        copy.info.clear()
        copy.save(data, format="PNG")
        template = template.replace("@@" + key + "@@", base64.b64encode(data.getvalue()).decode("ascii"))
    with path.open("x", encoding="utf-8") as f:
        f.write(template.replace("@@STATS@@", json.dumps(result).replace("<", "\\u003c")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("actual", type=Path)
    parser.add_argument("--layout", nargs=2, type=Path, metavar=("CSS_JSON", "NATIVE_JSON"))
    parser.add_argument("--anchors", nargs="+", help="subset of mandatory selectors, quoted separately")
    parser.add_argument("--slack", type=float, default=0, help="allowed geometry error in physical pixels")
    parser.add_argument("--tolerance", type=int, default=0, help="allowed per-channel difference")
    parser.add_argument("--max-ratio", type=float, default=0, help="allowed fraction of different pixels")
    parser.add_argument("--region", nargs=4, type=int, metavar=("X", "Y", "W", "H"))
    parser.add_argument("--diff", type=Path, help="new black/white PNG, white means different")
    parser.add_argument("--report", type=Path, help="new standalone HTML comparison containing both images")
    args = parser.parse_args()
    if not 0 <= args.max_ratio <= 1 or (args.anchors or args.slack) and not args.layout:
        parser.error("invalid ratio or layout options")
    try:
        with Image.open(args.reference) as expected, Image.open(args.actual) as actual:
            if expected.size != actual.size:
                raise ValueError(f"client dimensions differ {expected.size} vs {actual.size}")
            left, top, w, h = args.region or [0, 0, *actual.size]
            if min(left, top) < 0 or min(w, h) < 1 or left+w > actual.width or top+h > actual.height:
                raise ValueError("region outside image")
            box = (left, top, left+w, top+h)
            pair = (expected.crop(box), actual.crop(box))
            result, mask = difference(*pair, args.tolerance)
            result.update(region=box, tolerance=args.tolerance, max_ratio=args.max_ratio)
            if args.layout:
                css, native = map(load, args.layout)
                if args.anchors:
                    css["elements"] = {key: css["elements"][key] for key in args.anchors}
                if "viewport" in css and (len(css["viewport"]) != 2 or any(
                    abs(css["scale"] * unit - pixel) >= 1 for unit, pixel in zip(css["viewport"], expected.size)
                )):
                    raise ValueError("reference viewport does not match client PNG")
                result.update(checked=list(css["elements"]), slack=args.slack,
                              issues=layout(css, native, args.slack))
            if args.report:
                write_report(args.report, result, pair, mask)
            if args.diff:
                with args.diff.open("xb") as out:
                    mask.save(out, "PNG")
        print(json.dumps(result))
        return int(result["ratio"] > args.max_ratio or bool(result.get("issues")))
    except (KeyError, ValueError, AttributeError, TypeError, OSError, Image.DecompressionBombError) as exc:
        print(f"Invalid comparison: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
