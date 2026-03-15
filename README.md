# ezreader

macOS CLI tool that OCRs Japanese text from games and displays it in Brave for [Yomitan](https://github.com/themoeway/yomitan) lookup.

## How it works

1. Press **Ctrl+Shift+Z** while playing
2. Drag to select the text region on screen
3. Extracted Japanese text appears instantly in Brave
4. Hover over words with Yomitan to look them up and create Anki cards

## Requirements

- macOS (uses Vision framework for on-device OCR)
- [Brave Browser](https://brave.com) with Yomitan extension installed
- Python 3.12+, [uv](https://docs.astral.sh/uv/)
- Screen Recording permission (for screencapture)
- Accessibility permission (for global hotkey — add your terminal to System Settings → Privacy & Security → Accessibility)

## Install

```bash
git clone <repo>
cd ezreader
uv sync
```

## Run

```bash
uv run ezreader
```

Brave opens automatically. Press **Ctrl+Shift+Z** in-game, drag to select the dialogue box, and the text appears in the browser tab.

Press **Escape** during region selection to cancel. **Ctrl+C** in the terminal to quit.

## Tips

- Run your game in borderless-windowed mode so you can switch to Brave without a fullscreen animation
- Place Brave on the side of your screen (or a second monitor) — ezreader never steals focus
- A short sound plays on successful capture (Tink) or if nothing was detected (Basso)

## Development

```bash
uv run pytest
```
