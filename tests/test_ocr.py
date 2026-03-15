"""Tests for OCR module."""

from unittest.mock import patch, MagicMock

from ezreader.ocr import recognize_text


class TestRecognizeText:
    """Tests for recognize_text()."""

    def _make_observation(self, text):
        """Create a mock VNRecognizedTextObservation."""
        candidate = MagicMock()
        candidate.string.return_value = text
        obs = MagicMock()
        obs.topCandidates_.return_value = [candidate]
        return obs

    @patch("ezreader.ocr.Vision")
    @patch("ezreader.ocr.Quartz")
    def test_returns_list_of_strings(self, mock_quartz, mock_vision):
        obs = self._make_observation("hello")
        request = MagicMock()
        request.results.return_value = [obs]
        mock_vision.VNRecognizeTextRequest.alloc.return_value.init.return_value = request

        handler = MagicMock()
        handler.performRequests_error_.return_value = (True, None)
        mock_vision.VNImageRequestHandler.alloc.return_value.initWithCGImage_options_.return_value = handler

        result = recognize_text("/tmp/test.png")
        assert isinstance(result, list)
        assert result == ["hello"]

    @patch("ezreader.ocr.Vision")
    @patch("ezreader.ocr.Quartz")
    def test_multiple_observations(self, mock_quartz, mock_vision):
        obs1 = self._make_observation("line1")
        obs2 = self._make_observation("line2")
        obs3 = self._make_observation("line3")
        request = MagicMock()
        request.results.return_value = [obs1, obs2, obs3]
        mock_vision.VNRecognizeTextRequest.alloc.return_value.init.return_value = request

        handler = MagicMock()
        handler.performRequests_error_.return_value = (True, None)
        mock_vision.VNImageRequestHandler.alloc.return_value.initWithCGImage_options_.return_value = handler

        result = recognize_text("/tmp/test.png")
        assert result == ["line1", "line2", "line3"]

    @patch("ezreader.ocr.Vision")
    @patch("ezreader.ocr.Quartz")
    def test_empty_results(self, mock_quartz, mock_vision):
        request = MagicMock()
        request.results.return_value = []
        mock_vision.VNRecognizeTextRequest.alloc.return_value.init.return_value = request

        handler = MagicMock()
        handler.performRequests_error_.return_value = (True, None)
        mock_vision.VNImageRequestHandler.alloc.return_value.initWithCGImage_options_.return_value = handler

        result = recognize_text("/tmp/test.png")
        assert result == []

    @patch("ezreader.ocr.Vision")
    @patch("ezreader.ocr.Quartz")
    def test_raises_on_ocr_failure(self, mock_quartz, mock_vision):
        request = MagicMock()
        mock_vision.VNRecognizeTextRequest.alloc.return_value.init.return_value = request

        handler = MagicMock()
        handler.performRequests_error_.return_value = (False, "some error")
        mock_vision.VNImageRequestHandler.alloc.return_value.initWithCGImage_options_.return_value = handler

        try:
            recognize_text("/tmp/test.png")
            assert False, "Should have raised"
        except RuntimeError as e:
            assert "Vision OCR failed" in str(e)

    @patch("ezreader.ocr.Vision")
    @patch("ezreader.ocr.Quartz")
    def test_sets_japanese_recognition_language(self, mock_quartz, mock_vision):
        request = MagicMock()
        request.results.return_value = []
        mock_vision.VNRecognizeTextRequest.alloc.return_value.init.return_value = request

        handler = MagicMock()
        handler.performRequests_error_.return_value = (True, None)
        mock_vision.VNImageRequestHandler.alloc.return_value.initWithCGImage_options_.return_value = handler

        recognize_text("/tmp/test.png")
        request.setRecognitionLanguages_.assert_called_once_with(["ja", "en"])

    @patch("ezreader.ocr.Vision")
    @patch("ezreader.ocr.Quartz")
    def test_sets_accurate_recognition_level(self, mock_quartz, mock_vision):
        request = MagicMock()
        request.results.return_value = []
        mock_vision.VNRecognizeTextRequest.alloc.return_value.init.return_value = request

        handler = MagicMock()
        handler.performRequests_error_.return_value = (True, None)
        mock_vision.VNImageRequestHandler.alloc.return_value.initWithCGImage_options_.return_value = handler

        recognize_text("/tmp/test.png")
        request.setRecognitionLevel_.assert_called_once_with(
            mock_vision.VNRequestTextRecognitionLevelAccurate
        )

    @patch("ezreader.ocr.Vision")
    @patch("ezreader.ocr.Quartz")
    def test_loads_image_from_path(self, mock_quartz, mock_vision):
        request = MagicMock()
        request.results.return_value = []
        mock_vision.VNRecognizeTextRequest.alloc.return_value.init.return_value = request

        handler = MagicMock()
        handler.performRequests_error_.return_value = (True, None)
        mock_vision.VNImageRequestHandler.alloc.return_value.initWithCGImage_options_.return_value = handler

        recognize_text("/tmp/test.png")
        mock_quartz.CFURLCreateWithFileSystemPath.assert_called_once_with(
            None, "/tmp/test.png", mock_quartz.kCFURLPOSIXPathStyle, False
        )

    @patch("ezreader.ocr.Vision")
    @patch("ezreader.ocr.Quartz")
    def test_skips_observation_with_no_candidates(self, mock_quartz, mock_vision):
        obs_empty = MagicMock()
        obs_empty.topCandidates_.return_value = []
        obs_good = self._make_observation("text")

        request = MagicMock()
        request.results.return_value = [obs_empty, obs_good]
        mock_vision.VNRecognizeTextRequest.alloc.return_value.init.return_value = request

        handler = MagicMock()
        handler.performRequests_error_.return_value = (True, None)
        mock_vision.VNImageRequestHandler.alloc.return_value.initWithCGImage_options_.return_value = handler

        result = recognize_text("/tmp/test.png")
        assert result == ["text"]

    @patch("ezreader.ocr.Vision")
    @patch("ezreader.ocr.Quartz")
    def test_japanese_text_returned(self, mock_quartz, mock_vision):
        obs = self._make_observation("こんにちは世界")
        request = MagicMock()
        request.results.return_value = [obs]
        mock_vision.VNRecognizeTextRequest.alloc.return_value.init.return_value = request

        handler = MagicMock()
        handler.performRequests_error_.return_value = (True, None)
        mock_vision.VNImageRequestHandler.alloc.return_value.initWithCGImage_options_.return_value = handler

        result = recognize_text("/tmp/test.png")
        assert result == ["こんにちは世界"]
