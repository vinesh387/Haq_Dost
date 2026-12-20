"""Stage 3: Professional Scheme Matching Results experience for Haq Dost.

Sections:
A. Results overview (greeting, non-sensitive summary, honest counts)
B. Potential matches (`MAY_QUALIFY` only)
C. Needs more information (`NEEDS_MORE_INFO` only)
D. Not qualified (`DOES_NOT_MATCH`, respectful expandable section)
E. Informational government programmes (`UNVERIFIED` / `partially_verified`)
+ Plain-language explanation, draft PDF download, and profile/recheck actions.
"""

from __future__ import annotations

import html
from typing import Callable, Dict, List

import streamlit as st

import agents
from assessment import apply_profile_to_state, clear_assessment_state
from components import navigate_to, render_scheme_card, render_status_legend
from documents import generate_scheme_pdf, is_urdu_pdf_supported
from matcher import match_schemes
from models import (
    DocumentCategory,
    DocumentStatus,
    ExplanationResponse,
    FamilyProfile,
    MatchResult,
    MatchStatus,
    RoadmapStage,
    Scheme,
)
from roadmap import (
    ROADMAP_STAGE_ORDER,
    generate_application_roadmap,
    get_roadmap_status,
)
from texts import t
from validator import validate_family_profile


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def _get_cached_explanation(
    profile: FamilyProfile,
    results: List[MatchResult],
    language: str,
) -> ExplanationResponse:
    """Cache explanations per `(language, profile)` to avoid duplicate AI calls."""
    cache: Dict[str, ExplanationResponse] = st.session_state.setdefault("explanation_cache", {})
    signature = f"{language}:{profile.model_dump_json(exclude={'preferred_language'})}"
    if signature not in cache:
        cache[signature] = agents.explain_results(profile, results, language=language)
    return cache[signature]


def partition_results(results: List[MatchResult]) -> Dict[str, List[MatchResult]]:
    """Split match results strictly by deterministic MatchStatus."""
    return {
        "potential": [r for r in results if r.status == MatchStatus.MAY_QUALIFY],
        "more_info": [r for r in results if r.status == MatchStatus.NEEDS_MORE_INFO],
        "not_qualified": [r for r in results if r.status == MatchStatus.DOES_NOT_MATCH],
        "informational": [r for r in results if r.status == MatchStatus.UNVERIFIED],
    }


def _render_roadmap_panel(
    profile: FamilyProfile,
    res: MatchResult,
    language: str,
) -> None:
    """Render the interactive personalized Application Roadmap & Document Checklist."""
    scheme = res.scheme
    progress_map: Dict[str, str] = st.session_state.setdefault("roadmap_progress", {})
    doc_state_map: Dict[str, str] = st.session_state.setdefault("roadmap_doc_status", {})

    saved_stage_val = progress_map.get(scheme.id, RoadmapStage.REVIEWING.value)
    try:
        current_stage = RoadmapStage(saved_stage_val)
    except ValueError:
        current_stage = RoadmapStage.REVIEWING

    roadmap = generate_application_roadmap(
        profile=profile,
        scheme=scheme,
        match_result=res,
        current_stage=current_stage,
    )

    name = roadmap.scheme_name_ur if language == "ur" else roadmap.scheme_name_en
    scope = roadmap.scope_label_ur if language == "ur" else roadmap.scope_label_en
    summary = roadmap.summary_ur if language == "ur" else roadmap.summary_en
    method = roadmap.application_method_ur if language == "ur" else roadmap.application_method_en
    contact = roadmap.office_contact_ur if language == "ur" else roadmap.office_contact_en
    deadline_note = roadmap.deadline_note_ur if language == "ur" else roadmap.deadline_note_en
    warnings = roadmap.warnings_ur if language == "ur" else roadmap.warnings_en
    unverified_notes = (
        roadmap.unverified_notes_ur if language == "ur" else roadmap.unverified_notes_en
    )
    panel_cls = "hd-roadmap-panel hd-roadmap-panel-gold" if roadmap.is_informational_only else "hd-roadmap-panel"
    ver_label = t(f"res_ver_{roadmap.verification_status.value}", language)

    st.markdown("---")
    hdr_col, close_col = st.columns([3.4, 1.0], vertical_alignment="center")
    with hdr_col:
        st.markdown(f"## {t('rm_heading', language)}: {name}")
        st.caption(t("rm_subtitle", language))
    with close_col:
        if st.button(
            t("rm_btn_close", language),
            key=f"rm_close_{scheme.id}",
            use_container_width=True,
        ):
            st.session_state["selected_roadmap_scheme_id"] = None
            st.rerun()

    # Informational-only vs Verified preparation banner
    if roadmap.is_informational_only:
        st.warning(t("rm_info_only_banner", language))
    else:
        st.info(t("rm_verified_banner", language))

    # Overview metadata card
    arrow = "&larr;" if language == "ur" else "&rarr;"
    if roadmap.official_application_url and roadmap.is_valid_official_url:
        cls_label = t(f"rm_url_cls_{roadmap.application_url_classification.value}", language)
        portal_html = (
            f'<a class="hd-source-link hd-ltr-token" href="{_esc(roadmap.official_application_url)}" '
            f'target="_blank" rel="noopener noreferrer">'
            f'{_esc(roadmap.official_application_url)} {arrow}</a>'
            f' <span class="hd-chip" style="margin-inline-start:0.35rem;">{_esc(cls_label)}</span>'
        )
    else:
        portal_html = f'<span class="hd-scheme-sub">{_esc(t("rm_no_official_url", language))}</span>'

    dept_display = roadmap.department or t("rm_no_dept_listed", language)
    st.markdown(
        f"""
        <div class="{panel_cls}">
            <div class="hd-scheme-meta">
                <span class="hd-chip">{_esc(t('res_card_scope', language))}: {_esc(scope)}</span>
                <span class="hd-chip">{_esc(t('res_card_ver_status', language))}: {_esc(ver_label)}</span>
            </div>
            <p class="hd-scheme-desc">{_esc(summary)}</p>
            <div class="hd-review-grid">
                <div>
                    <div class="hd-review-label">{_esc(t('rm_label_department', language))}</div>
                    <div class="hd-review-value">{_esc(dept_display)}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('rm_label_method', language))}</div>
                    <div class="hd-review-value" style="font-weight:500;">{_esc(method)}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('rm_label_portal', language))}</div>
                    <div>{portal_html}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('rm_label_contact', language))}</div>
                    <div class="hd-review-value" style="font-weight:500;">{_esc(contact)}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('rm_label_deadline', language))}</div>
                    <div class="hd-review-value" style="font-weight:500;">{_esc(deadline_note)}</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if unverified_notes:
        st.markdown(f"**{t('rm_unverified_reqs_title', language)}**")
        for note in unverified_notes:
            st.write(f"- {note}")

    # Application Progress Tracker (6 manual stages)
    st.markdown(f"### {t('rm_tracker_heading', language)}")
    st.caption(t("rm_tracker_disclaimer", language))
    stage_options = [s.value for s in ROADMAP_STAGE_ORDER]
    selected_stage_val = st.selectbox(
        t("rm_tracker_select_label", language),
        options=stage_options,
        index=stage_options.index(current_stage.value),
        format_func=lambda v: t(f"rm_stage_{v}", language),
        key=f"rm_stage_select_{scheme.id}_{language}",
    )
    progress_map[scheme.id] = selected_stage_val
    stage_info = get_roadmap_status(RoadmapStage(selected_stage_val), language=language)
    active_idx = int(stage_info["step_number"]) - 1
    pills_html: List[str] = []
    for idx, stg in enumerate(ROADMAP_STAGE_ORDER):
        stg_label = t(f"rm_stage_{stg.value}", language)
        if idx < active_idx:
            cls_name, marker = "hd-rm-stage-pill hd-rm-stage-done", "✓"
        elif idx == active_idx:
            cls_name, marker = "hd-rm-stage-pill hd-rm-stage-active", "●"
        else:
            cls_name, marker = "hd-rm-stage-pill", "○"
        pills_html.append(
            f'<div class="{cls_name}"><span>{marker}</span><span>{_esc(stg_label)}</span></div>'
        )
    st.markdown(
        f"""
        <div class="hd-rm-stages">{"".join(pills_html)}</div>
        <div class="hd-scheme-sub"><strong>{_esc(stage_info['summary'])}</strong></div>
        <div class="hd-roadmap-progress-track">
            <div class="hd-roadmap-progress-fill" style="width:{stage_info['percent']}%;"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Document Checklist (separated strictly by verification category)
    st.markdown(f"### {t('rm_docs_heading', language)}")
    st.caption(t("rm_docs_privacy_note", language))
    if not roadmap.documents:
        st.info(t("rm_docs_empty", language))
    else:
        status_options = [s.value for s in DocumentStatus]
        ready_count = sum(
            1
            for doc in roadmap.documents
            if doc_state_map.get(doc.id, DocumentStatus.NOT_STARTED.value) == DocumentStatus.READY.value
        )
        st.caption(
            t("rm_doc_summary", language).format(ready=ready_count, total=len(roadmap.documents))
        )

        categories = [
            (DocumentCategory.CONFIRMED_REQUIRED, "rm_doc_cat_confirmed_required", "hd-status-green"),
            (DocumentCategory.NEEDS_CONFIRMATION, "rm_doc_cat_needs_confirmation", "hd-status-yellow"),
            (DocumentCategory.MAY_BE_REQUESTED, "rm_doc_cat_may_be_requested", "hd-status-blue"),
        ]
        for cat, cat_title_key, badge_cls in categories:
            cat_docs = [d for d in roadmap.documents if d.category == cat]
            if not cat_docs:
                continue
            st.markdown(
                f'<div style="margin:0.65rem 0 0.35rem 0;">'
                f'<span class="hd-status-badge {badge_cls}">{_esc(t(cat_title_key, language))}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
            for doc in cat_docs:
                doc_name = doc.name_ur if language == "ur" else doc.name_en
                doc_note = doc.notes_ur if language == "ur" else doc.notes_en
                d1, d2 = st.columns([2.6, 1.3], vertical_alignment="center")
                with d1:
                    st.write(f"**{doc_name}**")
                    if doc_note:
                        st.caption(doc_note)
                with d2:
                    cur_status = doc_state_map.get(doc.id, DocumentStatus.NOT_STARTED.value)
                    if cur_status not in status_options:
                        cur_status = DocumentStatus.NOT_STARTED.value
                    new_status = st.selectbox(
                        t("rm_doc_status_label", language),
                        options=status_options,
                        index=status_options.index(cur_status),
                        format_func=lambda v: t(f"rm_doc_status_{v}", language),
                        label_visibility="collapsed",
                        key=f"rm_doc_{doc.id}_{language}",
                    )
                    doc_state_map[doc.id] = new_status

    # Step-by-Step Application Guidance
    st.markdown(f"### {t('rm_steps_heading', language)}")
    for step in roadmap.steps:
        step_title = step.title_ur if language == "ur" else step.title_en
        step_instr = step.instruction_ur if language == "ur" else step.instruction_en
        badge_text = t("rm_step_badge_verified", language) if step.is_verified else t("rm_step_badge_general", language)
        badge_class = "hd-status-green" if step.is_verified else "hd-status-gray"
        st.markdown(
            f"""
            <div class="hd-roadmap-step">
                <div class="hd-roadmap-step-head">
                    <span class="hd-rule-title">{step.step_number}. {_esc(step_title)}</span>
                    <span class="hd-status-badge {badge_class}">{_esc(badge_text)}</span>
                </div>
                <p class="hd-rule-body">{_esc(step_instr)}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Important Warnings & Official Sources
    st.markdown(f"### {t('rm_warnings_heading', language)}")
    for warn in warnings:
        st.write(f"- {warn}")

    if roadmap.official_sources:
        st.markdown(f"**{t('rm_label_sources', language)}**")
        for src in roadmap.official_sources:
            st.markdown(
                f'- <a class="hd-source-link hd-ltr-token" href="{_esc(src.url)}" '
                f'target="_blank" rel="noopener noreferrer">{_esc(src.organization)} ({_esc(src.url)})</a>',
                unsafe_allow_html=True,
            )

    # Generate Personalized Preparation PDF (English LTR / Urdu RTL)
    st.markdown(f"### {t('pdf_rm_section_heading', language)}")
    st.caption(t("pdf_rm_section_sub", language))
    if language == "ur":
        if is_urdu_pdf_supported():
            st.caption(t("pdf_rm_urdu_active", language))
        else:
            st.caption(t("pdf_rm_urdu_fallback", language))

    gen_col, dl_col = st.columns([1.2, 1.4], vertical_alignment="center")
    with gen_col:
        if st.button(
            t("pdf_rm_btn_generate", language),
            key=f"rm_gen_pdf_{scheme.id}_{language}",
            type="primary",
            use_container_width=True,
        ):
            try:
                pdf_bytes = generate_scheme_pdf(
                    profile=profile,
                    scheme=scheme,
                    roadmap=roadmap,
                    match_result=res,
                    doc_status_map=doc_state_map,
                    current_stage=RoadmapStage(selected_stage_val),
                    language=language,
                    is_demo=bool(st.session_state.get("demo_mode_active", False)),
                )
                safe_slug = "".join(c if c.isalnum() or c in "-_" else "_" for c in scheme.id)
                filename = f"haq_dost_{safe_slug}_{language}.pdf"
                st.session_state["generated_scheme_pdf"] = {
                    "scheme_id": scheme.id,
                    "language": language,
                    "bytes": pdf_bytes,
                    "filename": filename,
                }
            except Exception:
                st.session_state["generated_scheme_pdf"] = None
                st.error(t("pdf_rm_error", language))

    cached_pdf = st.session_state.get("generated_scheme_pdf")
    is_matching_pdf = (
        isinstance(cached_pdf, dict)
        and cached_pdf.get("scheme_id") == scheme.id
        and cached_pdf.get("language") == language
        and isinstance(cached_pdf.get("bytes"), (bytes, bytearray))
        and len(cached_pdf["bytes"]) > 0
    )
    if is_matching_pdf:
        pdf_data: bytes = bytes(cached_pdf["bytes"])
        kb_size = max(1, round(len(pdf_data) / 1024))
        lang_label = "اردو (RTL)" if language == "ur" else "English (LTR)"
        with dl_col:
            st.download_button(
                t("pdf_rm_btn_download", language),
                data=pdf_data,
                file_name=cached_pdf["filename"],
                mime="application/pdf",
                key=f"rm_dl_pdf_{scheme.id}_{language}",
                use_container_width=True,
            )
        st.success(t("pdf_rm_success", language).format(kb=kb_size, lang=lang_label))
        with st.expander(t("pdf_rm_preview_heading", language), expanded=False):
            st.write(f"- **{t('pdf_rm_scheme_name', language)}:** {name}")
            st.write(f"- **{t('rm_docs_heading', language)}:** {len(roadmap.documents)}")
            st.write(f"- **{t('rm_steps_heading', language)}:** {len(roadmap.steps)}")
            st.write(f"- **{t('rm_tracker_heading', language)}:** {stage_info['summary']}")


def _render_card_with_roadmap_button(res: MatchResult, language: str, expanded: bool = False) -> None:
    """Render a scheme card paired with its 'View Application Roadmap' button."""
    render_scheme_card(res, language, expanded=expanded)
    if st.button(
        t("rm_btn_view", language),
        key=f"view_roadmap_{res.scheme.id}",
    ):
        st.session_state["selected_roadmap_scheme_id"] = res.scheme.id
        st.rerun()


def render_results_stage(
    profile: FamilyProfile,
    results: List[MatchResult],
    schemes: List[Scheme],
    language: str,
    generate_pdf_fn: Callable[..., bytes],
) -> None:
    """Render the complete, honest, bilingual Stage 3 results page."""
    buckets = partition_results(results)
    potential = buckets["potential"]
    more_info = buckets["more_info"]
    not_qualified = buckets["not_qualified"]
    informational = buckets["informational"]

    # A. Results Overview
    if st.session_state.get("demo_mode_active", False):
        st.warning(t("demo_mode_active_banner", language))
    if not agents.is_ai_available():
        st.caption(t("offline_fallback_banner", language))
    st.markdown(f"## {t('res_greeting', language)}")
    st.caption(t("res_greeting_sub", language))
    st.caption(t("deterministic_badge", language))

    if st.session_state.pop("res_rechecked_banner", False):
        st.success(t("res_rechecked_msg", language))

    # Non-sensitive family profile summary (NO CNIC, bank, or passwords)
    location_parts = [
        p
        for p in (
            profile.city,
            profile.district,
            t(f"province_{profile.province.value}", language),
            t(f"area_{profile.area_type.value}", language),
        )
        if p
    ]
    income_display = (
        f"PKR {profile.monthly_income_pkr:,}"
        if profile.monthly_income_pkr is not None
        else t("opt_not_sure", language)
    )
    st.markdown(
        f"""
        <div class="hd-review-card">
            <div class="hd-review-card-title">{_esc(t('res_profile_summary_title', language))}</div>
            <div class="hd-review-grid">
                <div>
                    <div class="hd-review-label">{_esc(t('review_location_label', language))}</div>
                    <div class="hd-review-value">{_esc(', '.join(location_parts))}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('review_size_label', language))}</div>
                    <div class="hd-review-value">{_esc(profile.household_size or t('opt_not_sure', language))}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('review_income_label', language))}</div>
                    <div class="hd-review-value"><span class="hd-ltr-token">{_esc(income_display)}</span></div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Honest overview counts (never fabricated)
    st.markdown(
        f"""
        <div class="hd-stat-grid">
            <div class="hd-stat-card">
                <p class="hd-stat-num">{len(results)}</p>
                <p class="hd-stat-label">{_esc(t('res_stat_evaluated', language))}</p>
            </div>
            <div class="hd-stat-card">
                <p class="hd-stat-num">{len(potential)}</p>
                <p class="hd-stat-label">{_esc(t('res_stat_potential', language))}</p>
            </div>
            <div class="hd-stat-card hd-stat-card-blue">
                <p class="hd-stat-num">{len(more_info)}</p>
                <p class="hd-stat-label">{_esc(t('res_stat_more_info', language))}</p>
            </div>
            <div class="hd-stat-card hd-stat-card-gold">
                <p class="hd-stat-num">{len(informational)}</p>
                <p class="hd-stat-label">{_esc(t('res_stat_informational', language))}</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_status_legend(language)

    # B. Potential Matches (MAY_QUALIFY only!)
    st.markdown(f"### {t('res_sec_potential_title', language)}")
    st.caption(t("res_sec_potential_sub", language))
    if potential:
        for res in potential:
            _render_card_with_roadmap_button(res, language, expanded=True)
    else:
        st.markdown(
            f"""
            <div class="hd-callout hd-callout-gold">
                <strong>{_esc(t('res_sec_potential_title', language))}</strong>
                <p>{_esc(t('res_sec_potential_empty', language))}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # C. Needs More Information (NEEDS_MORE_INFO only)
    if more_info:
        st.markdown(f"### {t('res_sec_more_info_title', language)}")
        st.caption(t("res_sec_more_info_sub", language))
        for res in more_info:
            _render_card_with_roadmap_button(res, language, expanded=False)

    # D. Not Qualified (DOES_NOT_MATCH — respectful expandable section)
    if not_qualified:
        with st.expander(
            f"{t('res_sec_not_qualified_title', language)} ({len(not_qualified)})",
            expanded=False,
        ):
            st.caption(t("res_sec_not_qualified_sub", language))
            for res in not_qualified:
                _render_card_with_roadmap_button(res, language, expanded=False)

    # E. Informational Government Programmes (partially_verified / unverified)
    if informational:
        st.markdown(f"### {t('res_sec_info_title', language)} ({len(informational)})")
        st.caption(t("res_sec_info_sub", language))
        for res in informational:
            _render_card_with_roadmap_button(res, language, expanded=False)

    # Interactive Application Roadmap panel (when user selects a scheme)
    selected_rm_id = st.session_state.get("selected_roadmap_scheme_id")
    if selected_rm_id:
        match_by_id = {r.scheme.id: r for r in results}
        selected_res = match_by_id.get(selected_rm_id)
        if selected_res is not None:
            _render_roadmap_panel(profile, selected_res, language)

    # Plain-language explanation & draft PDF
    explanation = _get_cached_explanation(profile, results, language=language)
    st.markdown(
        f"""
        <div class="hd-callout" style="margin-top:1.25rem;">
            <strong>{_esc(t('explanation_header', language))}</strong>
            <p>{_esc(explanation.summary)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    for step in explanation.next_steps:
        st.write(f"- {step}")
    st.caption(t("res_no_ai_disclaimer", language))

    pdf_bytes = generate_pdf_fn(
        profile,
        results,
        explanation=explanation.summary if language == "en" else "",
        language=language,
    )
    st.download_button(
        label=t("pdf_button", language),
        data=pdf_bytes,
        file_name=t("pdf_filename", language),
        mime="application/pdf",
        type="primary",
    )
    st.caption(t("pdf_note", language))
    if language == "ur":
        st.caption(t("pdf_urdu_font_note", language))

    # Action bar: Edit, Recheck, Return Home, New Assessment (with confirmation)
    st.markdown("---")
    a1, a2, a3, a4 = st.columns(4, gap="small")
    with a1:
        if st.button(
            t("res_btn_edit_profile", language),
            key="res_edit_profile_btn",
            use_container_width=True,
        ):
            apply_profile_to_state(st.session_state, profile)
            st.session_state["assessment_stage"] = "tell_us"
            st.rerun()
    with a2:
        if st.button(
            t("res_btn_recheck", language),
            key="res_recheck_btn",
            use_container_width=True,
        ):
            report = validate_family_profile(profile, schemes=schemes)
            if report.is_valid:
                st.session_state["last_results"] = match_schemes(profile, schemes)
                st.session_state["res_rechecked_banner"] = True
                st.rerun()
            else:
                st.error(t("pval_blocked_matching", language))
    with a3:
        if st.button(
            t("res_btn_return_home", language),
            key="res_home_btn",
            use_container_width=True,
        ):
            navigate_to("home")
            st.rerun()
    with a4:
        if st.button(
            t("res_btn_new_assessment", language),
            key="res_new_assessment_btn",
            use_container_width=True,
        ):
            st.session_state["res_confirm_new_pending"] = True
            st.rerun()

    if st.session_state.get("res_confirm_new_pending", False):
        st.markdown(
            f"""
            <div class="hd-confirm-danger">
                <strong>{_esc(t('res_new_confirm_title', language))}</strong>
                <p>{_esc(t('res_new_confirm_body', language))}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        c1, c2, _ = st.columns([1.2, 1.0, 2.0])
        with c1:
            if st.button(
                t("res_new_confirm_yes", language),
                key="res_new_confirm_yes",
                type="primary",
                use_container_width=True,
            ):
                clear_assessment_state(st.session_state)
                st.session_state["res_confirm_new_pending"] = False
                st.rerun()
        with c2:
            if st.button(
                t("res_new_confirm_cancel", language),
                key="res_new_confirm_cancel",
                use_container_width=True,
            ):
                st.session_state["res_confirm_new_pending"] = False
                st.rerun()

    st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)
    b1, _, b2 = st.columns([1.3, 1.8, 1.3])
    with b1:
        if st.button(
            t("btn_back_review", language),
            key="matches_back_review_btn",
            use_container_width=True,
        ):
            st.session_state["assessment_stage"] = "check_details"
            st.rerun()
    with b2:
        if st.button(
            t("btn_next_apply", language),
            key="matches_next_apply_btn",
            type="primary",
            use_container_width=True,
        ):
            st.session_state["assessment_stage"] = "apply"
            st.rerun()
