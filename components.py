"""Reusable UI components for the Haq Dost Streamlit interface.

All visible copy is pulled from `texts.t()` so English and Urdu
translations remain centralized. No business logic or eligibility decisions
occur in this module.
"""

from __future__ import annotations

import base64
import html
from datetime import date
from pathlib import Path
from typing import Tuple

import streamlit as st

from models import MatchResult, MatchStatus, Scheme
from texts import t

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
HERO_IMAGE_PATH = ASSETS_DIR / "hero_family.jpg"


def _esc(value: object) -> str:
    """Safely HTML-escape text interpolated into custom HTML blocks."""
    return html.escape(str(value), quote=True)


def _load_hero_image_data_uri() -> str:
    if not HERO_IMAGE_PATH.exists():
        return ""
    encoded = base64.b64encode(HERO_IMAGE_PATH.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def _is_scheme_closed(scheme: Scheme) -> bool:
    """Return True only when a verified scheme has an explicit past ISO deadline."""
    if not scheme.verified or not scheme.deadline:
        return False
    try:
        parsed = date.fromisoformat(scheme.deadline.strip())
    except ValueError:
        return False
    return parsed < date.today()


def get_status_presentation(res: MatchResult, language: str) -> Tuple[str, str, str]:
    """Map a MatchResult to `(label, badge_css_class, border_css_class)`.

    Status color mapping:
    - Green  : You may qualify (`MAY_QUALIFY`)
    - Yellow : Worth checking with the office (`UNVERIFIED`, explicitly flagged)
    - Blue   : More information needed (`NEEDS_MORE_INFO`)
    - Gray   : This round is closed (verified scheme with past ISO deadline)
    - Red    : Not a match (`DOES_NOT_MATCH`)
    """
    if _is_scheme_closed(res.scheme):
        return (
            t("status_closed", language),
            "hd-status-gray",
            "hd-border-gray",
        )
    if res.status == MatchStatus.MAY_QUALIFY:
        return (
            t("status_may_qualify", language),
            "hd-status-green",
            "hd-border-green",
        )
    if res.status == MatchStatus.NEEDS_MORE_INFO:
        return (
            t("status_needs_info", language),
            "hd-status-blue",
            "hd-border-blue",
        )
    if res.status == MatchStatus.DOES_NOT_MATCH:
        return (
            t("status_does_not_match", language),
            "hd-status-red",
            "hd-border-red",
        )
    return (
        t("status_worth_checking", language),
        "hd-status-yellow",
        "hd-border-yellow",
    )


def navigate_to(page: str, mode: str | None = None) -> None:
    """Update session state to switch pages (and optionally input mode)."""
    st.session_state["page"] = page
    if mode is not None:
        st.session_state["input_mode"] = mode


def render_navbar(language: str, active_page: str) -> None:
    """Render top brand bar with working navigation, language switch, and CTA."""
    cols = st.columns([2.75, 0.85, 1.35, 1.35, 0.9, 0.95, 1.25], vertical_alignment="center")

    with cols[0]:
        logo_initials = "حق" if language == "ur" else "HD"
        st.markdown(
            f"""
            <div class="hd-nav-brand">
                <div class="hd-logo-mark">{_esc(logo_initials)}</div>
                <div class="hd-brand-text">
                    <span class="hd-brand-title">{_esc(t('brand_upper', language))}</span>
                    <span class="hd-brand-sub">{_esc(t('brand_tagline', language))}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    nav_items = [
        (cols[1], "home", "nav_home"),
        (cols[2], "find", "nav_find"),
        (cols[3], "how", "nav_how"),
        (cols[4], "about", "nav_about"),
    ]
    for col, target_page, label_key in nav_items:
        with col:
            if st.button(
                t(label_key, language),
                key=f"nav_{target_page}",
                type="tertiary",
                use_container_width=True,
            ):
                navigate_to(target_page)
                st.rerun()

    with cols[5]:
        switch_label = (
            t("lang_switch_to_en", language)
            if language == "ur"
            else t("lang_switch_to_ur", language)
        )
        if st.button(switch_label, key="nav_lang_switch", use_container_width=True):
            st.session_state["language"] = "en" if language == "ur" else "ur"
            st.rerun()

    with cols[6]:
        if st.button(
            t("nav_get_started", language),
            key="nav_get_started",
            type="primary",
            use_container_width=True,
        ):
            navigate_to("find", mode="manual")
            st.rerun()

    st.markdown('<hr class="hd-nav-divider" />', unsafe_allow_html=True)


def render_hero(language: str) -> None:
    """Render the landing hero section with Pakistani family editorial visual."""
    left, right = st.columns([1.15, 1.0], gap="large", vertical_alignment="center")

    with left:
        st.markdown(
            f"""
            <span class="hd-eyebrow">{_esc(t('hero_eyebrow', language))}</span>
            <h1 class="hd-hero-title">{_esc(t('hero_heading', language))}</h1>
            <p class="hd-hero-subtitle">{_esc(t('hero_subtitle', language))}</p>
            """,
            unsafe_allow_html=True,
        )

        cta1, cta2, _ = st.columns([1.15, 1.15, 0.8])
        with cta1:
            if st.button(
                t("hero_cta_primary", language),
                key="hero_find_cta",
                type="primary",
                use_container_width=True,
            ):
                navigate_to("find")
                st.rerun()
        with cta2:
            if st.button(
                t("hero_cta_secondary", language),
                key="hero_how_cta",
                use_container_width=True,
            ):
                navigate_to("how")
                st.rerun()

        if st.button(
            t("demo_btn_enter", language),
            key="hero_demo_cta",
            use_container_width=False,
        ):
            st.session_state["demo_mode_active"] = True
            navigate_to("find")
            st.rerun()

        st.markdown(
            f'<div class="hd-trust-strip">{_esc(t("hero_trust_note", language))}</div>',
            unsafe_allow_html=True,
        )

    with right:
        data_uri = _load_hero_image_data_uri()
        if data_uri:
            st.markdown(
                f"""
                <div class="hd-hero-frame">
                    <img src="{data_uri}" alt="{_esc(t('hero_image_alt', language))}" />
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_feature_cards(language: str) -> None:
    """Render the three core value proposition cards beneath the hero."""
    st.markdown(
        f"""
        <div class="hd-section-head">
            <h2>{_esc(t('features_heading', language))}</h2>
            <p>{_esc(t('features_subtitle', language))}</p>
            <div class="hd-accent-bar"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    items = [
        ("01", "feat_1_title", "feat_1_desc"),
        ("02", "feat_2_title", "feat_2_desc"),
        ("03", "feat_3_title", "feat_3_desc"),
    ]
    cols = st.columns(3, gap="medium")
    for col, (badge, title_key, desc_key) in zip(cols, items):
        with col:
            st.markdown(
                f"""
                <div class="hd-card">
                    <div class="hd-icon-badge">{_esc(badge)}</div>
                    <h3>{_esc(t(title_key, language))}</h3>
                    <p>{_esc(t(desc_key, language))}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_how_it_works(language: str) -> None:
    """Render the four-step user journey and clear non-submission disclaimer."""
    st.markdown(
        f"""
        <div class="hd-section-head">
            <h2>{_esc(t('how_heading', language))}</h2>
            <p>{_esc(t('how_subtitle', language))}</p>
            <div class="hd-accent-bar"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    steps = [
        ("step_1_num", "step_1_title", "step_1_desc"),
        ("step_2_num", "step_2_title", "step_2_desc"),
        ("step_3_num", "step_3_title", "step_3_desc"),
        ("step_4_num", "step_4_title", "step_4_desc"),
    ]
    cols = st.columns(4, gap="medium")
    for col, (num_key, title_key, desc_key) in zip(cols, steps):
        with col:
            st.markdown(
                f"""
                <div class="hd-card">
                    <span class="hd-step-num">{_esc(t(num_key, language))}</span>
                    <h3>{_esc(t(title_key, language))}</h3>
                    <p>{_esc(t(desc_key, language))}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown(
        f"""
        <div class="hd-callout hd-callout-gold">
            <strong>{_esc(t('how_disclaimer_title', language))}</strong>
            <p>{_esc(t('how_disclaimer', language))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_about_section(language: str) -> None:
    """Render platform mission, privacy, rule transparency, and contact details."""
    st.markdown(
        f"""
        <div class="hd-section-head">
            <h2>{_esc(t('about_heading', language))}</h2>
            <p>{_esc(t('about_subtitle', language))}</p>
            <div class="hd-accent-bar"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cards = [
        ("about_mission_title", "about_mission_desc"),
        ("about_privacy_title", "about_privacy_desc"),
        ("about_rules_title", "about_rules_desc"),
        ("about_honesty_title", "about_honesty_desc"),
    ]
    row1 = st.columns(2, gap="medium")
    row2 = st.columns(2, gap="medium")
    for col, (title_key, desc_key) in zip(row1 + row2, cards):
        with col:
            st.markdown(
                f"""
                <div class="hd-card hd-card-about" style="margin-bottom: 1rem;">
                    <h3>{_esc(t(title_key, language))}</h3>
                    <p>{_esc(t(desc_key, language))}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown(
        f"""
        <div class="hd-callout">
            <strong>{_esc(t('about_contact_title', language))}</strong>
            <p>{_esc(t('about_contact_desc', language))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status_legend(language: str) -> None:
    """Render compact color guide for all five scheme card statuses."""
    legend_items = [
        ("hd-status-green", t("status_may_qualify", language)),
        ("hd-status-yellow", t("status_worth_checking", language)),
        ("hd-status-blue", t("status_needs_info", language)),
        ("hd-status-gray", t("status_closed", language)),
        ("hd-status-red", t("status_does_not_match", language)),
    ]
    chips = "".join(
        f'<span class="hd-status-badge {cls}">{_esc(label)}</span>'
        for cls, label in legend_items
    )
    st.markdown(
        f'<div class="hd-legend"><strong style="font-size:0.84rem;color:#52635D;">'
        f'{_esc(t("card_status_legend_title", language))}:</strong> {chips}</div>',
        unsafe_allow_html=True,
    )


def render_scheme_card(res: MatchResult, language: str, expanded: bool = False) -> None:
    """Render a reusable scheme card with distinct status styling and rule breakdown."""
    scheme = res.scheme
    name = scheme.name_ur if language == "ur" else scheme.name_en
    summary = scheme.summary_ur if language == "ur" else scheme.summary_en
    category_label = t(f"cat_{scheme.category.value}", language)
    scope_label = (
        t("res_card_scope_federal", language)
        if scheme.level == "federal" or scheme.province == "all"
        else ", ".join(t(f"province_{p}", language, fallback=p) for p in (scheme.provinces or [scheme.province]))
    )
    ver_label = t(f"res_ver_{scheme.verification_status.value}", language)
    status_label, badge_cls, border_cls = get_status_presentation(res, language)

    docs_preview_items = [
        (d.name_ur if language == "ur" else d.name_en)
        for d in scheme.required_documents[:2]
    ]
    if docs_preview_items:
        docs_preview_text = " · ".join(docs_preview_items)
        if len(scheme.required_documents) > 2:
            docs_preview_text += f" (+{len(scheme.required_documents) - 2})"
    else:
        docs_preview_text = t("no_documents_listed", language)

    department_html = (
        f'<div class="hd-scheme-sub"><strong>{_esc(t("res_card_department", language))}:</strong> '
        f'{_esc(scheme.department)}</div>'
        if scheme.department
        else ""
    )

    unverified_html = ""
    if not scheme.verified:
        unverified_html = (
            f'<div class="hd-scheme-sub" style="color:#8A5A00;font-weight:600;">'
            f'{_esc(t("card_unverified_tag", language))}</div>'
        )

    arrow = "&larr;" if language == "ur" else "&rarr;"
    links_parts = []
    if scheme.source_url and scheme.source_url.startswith("https://"):
        links_parts.append(
            f'<a class="hd-source-link hd-ltr-token" href="{_esc(scheme.source_url)}" '
            f'target="_blank" rel="noopener noreferrer">'
            f'{_esc(t("res_card_source_link", language))} {arrow}</a>'
        )
    else:
        links_parts.append(f'<span class="hd-scheme-sub">{_esc(t("card_no_source", language))}</span>')

    if scheme.application_url and scheme.application_url.startswith("https://"):
        links_parts.append(
            f'<a class="hd-source-link hd-ltr-token" style="margin-inline-start:1rem;" '
            f'href="{_esc(scheme.application_url)}" target="_blank" rel="noopener noreferrer">'
            f'{_esc(t("res_card_apply_link", language))} {arrow}</a>'
        )
    else:
        links_parts.append(
            f'<span class="hd-scheme-sub" style="margin-inline-start:0.85rem;">'
            f'{_esc(t("res_card_no_apply_link", language))}</span>'
        )

    st.markdown(
        f"""
        <div class="hd-scheme-card {border_cls}">
            <div class="hd-scheme-header">
                <p class="hd-scheme-title">{_esc(name)}</p>
                <span class="hd-status-badge {badge_cls}">{_esc(status_label)}</span>
            </div>
            <div class="hd-scheme-meta">
                <span class="hd-chip">{_esc(category_label)}</span>
                <span class="hd-chip">{_esc(t('res_card_scope', language))}: {_esc(scope_label)}</span>
                <span class="hd-chip">{_esc(t('res_card_ver_status', language))}: {_esc(ver_label)}</span>
            </div>
            {department_html}
            <p class="hd-scheme-desc">{_esc(summary)}</p>
            <div class="hd-scheme-sub"><strong>{_esc(t('card_docs_preview', language))}:</strong> {_esc(docs_preview_text)}</div>
            {unverified_html}
            <div style="margin-top:0.35rem;">{"".join(links_parts)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander(t("card_view_details", language), expanded=expanded):
        if scheme.verification_note:
            st.caption(f"**{t('res_limitations_label', language)}:** {scheme.verification_note}")
        if scheme.application_status.value == "unknown":
            st.caption(t("res_app_status_unknown", language))
        if scheme.verified and scheme.deadline:
            st.write(f"**{t('card_deadline_label', language)}:** {scheme.deadline}")
        if scheme.verified and scheme.stipend_amount_pkr is not None:
            st.write(f"**{t('card_stipend_label', language)}:** {scheme.stipend_amount_pkr:,}")

        reasons_ok = res.matched_reasons_ur if language == "ur" else res.matched_reasons_en
        reasons_bad = res.unmet_reasons_ur if language == "ur" else res.unmet_reasons_en

        if res.rule_evaluations:
            st.markdown(f"**{t('res_rules_heading', language)}**")
            outcome_meta = {
                "passed": (t("res_rule_passed_label", language), t("res_rule_passed_simple", language), "hd-status-green"),
                "failed": (t("res_rule_failed_label", language), t("res_rule_failed_simple", language), "hd-status-red"),
                "unknown": (t("res_rule_unknown_label", language), t("res_rule_unknown_simple", language), "hd-status-blue"),
                "not_applicable": (t("res_rule_na_label", language), t("res_rule_na_simple", language), "hd-status-gray"),
            }
            for ev in res.rule_evaluations:
                label_txt, simple_txt, cls = outcome_meta[ev.outcome.value]
                exp = ev.explanation_ur if language == "ur" else ev.explanation_en
                ev_link = (
                    f' · <a class="hd-source-link hd-ltr-token" href="{_esc(ev.evidence_url)}" '
                    f'target="_blank" rel="noopener noreferrer">{_esc(t("res_rule_evidence_label", language))}</a>'
                    if ev.evidence_url and ev.evidence_url.startswith("https://")
                    else ""
                )
                st.markdown(
                    f"""
                    <div class="hd-rule-row">
                        <div class="hd-rule-head">
                            <span class="hd-rule-title">{_esc(ev.rule_name)}</span>
                            <span class="hd-status-badge {cls}">{_esc(label_txt)}</span>
                        </div>
                        <p class="hd-rule-body">{_esc(exp)} <span style="color:#52635D;">({_esc(simple_txt)})</span></p>
                        <p class="hd-scheme-sub"><strong>{_esc(t('res_rule_condition_label', language))}:</strong> <span class="hd-ltr-token">{_esc(ev.required_condition)}</span>{ev_link}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            if reasons_ok:
                st.markdown(f"**{t('res_why_may_qualify', language)}**")
                for item in reasons_ok:
                    st.write(f"- {item}")
            if reasons_bad:
                st.markdown(f"**{t('card_unmet_label', language)}**")
                for item in reasons_bad:
                    st.write(f"- {item}")

        if res.missing_fields:
            localized_fields = [t(f"field_{f}", language, fallback=f) for f in res.missing_fields]
            st.caption(f"{t('card_missing_label', language)}: {', '.join(localized_fields)}")

        st.markdown(f"**{t('checklist_header', language)}**")
        if scheme.required_documents:
            for doc_item in scheme.required_documents:
                doc_name = doc_item.name_ur if language == "ur" else doc_item.name_en
                st.write(f"- [ ] {doc_name}")
        else:
            st.caption(t("no_documents_listed", language))


def render_footer(language: str) -> None:
    """Render the professional Haq Dost footer with official disclaimer."""
    st.markdown(
        f"""
        <div class="hd-footer">
            <div class="hd-footer-brand">{_esc(t('footer_brand', language))}</div>
            <div class="hd-footer-tag">{_esc(t('footer_tagline', language))}</div>
            <div class="hd-footer-links">
                <span>{_esc(t('footer_about', language))}</span>
                <span>{_esc(t('footer_how', language))}</span>
                <span>{_esc(t('footer_privacy', language))}</span>
                <span>{_esc(t('footer_contact', language))}</span>
            </div>
            <p class="hd-footer-disclaimer">{_esc(t('footer_disclaimer', language))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
