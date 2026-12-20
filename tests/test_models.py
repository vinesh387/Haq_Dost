"""Unit tests for Pydantic models and CNIC privacy guardrails."""

from __future__ import annotations

import unittest

from pydantic import ValidationError

from models import (
    EducationLevel,
    EmploymentStatus,
    ExplanationResponse,
    ExtractedProfileResponse,
    FamilyProfile,
    Language,
    Province,
    contains_cnic,
    redact_cnic,
)


class TestModels(unittest.TestCase):
    def test_valid_family_profile(self) -> None:
        profile = FamilyProfile(
            preferred_language=Language.UR,
            province=Province.PUNJAB,
            district="Lahore",
            household_size=5,
            monthly_income_pkr=30000,
            employment_status=EmploymentStatus.DAILY_WAGE,
            has_student=True,
            highest_student_education=EducationLevel.UNDERGRADUATE,
        )
        self.assertEqual(profile.province, Province.PUNJAB)
        self.assertEqual(profile.household_size, 5)

    def test_extra_cnic_field_forbidden(self) -> None:
        with self.assertRaises(ValidationError):
            FamilyProfile(cnic="12345-1234567-1")  # type: ignore[call-arg]

    def test_cnic_in_notes_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            FamilyProfile(additional_notes="My CNIC is 35202-1234567-1 please check")

    def test_cnic_without_dashes_in_district_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            FamilyProfile(district="3520212345671")

    def test_contains_and_redact_cnic(self) -> None:
        sample = "Contact ID 42101-7654321-9 and backup 4210176543219"
        self.assertTrue(contains_cnic(sample))
        redacted = redact_cnic(sample)
        self.assertFalse(contains_cnic(redacted))
        self.assertEqual(redacted.count("[REDACTED-CNIC]"), 2)

    def test_negative_income_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            FamilyProfile(monthly_income_pkr=-500)

    def test_ai_response_models_validate(self) -> None:
        extracted = ExtractedProfileResponse(
            profile=FamilyProfile(province=Province.SINDH, household_size=4),
            follow_up_questions_en=["What is your estimated monthly income?"],
            follow_up_questions_ur=["آپ کی اندازاً ماہانہ آمدنی کیا ہے؟"],
        )
        self.assertEqual(extracted.profile.province, Province.SINDH)

        explanation = ExplanationResponse(
            language=Language.EN,
            summary="You may qualify for matching verified schemes.",
            next_steps=["Verify details on the official portal."],
        )
        self.assertIn("may qualify", explanation.summary.lower())


if __name__ == "__main__":
    unittest.main()
