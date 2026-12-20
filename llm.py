"""Secure wrapper around the official Google Gemini SDK (`google-genai`).

This is the ONLY module in Haq Dost that communicates with Google Gemini.

Security & reliability rules:
- Never hardcode API keys.
- Load `GEMINI_API_KEY` (and optional `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS`)
  from environment / local `.env` via python-dotenv.
- Never log, print, or expose the API key in error messages.
- Never log raw household descriptions, raw audio bytes, or private transcripts.
- Set explicit request timeouts.
- Gracefully classify rate-limit, timeout, invalid JSON/schema, unsupported audio,
  and network errors.
- Always validate structured AI outputs into strict Pydantic models.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional, Type, TypeVar

from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")
load_dotenv()

T = TypeVar("T", bound=BaseModel)

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_TIMEOUT_SECONDS = 20.0

SUPPORTED_AUDIO_MIME_TYPES = frozenset(
    {
        "audio/wav",
        "audio/x-wav",
        "audio/wave",
        "audio/mp3",
        "audio/mpeg",
        "audio/webm",
        "audio/ogg",
        "audio/mp4",
        "audio/x-m4a",
        "audio/m4a",
        "audio/aac",
        "audio/flac",
    }
)


class LLMUnavailableError(RuntimeError):
    """Base error raised when Gemini cannot be used (missing key, SDK, or network)."""


class LLMRateLimitError(LLMUnavailableError):
    """Raised when Gemini returns a quota / rate-limit error (e.g. HTTP 429)."""


class LLMTimeoutError(LLMUnavailableError):
    """Raised when a Gemini request times out."""


class LLMInvalidResponseError(LLMUnavailableError):
    """Raised when Gemini returns empty text, invalid JSON, or invalid schema data."""


class UnsupportedAudioError(LLMInvalidResponseError):
    """Raised when audio bytes are empty or use an unsupported MIME type."""


def _parse_timeout(raw: Optional[str]) -> float:
    if not raw:
        return DEFAULT_TIMEOUT_SECONDS
    try:
        value = float(raw)
        return value if 1.0 <= value <= 120.0 else DEFAULT_TIMEOUT_SECONDS
    except ValueError:
        return DEFAULT_TIMEOUT_SECONDS


def _normalize_mime_type(mime_type: Optional[str]) -> str:
    """Strip parameters such as `; codecs=opus` and lowercase."""
    if not mime_type:
        return ""
    return mime_type.split(";", 1)[0].strip().lower()


def _build_transcription_instruction(language: str) -> str:
    lang = (language or "auto").strip().lower()
    if lang == "ur":
        lang_rule = (
            "The speaker is speaking Urdu. Transcribe faithfully in Urdu script. "
            "Do NOT translate Urdu speech into English."
        )
    elif lang == "en":
        lang_rule = (
            "The speaker is speaking English. Transcribe faithfully in plain English."
        )
    else:
        lang_rule = (
            "Automatically detect whether the speaker is using Urdu, English, or a natural mix. "
            "Preserve Urdu speech in Urdu script and English speech in English. "
            "Do NOT translate between languages."
        )
    return (
        "You are a faithful speech-to-text transcriber for Haq Dost.\n"
        f"{lang_rule}\n"
        "RULES:\n"
        "- Output ONLY the plain transcription text with no commentary, labels, or markdown.\n"
        "- Preserve the speaker's original meaning.\n"
        "- Do NOT extract eligibility details, summarize, or invent words.\n"
        "- If the audio is silent or unintelligible, return an empty string."
    )


class GeminiClient:
    """Thin client wrapper for structured Gemini calls and audio transcription."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
    ) -> None:
        self._api_key = (
            api_key if api_key is not None else os.getenv("GEMINI_API_KEY", "")
        ).strip()
        self.model_name = (
            model_name
            if model_name is not None
            else os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
        ).strip() or DEFAULT_GEMINI_MODEL
        self.timeout_seconds = (
            float(timeout_seconds)
            if timeout_seconds is not None
            else _parse_timeout(os.getenv("GEMINI_TIMEOUT_SECONDS"))
        )
        self._client = None

    def is_available(self) -> bool:
        """Return True if a non-empty API key is configured and SDK is importable."""
        if not self._api_key:
            return False
        try:
            import google.genai  # noqa: F401
        except ImportError:
            return False
        return True

    def _safe_error_text(self, exc: Exception) -> str:
        """Ensure the configured API key can never appear in exception messages."""
        msg = str(exc)
        if self._api_key and self._api_key in msg:
            msg = msg.replace(self._api_key, "[REDACTED-KEY]")
        return msg

    def _classify_api_error(self, exc: Exception) -> LLMUnavailableError:
        """Map SDK/network errors to safe typed exceptions without leaking keys."""
        err_lower = self._safe_error_text(exc).lower()
        err_type = type(exc).__name__
        if (
            "429" in err_lower
            or "rate limit" in err_lower
            or "quota" in err_lower
            or "resource_exhausted" in err_lower
        ):
            return LLMRateLimitError(
                "Gemini rate limit or quota reached. Please retry shortly or use the manual form."
            )
        if "timeout" in err_lower or "timed out" in err_lower or isinstance(exc, TimeoutError):
            return LLMTimeoutError(
                "Gemini request timed out. Please retry or use the manual form."
            )
        return LLMUnavailableError(
            f"Gemini request failed ({err_type}). Falling back to offline mode."
        )

    def _get_client(self):
        if not self.is_available():
            raise LLMUnavailableError(
                "Gemini API is not configured. Set GEMINI_API_KEY in .env or use manual/demo fallback."
            )
        if self._client is None:
            from google import genai
            from google.genai import types

            http_options = None
            try:
                http_options = types.HttpOptions(timeout=int(self.timeout_seconds * 1000))
            except Exception:
                http_options = None

            if http_options is not None:
                self._client = genai.Client(api_key=self._api_key, http_options=http_options)
            else:
                self._client = genai.Client(api_key=self._api_key)
        return self._client

    def generate_structured(
        self,
        prompt: str,
        system_instruction: str,
        response_model: Type[T],
    ) -> T:
        """Call Gemini requesting JSON matching `response_model` and validate via Pydantic."""
        client = self._get_client()
        try:
            from google.genai import types

            config = types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_json_schema=response_model.model_json_schema(),
                temperature=0.1,
            )
            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=config,
            )
        except LLMUnavailableError:
            raise
        except Exception as exc:
            raise self._classify_api_error(exc) from None

        raw_text = (getattr(response, "text", None) or "").strip()
        if not raw_text:
            raise LLMInvalidResponseError("Empty response received from Gemini.")

        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError:
            raise LLMInvalidResponseError("Gemini returned invalid JSON.") from None

        try:
            return response_model.model_validate(data)
        except ValidationError:
            raise LLMInvalidResponseError(
                "Gemini response did not match the required Haq Dost schema."
            ) from None

    def transcribe_audio(
        self,
        audio_bytes: bytes,
        mime_type: str = "audio/wav",
        language: str = "auto",
    ) -> str:
        """Transcribe browser-recorded audio to plain text via Gemini.

        Preserves Urdu script when Urdu is spoken and never translates or
        performs eligibility decisions.
        """
        if not audio_bytes or len(audio_bytes) == 0:
            raise UnsupportedAudioError("No audio data received. Please record again.")

        clean_mime = _normalize_mime_type(mime_type)
        if clean_mime not in SUPPORTED_AUDIO_MIME_TYPES:
            raise UnsupportedAudioError(
                f"Unsupported audio format ({clean_mime or 'unknown'})."
            )

        client = self._get_client()
        try:
            from google.genai import types

            audio_part = types.Part.from_bytes(data=audio_bytes, mime_type=clean_mime)
            config = types.GenerateContentConfig(
                system_instruction=_build_transcription_instruction(language),
                temperature=0.0,
            )
            response = client.models.generate_content(
                model=self.model_name,
                contents=[audio_part, "Transcribe this audio faithfully."],
                config=config,
            )
        except LLMUnavailableError:
            raise
        except Exception as exc:
            raise self._classify_api_error(exc) from None

        transcript = getattr(response, "text", None)
        if not isinstance(transcript, str):
            raise LLMInvalidResponseError("Invalid transcription response from Gemini.")

        cleaned = transcript.strip()
        if not cleaned:
            raise LLMInvalidResponseError("Empty transcription received from Gemini.")
        return cleaned
