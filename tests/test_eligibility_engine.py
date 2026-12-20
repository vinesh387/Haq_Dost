"""Rigorous audit & transparency tests for Haq Dost deterministic eligibility engine."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from matcher import evaluate_scheme, load_schemes, match_schemes
from models import (
    EducationLevel,
    EligibilityRules,
    FamilyProfile,
    MatchStatus,
    Province,
    RuleEvidence,
    RuleOutcome,
    Scheme,
    SchemeCategory,
    VerificationStatus,
)


def _synthetic_verified(
    scheme_id: str = "synth_verified",
    level: str = "federal",
    rules: EligibilityRules | None = None,
    evidence: list[RuleEvidence] | None = None,
) -> Scheme:
    return Scheme(
        id=scheme_id,
        name_en=f"Synthetic Verified Fixture ({scheme_id})",
        name_ur="فرضی تصدیق شدہ اسکیم",
        category=SchemeCategory.SCHOLARSHIP,
        level=level,
        verified=True,
        verification_status=VerificationStatus.VERIFIED,
        eligibility_rules=rules or EligibilityRules(),
        rule_evidence=evidence or [],
    )


class TestEligibilityEngineTransparency(unittest.TestCase):
    def test_all_mandatory_rules_pass(self) -> None:
        ev = [
            RuleEvidence(
                field="max_monthly_income_pkr",
                condition="<=",
                value="50000",
                source_url="https://example.gov.pk/policy",
                explanation="Fixture income limit.",
            )
        ]
        scheme = _synthetic_verified(
            rules=EligibilityRules(
                allowed_provinces=[Province.PUNJAB],
                max_monthly_income_pkr=50000,
                requires_student_in_household=True,
                min_education_level=EducationLevel.SECONDARY,
            ),
            evidence=ev,
        )
        profile = FamilyProfile(
            province=Province.PUNJAB,
            monthly_income_pkr=30000,
            has_student=True,
            highest_student_education=EducationLevel.UNDERGRADUATE,
        )
        result = evaluate_scheme(profile, scheme)
        self.assertEqual(result.status, MatchStatus.MAY_QUALIFY)
        self.assertTrue(all(r.outcome == RuleOutcome.PASSED for r in result.rule_evaluations))
        # Evidence URL preserved on evaluated income rule
        income_ev = next(r for r in result.rule_evaluations if r.field == "monthly_income_pkr")
        self.assertEqual(income_ev.evidence_url, "https://example.gov.pk/policy")

    def test_one_mandatory_rule_fails(self) -> None:
        scheme = _synthetic_verified(
            rules=EligibilityRules(
                allowed_provinces=[Province.PUNJAB],
                max_monthly_income_pkr=25000,
            )
        )
        profile = FamilyProfile(province=Province.PUNJAB, monthly_income_pkr=40000)
        result = evaluate_scheme(profile, scheme)
        self.assertEqual(result.status, MatchStatus.DOES_NOT_MATCH)
        outcomes = {r.field: r.outcome for r in result.rule_evaluations}
        self.assertEqual(outcomes["province"], RuleOutcome.PASSED)
        self.assertEqual(outcomes["monthly_income_pkr"], RuleOutcome.FAILED)

    def test_one_mandatory_rule_unknown_blocks_may_qualify(self) -> None:
        scheme = _synthetic_verified(
            rules=EligibilityRules(
                allowed_provinces=[Province.PUNJAB],
                max_monthly_income_pkr=50000,
            )
        )
        profile = FamilyProfile(province=Province.PUNJAB, monthly_income_pkr=None)
        result = evaluate_scheme(profile, scheme)
        self.assertEqual(result.status, MatchStatus.NEEDS_MORE_INFO)
        self.assertNotEqual(result.status, MatchStatus.MAY_QUALIFY)
        self.assertIn("monthly_income_pkr", result.missing_fields)
        self.assertTrue(result.unknown_reasons_en)
        self.assertTrue(result.unknown_reasons_ur)

    def test_several_unknown_rules(self) -> None:
        scheme = _synthetic_verified(
            rules=EligibilityRules(
                allowed_provinces=[Province.SINDH],
                max_monthly_income_pkr=30000,
                requires_disability_in_household=True,
                min_education_level=EducationLevel.PRIMARY,
            )
        )
        result = evaluate_scheme(FamilyProfile(), scheme)
        self.assertEqual(result.status, MatchStatus.NEEDS_MORE_INFO)
        self.assertEqual(len(result.missing_fields), 4)
        self.assertTrue(all(r.outcome == RuleOutcome.UNKNOWN for r in result.rule_evaluations))

    def test_partially_verified_and_unverified_never_match(self) -> None:
        partial = Scheme(
            id="partial_test",
            name_en="Partially Verified Fixture",
            name_ur="جزوی تصدیق شدہ",
            category=SchemeCategory.WELFARE,
            level="federal",
            verified=False,
            verification_status=VerificationStatus.PARTIALLY_VERIFIED,
        )
        unverified = Scheme(
            id="unverified_test",
            name_en="Unverified Fixture",
            name_ur="غیر تصدیق شدہ",
            category=SchemeCategory.WELFARE,
            level="federal",
            verified=False,
            verification_status=VerificationStatus.UNVERIFIED,
        )
        profile = FamilyProfile(province=Province.PUNJAB, monthly_income_pkr=10000)
        self.assertEqual(evaluate_scheme(profile, partial).status, MatchStatus.UNVERIFIED)
        self.assertEqual(evaluate_scheme(profile, unverified).status, MatchStatus.UNVERIFIED)

    def test_federal_vs_provincial_scope(self) -> None:
        federal = _synthetic_verified("fed", rules=EligibilityRules(requires_student_in_household=True))
        punjab_only = _synthetic_verified(
            "pb",
            level="provincial",
            rules=EligibilityRules(allowed_provinces=[Province.PUNJAB]),
        )

        # Federal marks province rule NOT_APPLICABLE and works across provinces
        for prov in (Province.PUNJAB, Province.SINDH, Province.KPK, Province.BALOCHISTAN):
            res = evaluate_scheme(FamilyProfile(province=prov, has_student=True), federal)
            self.assertEqual(res.status, MatchStatus.MAY_QUALIFY)
            prov_ev = next(r for r in res.rule_evaluations if r.field == "province")
            self.assertEqual(prov_ev.outcome, RuleOutcome.NOT_APPLICABLE)

        # Punjab-only: Punjab passes, Sindh & KP fail, Unknown -> NEEDS_MORE_INFO
        self.assertEqual(evaluate_scheme(FamilyProfile(province=Province.PUNJAB), punjab_only).status, MatchStatus.MAY_QUALIFY)
        self.assertEqual(evaluate_scheme(FamilyProfile(province=Province.SINDH), punjab_only).status, MatchStatus.DOES_NOT_MATCH)
        self.assertEqual(evaluate_scheme(FamilyProfile(province=Province.KPK), punjab_only).status, MatchStatus.DOES_NOT_MATCH)
        self.assertEqual(evaluate_scheme(FamilyProfile(province=Province.UNKNOWN), punjab_only).status, MatchStatus.NEEDS_MORE_INFO)

    def test_missing_education_and_disability_never_pass(self) -> None:
        scheme = _synthetic_verified(
            rules=EligibilityRules(
                requires_disability_in_household=True,
                min_education_level=EducationLevel.HIGHER_SECONDARY,
            )
        )
        profile = FamilyProfile(
            has_person_with_disability=None,
            highest_student_education=EducationLevel.UNKNOWN,
        )
        result = evaluate_scheme(profile, scheme)
        self.assertEqual(result.status, MatchStatus.NEEDS_MORE_INFO)
        outcomes = {r.field: r.outcome for r in result.rule_evaluations}
        self.assertEqual(outcomes["has_person_with_disability"], RuleOutcome.UNKNOWN)
        self.assertEqual(outcomes["highest_student_education"], RuleOutcome.UNKNOWN)

    def test_no_gemini_dependency_in_matcher(self) -> None:
        # Pure deterministic execution on real dataset with no API key / network
        schemes = load_schemes()
        results = match_schemes(FamilyProfile(province=Province.SINDH), schemes)
        self.assertEqual(len(results), len(schemes))
        self.assertTrue(all(r.status == MatchStatus.UNVERIFIED for r in results))


if __name__ == "__main__":
    unittest.main()
