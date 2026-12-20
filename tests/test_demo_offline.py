"""Comprehensive unit & Streamlit AppTest suite for Prompt 14: Demo Family & Offline Fallback."""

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

import agents
from assessment import (
    default_assessment_state,
    enter_demo_mode,
    exit_demo_mode,
    has_real_user_assessment_data,
    load_demo_family_into_state,
)
from documents import generate_draft_pdf, generate_scheme_pdf
from llm import LLMTimeoutError, LLMUnavailableError
from matcher import load_demo_families, load_schemes, match_schemes
from models import MatchStatus, Province, RoadmapStage
from roadmap import generate_application_roadmap
from texts import get_missing_keys, t

CNIC_RE = re.compile(r"\b\d{5}-\d{7}-\d\b")


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    parts: list[str] = [pdf_bytes.decode("latin-1", errors="ignore")]
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\n?endstream", pdf_bytes, re.DOTALL):
        raw = match.group(1).strip()
        if raw.endswith(b"~>") and not raw.startswith(b"<~"):
            try:
                parts.append(
                    zlib.decompress(base64.a85decode(raw[:-2], adobe=False)).decode(
                        "latin-1", errors="ignore"
                    )
                )
                continue
            except Exception:
                pass
        try:
            parts.append(zlib.decompress(raw).decode("latin-1", errors="ignore"))
        except zlib.error:
            parts.append(raw.decode("latin-1", errors="ignore"))
    return "\n".join(parts)


class TestDemoProfilesAndIsolation(unittest.TestCase):
    def test_01_all_four_demo_profiles_load_correctly(self) -> None:
        families = load_demo_families()
        self.assertGreaterEqual(len(families), 4)
        ids = {f.id for f in families}
        self.assertIn("demo_family_low_income_rural", ids)
        self.assertIn("demo_family_sindh_widow", ids)
        self.assertIn("demo_family_punjab_student", ids)
        self.assertIn("demo_family_kp_disability", ids)
        for fam in families:
            self.assertTrue(fam.is_demo)
            self.assertTrue(fam.label_en.strip())
            self.assertTrue(fam.label_ur.strip())
            self.assertTrue(fam.description_en.strip())
            self.assertTrue(fam.description_ur.strip())

    def test_02_demo_profiles_contain_fictional_data_only(self) -> None:
        for fam in load_demo_families():
            raw = fam.model_dump_json()
            self.assertIsNone(CNIC_RE.search(raw))
            self.assertIn("DEMO DATA", fam.label_en.upper())
            self.assertIn("نمونہ ڈیٹا", fam.label_ur)
            for member in fam.profile.members:
                if member.name:
                    self.assertTrue(member.name.startswith("Demo"))

    def test_03_switching_demo_profiles_resets_previous_data(self) -> None:
        families = load_demo_families()
        state = default_assessment_state()
        state["language"] = "ur"

        load_demo_family_into_state(state, families[0])
        state["roadmap_progress"]["s1"] = RoadmapStage.READY_TO_APPLY.value
        state["roadmap_doc_status"]["d1"] = "ready"
        state["generated_scheme_pdf"] = {"bytes": b"%PDF-demo"}

        # Switch to a different demo family
        load_demo_family_into_state(state, families[2])
        self.assertTrue(state["demo_mode_active"])
        self.assertEqual(state["applied_demo_id"], families[2].id)
        self.assertEqual(state["form_province"], families[2].profile.province.value)
        self.assertEqual(state["roadmap_progress"], {})
        self.assertEqual(state["roadmap_doc_status"], {})
        self.assertIsNone(state["generated_scheme_pdf"])
        self.assertEqual(state["language"], "ur")

    def test_04_exiting_demo_mode_clears_demo_specific_state(self) -> None:
        families = load_demo_families()
        state = default_assessment_state()
        state["language"] = "en"
        load_demo_family_into_state(state, families[1])
        state["roadmap_progress"]["x"] = RoadmapStage.PREPARING_DOCUMENTS.value

        exit_demo_mode(state)
        self.assertFalse(state["demo_mode_active"])
        self.assertIsNone(state["selected_demo_id"])
        self.assertIsNone(state["applied_demo_id"])
        self.assertEqual(state["form_province"], Province.UNKNOWN.value)
        self.assertEqual(state["form_district"], "")
        self.assertEqual(state["assessment_members"], [])
        self.assertEqual(state["roadmap_progress"], {})
        self.assertTrue(state["demo_exited_banner"])
        self.assertEqual(state["language"], "en")

    def test_05_real_user_data_not_accidentally_overwritten_in_ui(self) -> None:
        state = default_assessment_state()
        self.assertFalse(has_real_user_assessment_data(state))
        state["form_province"] = Province.SINDH.value
        state["form_district"] = "Sukkur"
        self.assertTrue(has_real_user_assessment_data(state))

        # In AppTest UI, clicking Load Demo with real user data MUST ask for confirmation first
        at = AppTest.from_file(str(APP_DIR / "app.py")).run()
        at.session_state["page"] = "find"
        at.session_state["assessment_stage"] = "tell_us"
        at.session_state["form_province"] = Province.SINDH.value
        at.session_state["form_district"] = "Sukkur"
        at.run()

        enter_btn = next(b for b in at.button if b.key == "enter_demo_mode_btn")
        enter_btn.click().run()
        load_btn = next(b for b in at.button if b.key == "load_demo_btn")
        load_btn.click().run()

        # Real data is still intact pending explicit confirmation
        self.assertEqual(at.session_state["form_district"], "Sukkur")
        self.assertIsNotNone(at.session_state["confirm_demo_overwrite_id"])
        self.assertTrue(any(t("demo_overwrite_warning", "en") in w.value for w in at.warning))


class TestOfflineFallbackSystem(unittest.TestCase):
    def test_06_07_08_missing_key_timeout_and_network_error_fallbacks(self) -> None:
        fam = load_demo_families()[0]
        schemes = load_schemes()
        results = match_schemes(fam.profile, schemes)

        class _NoKeyClient:
            def is_available(self) -> bool:
                return False

        class _TimeoutClient:
            def is_available(self) -> bool:
                return True

            def generate_structured(self, **kwargs):
                raise LLMTimeoutError("Simulated timeout")

        class _NetworkClient:
            def is_available(self) -> bool:
                return True

            def generate_structured(self, **kwargs):
                raise LLMUnavailableError("Simulated network disconnection")

        for fake_client in (_NoKeyClient(), _TimeoutClient(), _NetworkClient()):
            expl = agents.explain_results(fam.profile, results, language="en", client=fake_client)
            self.assertEqual(expl.language, "en")
            self.assertTrue(expl.summary.strip())
            # Offline fallback never claims AI succeeded or invented matches
            self.assertNotIn("Gemini AI analyzed", expl.summary)

    def test_09_10_11_offline_matching_roadmap_and_pdf_generation(self) -> None:
        fam = load_demo_families()[2]  # Punjab student demo
        schemes = load_schemes()
        with patch.object(agents, "is_ai_available", return_value=False):
            results = match_schemes(fam.profile, schemes)
            self.assertEqual(len(results), 10)
            # 14. Existing eligibility logic remains unchanged (0 MAY_QUALIFY on current dataset)
            self.assertEqual([r for r in results if r.status == MatchStatus.MAY_QUALIFY], [])

            roadmap = generate_application_roadmap(fam.profile, results[0].scheme, results[0])
            self.assertTrue(roadmap.is_informational_only)
            self.assertGreaterEqual(len(roadmap.steps), 1)
            self.assertGreaterEqual(len(roadmap.documents), 1)

            pdf = generate_scheme_pdf(
                profile=fam.profile,
                scheme=results[0].scheme,
                roadmap=roadmap,
                match_result=results[0],
                language="en",
                is_demo=True,
            )
            self.assertTrue(pdf.startswith(b"%PDF-"))
            self.assertIn(b"%%EOF", pdf[-128:])

    def test_13_demo_pdf_clearly_identified_as_demo(self) -> None:
        fam = load_demo_families()[0]
        scheme = load_schemes()[0]
        results = match_schemes(fam.profile, [scheme])

        scheme_pdf = generate_scheme_pdf(
            profile=fam.profile, scheme=scheme, match_result=results[0], language="en", is_demo=True
        )
        self.assertIn("DEMO DATA", _extract_pdf_text(scheme_pdf))

        draft_pdf = generate_draft_pdf(fam.profile, results, language="en", is_demo=True)
        self.assertIn("DEMO DATA", _extract_pdf_text(draft_pdf))

        # Non-demo PDF must NOT carry the demo banner
        real_pdf = generate_scheme_pdf(
            profile=fam.profile, scheme=scheme, match_result=results[0], language="en", is_demo=False
        )
        self.assertNotIn("DEMONSTRATION DOCUMENT ONLY", _extract_pdf_text(real_pdf))

    def test_12_english_urdu_translation_parity(self) -> None:
        missing = get_missing_keys()
        self.assertEqual(missing["missing_in_ur"], [])
        self.assertEqual(missing["missing_in_en"], [])


if __name__ == "__main__":
    unittest.main()
