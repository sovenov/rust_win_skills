"""Validate all prototype captures. Optionally pair a real Test-Demo.ps1 output folder."""
import argparse
import json
from pathlib import Path
import sys

from PIL import Image

UI = Path(__file__).resolve().parents[1] / "skills/rust-windows-ui-design"
sys.path.insert(0, str(UI / "scripts"))
from compare_ui import difference, layout, load  # noqa: E402

ANCHORS = ("#theme", "#action", "#progress", "#pdf", "#wav", "#zip")


def check(directory, native=None):
    plan = load(UI / "assets/html-reference/plan.json")
    total, pairs = 0, []
    for size, viewport in plan["viewports"].items():
        for scale in plan["scales"]:
            for state in plan["states"]:
                name = size + "-" + state["id"]
                base = directory / (name + "@" + str(scale))
                reference = load(Path(str(base) + ".json"))
                nodes = reference["elements"]
                if (reference["scale"] != scale or reference["viewport"] != viewport
                        or reference["content"] != viewport or reference["state"] != state["id"]
                        or nodes["#wav small"]["visible"] != (viewport[0] >= 480)):
                    raise ValueError(f"Unexpected viewport or breakpoint in {base}")
                for selector in ANCHORS:
                    node = nodes[selector]
                    x, y, width, height = node["bounds"]
                    if (not node["visible"] or any(node["overflow"]) or min(x, y) < 0 or
                            x + width > viewport[0] or y + height > viewport[1]):
                        raise ValueError(f"Clipping or absent control {selector} in {base}")
                if any(nodes[key]["text"] != value for key, value in state["text"].items()) or not nodes[state["focus"]]["focused"]:
                    raise ValueError(f"State mismatch in {base}")
                with Image.open(Path(str(base) + ".png")) as png:
                    if any(abs(a - b * scale) >= 1 for a, b in zip(png.size, viewport)):
                        raise ValueError(f"Physical dimensions in {base}")
                    if state["id"] == "reset":
                        with Image.open(directory / f"{size}-light@{scale}.png") as first:
                            if difference(first, png)[0]["pixels"]:
                                raise ValueError(f"Reset drift in {base}")
                    total += 1
                    if native is None or size not in ("compact", "wide"):
                        continue
                    actual = load(native / (name + ".png.json"))
                    if actual["scale"] != scale:
                        continue
                    reference["elements"] = {key: nodes[key] for key in ANCHORS}
                    # Allow fractional-edge rounding at non-integer scale.
                    issues = layout(reference, actual, 0 if scale == 1 else 1)
                    if issues:
                        raise ValueError(f"{base} {issues}")
                    with Image.open(native / (name + ".png")) as image:
                        stats = difference(png, image)[0]
                        pairs.append(dict(name=name, scale=scale, anchors=len(ANCHORS), **stats))
                        print(json.dumps(pairs[-1]))
    if native and len(pairs) != 10:
        raise ValueError("Need all ten captures at a matching scale")
    print(f"Validated {total} browser states and {len(pairs)} native pairs. Pixel deltas are measurements.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("web", type=Path)
    parser.add_argument("--native", type=Path)
    args = parser.parse_args()
    check(args.web, args.native)
