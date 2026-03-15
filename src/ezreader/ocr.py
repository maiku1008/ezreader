"""OCR using macOS Vision framework via PyObjC."""

import Vision
import Quartz


def recognize_text(image_path: str) -> list[str]:
    """Extract Japanese text from an image using macOS Vision OCR.

    Returns a list of recognized text strings, one per detected text region.
    """
    url = Quartz.CFURLCreateWithFileSystemPath(
        None, image_path, Quartz.kCFURLPOSIXPathStyle, False
    )
    image_source = Quartz.CGImageSourceCreateWithURL(url, None)
    cg_image = Quartz.CGImageSourceCreateImageAtIndex(image_source, 0, None)

    request = Vision.VNRecognizeTextRequest.alloc().init()
    request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    request.setRecognitionLanguages_(["ja", "en"])

    handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(
        cg_image, None
    )
    success, error = handler.performRequests_error_([request], None)
    if not success:
        raise RuntimeError(f"Vision OCR failed: {error}")

    results = []
    for observation in request.results():
        candidate = observation.topCandidates_(1)
        if candidate:
            results.append(candidate[0].string())

    return results
