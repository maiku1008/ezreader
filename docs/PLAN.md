# ezreader - Implementation Plan (Python)

## Architecture

```
[User presses Ctrl+Shift+Z]
       |  (pynput global hotkey)
       v
[screencapture -x -s /tmp/ezreader.png]  (user selects region)
       |  (subprocess)
       v
[macOS Vision OCR via PyObjC]
       |
       v
[Generate HTML, push via SSE]
       |  (FastAPI or built-in http.server)
       v
[Brave app-mode tab updates instantly]
       |
       v
[User hovers text -> Yomitan popup -> Anki card]
```

## Tech Stack

- **Python 3.12+** managed with `uv`
- **pynput** -- global hotkey listener
- **pyobjc-framework-Vision** -- macOS Vision OCR (VNRecognizeTextRequest)
- **FastAPI** -- async HTTP server with SSE support via `sse-starlette`
- **screencapture** CLI -- macOS built-in screenshot tool (interactive region selection via `-s`)

## Steps

### Step 1: Project Setup

- Init `uv` project
- Add dependencies: `pynput`, `pyobjc-framework-Vision`, `pyobjc-framework-Quartz`, `fastapi`, `uvicorn`, `sse-starlette`
- Create basic project structure:

```
ezreader/
├── pyproject.toml
├── src/
│   └── ezreader/
│       ├── __init__.py
│       ├── main.py          # CLI entry point, orchestration
│       ├── capture.py        # Screenshot via screencapture
│       ├── ocr.py            # Vision framework OCR
│       ├── server.py         # FastAPI + SSE server
│       └── templates/
│           └── index.html    # Yomitan-compatible HTML template
├── PLAN.md
└── RESEARCH.md
```

### Step 2: Screenshot Capture (`capture.py`)

- Call `screencapture -x -s -t png <path>` via `subprocess.run`
- `-s` flag enables interactive region selection (user drags to select area)
- Save to a temp file, return the path
- Play `Tink.aiff` on success, `Basso.aiff` on failure via `afplay`
- If user cancels selection (Escape), the failure sound plays

### Step 3: OCR (`ocr.py`)

- Use `pyobjc-framework-Vision` to call `VNRecognizeTextRequest`
- Set `recognitionLanguages` to `["ja", "en"]`
- Set `recognitionLevel` to accurate
- Load image from the screenshot path
- Return list of recognized text strings

### Step 4: HTML + SSE Server (`server.py`)

- FastAPI app serving on `localhost:8642`
- `/` serves `index.html` (dark theme, large Japanese font, `lang="ja"`)
- `/events` SSE endpoint pushes new text to the browser
- New captures prepend to a rolling buffer of ~20 entries
- Each capture is a `<div class="capture">` with `<p>` tags per text line
- No furigana (interferes with Yomitan)

### Step 5: HTML Template (`templates/index.html`)

- Dark background (`#1a1a2e`), light text
- Font: Hiragino Kaku Gothic Pro / Noto Sans JP, 28px
- `lang="ja"` on `<html>`
- JavaScript `EventSource("/events")` listener updates `#text` div
- Plain `<p>` tags -- Yomitan scans these correctly

### Step 6: Main Orchestration (`main.py`)

- Parse config (hotkey, port, max captures)
- Start FastAPI server in a background thread
- Open Brave in app mode: `open -a "Brave Browser" --args --app=http://localhost:8642`
- Register global hotkey via `pynput`
- On hotkey press:
  1. `capture.py` takes screenshot
  2. `ocr.py` extracts Japanese text
  3. `server.py` pushes new text via SSE
  4. Play confirmation sound

### Step 7: Config

- Simple TOML config at `~/.config/ezreader/config.toml`
- Defaults:
  - `hotkey = "ctrl+shift+z"`
  - `port = 8642`
  - `max_captures = 20`
  - `font_size = 28`
- Config is optional -- sensible defaults work out of the box

## Build Order

1. **Step 1** -- project setup, verify dependencies install
2. **Step 3** -- OCR first (this is the highest-risk component, validate it works on game text)
3. **Step 2** -- screenshot capture (trivial, quick win)
4. **Step 4 + 5** -- server + HTML template (test with hardcoded text, verify Yomitan works)
5. **Step 6** -- wire everything together with hotkey
6. **Step 7** -- config file (last, only if defaults need overriding)

## Validation Checkpoints

- After Step 3: manually run OCR on a game screenshot, verify Japanese text output
- After Step 4+5: open `localhost:8642` in Brave, confirm Yomitan hover-to-scan works on the HTML
- After Step 6: end-to-end test -- press hotkey in-game, see text appear in Brave, use Yomitan
