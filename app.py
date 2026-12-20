"""Modern bilingual Streamlit entry point for Haq Dost.

Modular architecture:
- `styles.py`     : Design tokens, responsive CSS, and Urdu RTL typography
- `components.py` : Top navbar, hero, feature cards, scheme cards, footer
- `assessment.py` : 4-stage Family Assessment (Tell Us, Check Details, Matches, Apply)
- `texts.py`      : Centralized English and Urdu translations (`t()`)
- `models.py`     : Pydantic schemas and CNIC safety validation
- `matcher.py`    : Deterministic Python eligibility rules and JSON loaders
- `llm.py`        : Secure Google Gemini API wrapper
- `agents.py`     : AI extraction/explanation orchestration with offline fallback
- `documents.py`  : ReportLab draft application summary PDF generator
"""

from __future__ import annotations

import html
import logging
from typing import Dict, List

import streamlit as st

import agents
from assessment import (
    ASSESSMENT_STAGES,
    ensure_assessment_state,
    render_apply_stage,
    render_check_details_stage,
    render_progress_indicator,
    render_tell_us_stage,
)
from components import (
    navigate_to,
    render_about_section,
    render_feature_cards,
    render_footer,
    render_hero,
    render_how_it_works,
    render_navbar,
)
from documents import generate_draft_pdf
from matcher import load_schemes
from results import render_results_stage
from styles import inject_theme
from texts import normalize_language, t


_LOGGER = logging.getLogger("haq_dost")
_VALID_PAGES = frozenset({"home", "find", "how", "about"})


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def _render_find_schemes_page(language: str) -> None:
    """Render the 4-stage Family Assessment experience."""
    ensure_assessment_state(st.session_state)
    try:
        schemes = load_schemes()
    except (OSError, ValueError) as exc:
        _LOGGER.warning("Scheme dataset load failed: %s", type(exc).__name__)
        st.error(t("res_data_load_error", language))
        return
    active_stage: str = st.session_state.get("assessment_stage", "tell_us")
    if active_stage not in ASSESSMENT_STAGES:
        active_stage = "tell_us"
        st.session_state["assessment_stage"] = active_stage

    st.markdown(
        f"""
        <div class="hd-dash-banner">
            <h1>{_esc(t('dash_welcome', language))}</h1>
            <p>{_esc(t('dash_subtitle', language))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_progress_indicator(active_stage, language)

    if active_stage == "check_details":
        render_check_details_stage(language, schemes)
    elif active_stage == "matches":
        saved_profile = st.session_state.get("last_profile")
        saved_results = st.session_state.get("last_results")
        if saved_profile is None or saved_results is None:
            st.session_state["assessment_stage"] = "tell_us"
            st.rerun()
            return
        render_results_stage(saved_profile, saved_results, schemes, language, generate_draft_pdf)
    elif active_stage == "apply":
        render_apply_stage(language, generate_draft_pdf)
    else:
        render_tell_us_stage(
            language,
            on_back_home=lambda: (navigate_to("home"), st.rerun()),
        )


def main() -> None:
    if "language" not in st.session_state:
        st.session_state["language"] = "en"
    if "page" not in st.session_state:
        st.session_state["page"] = "home"
    if "input_mode" not in st.session_state:
        st.session_state["input_mode"] = "manual"

    language: str = normalize_language(st.session_state["language"])
    st.session_state["language"] = language
    raw_page = st.session_state.get("page", "home")
    active_page: str = raw_page if raw_page in _VALID_PAGES else "home"
    st.session_state["page"] = active_page

    st.set_page_config(
        page_title=t("page_title", language),
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    inject_theme(language, active_page)
    render_navbar(language, active_page)

    if active_page == "find":
        _render_find_schemes_page(language)
    elif active_page == "how":
        render_how_it_works(language)
        st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)
        b_left, _, b_right = st.columns([0.9, 2.5, 1.2])
        with b_left:
            if st.button(t("btn_back", language), key="how_back_btn", use_container_width=True):
                navigate_to("home")
                st.rerun()
        with b_right:
            if st.button(
                t("hero_cta_primary", language),
                key="how_page_cta",
                type="primary",
                use_container_width=True,
            ):
                navigate_to("find")
                st.rerun()
    elif active_page == "about":
        render_about_section(language)
        st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)
        b_left, _, b_right = st.columns([0.9, 2.5, 1.2])
        with b_left:
            if st.button(t("btn_back", language), key="about_back_btn", use_container_width=True):
                navigate_to("home")
                st.rerun()
        with b_right:
            if st.button(
                t("btn_next", language),
                key="about_next_btn",
                type="primary",
                use_container_width=True,
            ):
                navigate_to("find")
                st.rerun()
    else:
        render_hero(language)
        render_feature_cards(language)
        render_how_it_works(language)

    render_footer(language)


if __name__ == "__main__":
    main()
