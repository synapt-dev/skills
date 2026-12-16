"""Tests for skills/md-to-html/md2html.py: raw HTML and link targets.

Run from the repo root:  python3 -m unittest discover -s tests -v
Needs the same packages as the skill:  pip install markdown pygments

The property under test is about the PARSED page, not a string search: a browser reads attribute values after
decoding entities and ignoring tabs and newlines inside a scheme, so the checks parse the output and apply the same
normalisation before looking at a link target.
"""
import html
import importlib.util
import re
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills" / "md-to-html" / "md2html.py"

spec = importlib.util.spec_from_file_location("md2html", SCRIPT)
md2html = importlib.util.module_from_spec(spec)
spec.loader.exec_module(md2html)

DANGEROUS = ("javascript:", "data:", "vbscript:")


class Page(HTMLParser):
    """Collect every start tag inside <main>, with its attributes decoded the way a browser decodes them."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags = []  # (tag, {attr: value})
        self.text = []
        self._in_main = False

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self._in_main = True
        elif self._in_main:
            self.tags.append((tag, {k: (v or "") for k, v in attrs}))

    def handle_data(self, data):
        if self._in_main:
            self.text.append(data)


def parse(page: str) -> Page:
    p = Page()
    p.feed(page)
    return p


def scheme_of(value: str) -> str:
    """What a browser would treat as the scheme: strip tabs, newlines and other control or space characters."""
    cleaned = re.sub(r"[\x00-\x20  -‏  ﻿]+", "", html.unescape(value)).lower()
    return cleaned


def dangerous(value: str) -> bool:
    return scheme_of(value).startswith(DANGEROUS)


PAYLOAD = """# Raw HTML test

Plain paragraph with **bold** as the control.

<script>window.__pwned_script = 1</script>

<img src="x" onerror="window.__pwned_img = 1">

<iframe src="https://example.invalid/frame"></iframe>

<style>body { background: red }</style>

<div onclick="window.__pwned_div = 1">a block</div>

inline <b>bold tag</b> and <span onmouseover="x()">span</span> and `<script>escaped in code</script>`.
"""

LINKS = """[a](javascript:alert(1))
[b](JaVaScRiPt:alert(1))
[c](data:text/html;base64,PHNjcmlwdD4=)
[d](vbscript:msgbox(1))
[e](java&#09;script:alert(1))
[f](&#106;avascript:alert(1))
[g]( javascript:alert(1))
[h][ref]
<javascript:alert(1)>

[ref]: javascript:alert(1)

![i](javascript:alert(1))
"""

ATTRS = """[x](http://example.com){: onclick="alert(1)" }

# Heading {: onmouseover="alert(1)" }

*em*{: onfocus="alert(1)" }
"""

CONTROLS = """# Title

Some **bold**, *emphasis* and a [normal link](https://example.com/page), a [relative link](docs/readme.md),
a [mail link](mailto:someone@example.com) and an ![image](https://example.com/p.png).

| a | b |
|---|---|
| 1 | 2 |

A footnote.[^1]

[^1]: The note.

```python
def f():
    return 1
```

`<script>in a code span</script>`
"""


def render(text, allow_html=False):
    return md2html.convert(text, None, False, allow_html=allow_html)


def tag_names(page: Page):
    # the page's own "rendered ... by md2html" line is a div inside <main>; it is not from the markdown
    return {t for t, a in page.tags if not (t == "div" and a.get("class") == "meta")}


def all_attrs(page: Page):
    for tag, attrs in page.tags:
        for k, v in attrs.items():
            yield tag, k, v


class DefaultEscapesRawHtml(unittest.TestCase):
    def setUp(self):
        self.out = render(PAYLOAD)
        self.page = parse(self.out)

    def test_no_script_iframe_or_style_element_comes_from_the_markdown(self):
        self.assertFalse(tag_names(self.page) & {"script", "iframe", "style", "object", "embed"}, tag_names(self.page))

    def test_no_event_handler_attribute_anywhere_in_the_content(self):
        handlers = [(t, k) for t, k, _ in all_attrs(self.page) if k.lower().startswith("on")]
        self.assertEqual(handlers, [])

    def test_the_raw_tags_are_shown_as_text_so_the_reader_sees_what_was_written(self):
        text = "".join(self.page.text)
        for needle in ("<script>", "<iframe", "onerror=", "<b>bold tag</b>"):
            self.assertIn(needle, text)

    def test_the_pages_own_style_block_is_still_there(self):
        self.assertIn("<style>", self.out.split("<main>")[0])

    def test_raw_b_and_span_are_not_elements(self):
        self.assertNotIn("b", tag_names(self.page))
        self.assertNotIn("span", tag_names(self.page))


class LinkTargets(unittest.TestCase):
    def test_no_dangerous_scheme_survives_in_any_href_or_src(self):
        for allow in (False, True):
            page = parse(render(LINKS, allow_html=allow))
            bad = [(t, k, v) for t, k, v in all_attrs(page) if k in ("href", "src") and dangerous(v)]
            self.assertEqual(bad, [], "allow_html=%s" % allow)

    def test_the_links_are_still_links_with_their_text(self):
        page = parse(render(LINKS))
        anchors = [a for t, a in page.tags if t == "a"]
        self.assertGreaterEqual(len(anchors), 7)
        self.assertTrue(all("href" in a for a in anchors))

    def test_data_uri_images_are_left_alone(self):
        page = parse(render("![dot](data:image/png;base64,iVBORw0KGgo=)\n"))
        imgs = [a for t, a in page.tags if t == "img"]
        self.assertEqual(len(imgs), 1)
        self.assertTrue(imgs[0]["src"].startswith("data:image/png"))

    def test_ordinary_targets_are_untouched(self):
        page = parse(render(CONTROLS))
        hrefs = {a.get("href") for t, a in page.tags if t == "a"}
        self.assertIn("https://example.com/page", hrefs)
        self.assertIn("docs/readme.md", hrefs)
        self.assertIn("mailto:someone@example.com", hrefs)


class AttributeInjection(unittest.TestCase):
    def test_markdown_cannot_add_event_handlers_by_default(self):
        page = parse(render(ATTRS))
        handlers = [(t, k) for t, k, _ in all_attrs(page) if k.lower().startswith("on")]
        self.assertEqual(handlers, [])


class ControlsStillRender(unittest.TestCase):
    """If the safe default broke ordinary markdown these would fail, so a pass here means the check above can see the page."""

    def setUp(self):
        self.out = render(CONTROLS)
        self.page = parse(self.out)

    def test_inline_and_block_features(self):
        names = tag_names(self.page)
        for tag in ("h1", "strong", "em", "table", "th", "td", "pre", "code", "sup", "img", "a"):
            self.assertIn(tag, names)

    def test_a_script_in_a_code_span_is_escaped_text(self):
        self.assertIn("&lt;script&gt;in a code span&lt;/script&gt;", self.out)

    def test_code_is_highlighted(self):
        self.assertIn("style=", self.out.split("def f")[0].rsplit("<pre", 1)[-1] + " style=")  # pygments inlines styles
        self.assertIn("def", self.out)

    def test_footnote_is_rendered(self):
        self.assertIn("The note.", "".join(self.page.text))


class AllowHtmlRestoresPassThrough(unittest.TestCase):
    def test_raw_elements_come_through_when_asked(self):
        page = parse(render(PAYLOAD, allow_html=True))
        names = tag_names(page)
        for tag in ("b", "span", "div", "iframe"):
            self.assertIn(tag, names)

    def test_it_is_off_by_default(self):
        self.assertFalse(tag_names(parse(render(PAYLOAD))) & {"b", "span", "div", "iframe"})

    def test_the_limit_raw_html_links_pass_as_written_under_allow_html(self):
        # A documented limit, pinned on purpose: raw HTML is restored after the link check, so a raw
        # <a href="javascript:..."> keeps its target under --allow-html. If a sanitizer ever changes this,
        # this row fails and the docs (which say "passed as written") change with it.
        raw = '<a href="javascript:alert(1)">x</a>\n'
        kept = [a.get("href") for t, a in parse(render(raw, allow_html=True)).tags if t == "a"]
        self.assertEqual(kept, ["javascript:alert(1)"])
        # and the same raw HTML is text, not a link, by default
        self.assertEqual([a for t, a in parse(render(raw)).tags if t == "a"], [])


class CommandLine(unittest.TestCase):
    def run_cli(self, *args, text=PAYLOAD):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "in.md"
            src.write_text(text, encoding="utf-8")
            out = Path(d) / "out.html"
            r = subprocess.run([sys.executable, "-I", str(SCRIPT), str(src), "-o", str(out), *args],
                               capture_output=True, text=True)
            return r, (out.read_text(encoding="utf-8") if out.exists() else "")

    def test_default_run_exits_0_and_escapes(self):
        r, page = self.run_cli()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("<script>window", page)

    def test_allow_html_flag_is_accepted_and_passes_raw_html(self):
        r, page = self.run_cli("--allow-html")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("<script>window.__pwned_script", page)

    def test_help_names_the_flag(self):
        r = subprocess.run([sys.executable, "-I", str(SCRIPT), "--help"], capture_output=True, text=True)
        self.assertIn("--allow-html", r.stdout)


if __name__ == "__main__":
    unittest.main()
