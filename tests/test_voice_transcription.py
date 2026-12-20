"""Comprehensive mocked unit and Streamlit tests for voice recording & transcription."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from agents import ConsentRequiredError, transcribe_voice_description
from llm import (
    GeminiClient,
    LLMInvalidResponseError,
    LLMRateLimitError,
    LLMTimeoutError,
    LLMUnavailableError,
    UnsupportedAudioError,
)
from models import ExtractedProfileResponse, FamilyProfile, Province

SAMPLE_WAV = b"RIFF\x24\x00\x00\x00WAVEfmt "


class TestGeminiAudioTranscription(unittest.TestCase):
    def test_1_english_transcription(self) -> None:
        client = GeminiClient(api_key="test-key-123")
        fake_sdk = MagicMock()
        fake_sdk.models.generate_content.return_value = SimpleNamespace(
            text="  We are a family of five living in Lahore.  "
        )
        client._client = fake_sdk
        with patch.object(client, "is_available", return_value=True):
            result = client.transcribe_audio(SAMPLE_WAV, mime_type="audio/wav", language="en")
        self.assertEqual(result, "We are a family of five living in Lahore.")

    def test_2_urdu_transcription_preserves_script(self) -> None:
        urdu_text = "میں سندھ کے دیہی علاقے میں رہتی ہوں اور میرے چار بچے ہیں۔"
        client = GeminiClient(api_key="test-key-123")
        fake_sdk = MagicMock()
        fake_sdk.models.generate_content.return_value = SimpleNamespace(text=urdu_text)
        client._client = fake_sdk
        with patch.object(client, "is_available", return_value=True):
            result = client.transcribe_audio(
                SAMPLE_WAV, mime_type="audio/webm; codecs=opus", language="ur"
            )
        self.assertEqual(result, urdu_text)
        sys_inst = fake_sdk.models.generate_content.call_args.kwargs["config"].system_instruction
        self.assertIn("Urdu script", sys_inst)
        self.assertIn("Do NOT translate", sys_inst)

    def test_3_empty_audio_rejected(self) -> None:
        client = GeminiClient(api_key="test-key-123")
        with patch.object(client, "is_available", return_value=True):
            with self.assertRaises(UnsupportedAudioError):
                client.transcribe_audio(b"", mime_type="audio/wav", language="en")

    def test_4_unsupported_mime_type_rejected(self) -> None:
        client = GeminiClient(api_key="test-key-123")
        with patch.object(client, "is_available", return_value=True):
            with self.assertRaises(UnsupportedAudioError):
                client.transcribe_audio(SAMPLE_WAV, mime_type="application/pdf", language="en")

    def test_5_api_unavailable_without_key(self) -> None:
        client = GeminiClient(api_key="")
        with self.assertRaises(LLMUnavailableError):
            client.transcribe_audio(SAMPLE_WAV, mime_type="audio/wav", language="auto")

    def test_6_timeout_error_classified(self) -> None:
        client = GeminiClient(api_key="test-key-123")
        fake_sdk = MagicMock()
        fake_sdk.models.generate_content.side_effect = TimeoutError("timed out")
        client._client = fake_sdk
        with patch.object(client, "is_available", return_value=True):
            with self.assertRaises(LLMTimeoutError):
                client.transcribe_audio(SAMPLE_WAV, mime_type="audio/wav", language="en")

    def test_7_rate_limit_error_and_no_key_leak(self) -> None:
        secret = "SECRET-VOICE-KEY-987"
        client = GeminiClient(api_key=secret)
        fake_sdk = MagicMock()
        fake_sdk.models.generate_content.side_effect = RuntimeError(
            f"429 RESOURCE_EXHAUSTED key={secret}"
        )
        client._client = fake_sdk
        with patch.object(client, "is_available", return_value=True):
            with self.assertRaises(LLMRateLimitError) as ctx:
                client.transcribe_audio(SAMPLE_WAV, mime_type="audio/wav", language="ur")
        self.assertNotIn(secret, str(ctx.exception))

    def test_8_no_consent_blocks_audio_upload(self) -> None:
        fake_client = MagicMock(spec=GeminiClient)
        fake_client.is_available.return_value = True
        with self.assertRaises(ConsentRequiredError):
            transcribe_voice_description(
                SAMPLE_WAV, mime_type="audio/wav", language="en", client=fake_client, consent_given=False
            )
        fake_client.transcribe_audio.assert_not_called()

    def test_9_empty_transcription_rejected(self) -> None:
        client = GeminiClient(api_key="test-key-123")
        fake_sdk = MagicMock()
        fake_sdk.models.generate_content.return_value = SimpleNamespace(text="   ")
        client._client = fake_sdk
        with patch.object(client, "is_available", return_value=True):
            with self.assertRaises(LLMInvalidResponseError):
                client.transcribe_audio(SAMPLE_WAV, mime_type="audio/wav", language="auto")

    def test_cnic_redacted_in_returned_transcript(self) -> None:
        fake_client = MagicMock(spec=GeminiClient)
        fake_client.is_available.return_value = True
        fake_client.transcribe_audio.return_value = "My CNIC is 35202-1234567-1 and I live in Sindh."
        result = transcribe_voice_description(
            SAMPLE_WAV,
            mime_type="audio/wav",
            language="en",
            client=fake_client,
            consent_given=True,
        )
        self.assertNotIn("35202-1234567-1", result)
        self.assertIn("[REDACTED-CNIC]", result)


class TestVoiceStreamlitWorkflow(unittest.TestCase):
    def test_10_11_transcription_edit_and_confirmed_extraction(self) -> None:
        mock_extracted = ExtractedProfileResponse(
            profile=FamilyProfile(province=Province.SINDH, monthly_income_pkr=18000),
            missing_fields=["district", "city"],
            follow_up_questions_en=["Which district do you live in?"],
        )
        with (
            patch("assessment.is_ai_available", return_value=True),
            patch("agents.extract_family_profile", return_value=mock_extracted) as mock_extract,
        ):
            at = AppTest.from_file(str(APP_DIR / "app.py")).run()
            at.button(key="nav_find").click().run()
            at.button(key="describe_mode_voice_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(at.session_state["describe_input_mode"], "voice")

            # Simulate completed transcription waiting for review and user checking consent
            at.session_state["voice_transcript_text"] = "We live in Sindh, income 1800."
            at.checkbox(key="w_voice_consent_v0").set_value(True).run()

            # User edits transcription before confirming
            v = int(at.session_state["widget_version"]) if "widget_version" in at.session_state else 0
            at.text_area(key=f"w_voice_transcript_v{v}").set_value(
                "We live in rural Sindh, income 18000."
            ).run()
            self.assertEqual(
                at.session_state["voice_transcript_text"],
                "We live in rural Sindh, income 18000.",
            )

            # Confirm transcription passes EDITED text to extract_family_profile()
            at.button(key="voice_confirm_extract_btn").click().run()
            self.assertFalse(at.exception)
            mock_extract.assert_called_once()
            self.assertEqual(
                mock_extract.call_args.args[0],
                "We live in rural Sindh, income 18000.",
            )
            self.assertIsNotNone(at.session_state["pending_extraction"])
            self.assertIsNone(at.session_state["last_results"])

    def test_12_existing_profile_preserved_on_voice_clear_and_failure(self) -> None:
        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.button(key="nav_find").click().run()
        at.text_input(key="w_form_district_v0").set_value("Hyderabad").run()
        at.button(key="describe_mode_voice_btn").click().run()
        at.session_state["voice_transcript_text"] = "Temporary voice note"
        at.run()

        # 13. Clear Recording discards audio/transcript without touching existing profile!
        at.button(key="voice_clear_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["voice_transcript_text"], "")
        self.assertEqual(at.session_state["form_district"], "Hyderabad")
        self.assertGreaterEqual(at.session_state["voice_recorder_ver"], 1)

    def test_14_manual_fallback_available_when_voice_offline(self) -> None:
        with patch("assessment.is_ai_available", return_value=False):
            at = AppTest.from_file(str(APP_DIR / "app.py")).run()
            at.button(key="nav_find").click().run()
            at.button(key="describe_mode_voice_btn").click().run()
            self.assertFalse(at.exception)
            # Manual form fields remain directly usable
            v = int(at.session_state["widget_version"]) if "widget_version" in at.session_state else 0
            at.text_input(key=f"w_form_city_v{v}").set_value("Multan").run()
            self.assertEqual(at.session_state["form_city"], "Multan")


if __name__ == "__main__":
    unittest.main()
