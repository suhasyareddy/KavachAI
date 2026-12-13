import io
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

from url_inspector import extract_urls_from_text


SCAN_IMAGE_ALLOWED_EXTENSIONS = (".png", ".jpg", ".jpeg")
SCAN_IMAGE_ALLOWED_MIME_TYPES = (
    "image/png",
    "image/jpeg",
    "image/jpg",
    "application/octet-stream",
)
SCAN_IMAGE_MAX_BYTES = 10 * 1024 * 1024  # 10 MB
EASYOCR_MODEL_DIR = Path(__file__).resolve().parent / ".easyocr"

_READER_LOCK = Lock()
_EASYOCR_READER: Optional[Any] = None


def validate_scan_image(
    filename: Optional[str],
    content_type: Optional[str],
    file_bytes: bytes,
) -> Optional[str]:
    """Validate uploaded screenshot format (.png, .jpg, .jpeg) and size."""
    lower_name = (filename or "").lower()
    if not any(lower_name.endswith(ext) for ext in SCAN_IMAGE_ALLOWED_EXTENSIONS):
        return "Invalid image type. Allowed formats: .png, .jpg, .jpeg"

    if content_type:
        mime = content_type.split(";")[0].strip().lower()
        if mime and mime not in SCAN_IMAGE_ALLOWED_MIME_TYPES:
            return f"Invalid image MIME type '{mime}'. Allowed formats: .png, .jpg, .jpeg"

    if len(file_bytes) <= 0:
        return "The uploaded image appears to be empty."

    if len(file_bytes) > SCAN_IMAGE_MAX_BYTES:
        mb = len(file_bytes) / (1024 * 1024)
        return f"Image is too large ({mb:.2f} MB). Maximum allowed size is 10 MB."

    return None


def _httpx_urlretrieve(url: str, filename: str, reporthook=None, data=None) -> None:
    """Download EasyOCR weights via httpx/certifi for reliable TLS on macOS."""
    import httpx

    with httpx.stream("GET", url, follow_redirects=True, timeout=180.0) as resp:
        resp.raise_for_status()
        with open(filename, "wb") as f:
            for chunk in resp.iter_bytes(65536):
                f.write(chunk)


def _get_easyocr_reader() -> Any:
    """Lazily initialize EasyOCR configured for English and Hindi/Devanagari."""
    global _EASYOCR_READER
    if _EASYOCR_READER is not None:
        return _EASYOCR_READER

    with _READER_LOCK:
        if _EASYOCR_READER is None:
            import easyocr
            import easyocr.utils as easyocr_utils

            user_net_dir = EASYOCR_MODEL_DIR / "user_network"
            EASYOCR_MODEL_DIR.mkdir(parents=True, exist_ok=True)
            user_net_dir.mkdir(parents=True, exist_ok=True)
            easyocr_utils.urlretrieve = _httpx_urlretrieve
            _EASYOCR_READER = easyocr.Reader(
                ["en", "hi"],
                gpu=False,
                model_storage_directory=str(EASYOCR_MODEL_DIR),
                user_network_directory=str(user_net_dir),
            )
    return _EASYOCR_READER


def decode_qr_codes(bgr_img: np.ndarray) -> Tuple[List[str], List[str]]:
    """
    Detect and decode QR codes in an uploaded screenshot using OpenCV QRCodeDetector.
    Returns (all_qr_payloads, extracted_qr_urls).
    """
    detector = cv2.QRCodeDetector()
    candidates = [bgr_img]

    gray = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2GRAY)
    candidates.append(gray)
    h, w = gray.shape[:2]
    if min(h, w) < 600:
        candidates.append(
            cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        )

    payloads: List[str] = []
    seen = set()

    for img in candidates:
        try:
            ok, decoded_info, _, _ = detector.detectAndDecodeMulti(img)
            if ok and decoded_info:
                for val in decoded_info:
                    txt = str(val or "").strip()
                    if txt and txt not in seen:
                        seen.add(txt)
                        payloads.append(txt)
        except Exception:
            pass

        try:
            single_val, _, _ = detector.detectAndDecode(img)
            txt = str(single_val or "").strip()
            if txt and txt not in seen:
                seen.add(txt)
                payloads.append(txt)
        except Exception:
            pass

        if payloads:
            break

    qr_urls: List[str] = []
    seen_urls = set()
    for p in payloads:
        urls, _ = extract_urls_from_text(p)
        for u in urls:
            if u not in seen_urls:
                seen_urls.add(u)
                qr_urls.append(u)
        if p.lower().startswith("upi://") and p not in seen_urls:
            seen_urls.add(p)
            qr_urls.append(p)

    return payloads, qr_urls


def preprocess_image_for_ocr(bgr_img: np.ndarray) -> Tuple[List[np.ndarray], List[str]]:
    """
    Pre-process screenshot before OCR using OpenCV:
      - Grayscale conversion
      - 2x upscaling for low-res images (min side < 1000 or width < 1000)
      - Denoising (fastNlMeansDenoising)
      - Adaptive thresholding (inverting dark-mode images first)
      - Vertical tiling with overlap for tall scrolling screenshots
    Returns (list_of_preprocessed_tiles, applied_steps).
    """
    steps: List[str] = ["grayscale"]
    gray = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2GRAY)

    h, w = gray.shape[:2]
    if w < 1000 or h < 1000:
        gray = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        steps.append("2x_upscale")

    # Invert dark-mode screenshots so text stays dark on light background
    if float(np.mean(gray)) < 127.0:
        gray = cv2.bitwise_not(gray)
        steps.append("dark_mode_invert")

    denoised = cv2.fastNlMeansDenoising(gray, None, h=8, templateWindowSize=7, searchWindowSize=21)
    steps.append("denoising")

    thresh = cv2.adaptiveThreshold(
        denoised,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11,
    )
    steps.append("adaptive_threshold")

    th_h, th_w = thresh.shape[:2]
    tiles: List[np.ndarray] = []

    if th_h > 1600 and (th_h / max(1, th_w)) >= 1.6:
        tile_h = 1200
        overlap = 160
        y = 0
        while y < th_h:
            y_end = min(th_h, y + tile_h)
            tiles.append(thresh[y:y_end, :])
            if y_end >= th_h:
                break
            y += tile_h - overlap
        steps.append(f"vertical_tiling({len(tiles)})")
    else:
        tiles.append(thresh)

    return tiles, steps


def _extract_with_pytesseract(tiles: List[np.ndarray]) -> Tuple[str, str, List[str]]:
    import pytesseract

    try:
        available_langs = set(pytesseract.get_languages(config=""))
    except Exception:
        available_langs = {"eng"}

    lang_code = "eng+hin" if "hin" in available_langs else "eng"
    lang_list = ["eng", "hin"] if "hin" in available_langs else ["eng"]

    lines: List[str] = []
    seen = set()
    for tile in tiles:
        pil_tile = Image.fromarray(tile)
        txt = pytesseract.image_to_string(pil_tile, lang=lang_code).strip()
        for line in txt.splitlines():
            clean = line.strip()
            if clean and clean not in seen:
                seen.add(clean)
                lines.append(clean)

    return "\n".join(lines), "pytesseract", lang_list


def extract_text_and_qr_from_image(
    file_bytes: bytes,
) -> Dict[str, Any]:
    """
    Decode QR codes via OpenCV QRCodeDetector, apply OpenCV OCR preprocessing
    (grayscale, 2x upscale, denoising, adaptive thresholding, vertical tiling),
    and extract text using EasyOCR (en + hi).
    """
    pil_img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
    rgb_array = np.array(pil_img)
    bgr_array = cv2.cvtColor(rgb_array, cv2.COLOR_RGB2BGR)

    qr_payloads, qr_urls = decode_qr_codes(bgr_array)
    tiles, preprocessing_steps = preprocess_image_for_ocr(bgr_array)

    ocr_engine = "easyocr"
    ocr_languages = ["en", "hi"]
    extracted_lines: List[str] = []
    seen_lines = set()

    try:
        reader = _get_easyocr_reader()
        for tile in tiles:
            tile_lines = reader.readtext(tile, detail=0, paragraph=True)
            for line in tile_lines:
                clean = str(line).strip()
                if clean and clean not in seen_lines:
                    seen_lines.add(clean)
                    extracted_lines.append(clean)
        extracted_text = "\n".join(extracted_lines).strip()
    except Exception as easyocr_err:
        try:
            extracted_text, ocr_engine, ocr_languages = _extract_with_pytesseract(tiles)
        except Exception as tess_err:
            raise RuntimeError(
                f"OCR extraction failed (easyocr: {easyocr_err}; pytesseract: {tess_err})"
            ) from tess_err

    return {
        "extractedText": extracted_text,
        "ocrEngine": ocr_engine,
        "ocrLanguages": ocr_languages,
        "qrPayloads": qr_payloads,
        "qrUrls": qr_urls,
        "preprocessingApplied": preprocessing_steps,
    }


def extract_text_from_image(file_bytes: bytes) -> Tuple[str, str, List[str]]:
    """Backwards-compatible tuple wrapper around extract_text_and_qr_from_image."""
    res = extract_text_and_qr_from_image(file_bytes)
    return res["extractedText"], res["ocrEngine"], res["ocrLanguages"]
