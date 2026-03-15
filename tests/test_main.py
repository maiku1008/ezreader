"""Tests for main module."""

import subprocess
from unittest.mock import patch, MagicMock, call

from ezreader.main import _on_capture, _open_browser, _start_server, PORT, HOTKEY


class TestOnCapture:
    """Tests for _on_capture() hotkey handler."""

    @patch("ezreader.main.play_sound")
    @patch("ezreader.main.push_text")
    @patch("ezreader.main.recognize_text", return_value=["detected text"])
    @patch("ezreader.main.take_screenshot")
    def test_success_flow(self, mock_screenshot, mock_ocr, mock_push, mock_sound):
        _on_capture()
        mock_screenshot.assert_called_once()
        mock_ocr.assert_called_once()
        mock_push.assert_called_once_with(["detected text"])
        mock_sound.assert_called_once_with(success=True)

    @patch("ezreader.main.play_sound")
    @patch("ezreader.main.push_text")
    @patch("ezreader.main.recognize_text", return_value=[])
    @patch("ezreader.main.take_screenshot")
    def test_empty_ocr_plays_failure_sound(self, mock_screenshot, mock_ocr, mock_push, mock_sound):
        _on_capture()
        mock_push.assert_not_called()
        mock_sound.assert_called_once_with(success=False)

    @patch("ezreader.main.play_sound")
    @patch("ezreader.main.push_text")
    @patch("ezreader.main.recognize_text")
    @patch("ezreader.main.take_screenshot", side_effect=subprocess.CalledProcessError(1, "screencapture"))
    def test_screenshot_failure_plays_error_sound(self, mock_screenshot, mock_ocr, mock_push, mock_sound):
        _on_capture()
        mock_ocr.assert_not_called()
        mock_push.assert_not_called()
        mock_sound.assert_called_once_with(success=False)

    @patch("ezreader.main.play_sound")
    @patch("ezreader.main.push_text")
    @patch("ezreader.main.recognize_text", side_effect=RuntimeError("OCR failed"))
    @patch("ezreader.main.take_screenshot")
    def test_ocr_failure_plays_error_sound(self, mock_screenshot, mock_ocr, mock_push, mock_sound):
        _on_capture()
        mock_push.assert_not_called()
        mock_sound.assert_called_once_with(success=False)

    @patch("ezreader.main.play_sound")
    @patch("ezreader.main.push_text")
    @patch("ezreader.main.recognize_text", return_value=["line1", "line2", "line3"])
    @patch("ezreader.main.take_screenshot")
    def test_multiple_lines_pushed(self, mock_screenshot, mock_ocr, mock_push, mock_sound):
        _on_capture()
        mock_push.assert_called_once_with(["line1", "line2", "line3"])

    @patch("ezreader.main.play_sound")
    @patch("ezreader.main.push_text")
    @patch("ezreader.main.recognize_text", return_value=["日本語"])
    @patch("ezreader.main.take_screenshot")
    def test_japanese_text_pushed(self, mock_screenshot, mock_ocr, mock_push, mock_sound):
        _on_capture()
        mock_push.assert_called_once_with(["日本語"])

    @patch("ezreader.main.play_sound")
    @patch("ezreader.main.push_text")
    @patch("ezreader.main.recognize_text")
    @patch("ezreader.main.take_screenshot")
    def test_ocr_receives_screenshot_path(self, mock_screenshot, mock_ocr, mock_push, mock_sound):
        from pathlib import Path
        mock_screenshot.return_value = Path("/tmp/ezreader_capture.png")
        mock_ocr.return_value = ["text"]
        _on_capture()
        mock_ocr.assert_called_once_with("/tmp/ezreader_capture.png")


class TestOpenBrowser:
    """Tests for _open_browser()."""

    @patch("ezreader.main.subprocess.Popen")
    def test_opens_brave(self, mock_popen):
        _open_browser()
        args = mock_popen.call_args[0][0]
        assert "Brave Browser" in args

    @patch("ezreader.main.subprocess.Popen")
    def test_uses_correct_url(self, mock_popen):
        _open_browser()
        args = mock_popen.call_args[0][0]
        assert f"http://localhost:{PORT}" in args

    @patch("ezreader.main.subprocess.Popen")
    def test_uses_open_command(self, mock_popen):
        _open_browser()
        args = mock_popen.call_args[0][0]
        assert args[0] == "open"

    @patch("ezreader.main.subprocess.Popen")
    def test_suppresses_output(self, mock_popen):
        _open_browser()
        kwargs = mock_popen.call_args[1]
        assert kwargs["stdout"] == subprocess.DEVNULL
        assert kwargs["stderr"] == subprocess.DEVNULL


class TestConstants:
    """Tests for module constants."""

    def test_port_is_8642(self):
        assert PORT == 8642

    def test_hotkey_is_ctrl_shift_z(self):
        from pynput import keyboard
        expected = keyboard.HotKey.parse("<ctrl>+<shift>+z")
        assert HOTKEY == expected
