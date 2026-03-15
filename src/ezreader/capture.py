"""Screenshot capture using macOS screencapture CLI."""

import subprocess
import tempfile
from pathlib import Path


def take_screenshot() -> Path:
    """Capture the screen and return the path to the saved PNG."""
    path = Path(tempfile.gettempdir()) / "ezreader_capture.png"
    subprocess.run(
        ["screencapture", "-x", "-s", "-t", "png", str(path)],
        check=True,
    )
    return path


def play_sound(success: bool = True) -> None:
    """Play a macOS system sound for feedback."""
    sound = "Tink.aiff" if success else "Basso.aiff"
    subprocess.Popen(
        ["afplay", f"/System/Library/Sounds/{sound}"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
