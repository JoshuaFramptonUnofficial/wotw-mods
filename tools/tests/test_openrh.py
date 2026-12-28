import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import openrh_pages  # noqa: E402
import openrh_sync  # noqa: E402


def package(**files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        for name, text in files.items():
            z.writestr(name.replace("__", "/").replace("_md", ".md"), text)
    return buffer.getvalue()


class Pages(unittest.TestCase):
    def test_markdown_is_escaped(self):
        _, lead, body = openrh_pages.convert("# T\n\nA `List<int>` & <b>**x**</b> {{block:x}}\n", set())
        self.assertIn("<code>List&lt;int&gt;</code> &amp; &lt;b&gt;<strong>x</strong>&lt;/b&gt;", body)
        self.assertNotIn("{{", body)
        self.assertTrue(lead.startswith("A List<int>"))

    def test_code_and_tables(self):
        _, _, body = openrh_pages.convert("# T\n\n<!-- code: a.cs#b -->\n```csharp\nif (a < b) { }\n```\n\n| A | B |\n| --- | --- |\n| `x \\| y` | z |\n", set())
        self.assertIn("<code>if (a &lt; b) { }</code>", body)
        self.assertIn("<td><code>x | y</code></td><td>z</td>", body)
        self.assertNotIn("code: a.cs", body)

    def test_emphasis(self):
        self.assertEqual("<em>a b</em> <strong>c</strong> 2 * 3 * 4 <code>*d*</code>", openrh_pages.inline("*a b* **c** 2 * 3 * 4 `*d*`", set()))

    def test_links(self):
        names = {"README.md", "events.md"}
        self.assertIn('href="/openrh/events/"', openrh_pages.inline("[e](events.md)", names))
        for bad in ("[x](gone.md)", "[x](javascript:alert(1))", "[x](http://a.example)"):
            with self.assertRaises(ValueError):
                openrh_pages.inline(bad, names)

    def test_unknown_markdown_is_refused(self):
        for bad in ("# T\n\n<script>x</script>\n", "# T\n\n  - nested\n", "# T\n\n```\nopen\n", "no title\n"):
            with self.assertRaises(ValueError):
                openrh_pages.convert_all({"README.md": bad})


class Sync(unittest.TestCase):
    def test_takes_only_guides(self):
        files = openrh_sync.read_package("OpenRH-SDK-1.2.3.zip", None, package(docs__README_md="# T", docs__events_md="# E", MyMod__x_md="# no", docs__sub__y_md="# no"))
        self.assertEqual({"README.md", "events.md", "release.json"}, set(files))
        self.assertIn('"version": "1.2.3"', files["release.json"])

    def test_refuses_other_packages(self):
        for name, data in (("Other-1.2.3.zip", package(docs__README_md="# T")), ("OpenRH-SDK-1.2.3.zip", package(a_md="x"))):
            with self.assertRaises(ValueError):
                openrh_sync.read_package(name, None, data)

    def test_save_removes_what_is_gone(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "openrh"
            self.assertTrue(openrh_sync.save({"README.md": "a", "old.md": "b"}, target))
            self.assertFalse(openrh_sync.save({"README.md": "a", "old.md": "b"}, target))
            self.assertTrue(openrh_sync.save({"README.md": "a"}, target))
            self.assertEqual(["README.md"], [p.name for p in target.iterdir()])


if __name__ == "__main__":
    unittest.main()
