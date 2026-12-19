import io
import os
import wave
from typing import Optional, Tuple

import av
import numpy as np
from groq import AsyncGroq


SCAN_AUDIO_ALLOWED_EXTENSIONS = (".mp3", ".wav", ".m4a", ".ogg", ".webm")
SCAN_AUDIO_ALLOWED_MIME_TYPES = (
    "audio/mpeg",
    "audio/mp3",
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/ogg",
    "application/ogg",
    "audio/mp4",
    "audio/x-m4a",
    "audio/m4a",
    "audio/aac",
    "audio/webm",
    "video/webm",
    "application/octet-stream",
)
SCAN_AUDIO_MAX_BYTES = 15 * 1024 * 1024  # 15 MB (matches frontend UPLOAD_RULES)


def validate_scan_audio(
    filename: Optional[str],
    content_type: Optional[str],
    file_bytes: bytes,
) -> Optional[str]:
    """Validate uploaded audio format (.mp3, .wav, .m4a, .ogg, .webm) and size (max 15 MB)."""
    lower_name = (filename or "").lower()
    if not any(lower_name.endswith(ext) for ext in SCAN_AUDIO_ALLOWED_EXTENSIONS):
        return "Invalid audio type. Allowed formats: .mp3, .wav, .m4a, .ogg, .webm"

    if content_type:
        mime = content_type.split(";")[0].strip().lower()
        if mime and mime not in SCAN_AUDIO_ALLOWED_MIME_TYPES:
            return (
                f"Invalid audio MIME type '{mime}'. "
                "Allowed formats: .mp3, .wav, .m4a, .ogg, .webm"
            )

    if len(file_bytes) <= 0:
        return "The uploaded audio file appears to be empty."

    if len(file_bytes) > SCAN_AUDIO_MAX_BYTES:
        mb = len(file_bytes) / (1024 * 1024)
        return f"Audio file is too large ({mb:.2f} MB). Maximum allowed size is 15 MB."

    return None


def preprocess_audio_to_16khz_mono_wav(
    file_bytes: bytes,
    filename: str = "audio.mp3",
) -> Tuple[bytes, bool]:
    """
    Decode audio (.mp3, .wav, .m4a, .ogg, .webm) using PyAV, resample to 16kHz mono PCM,
    normalize audio volume levels without clipping, and encode as WAV bytes.
    Returns (wav_bytes, was_preprocessed).
    """
    try:
        container = av.open(io.BytesIO(file_bytes))
        resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
        pcm_chunks = []

        for frame in container.decode(audio=0):
            resampled_frames = resampler.resample(frame)
            if resampled_frames is None:
                continue
            if not isinstance(resampled_frames, list):
                resampled_frames = [resampled_frames]
            for rf in resampled_frames:
                arr = rf.to_ndarray()
                pcm_chunks.append(arr.reshape(-1))

        # Flush resampler tail
        flushed = resampler.resample(None)
        if flushed:
            if not isinstance(flushed, list):
                flushed = [flushed]
            for rf in flushed:
                pcm_chunks.append(rf.to_ndarray().reshape(-1))

        container.close()

        if not pcm_chunks:
            return file_bytes, False

        samples = np.concatenate(pcm_chunks).astype(np.float32)
        peak = float(np.max(np.abs(samples)))
        if peak > 1e-3:
            target_peak = 0.90 * 32767.0
            gain = min(50.0, target_peak / peak)
            samples = samples * gain

        pcm_int16 = np.clip(samples, -32768.0, 32767.0).astype(np.int16)

        out_buf = io.BytesIO()
        with wave.open(out_buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)
            wf.writeframes(pcm_int16.tobytes())

        return out_buf.getvalue(), True
    except Exception:
        return file_bytes, False


async def transcribe_audio_with_groq(
    file_bytes: bytes,
    filename: str,
) -> Tuple[str, Optional[str], str, bool]:
    """
    Normalize audio to 16kHz mono WAV and transcribe via Groq's hosted Whisper API
    (whisper-large-v3) without locking to a single language so code-switching
    (regional + English) transcribes accurately.
    """
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        raise RuntimeError(
            "GROQ_API_KEY is not configured in backend/.env for hosted Whisper transcription."
        )

    processed_bytes, was_preprocessed = preprocess_audio_to_16khz_mono_wav(
        file_bytes, filename
    )
    upload_name = "normalized_16k_mono.wav" if was_preprocessed else (filename or "audio.mp3")

    model_name = os.getenv("GROQ_WHISPER_MODEL", "whisper-large-v3").strip() or "whisper-large-v3"
    async with AsyncGroq(api_key=api_key, timeout=20.0) as client:
        # Intentionally omit `language` parameter to allow mixed-language code-switching
        transcription = await client.audio.transcriptions.create(
            file=(upload_name, processed_bytes),
            model=model_name,
            response_format="verbose_json",
            temperature=0.0,
        )

    if isinstance(transcription, str):
        return transcription.strip(), None, model_name, was_preprocessed

    if isinstance(transcription, dict):
        text = str(transcription.get("text") or "").strip()
        detected_lang = transcription.get("language")
        return text, str(detected_lang) if detected_lang else None, model_name, was_preprocessed

    text = str(getattr(transcription, "text", "") or "").strip()
    detected_lang = getattr(transcription, "language", None)
    return text, str(detected_lang) if detected_lang else None, model_name, was_preprocessed
