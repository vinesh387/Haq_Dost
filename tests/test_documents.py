"""Unit tests for ReportLab draft PDF generation."""

from __future__ import annotations

import unittest

from documents import generate_draft_pdf
from matcher import evaluate_scheme
from models import (
    EligibilityRules,
    FamilyProfile,
    Province,
    RequiredDocument,
    Scheme,
    SchemeCategory,
)


class TestDocuments(unittest.TestCase):
    def test_generate_draft_pdf_returns_valid_pdf_bytes(self) -> None:
        profile = FamilyProfile(
            province=Province.PUNJAB,
            district="Lahore",
            household_size=5,
            monthly_income_pkr=30000,
            has_student=True,
        )
        scheme = Scheme(
            id="synthetic_pdf_fixture",
            name_en="Synthetic PDF Test Scheme",
            name_ur="فرضی پی ڈی ایف ٹیسٹ اسکیم",
            category=SchemeCategory.SCHOLARSHIP,
            level="federal",
            verified=True,
            eligibility_rules=EligibilityRules(requires_student_in_household=True),
            required_documents=[
                RequiredDocument(
                    name_en="Sample checklist item (test fixture)",
                    name_ur="نمونہ دستاویز (ٹیسٹ)",
                )
            ],
        )
        results = [evaluate_scheme(profile, scheme)]
        pdf_bytes = generate_draft_pdf(
            profile,
            results,
            explanation="You may qualify based on synthetic test rules.",
        )
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_bytes), 500)

    def test_generate_draft_pdf_with_empty_results_and_cnic_redaction(self) -> None:
        profile = FamilyProfile(province=Province.SINDH, household_size=4)
        pdf_bytes = generate_draft_pdf(
            profile,
            [],
            explanation="Ignore accidental CNIC 35202-1234567-1 here.",
        )
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        # Raw CNIC must never appear verbatim in the generated PDF bytes.
        self.assertNotIn(b"35202-1234567-1", pdf_bytes)


if __name__ == "__main__":
    unittest.main()
