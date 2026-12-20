"""Automated dataset integrity & verification policy tests for data/schemes.json."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

from pydantic import ValidationError

APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from matcher import evaluate_scheme, load_demo_families, load_schemes, match_schemes
from models import (
    EducationLevel,
    EligibilityRules,
    FamilyProfile,
    MatchStatus,
    Province,
    Scheme,
    SchemeCategory,
    VerificationStatus,
)


class TestSchemeDataset(unittest.TestCase):
    def setUp(self) -> None:
        self.schemes = load_schemes()
        self.by_id = {s.id: s for s in self.schemes}

    def test_every_scheme_has_unique_id(self) -> None:
        ids = [s.id for s in self.schemes]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate scheme IDs found!")
        self.assertEqual(len(self.schemes), 10)

    def test_every_verified_scheme_has_official_sources_and_rule_evidence(self) -> None:
        verified = [s for s in self.schemes if s.verified]
        # After Prompt 9 strict audit, all 10 researched schemes are partially_verified
        # until phase-specific sources and uncollected mandatory fields are confirmed.
        self.assertEqual(len(verified), 0)
        for scheme in verified:
            self.assertEqual(scheme.verification_status, VerificationStatus.VERIFIED)
            self.assertGreaterEqual(len(scheme.official_sources), 1, scheme.id)
            self.assertGreaterEqual(len(scheme.rule_evidence), 1, scheme.id)

    def test_unverified_and_partially_verified_cannot_match(self) -> None:
        non_verified = [s for s in self.schemes if s.verification_status != VerificationStatus.VERIFIED]
        self.assertEqual(len(non_verified), 10)
        profile = FamilyProfile(
            province=Province.PUNJAB,
            household_size=5,
            monthly_income_pkr=15000,
            has_student=True,
            has_widow=True,
            has_person_with_disability=True,
            highest_student_education=EducationLevel.UNDERGRADUATE,
        )
        for scheme in non_verified:
            self.assertFalse(scheme.verified, scheme.id)
            result = evaluate_scheme(profile, scheme)
            self.assertEqual(result.status, MatchStatus.UNVERIFIED, scheme.id)
            self.assertNotEqual(result.status, MatchStatus.MAY_QUALIFY, scheme.id)

    def test_province_restrictions_respected(self) -> None:
        # Test provincial scope metadata directly on downgraded dataset records
        honhaar = self.by_id["cm_punjab_honhaar_scholarship"]
        himmat = self.by_id["punjab_himmat_card"]
        self.assertEqual(honhaar.provinces, ["punjab"])
        self.assertEqual(himmat.provinces, ["punjab"])
        self.assertEqual(honhaar.eligibility_rules.allowed_provinces, [Province.PUNJAB])
        self.assertEqual(himmat.eligibility_rules.allowed_provinces, [Province.PUNJAB])

        # Neither may return MAY_QUALIFY while partially_verified
        punjab_profile = FamilyProfile(
            province=Province.PUNJAB,
            monthly_income_pkr=20000,
            has_student=True,
            has_person_with_disability=True,
            highest_student_education=EducationLevel.UNDERGRADUATE,
        )
        self.assertEqual(evaluate_scheme(punjab_profile, honhaar).status, MatchStatus.UNVERIFIED)
        self.assertEqual(evaluate_scheme(punjab_profile, himmat).status, MatchStatus.UNVERIFIED)

    def test_missing_thresholds_and_deadlines_remain_unknown(self) -> None:
        # BISP Kafaalat uses PMT, so max_monthly_income_pkr MUST stay None
        kafaalat = self.by_id["benazir_kafaalat"]
        self.assertIsNone(kafaalat.eligibility_rules.max_monthly_income_pkr)
        self.assertIsNone(kafaalat.deadline)
        self.assertEqual(kafaalat.application_status.value, "unknown")

        # Himmat Card uses PMT <= 45, so max_monthly_income_pkr MUST stay None
        himmat = self.by_id["punjab_himmat_card"]
        self.assertIsNone(himmat.eligibility_rules.max_monthly_income_pkr)
        self.assertIsNone(himmat.deadline)

        # No scheme in the dataset invents an unconfirmed deadline
        for scheme in self.schemes:
            self.assertIsNone(scheme.deadline, f"Unexpected unverified deadline on {scheme.id}")

    def test_malformed_scheme_records_rejected(self) -> None:
        # Cannot set verified=True when verification_status='partially_verified'
        with self.assertRaises(ValidationError):
            Scheme(
                id="bad_combo",
                name_en="Bad",
                name_ur="غلط",
                category=SchemeCategory.WELFARE,
                level="federal",
                verified=True,
                verification_status=VerificationStatus.PARTIALLY_VERIFIED,
            )

        # Extra unknown fields are rejected
        with self.assertRaises(ValidationError):
            Scheme(
                id="bad_extra",
                name_en="Bad",
                name_ur="غلط",
                category=SchemeCategory.WELFARE,
                level="federal",
                eligibility_rules=EligibilityRules(),
                invented_field="nope",  # type: ignore[call-arg]
            )

    def test_demo_families_load_and_produce_no_misleading_matches(self) -> None:
        families = load_demo_families()
        self.assertGreaterEqual(len(families), 4)
        for fam in families:
            results = match_schemes(fam.profile, self.schemes)
            may_qualify = [r for r in results if r.status == MatchStatus.MAY_QUALIFY]
            # Because all 10 dataset schemes are partially_verified after Prompt 9 audit,
            # NONE may return a misleading MAY_QUALIFY result.
            self.assertEqual(may_qualify, [], fam.id)
            self.assertEqual(len(results), 10)


if __name__ == "__main__":
    unittest.main()
