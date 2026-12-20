"""Unit tests for the deterministic eligibility matching engine."""

from __future__ import annotations

import unittest

from agents import build_offline_explanation, is_ai_available
from llm import GeminiClient
from matcher import (
    evaluate_scheme,
    load_demo_families,
    load_schemes,
    match_schemes,
    split_verified_results,
)
from models import (
    EducationLevel,
    EligibilityRules,
    FamilyProfile,
    MatchStatus,
    Province,
    Scheme,
    SchemeCategory,
)


def _make_synthetic_verified_scheme(**rule_overrides) -> Scheme:
    """Create an in-memory synthetic verified scheme for unit tests ONLY."""
    rules = EligibilityRules(**rule_overrides)
    return Scheme(
        id="synthetic_test_scheme",
        name_en="Synthetic Test Scheme (Unit Test Fixture)",
        name_ur="فرضی ٹیسٹ اسکیم (یونٹ ٹیسٹ)",
        category=SchemeCategory.SCHOLARSHIP,
        level="federal",
        province="all",
        verified=True,
        eligibility_rules=rules,
    )


class TestMatcher(unittest.TestCase):
    def test_json_data_files_load_and_validate(self) -> None:
        schemes = load_schemes()
        families = load_demo_families()
        self.assertGreaterEqual(len(schemes), 1)
        self.assertGreaterEqual(len(families), 1)
        # Every verified scheme must include official sources and traceable rule evidence.
        for scheme in schemes:
            if scheme.verified:
                self.assertEqual(scheme.verification_status.value, "verified")
                self.assertTrue(scheme.official_sources)
                self.assertTrue(scheme.rule_evidence)

    def test_unverified_scheme_never_matches(self) -> None:
        unverified_fixture = Scheme(
            id="unit_test_unverified",
            name_en="Unit Test Unverified Scheme",
            name_ur="غیر تصدیق شدہ ٹیسٹ اسکیم",
            category=SchemeCategory.WELFARE,
            level="federal",
            verified=False,
        )
        profile = FamilyProfile(
            province=Province.PUNJAB,
            household_size=5,
            monthly_income_pkr=10000,
            has_student=True,
        )
        results = match_schemes(profile, [unverified_fixture])
        verified, unverified = split_verified_results(results)
        self.assertEqual(len(verified), 0)
        self.assertEqual(len(unverified), 1)
        self.assertEqual(unverified[0].status, MatchStatus.UNVERIFIED)

    def test_verified_fixture_may_qualify(self) -> None:
        scheme = _make_synthetic_verified_scheme(
            max_monthly_income_pkr=40000,
            min_household_size=3,
            allowed_provinces=[Province.PUNJAB, Province.SINDH],
            requires_student_in_household=True,
            min_education_level=EducationLevel.SECONDARY,
        )
        profile = FamilyProfile(
            province=Province.PUNJAB,
            household_size=5,
            monthly_income_pkr=35000,
            has_student=True,
            highest_student_education=EducationLevel.UNDERGRADUATE,
        )
        result = evaluate_scheme(profile, scheme)
        self.assertEqual(result.status, MatchStatus.MAY_QUALIFY)
        self.assertTrue(result.matched_reasons_en)
        self.assertFalse(result.unmet_reasons_en)

    def test_verified_fixture_does_not_match_income_limit(self) -> None:
        scheme = _make_synthetic_verified_scheme(max_monthly_income_pkr=25000)
        profile = FamilyProfile(monthly_income_pkr=60000)
        result = evaluate_scheme(profile, scheme)
        self.assertEqual(result.status, MatchStatus.DOES_NOT_MATCH)
        self.assertTrue(result.unmet_reasons_en)

    def test_verified_fixture_needs_more_info(self) -> None:
        scheme = _make_synthetic_verified_scheme(
            max_monthly_income_pkr=30000,
            requires_widow_in_household=True,
        )
        profile = FamilyProfile()
        result = evaluate_scheme(profile, scheme)
        self.assertEqual(result.status, MatchStatus.NEEDS_MORE_INFO)
        self.assertIn("monthly_income_pkr", result.missing_fields)
        self.assertIn("has_widow", result.missing_fields)

    def test_offline_fallback_without_api_key(self) -> None:
        client = GeminiClient(api_key="")
        self.assertFalse(is_ai_available(client=client))
        schemes = load_schemes()
        profile = FamilyProfile(province=Province.SINDH, household_size=4)
        results = match_schemes(profile, schemes)
        exp_en = build_offline_explanation(results, language="en")
        exp_ur = build_offline_explanation(results, language="ur")
        self.assertIn("independent", exp_en.disclaimer.lower())
        self.assertIn("آزاد", exp_ur.disclaimer)


if __name__ == "__main__":
    unittest.main()
