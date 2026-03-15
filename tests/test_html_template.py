"""Tests for the HTML template (Yomitan compatibility)."""

from importlib.resources import files
from pathlib import Path


def _load_template() -> str:
    path = Path(str(files("ezreader").joinpath("templates/index.html")))
    return path.read_text()


class TestYomitanCompatibility:
    """Verify HTML meets Yomitan scanning requirements."""

    def test_lang_ja_on_html(self):
        html = _load_template()
        assert '<html lang="ja">' in html

    def test_uses_p_tags(self):
        html = _load_template()
        assert "<p>" in html or "capture" in html

    def test_no_ruby_tags(self):
        html = _load_template()
        assert "<ruby>" not in html
        assert "<rt>" not in html

    def test_no_canvas(self):
        html = _load_template()
        assert "<canvas" not in html

    def test_no_svg_text(self):
        html = _load_template()
        assert "<svg" not in html


class TestThemeAndStyling:
    """Verify dark theme and font settings."""

    def test_dark_background(self):
        html = _load_template()
        assert "#1a1a2e" in html

    def test_font_size_28px(self):
        html = _load_template()
        assert "28px" in html

    def test_hiragino_font(self):
        html = _load_template()
        assert "Hiragino Kaku Gothic Pro" in html

    def test_noto_sans_fallback(self):
        html = _load_template()
        assert "Noto Sans JP" in html

    def test_light_text_color(self):
        html = _load_template()
        assert "#e0e0e0" in html

    def test_line_height(self):
        html = _load_template()
        assert "line-height" in html


class TestSSEIntegration:
    """Verify client-side SSE setup."""

    def test_event_source_created(self):
        html = _load_template()
        assert 'EventSource("/events")' in html

    def test_text_container_exists(self):
        html = _load_template()
        assert 'id="text"' in html

    def test_onmessage_handler(self):
        html = _load_template()
        assert "onmessage" in html

    def test_updates_inner_html(self):
        html = _load_template()
        assert "innerHTML" in html


class TestHTMLStructure:
    """Verify basic HTML structure."""

    def test_doctype(self):
        html = _load_template()
        assert "<!DOCTYPE html>" in html

    def test_charset_utf8(self):
        html = _load_template()
        assert 'charset="utf-8"' in html

    def test_title(self):
        html = _load_template()
        assert "<title>ezreader</title>" in html

    def test_capture_class_styled(self):
        html = _load_template()
        assert ".capture" in html
