"""Comprehensive unit and Streamlit AppTest suite for Prompt 10 Results UI."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from matcher import evaluate_scheme, load_schemes, match_schemes
from models import (
    AreaType,
    EducationLevel,
    EligibilityRules,
    FamilyProfile,
    MatchStatus,
    Province,
    Scheme,
    SchemeCategory,
    VerificationStatus,
)
from results import partition_results
from texts import get_missing_keys, t


def _valid_profile(province: Province = Province.SINDH) -> FamilyProfile:
    return FamilyProfile(
        province=province,
        district="Hyderabad",
        city="Hyderabad",
        area_type=AreaType.URBAN,
        household_size=4,
        monthly_income_pkr=25000,
    )


def _synth_scheme(
    scheme_id: str,
    verified: bool = True,
    status: VerificationStatus = VerificationStatus.VERIFIED,
    app_url: str | None = None,
    rules: EligibilityRules | None = None,
) -> Scheme:
    return Scheme(
        id=scheme_id,
        name_en=f"Scheme {scheme_id}",
        name_ur=f"اسکیم {scheme_id}",
        category=SchemeCategory.WELFARE,
        level="federal",
        verified=verified,
        verification_status=status,
        application_url=app_url,
        eligibility_rules=rules or EligibilityRules(),
    )


class TestResultsPartitioningAndHonesty(unittest.TestCase):
    def test_partition_strictly_separates_all_four_categories(self) -> None:
        profile = _valid_profile(Province.PUNJAB)
        may_q = evaluate_scheme(profile, _synth_scheme("mq", rules=EligibilityRules(max_monthly_income_pkr=50000)))
        needs = evaluate_scheme(profile, _synth_scheme("ni", rules=EligibilityRules(requires_widow_in_household=True)))
        not_q = evaluate_scheme(profile, _synth_scheme("nq", rules=EligibilityRules(max_monthly_income_pkr=10000)))
        info_p = evaluate_scheme(
            profile,
            _synth_scheme("pv", verified=False, status=VerificationStatus.PARTIALLY_VERIFIED),
        )
        info_u = evaluate_scheme(
            profile,
            _synth_scheme("uv", verified=False, status=VerificationStatus.UNVERIFIED),
        )

        buckets = partition_results([may_q, needs, not_q, info_p, info_u])
        # 1. Potential matches ONLY for MAY_QUALIFY
        self.assertEqual([r.scheme.id for r in buckets["potential"]], ["mq"])
        # 4. Unknown mandatory rules stay in more_info (never potential)
        self.assertEqual([r.scheme.id for r in buckets["more_info"]], ["ni"])
        # 5. Failed rules stay in not_qualified
        self.assertEqual([r.scheme.id for r in buckets["not_qualified"]], ["nq"])
        # 2 & 3. Partially verified and unverified ONLY in informational
        self.assertEqual({r.scheme.id for r in buckets["informational"]}, {"pv", "uv"})

    def test_current_10_scheme_dataset_is_all_informational(self) -> None:
        schemes = load_schemes()
        profile = _valid_profile(Province.PUNJAB)
        results = match_schemes(profile, schemes)
        buckets = partition_results(results)
        self.assertEqual(len(buckets["potential"]), 0)
        self.assertEqual(len(buckets["informational"]), 10)

    def test_province_restrictions_respected_in_results(self) -> None:
        punjab_only = _synth_scheme(
            "pb_only",
            rules=EligibilityRules(allowed_provinces=[Province.PUNJAB]),
        )
        sindh_res = evaluate_scheme(_valid_profile(Province.SINDH), punjab_only)
        punjab_res = evaluate_scheme(_valid_profile(Province.PUNJAB), punjab_only)
        self.assertEqual(sindh_res.status, MatchStatus.DOES_NOT_MATCH)
        self.assertEqual(punjab_res.status, MatchStatus.MAY_QUALIFY)

    def test_english_urdu_translation_parity(self) -> None:
        missing = get_missing_keys()
        self.assertEqual(missing["missing_in_ur"], [])
        self.assertEqual(missing["missing_in_en"], [])


class TestResultsStreamlitUI(unittest.TestCase):
    def _open_results_page(self, profile: FamilyProfile | None = None) -> AppTest:
        prof = profile or _valid_profile()
        schemes = load_schemes()
        results = match_schemes(prof, schemes)
        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.session_state["page"] = "find"
        at.session_state["assessment_stage"] = "matches"
        at.session_state["last_profile"] = prof
        at.session_state["last_results"] = results
        at.run()
        return at

    def test_empty_verified_match_state_and_no_sensitive_data(self) -> None:
        at = self._open_results_page()
        self.assertFalse(at.exception)
        rendered_html = " ".join(m.value for m in at.markdown)
        # Honest empty state text appears
        self.assertIn(t("res_sec_potential_empty", "en"), rendered_html)
        # No raw enum leakage
        self.assertNotIn("MatchStatus.", rendered_html)
        self.assertNotIn("RuleOutcome.", rendered_html)
        # No CNIC-like strings anywhere
        self.assertNotIn("35202-", rendered_html)

    def test_edit_profile_recheck_and_new_assessment_confirmation(self) -> None:
        at = self._open_results_page()
        self.assertFalse(at.exception)

        # Recheck refreshes results cleanly
        at.button(key="res_recheck_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["last_results"]), 10)

        # New assessment requires confirmation
        at.button(key="res_new_assessment_btn").click().run()
        self.assertTrue(at.session_state["res_confirm_new_pending"])
        self.assertIsNotNone(at.session_state["last_profile"])

        # Cancel keeps profile intact
        at.button(key="res_new_confirm_cancel").click().run()
        self.assertFalse(at.session_state["res_confirm_new_pending"])
        self.assertIsNotNone(at.session_state["last_profile"])

        # Edit profile sends user to Stage 1 preserving existing answers
        at.button(key="res_edit_profile_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["assessment_stage"], "tell_us")
        self.assertEqual(at.session_state["form_city"], "Hyderabad")
        self.assertEqual(at.session_state["form_province"], "sindh")

    def test_missing_application_link_never_creates_fake_button(self) -> None:
        profile = _valid_profile()
        scheme_no_url = _synth_scheme("no_url", app_url=None)
        results = [evaluate_scheme(profile, scheme_no_url)]
        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.session_state["page"] = "find"
        at.session_state["assessment_stage"] = "matches"
        at.session_state["last_profile"] = profile
        at.session_state["last_results"] = results
        with patch("app.load_schemes", return_value=[scheme_no_url]):
            at.run()
        self.assertFalse(at.exception)
        rendered_html = " ".join(m.value for m in at.markdown)
        self.assertIn(t("res_card_no_apply_link", "en"), rendered_html)
        self.assertNotIn(t("res_card_apply_link", "en"), rendered_html)

    def test_urdu_results_page_renders_cleanly(self) -> None:
        at = self._open_results_page()
        at.button(key="nav_lang_switch").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["language"], "ur")
        rendered_html = " ".join(m.value for m in at.markdown)
        self.assertIn(t("res_sec_potential_empty", "ur"), rendered_html)


if __name__ == "__main__":
    unittest.main()
