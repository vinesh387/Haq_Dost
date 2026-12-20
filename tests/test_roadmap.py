"""Comprehensive unit and Streamlit AppTest suite for Prompt 11 Application Roadmap."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from matcher import evaluate_scheme, load_schemes, match_schemes
from models import (
    AreaType,
    DocumentCategory,
    EligibilityRules,
    FamilyProfile,
    MatchStatus,
    OfficialSource,
    Province,
    RequiredDocument,
    RoadmapStage,
    Scheme,
    SchemeCategory,
    VerificationStatus,
)
from roadmap import (
    ROADMAP_STAGE_ORDER,
    generate_application_roadmap,
    get_application_steps,
    get_roadmap_status,
    get_scheme_document_checklist,
    validate_official_application_url,
)
from texts import get_missing_keys, t

CNIC_RE = re.compile(r"\b\d{5}-\d{7}-\d\b")


def _sample_profile(
    province: Province = Province.PUNJAB,
    district: str = "Lahore",
    with_sensitive_notes: bool = False,
) -> FamilyProfile:
    return FamilyProfile(
        province=province,
        district=district,
        city=district,
        area_type=AreaType.URBAN,
        household_size=5,
        monthly_income_pkr=28000,
        has_student=True,
        has_person_with_disability=False,
        additional_notes=(
            "Private family circumstance note: secret bank info and transcript text"
            if with_sensitive_notes
            else None
        ),
    )


def _verified_scheme_fixture(
    scheme_id: str = "verified_demo",
    level: str = "federal",
    province: str = "all",
    provinces: list[str] | None = None,
    application_url: str | None = "https://bisp.gov.pk/apply",
    deadline: str | None = None,
) -> Scheme:
    return Scheme(
        id=scheme_id,
        name_en="Verified Demo Programme",
        name_ur="تصدیق شدہ ڈیمو پروگرام",
        category=SchemeCategory.SCHOLARSHIP,
        department="Test Government Department",
        level=level,
        province=province,
        provinces=provinces or [],
        summary_en="Official demo scheme for unit testing.",
        summary_ur="یونٹ ٹیسٹنگ کے لیے سرکاری ڈیمو اسکیم۔",
        verified=True,
        verification_status=VerificationStatus.VERIFIED,
        application_url=application_url,
        deadline=deadline,
        official_sources=[
            OfficialSource(
                organization="Government of Pakistan",
                url="https://bisp.gov.pk/",
                confirms="Official programme overview",
                date_checked="2026-12-20",
            )
        ],
        required_documents=[
            RequiredDocument(
                name_en="Official Enrollment Slip",
                name_ur="سرکاری داخلہ سلپ",
                notes_en="Issued by the educational institution.",
                notes_ur="تعلیمی ادارے کی طرف سے جاری کردہ۔",
            )
        ],
        eligibility_rules=EligibilityRules(max_monthly_income_pkr=50000),
    )


class TestRoadmapLogic(unittest.TestCase):
    def test_01_roadmap_generation(self) -> None:
        profile = _sample_profile()
        scheme = _verified_scheme_fixture()
        match = evaluate_scheme(profile, scheme)
        roadmap = generate_application_roadmap(profile, scheme, match_result=match)

        self.assertEqual(roadmap.scheme_id, scheme.id)
        self.assertEqual(roadmap.scheme_name_en, scheme.name_en)
        self.assertEqual(roadmap.scheme_name_ur, scheme.name_ur)
        self.assertFalse(roadmap.is_informational_only)
        self.assertTrue(roadmap.is_valid_official_url)
        self.assertEqual(roadmap.official_application_url, "https://bisp.gov.pk/apply")
        self.assertEqual(roadmap.current_stage, RoadmapStage.REVIEWING)
        self.assertEqual(len(roadmap.steps), 5)
        self.assertGreaterEqual(len(roadmap.documents), 2)

    def test_02_province_specific_guidance(self) -> None:
        profile = _sample_profile(province=Province.PUNJAB, district="Multan")
        scheme = _verified_scheme_fixture(
            scheme_id="pb_scheme",
            level="provincial",
            province="punjab",
            provinces=["punjab"],
            application_url="https://honhaarscholarship.punjabhec.gov.pk/",
        )
        roadmap = generate_application_roadmap(profile, scheme)
        self.assertIn("Punjab", roadmap.scope_label_en)
        self.assertIn("پنجاب", roadmap.scope_label_ur)
        # District hint appears in step 4 without inventing an address
        step4 = roadmap.steps[3]
        self.assertIn("Multan", step4.instruction_en)
        self.assertIn("Multan", step4.instruction_ur)
        # Provincial domicile suggestion is included as MAY_BE_REQUESTED
        domicile_docs = [d for d in roadmap.documents if "Domicile" in d.name_en]
        self.assertEqual(len(domicile_docs), 1)
        self.assertEqual(domicile_docs[0].category, DocumentCategory.MAY_BE_REQUESTED)
        self.assertFalse(domicile_docs[0].is_mandatory)

    def test_03_federal_programme_guidance(self) -> None:
        profile = _sample_profile(province=Province.SINDH, district="Hyderabad")
        scheme = _verified_scheme_fixture(level="federal", province="all")
        roadmap = generate_application_roadmap(profile, scheme)
        self.assertEqual(roadmap.scope_label_en, t("res_card_scope_federal", "en"))
        self.assertEqual(roadmap.scope_label_ur, t("res_card_scope_federal", "ur"))
        domicile_docs = [d for d in roadmap.documents if "Domicile" in d.name_en]
        self.assertEqual(domicile_docs, [])

    def test_04_document_checklist_accuracy(self) -> None:
        profile = _sample_profile()
        scheme = _verified_scheme_fixture()
        docs = get_scheme_document_checklist(scheme, profile=profile)
        doc_names = [d.name_en for d in docs]
        self.assertIn("Official Enrollment Slip", doc_names)
        self.assertTrue(any("CNIC" in name for name in doc_names))
        self.assertTrue(any("Educational certificates" in name for name in doc_names))
        self.assertTrue(any("Income certificate" in name for name in doc_names))
        # No disability doc since neither scheme nor profile requires/has it
        self.assertFalse(any("Disability Certificate" in name for name in doc_names))

    def test_05_confirmed_vs_unconfirmed_documents(self) -> None:
        profile = _sample_profile()
        verified = _verified_scheme_fixture()
        v_docs = get_scheme_document_checklist(verified, profile=profile)
        confirmed = [d for d in v_docs if d.category == DocumentCategory.CONFIRMED_REQUIRED]
        suggested = [d for d in v_docs if d.category == DocumentCategory.MAY_BE_REQUESTED]
        self.assertEqual(len(confirmed), 1)
        self.assertTrue(confirmed[0].is_mandatory)
        self.assertGreaterEqual(len(suggested), 1)
        self.assertTrue(all(not d.is_mandatory for d in suggested))

        # Partially verified scheme from dataset or fixture must NEVER mark documents mandatory
        partial = _verified_scheme_fixture()
        partial = partial.model_copy(
            update={"verified": False, "verification_status": VerificationStatus.PARTIALLY_VERIFIED}
        )
        p_docs = get_scheme_document_checklist(partial, profile=profile)
        self.assertEqual(
            [d for d in p_docs if d.category == DocumentCategory.CONFIRMED_REQUIRED], []
        )
        needs_confirm = [d for d in p_docs if d.category == DocumentCategory.NEEDS_CONFIRMATION]
        self.assertEqual(len(needs_confirm), 1)
        self.assertFalse(needs_confirm[0].is_mandatory)

    def test_06_invalid_official_urls_rejected(self) -> None:
        valid_urls = [
            "https://bisp.gov.pk",
            "https://www.bisp.gov.pk/apply",
            "https://8171.bisp.gov.pk/",
            "https://honhaarscholarship.punjabhec.gov.pk/",
            "https://scholarship.hec.gov.pk/",
            "https://peef.org.pk/peef-scholarships",
            "https://sub.peef.org.pk/",
        ]
        for url in valid_urls:
            self.assertTrue(validate_official_application_url(url), f"Expected valid: {url}")

        invalid_urls = [
            None,
            "",
            "   ",
            "http://bisp.gov.pk",  # non-HTTPS
            "https://example.com",
            "https://bisp.gov.pk.evil.com",
            "https://fake-gov-pk.org",
            "javascript:alert(1)",
            "not-a-url",
        ]
        for url in invalid_urls:
            self.assertFalse(validate_official_application_url(url), f"Expected invalid: {url}")

        bad_scheme = _verified_scheme_fixture(application_url="http://fake-site.com/apply")
        roadmap = generate_application_roadmap(_sample_profile(), bad_scheme)
        self.assertFalse(roadmap.is_valid_official_url)
        self.assertIsNone(roadmap.official_application_url)
        self.assertIn(t("rm_invalid_url_warning", "en"), roadmap.warnings_en)

    def test_07_missing_application_links_handled_gracefully(self) -> None:
        scheme = _verified_scheme_fixture(application_url=None)
        roadmap = generate_application_roadmap(_sample_profile(), scheme)
        self.assertIsNone(roadmap.official_application_url)
        self.assertFalse(roadmap.is_valid_official_url)
        self.assertEqual(roadmap.application_method_en, t("rm_method_office_confirm", "en"))
        self.assertIn("Please confirm with the official department", roadmap.steps[3].instruction_en)

    def test_10_partially_verified_scheme_restrictions(self) -> None:
        schemes = load_schemes()
        profile = _sample_profile()
        for scheme in schemes:
            roadmap = generate_application_roadmap(profile, scheme)
            self.assertTrue(roadmap.is_informational_only)
            self.assertEqual(
                [d for d in roadmap.documents if d.category == DocumentCategory.CONFIRMED_REQUIRED],
                [],
            )
            self.assertTrue(all(not d.is_mandatory for d in roadmap.documents))

    def test_11_no_fabricated_deadlines_fees_or_contacts(self) -> None:
        scheme = _verified_scheme_fixture(deadline=None)
        roadmap = generate_application_roadmap(_sample_profile(), scheme)
        confirm_en = t("rm_confirm_official", "en")
        confirm_ur = t("rm_confirm_official", "ur")
        self.assertEqual(roadmap.deadline_note_en, confirm_en)
        self.assertEqual(roadmap.deadline_note_ur, confirm_ur)
        self.assertEqual(roadmap.office_contact_en, confirm_en)
        self.assertEqual(roadmap.office_contact_ur, confirm_ur)
        # Ensure no fabricated phone numbers (e.g. 0800-xxxxx or +92...)
        combined = " ".join(
            [roadmap.deadline_note_en, roadmap.office_contact_en]
            + [s.instruction_en for s in roadmap.steps]
        )
        self.assertIsNone(re.search(r"\b0800-\d{4,6}\b", combined))
        self.assertIsNone(re.search(r"\+92\s?\d{2,}", combined))

    def test_12_no_cnic_or_private_information_leakage(self) -> None:
        # Raw CNIC patterns are rejected by FamilyProfile itself
        with self.assertRaises(Exception):
            FamilyProfile(
                province=Province.PUNJAB,
                district="Lahore",
                household_size=4,
                additional_notes="CNIC 35202-1234567-1",
            )

        # Private free-text notes must never appear in the generated roadmap
        profile = _sample_profile(with_sensitive_notes=True)
        scheme = _verified_scheme_fixture()
        roadmap = generate_application_roadmap(profile, scheme)
        serialized = roadmap.model_dump_json()
        self.assertIsNone(CNIC_RE.search(serialized))
        self.assertNotIn("secret bank info", serialized)
        self.assertNotIn("transcript text", serialized)

    def test_13_existing_matching_behavior_unchanged(self) -> None:
        schemes = load_schemes()
        profile = _sample_profile()
        results = match_schemes(profile, schemes)
        self.assertEqual(len(results), 10)
        self.assertEqual([r for r in results if r.status == MatchStatus.MAY_QUALIFY], [])
        self.assertTrue(all(r.status == MatchStatus.UNVERIFIED for r in results))

    def test_roadmap_stage_metadata(self) -> None:
        self.assertEqual(len(ROADMAP_STAGE_ORDER), 6)
        for idx, stage in enumerate(ROADMAP_STAGE_ORDER, start=1):
            meta_en = get_roadmap_status(stage, "en")
            meta_ur = get_roadmap_status(stage, "ur")
            self.assertEqual(meta_en["step_number"], idx)
            self.assertEqual(meta_ur["total_steps"], 6)
            self.assertFalse(str(meta_en["label"]).startswith("rm_stage_"))
            self.assertFalse(str(meta_ur["label"]).startswith("rm_stage_"))

    def test_translation_key_parity(self) -> None:
        missing = get_missing_keys()
        self.assertEqual(missing["missing_in_ur"], [])
        self.assertEqual(missing["missing_in_en"], [])


class TestRoadmapStreamlitUI(unittest.TestCase):
    def _open_results(self, language: str = "en") -> AppTest:
        prof = _sample_profile()
        schemes = load_schemes()
        results = match_schemes(prof, schemes)
        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.session_state["language"] = language
        at.session_state["page"] = "find"
        at.session_state["assessment_stage"] = "matches"
        at.session_state["last_profile"] = prof
        at.session_state["last_results"] = results
        at.session_state["selected_roadmap_scheme_id"] = None
        at.run()
        return at

    def test_08_and_14_open_close_roadmap_and_persist_progress(self) -> None:
        at = self._open_results("en")
        self.assertFalse(at.exception)

        # Click the first "View Application Roadmap" button
        rm_buttons = [b for b in at.button if b.label == t("rm_btn_view", "en")]
        self.assertGreaterEqual(len(rm_buttons), 1)
        rm_buttons[0].click().run()
        self.assertFalse(at.exception)

        selected_id = at.session_state["selected_roadmap_scheme_id"]
        self.assertIsNotNone(selected_id)

        # Confirm informational banner renders for partially verified scheme (via st.warning)
        warning_texts = " ".join(w.value for w in at.warning)
        self.assertIn(t("rm_info_only_banner", "en"), warning_texts)

        # Advance manual progress tracker
        stage_select = next(
            sb for sb in at.selectbox if sb.key == f"rm_stage_select_{selected_id}_en"
        )
        stage_select.set_value(RoadmapStage.PREPARING_DOCUMENTS.value).run()
        self.assertFalse(at.exception)
        self.assertEqual(
            at.session_state["roadmap_progress"][selected_id],
            RoadmapStage.PREPARING_DOCUMENTS.value,
        )

        # Update first document status in checklist and confirm persistence
        doc_selects = [sb for sb in at.selectbox if sb.key and sb.key.startswith("rm_doc_")]
        self.assertGreaterEqual(len(doc_selects), 1)
        first_doc_key = doc_selects[0].key
        doc_selects[0].set_value("ready").run()
        self.assertFalse(at.exception)
        doc_id = first_doc_key.removeprefix("rm_doc_").removesuffix("_en")
        self.assertEqual(at.session_state["roadmap_doc_status"][doc_id], "ready")

        # Close roadmap panel
        close_btn = next(b for b in at.button if b.label == t("rm_btn_close", "en"))
        close_btn.click().run()
        self.assertFalse(at.exception)
        self.assertIsNone(at.session_state["selected_roadmap_scheme_id"])

        # Re-open same scheme and verify progress and doc status persisted
        rm_buttons_again = [b for b in at.button if b.label == t("rm_btn_view", "en")]
        rm_buttons_again[0].click().run()
        self.assertEqual(
            at.session_state["roadmap_progress"][selected_id],
            RoadmapStage.PREPARING_DOCUMENTS.value,
        )
        self.assertEqual(at.session_state["roadmap_doc_status"][doc_id], "ready")

    def test_09_english_and_urdu_rendering(self) -> None:
        # English
        at_en = self._open_results("en")
        first_id = load_schemes()[0].id
        at_en.session_state["selected_roadmap_scheme_id"] = first_id
        at_en.run()
        self.assertFalse(at_en.exception)
        md_en = " ".join(m.value for m in at_en.markdown)
        self.assertIn(t("rm_heading", "en"), md_en)
        self.assertNotIn("rm_heading", md_en)

        # Urdu
        at_ur = self._open_results("ur")
        at_ur.session_state["selected_roadmap_scheme_id"] = first_id
        at_ur.run()
        self.assertFalse(at_ur.exception)
        md_ur = " ".join(m.value for m in at_ur.markdown)
        warnings_ur = " ".join(w.value for w in at_ur.warning)
        self.assertIn(t("rm_heading", "ur"), md_ur)
        self.assertIn(t("rm_info_only_banner", "ur"), warnings_ur)
        self.assertNotIn("rm_heading", md_ur)


if __name__ == "__main__":
    unittest.main()
