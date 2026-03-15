"""Tests for server module."""

import asyncio

import pytest
from httpx import AsyncClient, ASGITransport

import ezreader.server as server_mod
from ezreader.server import app, push_text, MAX_CAPTURES


@pytest.fixture(autouse=True)
def clear_state():
    """Reset server state before each test."""
    server_mod._captures.clear()
    server_mod._event = asyncio.Event()
    yield
    server_mod._captures.clear()


class TestPushText:
    """Tests for push_text()."""

    def test_adds_capture(self):
        push_text(["hello"])
        assert len(server_mod._captures) == 1

    def test_wraps_in_capture_div(self):
        push_text(["hello"])
        assert '<div class="capture">' in server_mod._captures[0]
        assert "</div>" in server_mod._captures[0]

    def test_wraps_lines_in_p_tags(self):
        push_text(["line1", "line2"])
        assert "<p>line1</p>" in server_mod._captures[0]
        assert "<p>line2</p>" in server_mod._captures[0]

    def test_prepends_newest_first(self):
        push_text(["first"])
        push_text(["second"])
        assert "second" in server_mod._captures[0]
        assert "first" in server_mod._captures[1]

    def test_rolling_buffer_limit(self):
        for i in range(MAX_CAPTURES + 5):
            push_text([f"capture-{i}"])
        assert len(server_mod._captures) == MAX_CAPTURES

    def test_oldest_dropped_when_over_limit(self):
        for i in range(MAX_CAPTURES + 1):
            push_text([f"capture-{i}"])
        all_text = "".join(server_mod._captures)
        assert "capture-0" not in all_text

    def test_newest_kept_when_over_limit(self):
        for i in range(MAX_CAPTURES + 5):
            push_text([f"capture-{i}"])
        assert f"capture-{MAX_CAPTURES + 4}" in server_mod._captures[0]

    def test_sets_event(self):
        assert not server_mod._event.is_set()
        push_text(["hello"])
        assert server_mod._event.is_set()

    def test_single_line(self):
        push_text(["only one"])
        assert "<p>only one</p>" in server_mod._captures[0]

    def test_empty_lines_list(self):
        push_text([])
        assert '<div class="capture"></div>' == server_mod._captures[0]

    def test_multiple_pushes_accumulate(self):
        push_text(["a"])
        push_text(["b"])
        push_text(["c"])
        assert len(server_mod._captures) == 3

    def test_japanese_text(self):
        push_text(["日本語テスト"])
        assert "<p>日本語テスト</p>" in server_mod._captures[0]

    def test_multiline_japanese(self):
        push_text(["一行目", "二行目", "三行目"])
        assert "<p>一行目</p>" in server_mod._captures[0]
        assert "<p>二行目</p>" in server_mod._captures[0]
        assert "<p>三行目</p>" in server_mod._captures[0]


class TestMaxCaptures:
    """Tests for MAX_CAPTURES constant."""

    def test_max_captures_is_20(self):
        assert MAX_CAPTURES == 20


@pytest.mark.asyncio
class TestIndexEndpoint:
    """Tests for GET / endpoint."""

    async def test_returns_200(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/")
        assert resp.status_code == 200

    async def test_returns_html(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/")
        assert "text/html" in resp.headers["content-type"]

    async def test_contains_lang_ja(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/")
        assert 'lang="ja"' in resp.text

    async def test_contains_event_source(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/")
        assert "EventSource" in resp.text

    async def test_contains_text_div(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/")
        assert 'id="text"' in resp.text

    async def test_has_dark_theme(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/")
        assert "#1a1a2e" in resp.text

    async def test_has_japanese_font(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/")
        assert "Hiragino Kaku Gothic Pro" in resp.text

    async def test_has_noto_sans_fallback(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/")
        assert "Noto Sans JP" in resp.text

    async def test_font_size_28px(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/")
        assert "28px" in resp.text

    async def test_events_endpoint_path_in_html(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/")
        assert "/events" in resp.text


class TestRenderCaptures:
    """Tests for _render_captures() used by SSE stream."""

    def test_empty_renders_empty(self):
        from ezreader.server import _render_captures
        assert _render_captures() == ""

    def test_single_capture_rendered(self):
        from ezreader.server import _render_captures
        push_text(["hello"])
        html = _render_captures()
        assert "<p>hello</p>" in html

    def test_multiple_captures_concatenated(self):
        from ezreader.server import _render_captures
        push_text(["first"])
        push_text(["second"])
        html = _render_captures()
        assert "first" in html
        assert "second" in html
        assert html.index("second") < html.index("first")

    def test_render_contains_all_lines(self):
        from ezreader.server import _render_captures
        push_text(["line1", "line2", "line3"])
        html = _render_captures()
        assert "<p>line1</p>" in html
        assert "<p>line2</p>" in html
        assert "<p>line3</p>" in html


class TestEventsEndpointRoute:
    """Tests for /events route registration."""

    def test_events_route_exists(self):
        routes = [r.path for r in app.routes]
        assert "/events" in routes

    def test_events_route_is_get(self):
        for route in app.routes:
            if hasattr(route, "path") and route.path == "/events":
                assert "GET" in route.methods
