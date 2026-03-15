"""FastAPI server with SSE for pushing OCR text to the browser."""

import asyncio
from importlib.resources import files
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from sse_starlette.sse import EventSourceResponse

app = FastAPI()

_captures: list[str] = []
_event: asyncio.Event = asyncio.Event()
MAX_CAPTURES = 20


def push_text(lines: list[str]) -> None:
    """Add a new capture and notify SSE listeners."""
    html_block = '<div class="capture">' + "".join(f"<p>{line}</p>" for line in lines) + "</div>"
    _captures.insert(0, html_block)
    if len(_captures) > MAX_CAPTURES:
        _captures.pop()
    _event.set()


def _render_captures() -> str:
    return "".join(_captures)


@app.get("/", response_class=HTMLResponse)
async def index():
    template_path = Path(str(files("ezreader").joinpath("templates/index.html")))
    return HTMLResponse(template_path.read_text())


@app.get("/events")
async def events():
    async def stream():
        while True:
            _event.clear()
            yield {"data": _render_captures()}
            await _event.wait()

    return EventSourceResponse(stream())
