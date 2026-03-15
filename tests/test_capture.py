"""Tests for capture module."""

import subprocess
from pathlib import Path
from unittest.mock import patch, call

from ezreader.capture import take_screenshot, play_sound


class TestTakeScreenshot:
    """Tests for take_screenshot()."""

    @patch("ezreader.capture.subprocess.run")
    def test_returns_path(self, mock_run):
        path = take_screenshot()
        assert isinstance(path, Path)
        assert path.name == "ezreader_capture.png"

    @patch("ezreader.capture.subprocess.run")
    def test_calls_screencapture_with_region_select(self, mock_run):
        take_screenshot()
        args = mock_run.call_args[0][0]
        assert args[0] == "screencapture"
        assert "-x" in args
        assert "-s" in args
        assert "-t" in args
        assert "png" in args

    @patch("ezreader.capture.subprocess.run")
    def test_calls_with_check_true(self, mock_run):
        take_screenshot()
        assert mock_run.call_args[1]["check"] is True

    @patch("ezreader.capture.subprocess.run")
    def test_path_ends_with_png(self, mock_run):
        path = take_screenshot()
        assert path.suffix == ".png"

    @patch("ezreader.capture.subprocess.run")
    def test_path_is_in_temp_dir(self, mock_run):
        import tempfile
        path = take_screenshot()
        assert str(path).startswith(tempfile.gettempdir())

    @patch("ezreader.capture.subprocess.run")
    def test_raises_on_cancelled_selection(self, mock_run):
        mock_run.side_effect = subprocess.CalledProcessError(1, "screencapture")
        try:
            take_screenshot()
            assert False, "Should have raised"
        except subprocess.CalledProcessError:
            pass

    @patch("ezreader.capture.subprocess.run")
    def test_output_path_passed_as_last_arg(self, mock_run):
        path = take_screenshot()
        args = mock_run.call_args[0][0]
        assert args[-1] == str(path)


class TestPlaySound:
    """Tests for play_sound()."""

    @patch("ezreader.capture.subprocess.Popen")
    def test_success_plays_tink(self, mock_popen):
        play_sound(success=True)
        args = mock_popen.call_args[0][0]
        assert "Tink.aiff" in args[1]

    @patch("ezreader.capture.subprocess.Popen")
    def test_failure_plays_basso(self, mock_popen):
        play_sound(success=False)
        args = mock_popen.call_args[0][0]
        assert "Basso.aiff" in args[1]

    @patch("ezreader.capture.subprocess.Popen")
    def test_uses_afplay(self, mock_popen):
        play_sound()
        args = mock_popen.call_args[0][0]
        assert args[0] == "afplay"

    @patch("ezreader.capture.subprocess.Popen")
    def test_suppresses_output(self, mock_popen):
        play_sound()
        kwargs = mock_popen.call_args[1]
        assert kwargs["stdout"] == subprocess.DEVNULL
        assert kwargs["stderr"] == subprocess.DEVNULL

    @patch("ezreader.capture.subprocess.Popen")
    def test_default_is_success(self, mock_popen):
        play_sound()
        args = mock_popen.call_args[0][0]
        assert "Tink.aiff" in args[1]

    @patch("ezreader.capture.subprocess.Popen")
    def test_sound_path_is_system_sounds(self, mock_popen):
        play_sound(success=True)
        args = mock_popen.call_args[0][0]
        assert args[1].startswith("/System/Library/Sounds/")
