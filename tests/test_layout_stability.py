"""Guards for the v1.4.2 layout fixes. A real browser measured them (docs/ARCHITECTURE.md, Motion performance);
these tests keep the rules that made the numbers drop from being undone by accident."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = ROOT / "app" / "static" / "css"


def test_fonts_are_preloaded_before_the_stylesheets(client):
    html = client.get("/").get_data(as_text=True)
    first_css = html.index('rel="stylesheet"')
    for name in ("archivo-wdth.woff2", "source-serif-4.woff2"):
        i = html.index(name)
        assert i < first_css and 'rel="preload"' in html[i - 120:i] and "crossorigin" in html[i:i + 120]


def test_no_font_shorthand_leaves_line_height_to_the_font(  ):
    """`font: 600 .95rem var(--font-display)` resets line-height to `normal`, which depends on the font's metrics, so
    the box grows or shrinks when the web font replaces the fallback and the page shifts. Always give a line-height."""
    bad = []
    for f in CSS.glob("*.css"):
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            for m in re.finditer(r"font:\s*[^;}]*var\(--font-(?:display|text)\)", line):
                if "/" not in m.group(0).split("var(")[0]:
                    bad.append(f"{f.name}:{n}: {m.group(0)}")
    assert not bad, bad


def test_search_field_height_does_not_depend_on_the_font():
    css = (CSS / "main.css").read_text(encoding="utf-8")
    rule = re.search(r"\.search input \{[^}]*\}", css).group(0)
    assert "height: 2.875rem" in rule and "padding: 0 " in rule


def test_flash_toasts_leave_the_page_flow_before_the_scripts_run():
    boot = (ROOT / "app" / "static" / "js" / "motion-boot.js").read_text(encoding="utf-8")
    assert 'classList.add("fx-ui")' in boot            # otherwise a flash message pushes <main> down when fx-ui.js runs
    assert 'classList.toggle("fx-ui"' in (ROOT / "app" / "static" / "js" / "fx-ui.js").read_text(encoding="utf-8")
