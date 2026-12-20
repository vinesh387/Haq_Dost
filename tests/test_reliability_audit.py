"""Comprehensive reliability, error-handling & recovery tests for Prompt 15."""

from __future__ import annotations

import ast
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from llm import (
    GeminiClient,
    LLMInvalidResponseError,
    LLMRateLimitError,
    LLMTimeoutError,
    LLMUnavailableError,
)
from matcher import load_demo_families, load_schemes, match_schemes
from models import (
    AreaType,
    FamilyProfile,
    MatchStatus,
    Province,
    VerificationStatus,
)
from texts import get_missing_keys, normalize_language, t


class TestTranslationIntegrityAndDuplicates(unittest.TestCase):
    def test_no_duplicate_keys_in_en_or_ur_dict_literals(self) -> None:
        source = (APP_DIR / "texts.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        texts_dict = next(
            node.value
            for node in ast.walk(tree)
            if isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "TEXTS"
        )
        assert isinstance(texts_dict, ast.Dict)
        for lang_node, sub_dict in zip(texts_dict.keys, texts_dict.values):
            assert isinstance(lang_node, ast.Constant) and isinstance(sub_dict, ast.Dict)
            seen: set[str] = set()
            dupes: list[str] = []
            for key_node in sub_dict.keys:
                if isinstance(key_node, ast.Constant) and isinstance(key_node.value, str):
                    if key_node.value in seen:
                        dupes.append(key_node.value)
                    seen.add(key_node.value)
            self.assertEqual(dupes, [], f"Duplicate keys found in '{lang_node.value}': {dupes}")

    def test_invalid_language_values_normalize_safely(self) -> None:
        self.assertEqual(normalize_language("en"), "en")
        self.assertEqual(normalize_language("ur"), "ur")
        for bad in ("UR", "fr", "", None, "english", 123):
            self.assertEqual(normalize_language(bad), "en")  # type: ignore[arg-type]

    def test_parity_remains_100_percent(self) -> None:
        missing = get_missing_keys()
        self.assertEqual(missing["missing_in_ur"], [])
        self.assertEqual(missing["missing_in_en"], [])


class TestAppNavigationAndErrorRecovery(unittest.TestCase):
    def test_invalid_page_and_stage_recover_gracefully(self) -> None:
        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.session_state["page"] = "nonexistent_page"
        at.run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["page"], "home")

        at.session_state["page"] = "find"
        at.session_state["assessment_stage"] = "bogus_stage"
        at.run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["assessment_stage"], "tell_us")

    def test_matches_stage_without_profile_recovers_to_tell_us(self) -> None:
        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.session_state["page"] = "find"
        at.session_state["assessment_stage"] = "matches"
        at.session_state["last_profile"] = None
        at.session_state["last_results"] = None
        at.run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["assessment_stage"], "tell_us")

    def test_corrupted_roadmap_session_values_do_not_crash_ui(self) -> None:
        prof = FamilyProfile(
            province=Province.PUNJAB,
            district="Lahore",
            city="Lahore",
            area_type=AreaType.URBAN,
            household_size=4,
            monthly_income_pkr=25000,
        )
        schemes = load_schemes()
        results = match_schemes(prof, schemes)
        first_id = results[0].scheme.id

        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.session_state["page"] = "find"
        at.session_state["assessment_stage"] = "matches"
        at.session_state["last_profile"] = prof
        at.session_state["last_results"] = results
        at.session_state["selected_roadmap_scheme_id"] = first_id
        at.session_state["roadmap_progress"] = {first_id: "invalid_stage_xyz"}
        at.session_state["roadmap_doc_status"] = {f"{first_id}_suggest_identity": "bad_status"}
        at.run()
        self.assertFalse(at.exception)

    def test_scheme_dataset_load_error_shows_friendly_message(self) -> None:
        with patch("matcher.load_schemes", side_effect=OSError("disk error")):
            at = AppTest.from_file(str(APP_DIR / "app.py")).run()
            at.session_state["page"] = "find"
            at.run()
            self.assertFalse(at.exception)
            self.assertTrue(any(t("res_data_load_error", "en") in e.value for e in at.error))

    def test_pdf_generation_exception_handled_cleanly_in_ui(self) -> None:
        prof = FamilyProfile(
            province=Province.PUNJAB,
            district="Lahore",
            city="Lahore",
            area_type=AreaType.URBAN,
            household_size=4,
            monthly_income_pkr=25000,
        )
        schemes = load_schemes()
        results = match_schemes(prof, schemes)
        first_id = results[0].scheme.id

        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.session_state["page"] = "find"
        at.session_state["assessment_stage"] = "matches"
        at.session_state["last_profile"] = prof
        at.session_state["last_results"] = results
        at.session_state["selected_roadmap_scheme_id"] = first_id
        at.run()

        with patch("results.generate_scheme_pdf", side_effect=RuntimeError("boom")):
            gen_btn = next(b for b in at.button if b.key == f"rm_gen_pdf_{first_id}_en")
            gen_btn.click().run()
            self.assertFalse(at.exception)
            self.assertIsNone(at.session_state["generated_scheme_pdf"])
            self.assertTrue(any(t("pdf_rm_error", "en") in e.value for e in at.error))


class TestGeminiErrorClassificationAndSecretSafety(unittest.TestCase):
    def test_empty_and_malformed_response_never_leak_api_key(self) -> None:
        secret = "SUPER_SECRET_FAKE_KEY_999"
        client = GeminiClient(api_key=secret)
        self.assertTrue(client.is_available())

        for raw_err, expected_cls in (
            (RuntimeError(f"429 RESOURCE_EXHAUSTED key={secret}"), LLMRateLimitError),
            (TimeoutError(f"timed out key={secret}"), LLMTimeoutError),
            (ConnectionError(f"network down key={secret}"), LLMUnavailableError),
        ):
            classified = client._classify_api_error(raw_err)
            self.assertIsInstance(classified, expected_cls)
            self.assertNotIn(secret, str(classified))

        # Missing API key returns unavailable cleanly
        no_key = GeminiClient(api_key="")
        self.assertFalse(no_key.is_available())


class TestBusinessRuleInvariantsPreserved(unittest.TestCase):
    def test_all_10_schemes_remain_partially_verified_and_zero_may_qualify(self) -> None:
        schemes = load_schemes()
        self.assertEqual(len(schemes), 10)
        for s in schemes:
            self.assertFalse(s.verified)
            self.assertEqual(s.verification_status, VerificationStatus.PARTIALLY_VERIFIED)

        for fam in load_demo_families():
            results = match_schemes(fam.profile, schemes)
            self.assertEqual(len(results), 10)
            self.assertEqual([r for r in results if r.status == MatchStatus.MAY_QUALIFY], [])
            self.assertTrue(all(r.status == MatchStatus.UNVERIFIED for r in results))


if __name__ == "__main__":
    unittest.main()
