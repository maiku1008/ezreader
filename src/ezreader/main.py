"""CLI entry point for ezreader."""

import subprocess
import threading

import uvicorn
from pynput import keyboard

from ezreader.capture import play_sound, take_screenshot
from ezreader.ocr import recognize_text
from ezreader.server import app, push_text

PORT = 8642
HOTKEY = keyboard.HotKey.parse("<ctrl>+<shift>+z")


def _on_capture() -> None:
    """Take screenshot, OCR it, push results to browser."""
    try:
        path = take_screenshot()
        lines = recognize_text(str(path))
        if lines:
            push_text(lines)
            play_sound(success=True)
        else:
            play_sound(success=False)
    except Exception as e:
        print(f"Capture failed: {e}")
        play_sound(success=False)


def _start_server() -> None:
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")


def _open_browser() -> None:
    subprocess.Popen(
        ["open", "-a", "Brave Browser", f"http://localhost:{PORT}"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def main() -> None:
    """Start ezreader: server, browser, and hotkey listener."""
    server_thread = threading.Thread(target=_start_server, daemon=True)
    server_thread.start()

    _open_browser()

    print(f"ezreader running on http://localhost:{PORT}")
    print("Press Ctrl+Shift+Z to capture. Ctrl+C to quit.")

    hotkey = keyboard.HotKey(HOTKEY, _on_capture)

    with keyboard.Listener(
        on_press=hotkey.press,
        on_release=hotkey.release,
    ) as listener:
        listener.join()
