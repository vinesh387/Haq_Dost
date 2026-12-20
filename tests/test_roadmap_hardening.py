"""Regression test suite for Prompt 12: State Reset, URL Security & Privacy Hardening."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from assessment import clear_assessment_state, default_assessment_state
from matcher import load_schemes, match_schemes
from models import (
    AreaType,
    FamilyProfile,
    MatchStatus,
    OfficialSource,
    Province,
    RoadmapStage,
    Scheme,
    SchemeCategory,
    UrlClassification,
    VerificationStatus,
)
from roadmap import (
    classify_official_url,
    generate_application_roadmap,
    is_approved_application_url,
    validate_official_application_url,
)
from texts import get_missing_keys, t

CNIC_RE = re.compile(r"\b\d{5}-\d{7}-\d\b")


def _profile(district: str = "Lahore", notes: str | None = None) -> FamilyProfile:
    return FamilyProfile(
        province=Province.PUNJAB,
        district=district,
        city=district,
        area_type=AreaType.URBAN,
        household_size=4,
        monthly_income_pkr=25000,
        additional_notes=notes,
    )


class TestRoadmapStateReset(unittest.TestCase):
    def test_clear_assessment_state_resets_all_roadmap_keys_and_keeps_language(self) -> None:
        state = default_assessment_state()
        state["language"] = "ur"
        state["page"] = "find"
        state["selected_roadmap_scheme_id"] = "benazir_taleemi_wazaif"
        state["roadmap_progress"] = {"benazir_taleemi_wazaif": RoadmapStage.READY_TO_APPLY.value}
        state["roadmap_doc_status"] = {"benazir_taleemi_wazaif_suggest_identity": "ready"}

        clear_assessment_state(state)

        self.assertIsNone(state["selected_roadmap_scheme_id"])
        self.assertEqual(state["roadmap_progress"], {})
        self.assertEqual(state["roadmap_doc_status"], {})
        # Unrelated preferences remain untouched
        self.assertEqual(state["language"], "ur")
        self.assertEqual(state["page"], "find")

    def test_roadmap_state_close_reopen_language_switch_and_new_assessment_reset(self) -> None:
        prof = _profile()
        schemes = load_schemes()
        results = match_schemes(prof, schemes)
        first_id = schemes[0].id

        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.session_state["language"] = "en"
        at.session_state["page"] = "find"
        at.session_state["assessment_stage"] = "matches"
        at.session_state["last_profile"] = prof
        at.session_state["last_results"] = results
        at.run()

        # Open roadmap & update tracker + doc status
        rm_btns = [b for b in at.button if b.label == t("rm_btn_view", "en")]
        rm_btns[0].click().run()
        first_id = at.session_state["selected_roadmap_scheme_id"]
        self.assertIsNotNone(first_id)

        stage_sb = next(sb for sb in at.selectbox if sb.key == f"rm_stage_select_{first_id}_en")
        stage_sb.set_value(RoadmapStage.CONFIRMING_REQUIREMENTS.value).run()

        doc_sb = next(sb for sb in at.selectbox if sb.key and sb.key.startswith("rm_doc_"))
        doc_id = doc_sb.key.removeprefix("rm_doc_").removesuffix("_en")
        doc_sb.set_value("ready").run()

        # Close and reopen -> progress survives within same assessment
        close_btn = next(b for b in at.button if b.label == t("rm_btn_close", "en"))
        close_btn.click().run()
        self.assertIsNone(at.session_state["selected_roadmap_scheme_id"])
        self.assertEqual(
            at.session_state["roadmap_progress"][first_id],
            RoadmapStage.CONFIRMING_REQUIREMENTS.value,
        )
        self.assertEqual(at.session_state["roadmap_doc_status"][doc_id], "ready")

        # Switch language to Urdu -> roadmap progress survives
        at.session_state["language"] = "ur"
        at.session_state["selected_roadmap_scheme_id"] = first_id
        at.run()
        self.assertFalse(at.exception)
        self.assertEqual(
            at.session_state["roadmap_progress"][first_id],
            RoadmapStage.CONFIRMING_REQUIREMENTS.value,
        )
        self.assertEqual(at.session_state["roadmap_doc_status"][doc_id], "ready")

        # Starting a new assessment clears roadmap state (no leak into next assessment)
        clear_assessment_state(at.session_state)
        self.assertIsNone(at.session_state["selected_roadmap_scheme_id"])
        self.assertEqual(at.session_state["roadmap_progress"], {})
        self.assertEqual(at.session_state["roadmap_doc_status"], {})
        self.assertEqual(at.session_state["language"], "ur")


class TestOfficialUrlSecurity(unittest.TestCase):
    def test_exact_approved_domains_and_subdomains(self) -> None:
        # Approved official government application portals
        gov_app_urls = [
            "https://bisp.gov.pk/",
            "https://www.bisp.gov.pk/apply",
            "https://8171.bisp.gov.pk/",
            "https://portal.bisp.gov.pk/check",
            "https://acag.punjab.gov.pk/",
            "https://cmp.punjab.gov.pk/",
            "https://honhaarscholarship.punjabhec.gov.pk/",
            "https://scholarship.hec.gov.pk/",
            "https://www.dpmis.punjab.gov.pk/",
            "https://www.pbm.gov.pk/",
        ]
        for url in gov_app_urls:
            self.assertTrue(is_approved_application_url(url), f"Should approve: {url}")
            self.assertTrue(validate_official_application_url(url), f"Should validate: {url}")
            self.assertEqual(
                classify_official_url(url),
                UrlClassification.OFFICIAL_GOVERNMENT_PORTAL,
                url,
            )

        # Approved official programme site (non-.gov.pk)
        for url in ("https://peef.org.pk/", "https://apply.peef.org.pk/form"):
            self.assertTrue(is_approved_application_url(url), url)
            self.assertEqual(
                classify_official_url(url),
                UrlClassification.OFFICIAL_PROGRAMME_SITE,
                url,
            )

    def test_source_only_urls_do_not_become_application_portals(self) -> None:
        source_only = [
            "https://www.punjab.gov.pk/",
            "https://swd.punjab.gov.pk/",
            "https://www.pass.gov.pk/",
            "https://www.hec.gov.pk/",
        ]
        for url in source_only:
            self.assertEqual(
                classify_official_url(url),
                UrlClassification.OFFICIAL_GOVERNMENT_PORTAL,
                url,
            )
            self.assertFalse(is_approved_application_url(url), f"Source-only rejected as app: {url}")

        # Verify source-only URL placed in application_url is NOT exposed as official_application_url
        scheme = Scheme(
            id="src_only_test",
            name_en="Test",
            name_ur="ٹیسٹ",
            category=SchemeCategory.WELFARE,
            level="provincial",
            province="punjab",
            provinces=["punjab"],
            verified=False,
            verification_status=VerificationStatus.PARTIALLY_VERIFIED,
            application_url="https://www.punjab.gov.pk/",
            official_sources=[
                OfficialSource(
                    organization="Government of Punjab",
                    url="https://www.punjab.gov.pk/",
                    confirms="Overview",
                    date_checked="2026-12-20",
                )
            ],
        )
        roadmap = generate_application_roadmap(_profile(), scheme)
        self.assertFalse(roadmap.is_valid_official_url)
        self.assertIsNone(roadmap.official_application_url)
        self.assertEqual(roadmap.application_url_classification, UrlClassification.REJECTED)
        # Source reference IS preserved because it is a valid official government source
        self.assertEqual(len(roadmap.official_sources), 1)

    def test_lookalikes_http_credentials_ips_ports_and_edu_rejected(self) -> None:
        rejected_urls = [
            None,
            "",
            "   ",
            # HTTP and non-HTTPS schemes
            "http://bisp.gov.pk/",
            "ftp://bisp.gov.pk/",
            "javascript:alert(1)",
            "data:text/html,hi",
            # Lookalike / deceptive domains
            "https://gov.pk.example.com/",
            "https://example-gov.pk/",
            "https://bisp.gov.pk.evil.com/",
            "https://evilbisp.gov.pk/",
            "https://fake-peef.org.pk/",
            "https://peef.org.pk.attacker.net/",
            # Unapproved .edu.pk & arbitrary .gov.pk / .com
            "https://portal.lums.edu.pk/aid",
            "https://random-school.edu.pk/",
            "https://random-dept.gov.pk/",
            "https://example.org/info",
            # Embedded credentials
            "https://user:pass@bisp.gov.pk/",
            "https://bisp.gov.pk@evil.com/",
            # IP addresses & local network hosts
            "https://127.0.0.1/",
            "https://192.168.1.1/",
            "https://10.0.0.1/",
            "https://[::1]/",
            "https://localhost/",
            "https://portal.local/",
            "https://app.internal/",
            # Unexpected / malformed ports & whitespace/control chars
            "https://bisp.gov.pk:8443/",
            "https://bisp.gov.pk:80/",
            "https://bisp.gov.pk:notaport/",
            "https://bisp.gov.pk/path with space",
            "https://bisp.gov.pk/\r\nevil",
        ]
        for url in rejected_urls:
            self.assertEqual(
                classify_official_url(url),
                UrlClassification.REJECTED,
                f"Expected REJECTED: {url!r}",
            )
            self.assertFalse(
                validate_official_application_url(url),
                f"Expected False: {url!r}",
            )


class TestPrivacyAndInvariants(unittest.TestCase):
    def test_sensitive_data_excluded_from_roadmap_outputs(self) -> None:
        prof = _profile(notes="Private household note and secret audio transcript text")
        scheme = load_schemes()[0]
        roadmap = generate_application_roadmap(prof, scheme)
        dump = roadmap.model_dump_json()
        self.assertIsNone(CNIC_RE.search(dump))
        self.assertNotIn("Private household note", dump)
        self.assertNotIn("secret audio transcript", dump)
        # Bilingual clarity warnings present in both languages
        self.assertIn(t("rm_warning_guidance_only", "en"), roadmap.warnings_en)
        self.assertIn(t("rm_warning_reqs_may_change", "en"), roadmap.warnings_en)
        self.assertIn(t("rm_warning_guidance_only", "ur"), roadmap.warnings_ur)
        self.assertIn(t("rm_warning_reqs_may_change", "ur"), roadmap.warnings_ur)

    def test_existing_matching_and_translation_parity_intact(self) -> None:
        schemes = load_schemes()
        self.assertEqual(len(schemes), 10)
        results = match_schemes(_profile(), schemes)
        self.assertEqual([r for r in results if r.status == MatchStatus.MAY_QUALIFY], [])
        self.assertTrue(all(r.status == MatchStatus.UNVERIFIED for r in results))

        missing = get_missing_keys()
        self.assertEqual(missing["missing_in_ur"], [])
        self.assertEqual(missing["missing_in_en"], [])


if __name__ == "__main__":
    unittest.main()
