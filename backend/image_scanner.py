import base64
from collections import OrderedDict
import gc
import io
import json
import logging
import os
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

from url_inspector import extract_urls_from_text

logger = logging.getLogger("kavachai.ocr")


SCAN_IMAGE_ALLOWED_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")
SCAN_IMAGE_ALLOWED_MIME_TYPES = (
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/webp",
    "application/octet-stream",
)
SCAN_IMAGE_MAX_BYTES = 5 * 1024 * 1024  # 5 MB (matches frontend UPLOAD_RULES)
EASYOCR_MODEL_DIR = Path(__file__).resolve().parent / ".easyocr"

_EASYOCR_MODEL_FILES = {
    "hi": "devanagari.pth",
    "kn": "kannada.pth",
    "te": "telugu.pth",
}
_LANGUAGE_LABELS = {
    "en": "English",
    "hi": "Hindi",
    "kn": "Kannada",
    "te": "Telugu",
}

_READER_LOCK = Lock()
_EASYOCR_READER: Optional[Any] = None
_EASYOCR_READERS: "OrderedDict[Tuple[str, ...], Any]" = OrderedDict()


def validate_scan_image(
    filename: Optional[str],
    content_type: Optional[str],
    file_bytes: bytes,
) -> Optional[str]:
    """Validate uploaded screenshot format (.png, .jpg, .jpeg, .webp) and size (max 5 MB)."""
    lower_name = (filename or "").lower()
    if not any(lower_name.endswith(ext) for ext in SCAN_IMAGE_ALLOWED_EXTENSIONS):
        return "Invalid image type. Allowed formats: .png, .jpg, .jpeg, .webp"

    if content_type:
        mime = content_type.split(";")[0].strip().lower()
        if mime and mime not in SCAN_IMAGE_ALLOWED_MIME_TYPES:
            return f"Invalid image MIME type '{mime}'. Allowed formats: .png, .jpg, .jpeg, .webp"

    if len(file_bytes) <= 0:
        return "The uploaded image appears to be empty."

    if len(file_bytes) > SCAN_IMAGE_MAX_BYTES:
        mb = len(file_bytes) / (1024 * 1024)
        return f"Image is too large ({mb:.2f} MB). Maximum allowed size is 5 MB."

    return None


def _httpx_urlretrieve(url: str, filename: str, reporthook=None, data=None) -> None:
    """Download EasyOCR weights via httpx/certifi for reliable TLS on macOS."""
    import httpx

    with httpx.stream("GET", url, follow_redirects=True, timeout=180.0) as resp:
        resp.raise_for_status()
        with open(filename, "wb") as f:
            for chunk in resp.iter_bytes(65536):
                f.write(chunk)


def _has_local_easyocr_weights(lang: str) -> bool:
    model_file = _EASYOCR_MODEL_FILES.get(lang)
    if not model_file:
        return True
    return (EASYOCR_MODEL_DIR / model_file).is_file()


def _easyocr_downloads_enabled() -> bool:
    return os.getenv("EASYOCR_ALLOW_DOWNLOAD", "false").strip().lower() in (
        "1",
        "true",
        "yes",
    )


def get_max_cached_readers() -> int:
    """Return bounded LRU cache capacity for EasyOCR Reader instances (default 1)."""
    raw = os.getenv("EASYOCR_MAX_CACHED_READERS", "1").strip()
    try:
        return max(1, int(raw))
    except ValueError:
        return 1


def _release_evicted_reader(reader: Any) -> None:
    """Safely release references after eviction without mutating active instances."""
    del reader
    gc.collect()


def _clear_easyocr_cache() -> int:
    """Evict all cached EasyOCR readers cleanly under lock."""
    global _EASYOCR_READER
    with _READER_LOCK:
        evicted = list(_EASYOCR_READERS.values())
        _EASYOCR_READERS.clear()
        _EASYOCR_READER = None
    for reader in evicted:
        _release_evicted_reader(reader)
    return len(evicted)


def _get_easyocr_reader(
    langs: Tuple[str, ...] = ("en", "hi"),
    download_enabled: Optional[bool] = None,
) -> Any:
    """Lazily initialize EasyOCR reader with thread-safe bounded LRU caching."""
    global _EASYOCR_READER
    key = tuple(langs)
    allow_dl = _easyocr_downloads_enabled() if download_enabled is None else download_enabled
    max_cached = get_max_cached_readers()
    evicted_readers: List[Any] = []

    with _READER_LOCK:
        if key in _EASYOCR_READERS:
            _EASYOCR_READERS.move_to_end(key)
            reader = _EASYOCR_READERS[key]
            if key == ("en", "hi"):
                _EASYOCR_READER = reader
            return reader

        if key == ("en", "hi") and _EASYOCR_READER is not None:
            while len(_EASYOCR_READERS) >= max_cached:
                _, old_reader = _EASYOCR_READERS.popitem(last=False)
                evicted_readers.append(old_reader)
            _EASYOCR_READERS[key] = _EASYOCR_READER
            reader = _EASYOCR_READER
        else:
            import easyocr
            import easyocr.utils as easyocr_utils

            user_net_dir = EASYOCR_MODEL_DIR / "user_network"
            EASYOCR_MODEL_DIR.mkdir(parents=True, exist_ok=True)
            user_net_dir.mkdir(parents=True, exist_ok=True)
            easyocr_utils.urlretrieve = _httpx_urlretrieve
            reader = easyocr.Reader(
                list(key),
                gpu=False,
                download_enabled=allow_dl,
                model_storage_directory=str(EASYOCR_MODEL_DIR),
                user_network_directory=str(user_net_dir),
            )

            while len(_EASYOCR_READERS) >= max_cached:
                evicted_key, old_reader = _EASYOCR_READERS.popitem(last=False)
                if evicted_key == ("en", "hi") or old_reader is _EASYOCR_READER:
                    _EASYOCR_READER = None
                evicted_readers.append(old_reader)

            _EASYOCR_READERS[key] = reader
            if key == ("en", "hi"):
                _EASYOCR_READER = reader

    if evicted_readers:
        while evicted_readers:
            old_reader = evicted_readers.pop()
            if old_reader is not reader:
                _release_evicted_reader(old_reader)
            del old_reader
        gc.collect()
    return reader


def _detect_scripts_in_text(text: str) -> List[str]:
    """Identify Indian & Latin scripts present in extracted text via Unicode ranges."""
    scripts: List[str] = []
    if any("a" <= ch.lower() <= "z" for ch in text):
        scripts.append("en")
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        scripts.append("hi")
    if any("\u0c80" <= ch <= "\u0cff" for ch in text):
        scripts.append("kn")
    if any("\u0c00" <= ch <= "\u0c7f" for ch in text):
        scripts.append("te")
    return scripts


def _has_target_script(text: str, lang: str) -> bool:
    if not text or not text.strip():
        return False
    detected = _detect_scripts_in_text(text)
    if lang in ("kn", "te", "hi"):
        return lang in detected
    return bool(detected)


def _looks_incomplete_or_mixed_ocr(
    extracted_text: str,
    tiles: List[np.ndarray],
) -> bool:
    """
    Detect when baseline English/Hindi OCR likely missed regional script regions:
    - extracted text is empty or has fewer than 4 alphanumeric characters
    - extracted text has a high ratio of symbol noise (common when Devanagari
      weights misread Kannada/Telugu curved glyphs)
    - substantial dark foreground ink exists across image tiles relative to
      minimal extracted ASCII/Devanagari characters (mixed regional screenshot)
    """
    cleaned = (extracted_text or "").strip()
    if len(cleaned) < 4:
        return True

    alnum_count = sum(1 for ch in cleaned if ch.isalnum())
    if alnum_count < 4:
        return True

    non_space = sum(1 for ch in cleaned if not ch.isspace())
    if non_space >= 8 and (alnum_count / non_space) < 0.45:
        return True

    # If Kannada or Telugu script was already extracted, no missing-script flag needed
    scripts = set(_detect_scripts_in_text(cleaned))
    if "kn" in scripts or "te" in scripts:
        return False

    # Estimate dark foreground text pixels in thresholded binary tiles vs extracted chars
    try:
        ink_pixels = sum(int(np.count_nonzero(tile < 128)) for tile in tiles)
        total_pixels = max(1, sum(int(tile.size) for tile in tiles))
        ink_ratio = ink_pixels / total_pixels
        # Only flag if image clearly contains heavy multi-region text (>1.2% ink) yet extracted <= 28 chars
        if ink_ratio > 0.012 and alnum_count <= 28:
            return True
    except Exception:
        pass

    return False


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


def _get_available_tesseract_langs() -> set[str]:
    try:
        import pytesseract

        return set(pytesseract.get_languages(config=""))
    except Exception:
        return set()


def _extract_with_pytesseract(
    tiles: List[np.ndarray],
    preferred_language: str = "en",
    selected_lang_codes: Optional[List[str]] = None,
) -> Tuple[str, str, List[str]]:
    import pytesseract

    available_langs = _get_available_tesseract_langs() or {"eng"}
    tess_map = {"en": "eng", "hi": "hin", "kn": "kan", "te": "tel"}
    reverse_map = {"eng": "en", "hin": "hi", "kan": "kn", "tel": "te"}

    if selected_lang_codes:
        selected_tess = [
            code for code in dict.fromkeys(selected_lang_codes) if code in available_langs
        ]
        if not selected_tess:
            raise RuntimeError("Requested regional Tesseract language packs are not installed.")
    else:
        preferred_tess = tess_map.get(preferred_language, "eng")
        candidate_order = ["eng", preferred_tess, "hin", "kan", "tel"]
        selected_tess = [
            code for code in dict.fromkeys(candidate_order) if code in available_langs
        ] or ["eng"]

    lang_code = "+".join(selected_tess)
    short_langs = [reverse_map.get(code, code) for code in selected_tess]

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

    return "\n".join(lines), "pytesseract", short_langs


def _create_vision_client(api_key: str) -> Any:
    """Factory hook for synchronous Groq Vision OCR client (mockable in tests)."""
    from groq import Groq

    return Groq(api_key=api_key, timeout=15.0)


def _extract_text_with_vision_ocr(
    file_bytes: bytes,
    preferred_language: str = "en",
    mime_type: str = "image/png",
) -> Tuple[Optional[str], List[str], str]:
    """
    Vision-model OCR fallback (Groq Vision) for Kannada (ಕನ್ನಡ), Telugu (తెలుగు),
    and mixed-script screenshots when local EasyOCR/Tesseract regional weights are absent.
    Returns (extracted_text_or_none, detected_languages, status).
    """
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        return None, [], "unconfigured"

    vision_model = (
        os.getenv("GROQ_VISION_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct").strip()
        or "meta-llama/llama-4-scout-17b-16e-instruct"
    )
    b64_img = base64.b64encode(file_bytes).decode("ascii")
    pref_label = _LANGUAGE_LABELS.get(preferred_language, "English")

    try:
        client = _create_vision_client(api_key)
        completion = client.chat.completions.create(
            model=vision_model,
            temperature=0.0,
            max_tokens=700,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a precise multilingual OCR engine for Indian screenshots "
                        "(English, Kannada ಕನ್ನಡ, Telugu తెలుగు, and Hindi हिन्दी). "
                        "Transcribe ONLY text actually visible in the image without inventing or translating. "
                        'Return strict JSON: {"extractedText": "<exact visible text or empty string>", "detectedLanguages": ["en", ...]}.'
                    ),
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                f"Preferred script hint: {pref_label}. Extract every visible line of text verbatim, "
                                "including mixed English URLs/numbers and regional scripts. "
                                "If no readable text exists in the image, return an empty string for extractedText."
                            ),
                        },
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime_type};base64,{b64_img}"},
                        },
                    ],
                },
            ],
        )
        raw_content = completion.choices[0].message.content or "{}"
        parsed = json.loads(raw_content)
        extracted = str(parsed.get("extractedText") or "").strip()
        raw_langs = parsed.get("detectedLanguages") or []
        valid_langs = [
            str(lang).strip().lower()
            for lang in raw_langs
            if str(lang).strip().lower() in ("en", "hi", "kn", "te")
        ]
        for sc in _detect_scripts_in_text(extracted):
            if sc not in valid_langs:
                valid_langs.append(sc)
        return extracted, valid_langs, "ok"
    except Exception as exc:
        logger.warning("Vision OCR fallback failed (%s)", type(exc).__name__)
        return None, [], "failed"


def _append_unique_lines(target: List[str], seen: set[str], raw_lines: List[str]) -> None:
    for line in raw_lines:
        clean = str(line or "").strip()
        if clean and clean not in seen:
            seen.add(clean)
            target.append(clean)


def extract_text_and_qr_from_image(
    file_bytes: bytes,
    preferred_language: str = "en",
    *,
    allow_vision_ocr: bool = False,
) -> Dict[str, Any]:
    """
    Decode QR codes via OpenCV QRCodeDetector, preprocess image, run bounded-LRU
    EasyOCR, supplement missing regional scripts (Kannada/Telugu) via local
    PyTesseract (`eng+kan`, `eng+tel`) when installed, and invoke Groq Vision OCR
    fallback ONLY when `allow_vision_ocr=True` (explicit user consent).
    Reports `ocrSucceeded=False` and `ocrWarning` honestly whenever extraction fails.
    """
    pref_lang = (preferred_language or "en").strip().lower()
    if pref_lang not in _LANGUAGE_LABELS:
        pref_lang = "en"

    try:
        pil_img = Image.open(io.BytesIO(file_bytes))
        fmt = (pil_img.format or "PNG").upper()
        pil_mime = {
            "PNG": "image/png",
            "JPEG": "image/jpeg",
            "JPG": "image/jpeg",
            "WEBP": "image/webp",
        }.get(fmt, "image/png")
        pil_rgb = pil_img.convert("RGB")
    except Exception as exc:
        raise ValueError(f"Invalid or corrupted image file: {exc}") from exc

    rgb_array = np.array(pil_rgb)
    bgr_array = cv2.cvtColor(rgb_array, cv2.COLOR_RGB2BGR)

    qr_payloads, qr_urls = decode_qr_codes(bgr_array)
    tiles, preprocessing_steps = preprocess_image_for_ocr(bgr_array)

    engines_used: List[str] = []
    verified_langs: List[str] = []
    extracted_lines: List[str] = []
    seen_lines: set[str] = set()
    local_error_types: List[str] = []

    # 1. Select primary local EasyOCR reader without initializing multiple 1+ GB models needlessly
    use_regional_primary = pref_lang in ("kn", "te") and (
        _has_local_easyocr_weights(pref_lang) or _easyocr_downloads_enabled()
    )
    primary_easyocr_langs: Tuple[str, ...] = (
        ("en", pref_lang) if use_regional_primary else ("en", "hi")
    )

    try:
        primary_reader = _get_easyocr_reader(primary_easyocr_langs)
        for tile in tiles:
            tile_lines = primary_reader.readtext(tile, detail=0, paragraph=True)
            _append_unique_lines(extracted_lines, seen_lines, tile_lines)
        engines_used.append("easyocr")
        for lc in primary_easyocr_langs:
            if lc not in verified_langs:
                verified_langs.append(lc)
    except Exception as exc:
        local_error_types.append(f"easyocr:{type(exc).__name__}")
        logger.warning("EasyOCR execution failed (%s)", type(exc).__name__)

    extracted_text = "\n".join(extracted_lines).strip()

    # 2. If EasyOCR failed completely, run full PyTesseract fallback
    if not engines_used:
        try:
            tess_text, tess_engine, tess_langs = _extract_with_pytesseract(
                tiles, preferred_language=pref_lang
            )
            _append_unique_lines(extracted_lines, seen_lines, tess_text.splitlines())
            engines_used.append(tess_engine)
            for lc in tess_langs:
                if lc not in verified_langs:
                    verified_langs.append(lc)
            extracted_text = "\n".join(extracted_lines).strip()
        except Exception as exc:
            local_error_types.append(f"pytesseract:{type(exc).__name__}")
            logger.warning("PyTesseract fallback failed (%s)", type(exc).__name__)

    # 3. Supplement baseline EasyOCR with regional PyTesseract (eng+kan / eng+tel)
    #    ONLY when regional EasyOCR wasn't verified AND corresponding Tesseract packs exist
    needs_regional_check = (
        (pref_lang in ("kn", "te") and pref_lang not in verified_langs)
        or (pref_lang in ("kn", "te") and not _has_target_script(extracted_text, pref_lang))
        or _looks_incomplete_or_mixed_ocr(extracted_text, tiles)
    )

    if "easyocr" in engines_used and needs_regional_check:
        avail_tess = _get_available_tesseract_langs()
        tess_reg_targets: List[str] = []
        if pref_lang == "kn" and "kan" in avail_tess and "kn" not in verified_langs:
            tess_reg_targets = ["eng", "kan"]
        elif pref_lang == "te" and "tel" in avail_tess and "te" not in verified_langs:
            tess_reg_targets = ["eng", "tel"]
        elif pref_lang in ("en", "hi"):
            extra_tess = [code for code in ("kan", "tel") if code in avail_tess]
            if extra_tess:
                tess_reg_targets = ["eng"] + extra_tess

        if tess_reg_targets:
            try:
                sup_text, sup_engine, sup_langs = _extract_with_pytesseract(
                    tiles,
                    preferred_language=pref_lang,
                    selected_lang_codes=tess_reg_targets,
                )
                if sup_engine not in engines_used:
                    engines_used.append(sup_engine)
                if sup_text:
                    _append_unique_lines(extracted_lines, seen_lines, sup_text.splitlines())
                    extracted_text = "\n".join(extracted_lines).strip()
                for lc in sup_langs:
                    if lc not in verified_langs:
                        verified_langs.append(lc)
            except Exception as exc:
                local_error_types.append(f"pytesseract_regional:{type(exc).__name__}")
                logger.warning("Regional PyTesseract failed (%s)", type(exc).__name__)

    # 4. Vision-model fallback: NEVER transmit screenshots externally without explicit user consent!
    still_missing_regional = pref_lang in ("kn", "te") and (
        pref_lang not in verified_langs or not _has_target_script(extracted_text, pref_lang)
    )
    still_incomplete_mixed = _looks_incomplete_or_mixed_ocr(extracted_text, tiles)
    vision_status = "not_needed"

    if not engines_used or still_missing_regional or still_incomplete_mixed:
        if not allow_vision_ocr:
            vision_status = "consent_required"
        else:
            vision_text, vision_langs, vision_status = _extract_text_with_vision_ocr(
                file_bytes,
                preferred_language=pref_lang,
                mime_type=pil_mime,
            )
            if vision_status == "ok":
                if vision_text:
                    engines_used.append("groq_vision")
                    _append_unique_lines(
                        extracted_lines, seen_lines, vision_text.splitlines()
                    )
                    extracted_text = "\n".join(extracted_lines).strip()
                    for lc in vision_langs + _detect_scripts_in_text(extracted_text):
                        if lc not in verified_langs:
                            verified_langs.append(lc)
                else:
                    # Vision returned empty extractedText -> explicitly treat Vision as empty/unverified
                    vision_status = "empty"

    if not engines_used:
        if qr_payloads:
            return {
                "extractedText": "",
                "ocrEngine": "qr_only",
                "ocrLanguages": [],
                "ocrSucceeded": False,
                "ocrWarning": (
                    "Local text OCR engines are unavailable; scanned decoded QR code content only."
                ),
                "qrPayloads": qr_payloads,
                "qrUrls": qr_urls,
                "preprocessingApplied": preprocessing_steps,
            }
        raise RuntimeError(
            "OCR extraction failed across all local engines (" + ", ".join(local_error_types) + ")"
        )

    ocr_engine = "+".join(dict.fromkeys(engines_used))
    has_text = bool(extracted_text.strip())
    ocr_succeeded = has_text
    ocr_warning: Optional[str] = None

    if not has_text:
        ocr_succeeded = False
        if pref_lang in ("kn", "te") and pref_lang not in verified_langs:
            lang_name = _LANGUAGE_LABELS[pref_lang]
            if vision_status == "consent_required":
                ocr_warning = (
                    f"No readable text was extracted locally and {lang_name} OCR requires regional models or "
                    "external Vision OCR consent."
                )
            elif vision_status == "unconfigured":
                ocr_warning = (
                    f"{lang_name} OCR weights are not installed locally and Vision OCR fallback is unconfigured."
                )
            else:
                ocr_warning = (
                    f"{lang_name} OCR could not extract readable text from this screenshot."
                )
        elif vision_status == "consent_required":
            ocr_warning = (
                "No readable text could be extracted locally; enable Vision OCR consent for cloud assistance."
            )
        elif vision_status == "empty":
            ocr_warning = "Screenshot OCR did not detect any readable text (empty OCR result)."
        elif vision_status == "failed":
            ocr_warning = "Local OCR found no readable text and external Vision OCR fallback failed."
        else:
            ocr_warning = "No readable text could be extracted from the screenshot."
    elif pref_lang in ("kn", "te") and pref_lang not in verified_langs:
        lang_name = _LANGUAGE_LABELS[pref_lang]
        ocr_succeeded = False
        if vision_status == "consent_required":
            ocr_warning = (
                f"{lang_name} script OCR is unavailable locally without external Vision OCR consent. "
                f"Only {'/'.join(verified_langs) or 'available'} text was scanned."
            )
        elif vision_status == "unconfigured":
            ocr_warning = (
                f"{lang_name} OCR weights are not installed locally and Vision OCR fallback is unconfigured. "
                f"Only {'/'.join(verified_langs) or 'available'} text could be scanned."
            )
        else:
            ocr_warning = (
                f"{lang_name} OCR could not verify regional text in this screenshot. "
                f"Only {'/'.join(verified_langs) or 'available'} text was scanned."
            )
    elif still_incomplete_mixed and not (_has_target_script(extracted_text, "kn") or _has_target_script(extracted_text, "te")):
        if vision_status == "consent_required":
            ocr_warning = (
                "Some regions of this screenshot may contain unextracted regional text; enable Vision OCR consent for mixed-language analysis."
            )
        elif vision_status in ("failed", "empty"):
            ocr_warning = (
                "Some regions of this screenshot may contain unextracted text that could not be verified."
            )

    return {
        "extractedText": extracted_text,
        "ocrEngine": ocr_engine,
        "ocrLanguages": verified_langs,
        "ocrSucceeded": ocr_succeeded,
        "ocrWarning": ocr_warning,
        "qrPayloads": qr_payloads,
        "qrUrls": qr_urls,
        "preprocessingApplied": preprocessing_steps,
    }


def extract_text_from_image(file_bytes: bytes) -> Tuple[str, str, List[str]]:
    """Backwards-compatible tuple wrapper around extract_text_and_qr_from_image."""
    res = extract_text_and_qr_from_image(file_bytes)
    return res["extractedText"], res["ocrEngine"], res["ocrLanguages"]
