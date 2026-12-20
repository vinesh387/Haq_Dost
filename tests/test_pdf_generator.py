"""Comprehensive unit & Streamlit AppTest suite for Prompt 13 PDF Application Generator."""

from __future__ import annotations

import base64
import re
import sys
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from assessment import clear_assessment_state, default_assessment_state
from documents import (
    _safe_text,
    generate_scheme_pdf,
    is_urdu_pdf_supported,
    shape_urdu_text,
)
from matcher import evaluate_scheme, load_schemes, match_schemes
from models import (
    AreaType,
    EligibilityRules,
    FamilyMember,
    FamilyProfile,
    MatchStatus,
    OfficialSource,
    Province,
    Relationship,
    RequiredDocument,
    RoadmapStage,
    Scheme,
    SchemeCategory,
    VerificationStatus,
)
from roadmap import generate_application_roadmap
from texts import get_missing_keys, t

CNIC_RE = re.compile(r"\b\d{5}-\d{7}-\d\b")


def _extract_pdf_streams_text(pdf_bytes: bytes) -> str:
    """Decode ASCII85+FlateDecode or raw FlateDecode PDF streams for content verification."""
    parts: list[str] = [pdf_bytes.decode("latin-1", errors="ignore")]
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\n?endstream", pdf_bytes, re.DOTALL):
        raw = match.group(1).strip()
        if raw.endswith(b"~>") and not raw.startswith(b"<~"):
            try:
                decoded = base64.a85decode(raw[:-2], adobe=False)
                parts.append(zlib.decompress(decoded).decode("latin-1", errors="ignore"))
                continue
            except Exception:
                pass
        try:
            decoded = base64.a85decode(raw, adobe=True)
            parts.append(zlib.decompress(decoded).decode("latin-1", errors="ignore"))
            continue
        except Exception:
            pass
        try:
            parts.append(zlib.decompress(raw).decode("latin-1", errors="ignore"))
        except zlib.error:
            parts.append(raw.decode("latin-1", errors="ignore"))
    return "\n".join(parts)


def _sample_profile(
    district: str = "Lahore",
    with_member_name: bool = True,
    with_private_notes: bool = True,
) -> FamilyProfile:
    members = (
        [
            FamilyMember(
                name="SENSITIVE_MEMBER_NAME_XYZ",
                age=20,
                relationship=Relationship.CHILD,
            )
        ]
        if with_member_name
        else []
    )
    return FamilyProfile(
        province=Province.PUNJAB,
        district=district,
        city=district,
        area_type=AreaType.URBAN,
        household_size=4,
        earning_members=1,
        monthly_income_pkr=25000,
        has_student=True,
        members=members,
        additional_notes=(
            "PRIVATE_NOTE_NEVER_EXPORT raw audio transcript secret"
            if with_private_notes
            else None
        ),
    )


def _verified_scheme(
    scheme_id: str = "test_verified_pdf",
    app_url: str | None = "https://honhaarscholarship.punjabhec.gov.pk/",
    docs: list[RequiredDocument] | None = None,
) -> Scheme:
    return Scheme(
        id=scheme_id,
        name_en="Test Scholarship Programme",
        name_ur="ٹیسٹ وظیفہ پروگرام",
        category=SchemeCategory.SCHOLARSHIP,
        department="Test Higher Education Department",
        level="provincial",
        province="punjab",
        provinces=["punjab"],
        summary_en="Official demo scholarship summary for PDF testing.",
        summary_ur="پی ڈی ایف ٹیسٹنگ کے لیے ڈیمو وظیفہ خلاصہ۔",
        verified=True,
        verification_status=VerificationStatus.VERIFIED,
        application_url=app_url,
        required_documents=docs
        if docs is not None
        else [
            RequiredDocument(
                name_en="Official Enrollment Verification Slip",
                name_ur="سرکاری داخلہ تصدیق سلپ",
            )
        ],
        official_sources=[
            OfficialSource(
                organization="Punjab HEC",
                url="https://honhaarscholarship.punjabhec.gov.pk/",
                confirms="Official programme portal",
                date_checked="2026-12-20",
            )
        ],
        eligibility_rules=EligibilityRules(
            allowed_provinces=[Province.PUNJAB],
            max_monthly_income_pkr=50000,
        ),
    )


class TestSchemePdfGeneration(unittest.TestCase):
    def test_english_pdf_valid_and_contains_scheme_checklist_roadmap(self) -> None:
        profile = _sample_profile()
        scheme = _verified_scheme()
        match = evaluate_scheme(profile, scheme)
        roadmap = generate_application_roadmap(
            profile, scheme, match_result=match, current_stage=RoadmapStage.PREPARING_DOCUMENTS
        )
        pdf = generate_scheme_pdf(
            profile=profile,
            scheme=scheme,
            roadmap=roadmap,
            match_result=match,
            doc_status_map={roadmap.documents[0].id: "ready"},
            current_stage=RoadmapStage.PREPARING_DOCUMENTS,
            language="en",
        )
        self.assertIsInstance(pdf, bytes)
        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertIn(b"%%EOF", pdf[-128:])

        text = _extract_pdf_streams_text(pdf)
        self.assertIn("Test Scholarship Programme", text)
        self.assertIn("Official Enrollment Verification Slip", text)
        self.assertIn("Application Preparation Package", text)
        self.assertIn("honhaarscholarship.punjabhec.gov.pk", text)
        self.assertIn("NOT an official application form", text)
        self.assertIn("2. Preparing Documents", text)
        self.assertIn("Ready", text)

    def test_urdu_pdf_shaping_and_embedded_unicode_font(self) -> None:
        self.assertTrue(is_urdu_pdf_supported(), "Expected Urdu TTF font + shaping libs available")
        shaped = shape_urdu_text("حق دوست — درخواست")
        self.assertTrue(len(shaped) > 0)
        # Shaping converts base Urdu letters into Arabic presentation forms
        self.assertNotEqual(shaped, "حق دوست — درخواست")

        profile = _sample_profile()
        scheme = _verified_scheme()
        pdf_ur = generate_scheme_pdf(profile=profile, scheme=scheme, language="ur")
        self.assertTrue(pdf_ur.startswith(b"%PDF-"))
        self.assertIn(b"%%EOF", pdf_ur[-128:])
        self.assertGreater(len(pdf_ur), 10000)  # embedded TrueType Unicode font subset
        # ReportLab embeds regular & bold TrueType Unicode font subsets (/F2+0, /F3+0)
        self.assertIn(b"/F2+0", pdf_ur)
        self.assertIn(b"/TrueType", pdf_ur)
        self.assertIn(b"/FontFile2", pdf_ur)

    def test_missing_urdu_font_graceful_fallback_and_strict_mode(self) -> None:
        profile = _sample_profile()
        scheme = _verified_scheme()
        with patch("documents.is_urdu_pdf_supported", return_value=False):
            fallback_pdf = generate_scheme_pdf(profile=profile, scheme=scheme, language="ur")
            self.assertTrue(fallback_pdf.startswith(b"%PDF-"))
            text = _extract_pdf_streams_text(fallback_pdf)
            self.assertIn("Application Preparation Package", text)

            with self.assertRaises(RuntimeError):
                generate_scheme_pdf(
                    profile=profile, scheme=scheme, language="ur", strict_urdu_font=True
                )

    def test_cnic_masking_and_sensitive_info_exclusion(self) -> None:
        masked = _safe_text("CNIC 35202-1234567-1 & <test>", language="en")
        self.assertNotIn("35202-1234567-1", masked)
        self.assertIn("&amp;", masked)
        self.assertIn("&lt;test&gt;", masked)

        # In Urdu mode, XML escape must NOT be reversed by BiDi!
        masked_ur = _safe_text("حق & دوست <ٹیسٹ>", language="ur")
        self.assertIn("&amp;", masked_ur)
        self.assertNotIn(";pma&", masked_ur)

        profile = _sample_profile(with_member_name=True, with_private_notes=True)
        scheme = _verified_scheme()
        pdf = generate_scheme_pdf(profile=profile, scheme=scheme, language="en")
        text = _extract_pdf_streams_text(pdf)
        self.assertIsNone(CNIC_RE.search(text))
        self.assertNotIn("SENSITIVE_MEMBER_NAME_XYZ", text)
        self.assertNotIn("PRIVATE_NOTE_NEVER_EXPORT", text)
        self.assertNotIn("raw audio transcript", text)

    def test_invalid_application_url_rejected_from_pdf(self) -> None:
        scheme = _verified_scheme(app_url="https://bisp.gov.pk.evil.com/fake-apply")
        pdf = generate_scheme_pdf(profile=_sample_profile(), scheme=scheme, language="en")
        text = _extract_pdf_streams_text(pdf)
        self.assertNotIn("evil.com", text)
        self.assertNotIn("fake-apply", text)
        self.assertIn("No verified official government portal URL", text)

    def test_missing_profile_empty_checklist_special_chars_and_invalid_scheme(self) -> None:
        # Missing scheme raises ValueError cleanly
        with self.assertRaises(ValueError):
            generate_scheme_pdf(profile=_sample_profile(), scheme=None)

        # Missing profile + empty required_documents + special XML chars + long district text
        long_scheme = _verified_scheme(docs=[])
        long_scheme = long_scheme.model_copy(
            update={
                "name_en": "Grant & Aid <Special> " + ("Programme " * 15),
                "summary_en": "Long summary with & < > symbols. " * 20,
            }
        )
        pdf = generate_scheme_pdf(profile=None, scheme=long_scheme, language="en")
        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertIn(b"%%EOF", pdf[-128:])

    def test_partially_verified_dataset_scheme_never_claims_eligibility(self) -> None:
        schemes = load_schemes()
        profile = _sample_profile()
        results = match_schemes(profile, schemes)
        self.assertEqual([r for r in results if r.status == MatchStatus.MAY_QUALIFY], [])
        res = results[0]
        pdf = generate_scheme_pdf(
            profile=profile, scheme=res.scheme, match_result=res, language="en"
        )
        text = _extract_pdf_streams_text(pdf)
        self.assertIn("Informational Only", text)
        self.assertIn("does NOT submit applications", text)


class TestPdfGeneratorStreamlitUI(unittest.TestCase):
    def _open_roadmap(self, language: str = "en") -> tuple[AppTest, str]:
        prof = _sample_profile()
        schemes = load_schemes()
        results = match_schemes(prof, schemes)
        first_id = results[0].scheme.id
        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.session_state["language"] = language
        at.session_state["page"] = "find"
        at.session_state["assessment_stage"] = "matches"
        at.session_state["last_profile"] = prof
        at.session_state["last_results"] = results
        at.session_state["selected_roadmap_scheme_id"] = first_id
        at.run()
        return at, first_id

    def test_generate_pdf_ui_english_and_urdu_and_reset(self) -> None:
        # English UI
        at_en, first_id = self._open_roadmap("en")
        self.assertFalse(at_en.exception)
        gen_btn = next(b for b in at_en.button if b.key == f"rm_gen_pdf_{first_id}_en")
        gen_btn.click().run()
        self.assertFalse(at_en.exception)
        cached = at_en.session_state["generated_scheme_pdf"]
        self.assertIsNotNone(cached)
        self.assertTrue(cached["bytes"].startswith(b"%PDF-"))
        self.assertTrue(any(t("pdf_rm_success", "en")[:20] in s.value for s in at_en.success))

        # Reset clears generated_scheme_pdf
        clear_assessment_state(at_en.session_state)
        self.assertIsNone(at_en.session_state["generated_scheme_pdf"])

        # Urdu UI
        at_ur, first_id_ur = self._open_roadmap("ur")
        self.assertFalse(at_ur.exception)
        gen_btn_ur = next(b for b in at_ur.button if b.key == f"rm_gen_pdf_{first_id_ur}_ur")
        gen_btn_ur.click().run()
        self.assertFalse(at_ur.exception)
        cached_ur = at_ur.session_state["generated_scheme_pdf"]
        self.assertIsNotNone(cached_ur)
        self.assertEqual(cached_ur["language"], "ur")
        self.assertTrue(cached_ur["bytes"].startswith(b"%PDF-"))

    def test_translation_parity(self) -> None:
        missing = get_missing_keys()
        self.assertEqual(missing["missing_in_ur"], [])
        self.assertEqual(missing["missing_in_en"], [])


if __name__ == "__main__":
    unittest.main()
