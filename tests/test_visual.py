import tempfile
from pathlib import Path
import unittest
from PIL import Image
from test_skills import UI, load_script

images = load_script(UI / "scripts/compare_ui.py")


class Visual(unittest.TestCase):
    def test_exact_and_alpha(self):
        a = Image.new("RGBA", (10, 10), "white")
        b = a.copy()
        self.assertEqual(images.difference(a, b)[0]["pixels"], 0)
        b.putpixel((4, 7), (255, 255, 255, 251))
        stats, mask = images.difference(a, b)
        self.assertEqual((stats["ratio"], stats["bounds"], mask.getpixel((4, 7))), (0.01, (4, 7, 5, 8), 255))
        self.assertEqual(images.difference(a, b, 4)[0]["pixels"], 0)
        with self.assertRaises(ValueError):
            images.difference(b, b.resize((9, 10)))

    def test_report_is_self_contained(self):
        with tempfile.TemporaryDirectory() as tmp:
            image = Image.new("RGB", (4, 5), "white")
            stats, mask = images.difference(image, image)
            stats["checked"] = ["</script><script>bad()</script>"]
            path = Path(tmp) / "report.html"
            images.write_report(path, stats, [image, image], mask)
            page = path.read_text(encoding="utf8")
            self.assertEqual(page.count("data:image/png;base64,"), 3)
            self.assertNotIn("</script><script>bad()", page)
            self.assertNotIn("@@", page)
            with self.assertRaises(FileExistsError):
                images.write_report(path, stats, [image, image], mask)

    def test_compare_anchors(self):
        expected = {"scale": 1.25, "elements": {"a": {"bounds": [8, 4, 8, 4], "visible": True, "text": "Save"}}}
        actual = {"scale": 1.25, "elements": {"a": {"bounds": [10, 5, 10, 5], "visible": True}}}
        self.assertFalse(images.layout(expected, actual))
        actual["elements"]["a"].update(bounds=[11, 5, 10, 5], text="Cancel")
        self.assertEqual(set(images.layout(expected, actual)), {"a", "a.text"})
        self.assertEqual(set(images.layout(expected, actual, 1)), {"a.text"})
        actual["elements"].clear()
        self.assertIn("a", images.layout(expected, actual))
        actual["scale"] = 1
        with self.assertRaises(ValueError):
            images.layout(expected, actual)
