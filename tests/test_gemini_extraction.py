"""Comprehensive unit and Streamlit tests for mocked Gemini AI extraction."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from pydantic import ValidationError
from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from agents import ConsentRequiredError, extract_family_profile
from assessment import default_assessment_state, merge_profile_into_state
from llm import (
    GeminiClient,
    LLMInvalidResponseError,
    LLMRateLimitError,
    LLMTimeoutError,
    LLMUnavailableError,
)
from models import (
    AreaType,
    EducationLevel,
    EducationStatus,
    ExtractedProfileResponse,
    FamilyMember,
    FamilyProfile,
    Province,
    Relationship,
)


def _mock_sdk_response(text: str) -> SimpleNamespace:
    return SimpleNamespace(text=text)


def _sample_english_payload() -> dict:
    return {
        "profile": {
            "preferred_language": "en",
            "province": "sindh",
            "district": None,
            "city": None,
            "area_type": "rural",
            "household_size": 5,
            "earning_members": None,
            "monthly_income_pkr": 18000,
            "income_source": "unknown",
            "housing_status": "unknown",
            "employment_status": "unknown",
            "members": [
                {
                    "name": "Son (University)",
                    "age": 20,
                    "gender": "male",
                    "relationship": "child",
                    "education_level": "undergraduate",
                    "education_status": "studying",
                    "employment_status": "student",
                    "is_disabled": False,
                },
                {
                    "name": "Daughter (College)",
                    "age": 17,
                    "gender": "female",
                    "relationship": "child",
                    "education_level": "higher_secondary",
                    "education_status": "studying",
                    "employment_status": "student",
                    "is_disabled": False,
                },
            ],
            "has_widow": True,
            "receives_bisp_support": True,
            "bisp_category": "unknown",
            "has_student": True,
            "highest_student_education": "undergraduate",
        },
        "missing_fields": ["district", "city", "bisp_category"],
        "uncertain_fields": ["earning_members"],
        "follow_up_questions_en": ["Which district do you live in?"],
        "follow_up_questions_ur": ["آپ کس ضلع میں رہتے ہیں؟"],
        "extraction_warnings": [],
        "detected_sensitive_info": False,
    }


def _sample_urdu_payload() -> dict:
    payload = _sample_english_payload()
    payload["profile"]["preferred_language"] = "ur"
    return payload


class TestGeminiClientSecurityAndErrors(unittest.TestCase):
    def test_api_unavailable_without_key(self) -> None:
        client = GeminiClient(api_key="")
        self.assertFalse(client.is_available())
        with self.assertRaises(LLMUnavailableError):
            client.generate_structured("hi", "sys", ExtractedProfileResponse)

    def test_invalid_gemini_json_raises_typed_error(self) -> None:
        client = GeminiClient(api_key="test-secret-key-123")
        fake_sdk = MagicMock()
        fake_sdk.models.generate_content.return_value = _mock_sdk_response("{not valid json")
        client._client = fake_sdk
        with patch.object(client, "is_available", return_value=True):
            with self.assertRaises(LLMInvalidResponseError):
                client.generate_structured("desc", "sys", ExtractedProfileResponse)

    def test_invalid_pydantic_schema_and_unexpected_eligible_field_rejected(self) -> None:
        bad_payload = _sample_english_payload()
        bad_payload["eligible"] = True  # Forbidden: Gemini must never decide eligibility!
        client = GeminiClient(api_key="test-secret-key-123")
        fake_sdk = MagicMock()
        fake_sdk.models.generate_content.return_value = _mock_sdk_response(json.dumps(bad_payload))
        client._client = fake_sdk
        with patch.object(client, "is_available", return_value=True):
            with self.assertRaises(LLMInvalidResponseError):
                client.generate_structured("desc", "sys", ExtractedProfileResponse)

        with self.assertRaises(ValidationError):
            ExtractedProfileResponse.model_validate(bad_payload)

    def test_rate_limit_error_and_api_key_not_leaked(self) -> None:
        secret = "SUPER-SECRET-TEST-KEY-999"
        client = GeminiClient(api_key=secret)
        fake_sdk = MagicMock()
        fake_sdk.models.generate_content.side_effect = RuntimeError(
            f"429 RESOURCE_EXHAUSTED for key {secret}"
        )
        client._client = fake_sdk
        with patch.object(client, "is_available", return_value=True):
            with self.assertRaises(LLMRateLimitError) as ctx:
                client.generate_structured("desc", "sys", ExtractedProfileResponse)
        self.assertNotIn(secret, str(ctx.exception))

    def test_timeout_error_classified(self) -> None:
        client = GeminiClient(api_key="test-secret-key-123")
        fake_sdk = MagicMock()
        fake_sdk.models.generate_content.side_effect = TimeoutError("request timed out")
        client._client = fake_sdk
        with patch.object(client, "is_available", return_value=True):
            with self.assertRaises(LLMTimeoutError):
                client.generate_structured("desc", "sys", ExtractedProfileResponse)


class TestExtractionOrchestration(unittest.TestCase):
    def test_valid_english_extraction(self) -> None:
        fake_client = MagicMock(spec=GeminiClient)
        fake_client.is_available.return_value = True
        fake_client.generate_structured.return_value = ExtractedProfileResponse.model_validate(
            _sample_english_payload()
        )
        msg = (
            "I am a widow living in rural Sindh. My monthly household income is 18000 rupees. "
            "I have four children. One son studies at university, one daughter is in college, "
            "and two children attend primary school. I receive BISP support."
        )
        result = extract_family_profile(msg, language="en", client=fake_client, consent_given=True)
        self.assertEqual(result.profile.province, Province.SINDH)
        self.assertEqual(result.profile.area_type, AreaType.RURAL)
        self.assertEqual(result.profile.monthly_income_pkr, 18000)
        self.assertTrue(result.profile.has_widow)
        self.assertTrue(result.profile.receives_bisp_support)
        self.assertEqual(result.profile.members[0].education_level, EducationLevel.UNDERGRADUATE)
        self.assertEqual(result.profile.members[1].education_level, EducationLevel.HIGHER_SECONDARY)
        self.assertIn("district", result.missing_fields)
        self.assertIn("earning_members", result.uncertain_fields)

    def test_valid_urdu_extraction(self) -> None:
        fake_client = MagicMock(spec=GeminiClient)
        fake_client.is_available.return_value = True
        fake_client.generate_structured.return_value = ExtractedProfileResponse.model_validate(
            _sample_urdu_payload()
        )
        msg = (
            "میں سندھ کے ایک دیہی علاقے میں رہتی ہوں۔ میں بیوہ ہوں اور میرے چار بچے ہیں۔ "
            "میری ماہانہ آمدنی 18000 روپے ہے۔"
        )
        result = extract_family_profile(msg, language="ur", client=fake_client, consent_given=True)
        self.assertEqual(result.profile.province, Province.SINDH)
        self.assertEqual(result.profile.preferred_language.value, "ur")
        self.assertTrue(result.follow_up_questions_ur)

    def test_missing_and_ambiguous_information_preserved(self) -> None:
        payload = {
            "profile": {"preferred_language": "en"},
            "missing_fields": [],
            "uncertain_fields": ["monthly_income_pkr"],
            "follow_up_questions_en": ["Which province and district do you live in?"],
            "follow_up_questions_ur": ["آپ کس صوبے اور ضلع میں رہتے ہیں؟"],
            "extraction_warnings": [],
            "detected_sensitive_info": False,
        }
        fake_client = MagicMock(spec=GeminiClient)
        fake_client.is_available.return_value = True
        fake_client.generate_structured.return_value = ExtractedProfileResponse.model_validate(payload)
        result = extract_family_profile(
            "I am a mother with three children.",
            language="en",
            client=fake_client,
            consent_given=True,
        )
        # Missing core fields enriched deterministically without inventing values
        self.assertEqual(result.profile.province, Province.UNKNOWN)
        self.assertIsNone(result.profile.monthly_income_pkr)
        self.assertIn("province", result.missing_fields)
        self.assertIn("monthly_income_pkr", result.missing_fields)
        self.assertIn("monthly_income_pkr", result.uncertain_fields)

    def test_cnic_redacted_before_sending_to_gemini(self) -> None:
        fake_client = MagicMock(spec=GeminiClient)
        fake_client.is_available.return_value = True
        fake_client.generate_structured.return_value = ExtractedProfileResponse.model_validate(
            _sample_english_payload()
        )
        raw_msg = "Family in Sindh, CNIC 35202-1234567-1 and 4210176543219 income 18000"
        result = extract_family_profile(raw_msg, language="en", client=fake_client, consent_given=True)
        sent_prompt = fake_client.generate_structured.call_args.kwargs["prompt"]
        self.assertNotIn("35202-1234567-1", sent_prompt)
        self.assertNotIn("4210176543219", sent_prompt)
        self.assertIn("[REDACTED-CNIC]", sent_prompt)
        self.assertTrue(result.detected_sensitive_info)
        self.assertTrue(result.extraction_warnings)

    def test_no_consent_blocks_external_call(self) -> None:
        fake_client = MagicMock(spec=GeminiClient)
        fake_client.is_available.return_value = True
        with self.assertRaises(ConsentRequiredError):
            extract_family_profile("Family in Sindh", language="en", client=fake_client, consent_given=False)
        fake_client.generate_structured.assert_not_called()

    def test_merge_preserves_existing_valid_profile_values(self) -> None:
        state = default_assessment_state()
        state["form_province"] = Province.BALOCHISTAN.value
        state["form_district"] = "Quetta"
        state["form_monthly_income"] = 22000

        extracted = FamilyProfile(
            province=Province.SINDH,  # Must NOT overwrite existing Balochistan
            district=None,            # Must NOT clear existing Quetta
            city="Gwadar",            # Empty -> SHOULD fill
            area_type=AreaType.RURAL, # Unknown -> SHOULD fill
            monthly_income_pkr=18000, # Existing non-zero -> preserve
            has_widow=True,           # Unknown -> SHOULD fill
            members=[
                FamilyMember(
                    name="Child",
                    age=14,
                    relationship=Relationship.CHILD,
                    education_status=EducationStatus.STUDYING,
                    education_level=EducationLevel.SECONDARY,
                )
            ],
        )
        merge_profile_into_state(state, extracted)
        self.assertEqual(state["form_province"], Province.BALOCHISTAN.value)
        self.assertEqual(state["form_district"], "Quetta")
        self.assertEqual(state["form_monthly_income"], 22000)
        self.assertEqual(state["form_city"], "Gwadar")
        self.assertEqual(state["form_area_type"], AreaType.RURAL.value)
        self.assertEqual(state["form_widow_tri"], "yes")
        self.assertEqual(len(state["assessment_members"]), 1)
        # Never auto-confirms or runs eligibility matching!
        self.assertIsNone(state["confirmed_profile"])
        self.assertIsNone(state["last_results"])


class TestGeminiStreamlitWorkflow(unittest.TestCase):
    def test_preview_accept_no_auto_match_and_manual_fallback(self) -> None:
        mock_extracted = ExtractedProfileResponse.model_validate(_sample_english_payload())
        with (
            patch("assessment.is_ai_available", return_value=True),
            patch("agents.extract_family_profile", return_value=mock_extracted) as mock_extract,
        ):
            at = AppTest.from_file(str(APP_DIR / "app.py")).run()
            at.button(key="nav_find").click().run()
            at.text_area(key="w_ai_description_v0").set_value(
                "I am a widow in rural Sindh with income 18000."
            ).run()

            # Without consent, Gemini must NOT be called
            at.button(key="ai_extract_btn").click().run()
            mock_extract.assert_not_called()

            # With consent, Gemini is called and preview appears
            at.checkbox(key="w_ai_consent_v0").set_value(True).run()
            at.button(key="ai_extract_btn").click().run()
            self.assertFalse(at.exception)
            mock_extract.assert_called_once()
            self.assertIsNotNone(at.session_state["pending_extraction"])
            # Matching must NOT run!
            self.assertIsNone(at.session_state["last_results"])

            # Accept and Fill Form -> merges fields, clears preview, STILL no matching
            at.button(key="ai_accept_fill_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(at.session_state["form_province"], "sindh")
            self.assertEqual(at.session_state["form_monthly_income"], 18000)
            self.assertIsNone(at.session_state["pending_extraction"])
            self.assertIsNone(at.session_state["last_results"])

    def test_rate_limit_error_preserves_message_and_allows_manual_fallback(self) -> None:
        typed = "My family lives in rural Sindh earning 18000 PKR."
        with (
            patch("assessment.is_ai_available", return_value=True),
            patch("agents.extract_family_profile", side_effect=LLMRateLimitError("429")),
        ):
            at = AppTest.from_file(str(APP_DIR / "app.py")).run()
            at.button(key="nav_find").click().run()
            at.text_area(key="w_ai_description_v0").set_value(typed).run()
            at.checkbox(key="w_ai_consent_v0").set_value(True).run()
            at.button(key="ai_extract_btn").click().run()
            self.assertFalse(at.exception)
            self.assertTrue(at.session_state["ai_last_error"])
            self.assertEqual(at.session_state["ai_error_key"], "describe_rate_limit_error")
            self.assertEqual(at.session_state["ai_description_text"], typed)
            # Manual form remains fully usable
            at.text_input(key="w_form_district_v0").set_value("Badin").run()
            self.assertEqual(at.session_state["form_district"], "Badin")


if __name__ == "__main__":
    unittest.main()
