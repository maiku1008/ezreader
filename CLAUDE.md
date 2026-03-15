# ezreader

macOS CLI tool that OCRs Japanese text from games and displays it in Brave for Yomitan lookup.

## Tech Stack

- Python 3.12+, managed with `uv` (`uv run`, `uv add`, never `pip` or `python3`)
- FastAPI + uvicorn + sse-starlette (async HTTP server with SSE)
- pynput (global hotkey listener)
- pyobjc-framework-Vision + pyobjc-framework-Quartz (macOS Vision OCR)
- screencapture CLI with `-s` flag (macOS built-in screenshot, interactive region selection)

## Documentation
@docs/PLAN.md
@docs/RESEARCH.md

## Project Structure

```
src/ezreader/
├── __init__.py
├── main.py          # CLI entry point, orchestration
├── capture.py       # Screenshot via screencapture
├── ocr.py           # Vision framework OCR
├── server.py        # FastAPI + SSE server
└── templates/
    └── index.html   # Yomitan-compatible HTML template
```

## Architecture

Hotkey press -> `screencapture -x -s` (interactive region select) -> Vision OCR (pyobjc) -> SSE push -> Brave app-mode tab updates.

- Browser: Brave (`open -a "Brave Browser" --args --app=http://localhost:8642`)
- Hotkey default: Ctrl+Shift+Z
- Server: localhost:8642
- Audio feedback: `afplay` with macOS system sounds (Tink.aiff success, Basso.aiff failure)

## HTML/Yomitan Rules

- `lang="ja"` on `<html>` tag
- Plain `<p>` tags for text (Yomitan scans these)
- No furigana / no `<ruby>` tags (interferes with Yomitan)
- No canvas or SVG for text
- Dark theme (`#1a1a2e` background), large font (28px)
- Font: Hiragino Kaku Gothic Pro / Noto Sans JP

## Commands

```bash
uv run ezreader          # run the app
uv run pytest            # run tests
```

## Key Decisions

- OCR uses macOS Vision framework via pyobjc (on-device, fast, free)
- SSE for live updates (no polling, no WebSocket complexity)
- New captures prepend (newest first), rolling buffer of ~20
- Config at `~/.config/ezreader/config.toml` (optional, sensible defaults)
