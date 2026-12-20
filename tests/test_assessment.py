"""Comprehensive unit and Streamlit flow tests for the 4-stage Family Assessment."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

from pydantic import ValidationError
from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from assessment import (
    clear_assessment_state,
    default_assessment_state,
    should_show_bisp_category,
    should_show_disability_members,
    should_show_member_education_level,
    should_show_plot_details,
    validate_and_build_profile,
)
from models import (
    AreaType,
    BispCategory,
    EducationLevel,
    EducationStatus,
    EmploymentStatus,
    FamilyMember,
    FamilyProfile,
    Gender,
    HousingStatus,
    IncomeSource,
    Province,
    Relationship,
)


def _valid_state() -> dict:
    state = default_assessment_state()
    state.update(
        {
            "form_province": Province.BALOCHISTAN.value,
            "form_district": "Quetta",
            "form_city": "Quetta",
            "form_area_type": AreaType.URBAN.value,
            "form_household_size": 4,
            "form_earning_members": 1,
            "form_monthly_income": 30000,
            "form_income_source": IncomeSource.DAILY_WAGE.value,
            "form_housing_status": HousingStatus.RENTED.value,
            "form_widow_tri": "no",
            "form_bisp_tri": "yes",
            "form_bisp_category": BispCategory.KAFAALAT.value,
            "form_disability_tri": "yes",
            "form_edu_support_tri": "yes",
            "form_plot_tri": "yes",
            "form_plot_details": "3-marla plot",
            "assessment_members": [
                {
                    "uid": 1,
                    "name": "Head",
                    "age": 42,
                    "gender": Gender.MALE.value,
                    "relationship": Relationship.HEAD.value,
                    "education_status": EducationStatus.COMPLETED.value,
                    "education_level": EducationLevel.SECONDARY.value,
                    "employment_status": EmploymentStatus.DAILY_WAGE.value,
                    "is_disabled": False,
                },
                {
                    "uid": 2,
                    "name": "Daughter",
                    "age": 18,
                    "gender": Gender.FEMALE.value,
                    "relationship": Relationship.CHILD.value,
                    "education_status": EducationStatus.STUDYING.value,
                    "education_level": EducationLevel.UNDERGRADUATE.value,
                    "employment_status": EmploymentStatus.STUDENT.value,
                    "is_disabled": True,
                },
            ],
        }
    )
    return state


class TestAssessmentModelsAndValidation(unittest.TestCase):
    def test_valid_family_profile_with_multiple_members(self) -> None:
        state = _valid_state()
        profile, errors = validate_and_build_profile(state, language="en")
        self.assertEqual(errors, [])
        self.assertIsNotNone(profile)
        assert profile is not None
        self.assertEqual(profile.province, Province.BALOCHISTAN)
        self.assertEqual(profile.city, "Quetta")
        self.assertEqual(profile.area_type, AreaType.URBAN)
        self.assertEqual(len(profile.members), 2)
        self.assertEqual(profile.bisp_category, BispCategory.KAFAALAT)
        self.assertEqual(profile.disability_member_indices, [1])
        self.assertEqual(profile.residential_plot_details, "3-marla plot")
        self.assertTrue(profile.has_student)
        self.assertEqual(profile.highest_student_education, EducationLevel.UNDERGRADUATE)

    def test_no_arbitrary_maximum_family_size(self) -> None:
        profile = FamilyProfile(province=Province.SINDH, household_size=65)
        self.assertEqual(profile.household_size, 65)

    def test_invalid_age_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            FamilyMember(age=-1)
        with self.assertRaises(ValidationError):
            FamilyMember(age=121)

        state = _valid_state()
        state["assessment_members"][0]["age"] = 145
        profile, errors = validate_and_build_profile(state, language="en")
        self.assertIsNone(profile)
        self.assertTrue(any("0 and 120" in e for e in errors))

    def test_negative_income_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            FamilyProfile(monthly_income_pkr=-100)

        state = _valid_state()
        state["form_monthly_income"] = -5000
        profile, errors = validate_and_build_profile(state, language="en")
        self.assertIsNone(profile)
        self.assertTrue(any("negative" in e.lower() for e in errors))

    def test_missing_required_location_information(self) -> None:
        state = default_assessment_state()
        # Verify default province does NOT assume Punjab
        self.assertEqual(state["form_province"], Province.UNKNOWN.value)
        profile, errors = validate_and_build_profile(state, language="en")
        self.assertIsNone(profile)
        self.assertGreaterEqual(len(errors), 4)

        # Also verify localized Urdu error messages
        profile_ur, errors_ur = validate_and_build_profile(state, language="ur")
        self.assertIsNone(profile_ur)
        self.assertGreaterEqual(len(errors_ur), 4)

    def test_conditional_question_logic(self) -> None:
        self.assertTrue(should_show_bisp_category(True))
        self.assertFalse(should_show_bisp_category(False))
        self.assertFalse(should_show_bisp_category(None))

        self.assertTrue(should_show_member_education_level(EducationStatus.STUDYING.value))
        self.assertTrue(should_show_member_education_level(EducationStatus.COMPLETED.value))
        self.assertFalse(should_show_member_education_level(EducationStatus.NOT_ENROLLED.value))
        self.assertFalse(should_show_member_education_level(EducationStatus.UNKNOWN.value))

        self.assertTrue(should_show_disability_members(True))
        self.assertFalse(should_show_disability_members(False))

        self.assertTrue(should_show_plot_details(True))
        self.assertFalse(should_show_plot_details(False))

    def test_student_education_consistency_validation(self) -> None:
        with self.assertRaises(ValidationError):
            FamilyMember(
                age=15,
                education_status=EducationStatus.STUDYING,
                education_level=EducationLevel.NONE,
            )

        state = _valid_state()
        state["assessment_members"][1]["education_level"] = EducationLevel.UNKNOWN.value
        profile, errors = validate_and_build_profile(state, language="en")
        self.assertIsNone(profile)
        self.assertTrue(errors)

    def test_household_member_count_and_earning_consistency(self) -> None:
        state = _valid_state()
        state["form_household_size"] = 1
        profile, errors = validate_and_build_profile(state, language="en")
        self.assertIsNone(profile)
        self.assertTrue(any("exceed" in e.lower() for e in errors))

        state2 = _valid_state()
        state2["form_earning_members"] = 10
        profile2, errors2 = validate_and_build_profile(state2, language="en")
        self.assertIsNone(profile2)
        self.assertTrue(any("earning" in e.lower() for e in errors2))


class TestAssessmentAppFlows(unittest.TestCase):
    def test_dynamic_add_remove_member_and_language_switch_preservation(self) -> None:
        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.button(key="nav_find").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["assessment_stage"], "tell_us")
        # Default province must never assume Punjab
        self.assertEqual(at.session_state["form_province"], Province.UNKNOWN.value)

        # Add 2 dynamic members
        at.button(key="add_member_btn").click().run()
        at.button(key="add_member_btn").click().run()
        self.assertEqual(len(at.session_state["assessment_members"]), 2)

        # Fill first member name & age using current widget version
        v = int(at.session_state["widget_version"]) if "widget_version" in at.session_state else 0
        at.text_input(key=f"mem_1_name_en_v{v}").set_value("Elder Brother").run()
        at.number_input(key=f"mem_1_age_en_v{v}").set_value(24).run()

        # Switch to Urdu and verify dynamic members + data remain preserved
        at.button(key="nav_lang_switch").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["language"], "ur")
        self.assertEqual(len(at.session_state["assessment_members"]), 2)
        self.assertEqual(at.session_state["assessment_members"][0]["name"], "Elder Brother")
        self.assertEqual(at.session_state["assessment_members"][0]["age"], 24)

        # Remove second member
        at.button(key="mem_remove_2").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["assessment_members"]), 1)

    def test_review_screen_waits_for_explicit_confirmation(self) -> None:
        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.button(key="nav_find").click().run()

        # Load fictional Demo Family 2 (Sindh widow-headed household) via Demo Mode UI
        at.button(key="enter_demo_mode_btn").click().run()
        at.button(key="select_demo_demo_family_sindh_widow_en").click().run()
        at.button(key="load_demo_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["form_province"], "sindh")
        self.assertEqual(len(at.session_state["assessment_members"]), 4)

        # Proceed to Check Details (Stage 2)
        at.button(key="stage1_next_review_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["assessment_stage"], "check_details")
        # Crucial rule: matching must NOT have run yet!
        self.assertIsNone(at.session_state["last_results"])

        # Edit Information sends user back without losing data
        at.button(key="review_edit_btn").click().run()
        self.assertEqual(at.session_state["assessment_stage"], "tell_us")
        self.assertEqual(at.session_state["form_city"], "Mithi")

        # Return to Check Details and Confirm Details -> NOW matching runs
        at.button(key="stage1_next_review_btn").click().run()
        at.button(key="review_confirm_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["assessment_stage"], "matches")
        self.assertIsNotNone(at.session_state["last_results"])

    def test_clear_all_requires_confirmation(self) -> None:
        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.button(key="nav_find").click().run()
        at.text_input(key="w_form_city_v0").set_value("Sukkur").run()
        at.button(key="add_member_btn").click().run()

        # Click Clear All -> enters pending confirmation; data still intact!
        at.button(key="stage1_clear_all_btn").click().run()
        self.assertTrue(at.session_state["confirm_clear_pending"])
        self.assertEqual(at.session_state["form_city"], "Sukkur")
        self.assertEqual(len(at.session_state["assessment_members"]), 1)

        # Cancel keeps everything intact
        at.button(key="stage1_clear_confirm_cancel").click().run()
        self.assertFalse(at.session_state["confirm_clear_pending"])
        self.assertEqual(at.session_state["form_city"], "Sukkur")

        # Confirm wipes everything cleanly
        at.button(key="stage1_clear_all_btn").click().run()
        at.button(key="stage1_clear_confirm_yes").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["form_city"], "")
        self.assertEqual(at.session_state["form_province"], Province.UNKNOWN.value)
        self.assertEqual(len(at.session_state["assessment_members"]), 0)
        self.assertIsNone(at.session_state["last_results"])

    def test_clear_state_helper_resets_everything(self) -> None:
        state = _valid_state()
        state["last_results"] = ["dummy"]
        clear_assessment_state(state)
        self.assertEqual(state["form_province"], Province.UNKNOWN.value)
        self.assertEqual(state["assessment_members"], [])
        self.assertIsNone(state["last_results"])
        self.assertEqual(state["assessment_stage"], "tell_us")


if __name__ == "__main__":
    unittest.main()
