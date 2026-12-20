"""Automated unit and Streamlit flow tests for Haq Dost bilingual localization."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from agents import build_offline_explanation
from documents import generate_draft_pdf
from matcher import load_schemes, match_schemes
from models import ExplanationResponse, FamilyProfile, Language, Province
from texts import (
    TEXTS,
    get_direction,
    get_missing_keys,
    get_text,
    get_text_align,
    t,
)


def _fill_minimal_valid_stage1(at: AppTest, language: str = "en") -> None:
    """Fill required location and household fields in Stage 1."""
    v = int(at.session_state["widget_version"]) if "widget_version" in at.session_state else 0
    at.selectbox(key=f"form_province_widget_{language}_v{v}").set_value("sindh").run()
    at.text_input(key=f"w_form_district_v{v}").set_value("Multan").run()
    at.text_input(key=f"w_form_city_v{v}").set_value("Multan").run()
    at.selectbox(key=f"form_area_widget_{language}_v{v}").set_value("urban").run()
    at.number_input(key=f"w_form_household_size_v{v}").set_value(7).run()
    at.number_input(key=f"w_form_monthly_income_v{v}").set_value(32000).run()


class TestLocalizationKeys(unittest.TestCase):
    def test_all_keys_exist_in_both_languages_and_non_empty(self) -> None:
        missing = get_missing_keys()
        self.assertEqual(missing["missing_in_ur"], [], f"Missing in ur: {missing['missing_in_ur']}")
        self.assertEqual(missing["missing_in_en"], [], f"Missing in en: {missing['missing_in_en']}")

        for lang in ("en", "ur"):
            for key, value in TEXTS[lang].items():
                self.assertIsInstance(value, str, f"{lang}.{key} must be str")
                self.assertTrue(value.strip(), f"{lang}.{key} must not be blank")

    def test_missing_key_never_returns_raw_key(self) -> None:
        raw_key = "definitely_nonexistent_translation_key_xyz"
        self.assertEqual(t(raw_key, "en"), "")
        self.assertEqual(t(raw_key, "ur"), "")
        self.assertEqual(t(raw_key, "ur", fallback="Safe fallback"), "Safe fallback")
        self.assertEqual(get_text(raw_key, "en"), "")

    def test_english_ltr_and_urdu_rtl_helpers(self) -> None:
        self.assertEqual(get_direction("en"), "ltr")
        self.assertEqual(get_text_align("en"), "left")
        self.assertEqual(get_direction("ur"), "rtl")
        self.assertEqual(get_text_align("ur"), "right")
        self.assertEqual(get_direction("fr"), "ltr")

    def test_offline_explanation_uses_localized_copy(self) -> None:
        schemes = load_schemes()
        profile = FamilyProfile(province=Province.PUNJAB, household_size=4)
        results = match_schemes(profile, schemes)

        exp_en = build_offline_explanation(results, language="en")
        exp_ur = build_offline_explanation(results, language="ur")

        self.assertEqual(exp_en.language, Language.EN)
        self.assertEqual(exp_ur.language, Language.UR)
        self.assertIn("independent", exp_en.disclaimer.lower())
        self.assertIn("آزاد", exp_ur.disclaimer)

    def test_pdf_uses_centralized_texts_and_valid_bytes(self) -> None:
        profile = FamilyProfile(province=Province.PUNJAB, district="Lahore", household_size=5)
        schemes = load_schemes()
        results = match_schemes(profile, schemes)
        pdf_en = generate_draft_pdf(profile, results, language="en")
        pdf_ur = generate_draft_pdf(profile, results, language="ur")
        self.assertTrue(pdf_en.startswith(b"%PDF-"))
        self.assertTrue(pdf_ur.startswith(b"%PDF-"))


class TestLocalizationAppFlows(unittest.TestCase):
    def test_navigation_works_in_both_languages(self) -> None:
        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["language"], "en")

        for btn_key, expected_page in [
            ("nav_find", "find"),
            ("nav_how", "how"),
            ("nav_about", "about"),
            ("nav_home", "home"),
        ]:
            at.button(key=btn_key).click().run()
            self.assertFalse(at.exception)
            self.assertEqual(at.session_state["page"], expected_page)

        at.button(key="nav_lang_switch").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["language"], "ur")

        for btn_key, expected_page in [
            ("nav_find", "find"),
            ("nav_how", "how"),
            ("nav_about", "about"),
            ("nav_home", "home"),
        ]:
            at.button(key=btn_key).click().run()
            self.assertFalse(at.exception)
            self.assertEqual(at.session_state["page"], expected_page)
            self.assertEqual(at.session_state["language"], "ur")

    def test_language_switch_preserves_form_inputs_and_results(self) -> None:
        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.button(key="nav_find").click().run()
        self.assertFalse(at.exception)

        _fill_minimal_valid_stage1(at, "en")

        # Switch EN -> UR BEFORE advancing and confirm values survive
        at.button(key="nav_lang_switch").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["language"], "ur")
        self.assertEqual(at.session_state["form_province"], "sindh")
        self.assertEqual(at.session_state["form_district"], "Multan")
        self.assertEqual(at.session_state["form_city"], "Multan")
        self.assertEqual(at.session_state["form_household_size"], 7)

        # Advance to Check Details and Confirm Details in Urdu mode
        at.button(key="stage1_next_review_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["assessment_stage"], "check_details")
        at.button(key="review_confirm_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["assessment_stage"], "matches")
        results_ur = [
            (r.scheme.id, r.status.value) for r in at.session_state["last_results"]
        ]

        # Switch UR -> EN and confirm results + form values remain identical
        at.button(key="nav_lang_switch").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["language"], "en")
        self.assertEqual(at.session_state["form_district"], "Multan")
        self.assertEqual(at.session_state["form_household_size"], 7)
        results_en = [
            (r.scheme.id, r.status.value) for r in at.session_state["last_results"]
        ]
        self.assertEqual(results_ur, results_en)

    def test_language_switch_does_not_duplicate_ai_explanation_calls(self) -> None:
        fake_en = ExplanationResponse(
            language=Language.EN,
            summary="Cached EN explanation.",
            next_steps=[],
            disclaimer=t("exp_disclaimer", "en"),
        )
        fake_ur = ExplanationResponse(
            language=Language.UR,
            summary="Cached UR explanation.",
            next_steps=[],
            disclaimer=t("exp_disclaimer", "ur"),
        )

        with patch(
            "agents.explain_results",
            side_effect=lambda profile, results, language="en": fake_ur if language == "ur" else fake_en,
        ) as mock_explain:
            at = AppTest.from_file(str(APP_DIR / "app.py")).run()
            at.button(key="nav_find").click().run()
            _fill_minimal_valid_stage1(at, "en")
            at.button(key="stage1_next_review_btn").click().run()
            at.button(key="review_confirm_btn").click().run()
            self.assertEqual(mock_explain.call_count, 1)

            # Switch EN -> UR (1 new call for Urdu)
            at.button(key="nav_lang_switch").click().run()
            self.assertEqual(mock_explain.call_count, 2)

            # Switch UR -> EN again (must hit cache, NO duplicate call!)
            at.button(key="nav_lang_switch").click().run()
            self.assertEqual(mock_explain.call_count, 2)


if __name__ == "__main__":
    unittest.main()
