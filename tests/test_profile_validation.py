"""Comprehensive unit and Streamlit tests for Family Profile Validation Assistant."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from pydantic import ValidationError
from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from agents import ConsentRequiredError, suggest_profile_clarifications
from assessment import default_assessment_state
from llm import GeminiClient, LLMTimeoutError, LLMUnavailableError
from models import (
    AreaType,
    BispCategory,
    ClarificationSuggestionResponse,
    EducationLevel,
    EducationStatus,
    EligibilityRules,
    EmploymentStatus,
    FamilyMember,
    FamilyProfile,
    HousingStatus,
    IncomeSource,
    Province,
    Relationship,
    Scheme,
    SchemeCategory,
)
from validator import validate_family_profile, validate_raw_assessment_state


def _complete_profile() -> FamilyProfile:
    return FamilyProfile(
        province=Province.SINDH,
        district="Hyderabad",
        city="Hyderabad",
        area_type=AreaType.URBAN,
        household_size=4,
        earning_members=1,
        monthly_income_pkr=30000,
        income_source=IncomeSource.SALARIED,
        housing_status=HousingStatus.RENTED,
        employment_status=EmploymentStatus.EMPLOYED,
        receives_bisp_support=False,
        needs_educational_support=True,
        owns_agricultural_land=False,
        owns_residential_plot=False,
        has_widow=False,
        has_person_with_disability=False,
        has_student=True,
        highest_student_education=EducationLevel.UNDERGRADUATE,
        members=[
            FamilyMember(
                name="Head",
                age=44,
                relationship=Relationship.HEAD,
                education_status=EducationStatus.COMPLETED,
                education_level=EducationLevel.SECONDARY,
                employment_status=EmploymentStatus.EMPLOYED,
            ),
            FamilyMember(
                name="Student",
                age=19,
                relationship=Relationship.CHILD,
                education_status=EducationStatus.STUDYING,
                education_level=EducationLevel.UNDERGRADUATE,
                employment_status=EmploymentStatus.STUDENT,
            ),
        ],
    )


def _verified_scheme(scheme_id: str = "verified_test", **rule_overrides) -> Scheme:
    return Scheme(
        id=scheme_id,
        name_en=f"Verified Test Scheme ({scheme_id})",
        name_ur="تصدیق شدہ ٹیسٹ اسکیم",
        category=SchemeCategory.WELFARE,
        level="federal",
        verified=True,
        eligibility_rules=EligibilityRules(**rule_overrides),
    )


class TestProfileValidationRules(unittest.TestCase):
    def test_complete_profile_is_valid_and_complete(self) -> None:
        profile = _complete_profile()
        report = validate_family_profile(profile, schemes=[])
        self.assertTrue(report.is_valid)
        self.assertEqual(report.completeness_status, "complete")
        self.assertEqual(report.errors, [])
        self.assertEqual(report.missing_required, [])

    def test_missing_optional_fields_never_block(self) -> None:
        profile = FamilyProfile(
            province=Province.PUNJAB,
            district="Multan",
            city="Multan",
            area_type=AreaType.URBAN,
            household_size=3,
            monthly_income_pkr=25000,
        )
        report = validate_family_profile(profile, schemes=[])
        self.assertTrue(report.is_valid)
        self.assertTrue(report.missing_optional)
        self.assertEqual(report.errors, [])

    def test_missing_info_required_for_verified_scheme(self) -> None:
        scheme = _verified_scheme(
            "income_and_disability",
            max_monthly_income_pkr=40000,
            requires_disability_in_household=True,
        )
        profile = FamilyProfile(
            province=Province.KPK,
            district="Peshawar",
            city="Peshawar",
            area_type=AreaType.URBAN,
            household_size=4,
            # income & disability intentionally unknown
        )
        report = validate_family_profile(profile, schemes=[scheme])
        self.assertTrue(report.is_valid)
        self.assertEqual(report.completeness_status, "needs_clarification")
        self.assertIn("monthly_income_pkr", report.missing_scheme_specific)
        self.assertIn("has_person_with_disability", report.missing_scheme_specific)

    def test_negative_income_detected_in_raw_state(self) -> None:
        state = default_assessment_state()
        state.update(
            {
                "form_province": "sindh",
                "form_district": "Badin",
                "form_city": "Badin",
                "form_area_type": "rural",
                "form_household_size": 4,
                "form_monthly_income": -5000,
            }
        )
        report = validate_raw_assessment_state(state)
        self.assertFalse(report.is_valid)
        self.assertTrue(any(e.field == "monthly_income_pkr" for e in report.errors))

    def test_invalid_household_member_count_detected(self) -> None:
        state = default_assessment_state()
        state.update(
            {
                "form_province": "sindh",
                "form_district": "Badin",
                "form_city": "Badin",
                "form_area_type": "rural",
                "form_household_size": 2,
                "form_earning_members": 5,
            }
        )
        report = validate_raw_assessment_state(state)
        self.assertFalse(report.is_valid)
        self.assertTrue(any(e.field == "earning_members" for e in report.errors))

    def test_invalid_member_age_detected(self) -> None:
        state = default_assessment_state()
        state.update(
            {
                "form_province": "kpk",
                "form_district": "Swat",
                "form_city": "Mingora",
                "form_area_type": "rural",
                "form_household_size": 3,
                "assessment_members": [
                    {
                        "name": "Member",
                        "age": 150,
                        "education_status": "unknown",
                        "education_level": "unknown",
                    }
                ],
            }
        )
        report = validate_raw_assessment_state(state)
        self.assertFalse(report.is_valid)
        self.assertTrue(any(e.message_key == "val_member_age_invalid" for e in report.errors))

    def test_conflicting_household_information_blocked(self) -> None:
        profile = _complete_profile().model_copy(
            update={
                "has_person_with_disability": False,
                "has_student": False,
                "has_elderly_member": False,
                "members": [
                    FamilyMember(
                        name="Elder",
                        age=70,
                        is_disabled=True,
                        education_status=EducationStatus.STUDYING,
                        education_level=EducationLevel.SECONDARY,
                    )
                ],
            }
        )
        report = validate_family_profile(profile, schemes=[])
        self.assertFalse(report.is_valid)
        keys = {e.message_key for e in report.errors}
        self.assertIn("pval_conflict_disability_false", keys)
        self.assertIn("pval_conflict_student_false", keys)
        self.assertIn("pval_conflict_elderly_false", keys)

    def test_unknown_values_not_converted_to_zero_or_false(self) -> None:
        profile = FamilyProfile(
            province=Province.BALOCHISTAN,
            district="Quetta",
            city="Quetta",
            area_type=AreaType.URBAN,
            household_size=5,
            monthly_income_pkr=None,  # MUST remain unknown, NOT 0
        )
        report = validate_family_profile(profile, schemes=[])
        self.assertIsNone(profile.monthly_income_pkr)
        self.assertIn("monthly_income_pkr", report.ambiguous_fields)
        self.assertTrue(any(fq.field == "monthly_income_pkr" for fq in report.follow_up_questions))

    def test_conditional_follow_up_questions_only_when_relevant(self) -> None:
        # Without disability/plot/BISP/student issues -> no irrelevant follow-ups
        clean = _complete_profile()
        clean_report = validate_family_profile(clean, schemes=[])
        self.assertEqual(clean_report.follow_up_questions, [])

        # With disability + verified disability scheme + plot + verified housing scheme + BISP unknown cat
        disability_scheme = _verified_scheme("dis_s", requires_disability_in_household=True)
        housing_scheme = Scheme(
            id="housing_s",
            name_en="Verified Housing Test",
            name_ur="رہائشی ٹیسٹ",
            category=SchemeCategory.HOUSING,
            level="federal",
            verified=True,
            eligibility_rules=EligibilityRules(),
        )
        special = _complete_profile().model_copy(
            update={
                "has_person_with_disability": True,
                "receives_bisp_support": True,
                "bisp_category": BispCategory.UNKNOWN,
                "owns_residential_plot": True,
                "residential_plot_details": None,
                "highest_student_education": EducationLevel.UNKNOWN,
            }
        )
        spec_report = validate_family_profile(
            special, schemes=[disability_scheme, housing_scheme]
        )
        fq_keys = {fq.question_key for fq in spec_report.follow_up_questions}
        self.assertIn("pval_fq_disability_cert", fq_keys)
        self.assertIn("pval_fq_disability_which_member", fq_keys)
        self.assertIn("pval_fq_bisp_cat", fq_keys)
        self.assertIn("pval_fq_plot_details", fq_keys)
        self.assertIn("pval_fq_student_edu", fq_keys)

    def test_user_correction_followed_by_revalidation_succeeds(self) -> None:
        bad = _complete_profile().model_copy(
            update={
                "has_person_with_disability": False,
                "members": [FamilyMember(name="A", age=30, is_disabled=True)],
            }
        )
        bad_report = validate_family_profile(bad, schemes=[])
        self.assertFalse(bad_report.is_valid)

        fixed = bad.model_copy(update={"has_person_with_disability": True})
        fixed_report = validate_family_profile(fixed, schemes=[])
        self.assertTrue(fixed_report.is_valid)
        self.assertEqual(fixed_report.errors, [])


class TestClarificationAISafeguards(unittest.TestCase):
    def test_no_consent_blocks_ai_clarification(self) -> None:
        profile = _complete_profile()
        report = validate_family_profile(profile, schemes=[])
        fake_client = MagicMock(spec=GeminiClient)
        fake_client.is_available.return_value = True
        with self.assertRaises(ConsentRequiredError):
            suggest_profile_clarifications(
                profile, report, language="en", client=fake_client, consent_given=False
            )
        fake_client.generate_structured.assert_not_called()

    def test_gemini_unavailable_and_timeout_handled(self) -> None:
        profile = _complete_profile()
        report = validate_family_profile(profile, schemes=[])

        unavailable_client = GeminiClient(api_key="")
        with self.assertRaises(LLMUnavailableError):
            suggest_profile_clarifications(
                profile, report, language="en", client=unavailable_client, consent_given=True
            )

        timeout_client = MagicMock(spec=GeminiClient)
        timeout_client.is_available.return_value = True
        timeout_client.generate_structured.side_effect = LLMTimeoutError("timed out")
        with self.assertRaises(LLMTimeoutError):
            suggest_profile_clarifications(
                profile, report, language="ur", client=timeout_client, consent_given=True
            )

    def test_gemini_cannot_override_confirmed_profile_or_inject_eligibility(self) -> None:
        with self.assertRaises(ValidationError):
            ClarificationSuggestionResponse.model_validate(
                {
                    "unclear_notes": [],
                    "follow_up_questions_en": [],
                    "follow_up_questions_ur": [],
                    "explanations_en": [],
                    "explanations_ur": [],
                    "updated_profile": {"monthly_income_pkr": 0},  # Forbidden!
                }
            )

        profile = _complete_profile()
        original_income = profile.monthly_income_pkr
        report = validate_family_profile(profile, schemes=[])
        fake_client = MagicMock(spec=GeminiClient)
        fake_client.is_available.return_value = True
        fake_client.generate_structured.return_value = ClarificationSuggestionResponse(
            follow_up_questions_en=["Confirm your district if needed."],
            follow_up_questions_ur=["اگر ضرورت ہو تو اپنے ضلع کی تصدیق کریں۔"],
        )
        res = suggest_profile_clarifications(
            profile, report, language="en", client=fake_client, consent_given=True
        )
        self.assertEqual(profile.monthly_income_pkr, original_income)
        self.assertTrue(res.follow_up_questions_en)


class TestValidationStreamlitGate(unittest.TestCase):
    def test_invalid_profile_cannot_proceed_to_matching(self) -> None:
        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.button(key="nav_find").click().run()

        # Put a conflicting profile directly into Stage 2 to verify matching gate
        bad_profile = _complete_profile().model_copy(
            update={
                "has_person_with_disability": False,
                "members": [FamilyMember(name="Member", age=25, is_disabled=True)],
            }
        )
        at.session_state["confirmed_profile"] = bad_profile
        at.session_state["assessment_stage"] = "check_details"
        at.run()

        self.assertFalse(at.exception)
        # Confirm Details button must be disabled when validation fails
        confirm_btn = at.button(key="review_confirm_btn")
        self.assertTrue(confirm_btn.disabled)
        self.assertIsNone(at.session_state["last_results"])


if __name__ == "__main__":
    unittest.main()
