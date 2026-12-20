"""Modular 4-stage Family Assessment experience for Haq Dost.

Stages:
1. tell_us       : Structured family form (Location, Household, Dynamic Members, Special)
2. check_details : Review summary before explicit confirmation (no matching yet)
3. matches       : Deterministic rule-matching results (triggered ONLY after Confirm)
4. apply         : Document checklist and draft PDF download

Privacy & safety:
- Never collects CNIC numbers, bank details, or passwords.
- Never assumes a family lives in Punjab (default province is `unknown`).
- Requires explicit consent before sending sanitized text to Gemini.
- Requires confirmation before clearing entered session data.
- Does not impose an arbitrary maximum family size.
"""

from __future__ import annotations

import html
from typing import Any, Callable, Dict, List, Optional, Tuple

import streamlit as st
from pydantic import ValidationError

import agents
from agents import ConsentRequiredError, is_ai_available
from llm import (
    LLMInvalidResponseError,
    LLMRateLimitError,
    LLMTimeoutError,
    LLMUnavailableError,
    UnsupportedAudioError,
)
from matcher import load_demo_families, match_schemes
from models import (
    AreaType,
    BispCategory,
    ClarificationSuggestionResponse,
    EDUCATION_ORDER,
    EducationLevel,
    EducationStatus,
    EmploymentStatus,
    ExtractedProfileResponse,
    FamilyMember,
    FamilyProfile,
    Gender,
    HousingStatus,
    IncomeSource,
    Language,
    MatchResult,
    MatchStatus,
    ProfileValidationReport,
    Province,
    Relationship,
    Scheme,
    contains_cnic,
)
from texts import t
from validator import validate_family_profile

ASSESSMENT_STAGES = ("tell_us", "check_details", "matches", "apply")
TRI_OPTIONS = ("unknown", "yes", "no")


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def _tri_to_bool(value: str) -> Optional[bool]:
    if value == "yes":
        return True
    if value == "no":
        return False
    return None


def _bool_to_tri(value: Optional[bool]) -> str:
    if value is True:
        return "yes"
    if value is False:
        return "no"
    return "unknown"


# ---------------------------------------------------------------------------
# Pure conditional question helpers (unit-testable without Streamlit)
# ---------------------------------------------------------------------------


def should_show_bisp_category(receives_bisp: Optional[bool]) -> bool:
    """Show BISP category only when the household reports receiving BISP support."""
    return receives_bisp is True


def should_show_member_education_level(education_status: str) -> bool:
    """Show education level only when a member is studying or completed schooling."""
    return education_status in (
        EducationStatus.STUDYING.value,
        EducationStatus.COMPLETED.value,
    )


def should_show_disability_members(has_disability: Optional[bool]) -> bool:
    """Show disability member selector only when disability is indicated."""
    return has_disability is True


def should_show_plot_details(owns_plot: Optional[bool]) -> bool:
    """Show residential plot details only when plot ownership is Yes."""
    return owns_plot is True


def default_member_dict() -> Dict[str, Any]:
    """Return a clean default dict for a new dynamic family member row."""
    return {
        "name": "",
        "age": 0,
        "gender": Gender.UNKNOWN.value,
        "relationship": Relationship.UNKNOWN.value,
        "education_status": EducationStatus.UNKNOWN.value,
        "education_level": EducationLevel.UNKNOWN.value,
        "employment_status": EmploymentStatus.UNKNOWN.value,
        "is_disabled": False,
    }


def default_assessment_state() -> Dict[str, Any]:
    """Return initial empty assessment state (never assumes Punjab!)."""
    return {
        "assessment_stage": "tell_us",
        "form_province": Province.UNKNOWN.value,
        "form_district": "",
        "form_city": "",
        "form_area_type": AreaType.UNKNOWN.value,
        "form_household_size": 1,
        "form_earning_members": 0,
        "form_monthly_income": 0,
        "form_income_source": IncomeSource.UNKNOWN.value,
        "form_housing_status": HousingStatus.UNKNOWN.value,
        "form_employment": EmploymentStatus.UNKNOWN.value,
        "form_education": EducationLevel.UNKNOWN.value,
        "form_female_head": False,
        "form_widow_tri": "unknown",
        "form_bisp_tri": "unknown",
        "form_bisp_category": BispCategory.UNKNOWN.value,
        "form_disability_tri": "unknown",
        "form_disability_indices": [],
        "form_elderly": False,
        "form_student": False,
        "form_edu_support_tri": "unknown",
        "form_agri_land": False,
        "form_plot_tri": "unknown",
        "form_plot_details": "",
        "form_notes": "",
        "assessment_members": [],
        "member_next_uid": 1,
        "confirmed_profile": None,
        "last_profile": None,
        "last_results": None,
        "confirm_clear_pending": False,
        "demo_mode_active": False,
        "selected_demo_id": None,
        "applied_demo_id": None,
        "confirm_demo_overwrite_id": None,
        "ai_consent": False,
        "ai_description_text": "",
        "ai_last_error": False,
        "ai_error_key": None,
        "describe_input_mode": "type",
        "voice_spoken_lang": "auto",
        "voice_consent": False,
        "voice_transcript_text": "",
        "voice_last_error": False,
        "voice_error_key": None,
        "voice_recorder_ver": 0,
        "voice_cnic_redacted": False,
        "voice_cleared_banner": False,
        "pending_extraction": None,
        "accepted_extraction_banner": False,
        "pval_ai_consent": False,
        "pval_ai_suggestions": None,
        "pval_ai_error_key": None,
        "pval_skipped_optional": False,
        "follow_ups_en": [],
        "follow_ups_ur": [],
        "selected_roadmap_scheme_id": None,
        "roadmap_progress": {},
        "roadmap_doc_status": {},
        "generated_scheme_pdf": None,
    }


def _bump_widget_version(state: Dict[str, Any]) -> None:
    """Increment widget version so widgets cleanly re-read canonical state."""
    state["widget_version"] = int(state.get("widget_version", 0)) + 1


def apply_profile_to_state(state: Dict[str, Any], profile: FamilyProfile) -> None:
    """Copy a validated FamilyProfile into persistent session-state keys."""
    state["form_province"] = profile.province.value
    state["form_district"] = profile.district or ""
    state["form_city"] = profile.city or ""
    state["form_area_type"] = profile.area_type.value
    state["form_household_size"] = int(profile.household_size or 1)
    state["form_earning_members"] = int(profile.earning_members or 0)
    state["form_monthly_income"] = int(profile.monthly_income_pkr or 0)
    state["form_income_source"] = profile.income_source.value
    state["form_housing_status"] = profile.housing_status.value
    state["form_employment"] = profile.employment_status.value
    state["form_education"] = profile.highest_student_education.value
    state["form_female_head"] = bool(profile.is_female_headed)
    state["form_widow_tri"] = _bool_to_tri(profile.has_widow)
    state["form_bisp_tri"] = _bool_to_tri(profile.receives_bisp_support)
    state["form_bisp_category"] = profile.bisp_category.value
    state["form_disability_tri"] = _bool_to_tri(profile.has_person_with_disability)
    state["form_disability_indices"] = list(profile.disability_member_indices)
    state["form_elderly"] = bool(profile.has_elderly_member)
    state["form_student"] = bool(profile.has_student)
    state["form_edu_support_tri"] = _bool_to_tri(profile.needs_educational_support)
    state["form_agri_land"] = bool(profile.owns_agricultural_land)
    state["form_plot_tri"] = _bool_to_tri(profile.owns_residential_plot)
    state["form_plot_details"] = profile.residential_plot_details or ""
    state["form_notes"] = profile.additional_notes or ""

    loaded_members: List[Dict[str, Any]] = []
    for idx, mem in enumerate(profile.members, start=1):
        loaded_members.append(
            {
                "uid": idx,
                "name": mem.name or "",
                "age": int(mem.age),
                "gender": mem.gender.value,
                "relationship": mem.relationship.value,
                "education_status": mem.education_status.value,
                "education_level": mem.education_level.value,
                "employment_status": mem.employment_status.value,
                "is_disabled": bool(mem.is_disabled),
            }
        )
    state["assessment_members"] = loaded_members
    state["member_next_uid"] = len(loaded_members) + 1
    _bump_widget_version(state)


def merge_profile_into_state(state: Dict[str, Any], extracted: FamilyProfile) -> None:
    """Safely merge AI-extracted fields into existing assessment state.

    Critical guarantees:
    - Previously entered valid non-empty values are preserved unless empty/unknown.
    - Missing/unknown extracted fields NEVER overwrite existing valid information.
    - Does NOT set `confirmed_profile` and does NOT run eligibility matching.
    """
    if (
        extracted.province != Province.UNKNOWN
        and state.get("form_province", Province.UNKNOWN.value) == Province.UNKNOWN.value
    ):
        state["form_province"] = extracted.province.value
    if (extracted.district or "").strip() and not (state.get("form_district") or "").strip():
        state["form_district"] = extracted.district.strip()
    if (extracted.city or "").strip() and not (state.get("form_city") or "").strip():
        state["form_city"] = extracted.city.strip()
    if (
        extracted.area_type != AreaType.UNKNOWN
        and state.get("form_area_type", AreaType.UNKNOWN.value) == AreaType.UNKNOWN.value
    ):
        state["form_area_type"] = extracted.area_type.value
    if extracted.household_size is not None and int(state.get("form_household_size") or 1) <= 1:
        state["form_household_size"] = int(extracted.household_size)
    if extracted.earning_members is not None and int(state.get("form_earning_members") or 0) == 0:
        state["form_earning_members"] = int(extracted.earning_members)
    if extracted.monthly_income_pkr is not None and int(state.get("form_monthly_income") or 0) == 0:
        state["form_monthly_income"] = int(extracted.monthly_income_pkr)
    if (
        extracted.income_source != IncomeSource.UNKNOWN
        and state.get("form_income_source", IncomeSource.UNKNOWN.value) == IncomeSource.UNKNOWN.value
    ):
        state["form_income_source"] = extracted.income_source.value
    if (
        extracted.housing_status != HousingStatus.UNKNOWN
        and state.get("form_housing_status", HousingStatus.UNKNOWN.value) == HousingStatus.UNKNOWN.value
    ):
        state["form_housing_status"] = extracted.housing_status.value
    if (
        extracted.employment_status != EmploymentStatus.UNKNOWN
        and state.get("form_employment", EmploymentStatus.UNKNOWN.value) == EmploymentStatus.UNKNOWN.value
    ):
        state["form_employment"] = extracted.employment_status.value
    if (
        extracted.highest_student_education != EducationLevel.UNKNOWN
        and state.get("form_education", EducationLevel.UNKNOWN.value) == EducationLevel.UNKNOWN.value
    ):
        state["form_education"] = extracted.highest_student_education.value
    if extracted.is_female_headed is True:
        state["form_female_head"] = True
    if extracted.has_widow is not None and state.get("form_widow_tri", "unknown") == "unknown":
        state["form_widow_tri"] = _bool_to_tri(extracted.has_widow)
    if (
        extracted.receives_bisp_support is not None
        and state.get("form_bisp_tri", "unknown") == "unknown"
    ):
        state["form_bisp_tri"] = _bool_to_tri(extracted.receives_bisp_support)
    if (
        extracted.bisp_category != BispCategory.UNKNOWN
        and state.get("form_bisp_category", BispCategory.UNKNOWN.value) == BispCategory.UNKNOWN.value
    ):
        state["form_bisp_category"] = extracted.bisp_category.value
    if (
        extracted.has_person_with_disability is not None
        and state.get("form_disability_tri", "unknown") == "unknown"
    ):
        state["form_disability_tri"] = _bool_to_tri(extracted.has_person_with_disability)
    if extracted.has_elderly_member is True:
        state["form_elderly"] = True
    if extracted.has_student is True:
        state["form_student"] = True
    if (
        extracted.needs_educational_support is not None
        and state.get("form_edu_support_tri", "unknown") == "unknown"
    ):
        state["form_edu_support_tri"] = _bool_to_tri(extracted.needs_educational_support)
    if extracted.owns_agricultural_land is True:
        state["form_agri_land"] = True
    if (
        extracted.owns_residential_plot is not None
        and state.get("form_plot_tri", "unknown") == "unknown"
    ):
        state["form_plot_tri"] = _bool_to_tri(extracted.owns_residential_plot)
    if (extracted.residential_plot_details or "").strip() and not (
        state.get("form_plot_details") or ""
    ).strip():
        state["form_plot_details"] = extracted.residential_plot_details.strip()
    if (extracted.additional_notes or "").strip() and not (
        state.get("form_notes") or ""
    ).strip():
        state["form_notes"] = extracted.additional_notes.strip()

    # Merge extracted family members only when no members exist yet so existing edits stay intact.
    if extracted.members and not state.get("assessment_members"):
        next_uid = int(state.get("member_next_uid", 1))
        merged_members: List[Dict[str, Any]] = []
        for mem in extracted.members:
            merged_members.append(
                {
                    "uid": next_uid,
                    "name": mem.name or "",
                    "age": int(mem.age),
                    "gender": mem.gender.value,
                    "relationship": mem.relationship.value,
                    "education_status": mem.education_status.value,
                    "education_level": mem.education_level.value,
                    "employment_status": mem.employment_status.value,
                    "is_disabled": bool(mem.is_disabled),
                }
            )
            next_uid += 1
        state["assessment_members"] = merged_members
        state["member_next_uid"] = next_uid
        if int(state.get("form_household_size") or 1) < len(merged_members):
            state["form_household_size"] = len(merged_members)

    _bump_widget_version(state)


def clear_assessment_state(state: Dict[str, Any]) -> None:
    """Clear all assessment fields, members, demo flags, roadmap state, and cached PDFs."""
    next_version = int(state.get("widget_version", 0)) + 1
    defaults = default_assessment_state()
    for key, val in defaults.items():
        state[key] = val
    state["widget_version"] = next_version
    state["stage1_errors"] = []
    state["explanation_cache"] = {}
    state["clear_done_banner"] = True


def has_real_user_assessment_data(state: Dict[str, Any]) -> bool:
    """Return True if non-default user data is currently entered and no demo profile is active."""
    if state.get("applied_demo_id"):
        return False
    return any(
        [
            state.get("form_province", Province.UNKNOWN.value) != Province.UNKNOWN.value,
            bool((state.get("form_district") or "").strip()),
            bool((state.get("form_city") or "").strip()),
            int(state.get("form_monthly_income") or 0) > 0,
            int(state.get("form_household_size") or 1) > 1,
            bool(state.get("assessment_members")),
            bool((state.get("form_notes") or "").strip()),
            state.get("confirmed_profile") is not None,
            state.get("last_profile") is not None,
        ]
    )


def enter_demo_mode(state: Dict[str, Any]) -> None:
    """Activate Demo Mode UI without overwriting existing user input."""
    state["demo_mode_active"] = True
    state["confirm_demo_overwrite_id"] = None


def load_demo_family_into_state(state: Dict[str, Any], demo_family: Any) -> None:
    """Reset prior assessment/roadmap/PDF state and load a fictional demo family cleanly."""
    next_version = int(state.get("widget_version", 0)) + 1
    defaults = default_assessment_state()
    for key, val in defaults.items():
        state[key] = val
    state["widget_version"] = next_version
    state["stage1_errors"] = []
    state["explanation_cache"] = {}
    state["clear_done_banner"] = False
    apply_profile_to_state(state, demo_family.profile)
    state["demo_mode_active"] = True
    state["selected_demo_id"] = demo_family.id
    state["applied_demo_id"] = demo_family.id
    state["confirm_demo_overwrite_id"] = None


def exit_demo_mode(state: Dict[str, Any]) -> None:
    """Exit Demo Mode and clear all demo-specific, roadmap, and cached PDF state."""
    clear_assessment_state(state)
    state["demo_mode_active"] = False
    state["selected_demo_id"] = None
    state["applied_demo_id"] = None
    state["confirm_demo_overwrite_id"] = None
    state["clear_done_banner"] = False
    state["demo_exited_banner"] = True


def ensure_assessment_state(state: Dict[str, Any]) -> None:
    """Initialize missing assessment state keys without overwriting user input."""
    for key, val in default_assessment_state().items():
        if key not in state:
            state[key] = val


def validate_and_build_profile(
    state: Dict[str, Any],
    language: str = "en",
) -> Tuple[Optional[FamilyProfile], List[str]]:
    """Validate Stage 1 state using Pydantic models and return `(profile, errors)`.

    Never discards user input on validation failure.
    """
    errors: List[str] = []

    province_val = state.get("form_province", Province.UNKNOWN.value)
    district_val = (state.get("form_district") or "").strip()
    city_val = (state.get("form_city") or "").strip()
    area_val = state.get("form_area_type", AreaType.UNKNOWN.value)

    # A. Required location information
    if province_val == Province.UNKNOWN.value:
        errors.append(t("val_province_required", language))
    if not district_val:
        errors.append(t("val_district_required", language))
    if not city_val:
        errors.append(t("val_city_required", language))
    if area_val == AreaType.UNKNOWN.value:
        errors.append(t("val_area_required", language))

    # CNIC checks across all free-text fields
    plot_details_val = (state.get("form_plot_details") or "").strip()
    notes_val = (state.get("form_notes") or "").strip()
    if any(contains_cnic(txt) for txt in (district_val, city_val, plot_details_val, notes_val)):
        errors.append(t("val_cnic_detected", language))

    # B. Household checks
    household_size = int(state.get("form_household_size") or 0)
    earning_members = int(state.get("form_earning_members") or 0)
    monthly_income = state.get("form_monthly_income", 0)
    monthly_income_int = int(monthly_income) if monthly_income is not None else 0

    if household_size < 1:
        errors.append(t("val_household_size_required", language))
    if monthly_income_int < 0:
        errors.append(t("val_income_negative", language))
    if earning_members < 0:
        errors.append(t("val_earning_negative", language))
    if household_size >= 1 and earning_members > household_size:
        errors.append(t("val_earning_exceeds_size", language))

    # C. Validate dynamic family members
    raw_members: List[Dict[str, Any]] = list(state.get("assessment_members") or [])
    if household_size >= 1 and len(raw_members) > household_size:
        errors.append(
            t("val_members_exceed_size", language).format(
                added=len(raw_members),
                total=household_size,
            )
        )

    validated_members: List[FamilyMember] = []
    has_disability_bool = _tri_to_bool(state.get("form_disability_tri", "unknown"))
    disability_indices: List[int] = []

    for idx, mem_raw in enumerate(raw_members):
        num = idx + 1
        mem_name = (mem_raw.get("name") or "").strip()
        if contains_cnic(mem_name):
            errors.append(t("val_cnic_detected", language))
            continue

        mem_age = int(mem_raw.get("age", -1))
        if mem_age < 0 or mem_age > 120:
            errors.append(t("val_member_age_invalid", language).format(num=num))
            continue

        edu_status_val = mem_raw.get("education_status", EducationStatus.UNKNOWN.value)
        edu_level_val = mem_raw.get("education_level", EducationLevel.UNKNOWN.value)
        if edu_status_val == EducationStatus.STUDYING.value and edu_level_val in (
            EducationLevel.UNKNOWN.value,
            EducationLevel.NONE.value,
        ):
            errors.append(t("val_student_education_required", language).format(num=num))
            continue

        if not should_show_member_education_level(edu_status_val):
            edu_level_val = (
                EducationLevel.NONE.value
                if edu_status_val == EducationStatus.NOT_ENROLLED.value
                else EducationLevel.UNKNOWN.value
            )

        is_mem_disabled = bool(mem_raw.get("is_disabled", False)) if has_disability_bool is True else False
        try:
            member_obj = FamilyMember(
                name=mem_name or None,
                age=mem_age,
                gender=Gender(mem_raw.get("gender", Gender.UNKNOWN.value)),
                relationship=Relationship(mem_raw.get("relationship", Relationship.UNKNOWN.value)),
                education_level=EducationLevel(edu_level_val),
                education_status=EducationStatus(edu_status_val),
                employment_status=EmploymentStatus(
                    mem_raw.get("employment_status", EmploymentStatus.UNKNOWN.value)
                ),
                is_disabled=is_mem_disabled,
            )
            validated_members.append(member_obj)
            if is_mem_disabled:
                disability_indices.append(idx)
        except ValidationError:
            errors.append(t("validation_general_error", language))

    if errors:
        return None, errors

    # Derive helpful summary fields from dynamic members without inventing anything
    has_student_derived = any(
        m.education_status == EducationStatus.STUDYING
        or m.employment_status == EmploymentStatus.STUDENT
        for m in validated_members
    )
    has_elderly_derived = any(m.age >= 60 for m in validated_members)
    widow_bool = _tri_to_bool(state.get("form_widow_tri", "unknown"))
    bisp_bool = _tri_to_bool(state.get("form_bisp_tri", "unknown"))
    plot_bool = _tri_to_bool(state.get("form_plot_tri", "unknown"))
    edu_support_bool = _tri_to_bool(state.get("form_edu_support_tri", "unknown"))

    student_levels = [
        m.education_level
        for m in validated_members
        if m.education_status == EducationStatus.STUDYING
        and m.education_level != EducationLevel.UNKNOWN
    ]
    if student_levels:
        highest_edu = max(student_levels, key=lambda lvl: EDUCATION_ORDER[lvl])
    else:
        highest_edu = EducationLevel(state.get("form_education", EducationLevel.UNKNOWN.value))

    head_emp = EmploymentStatus(state.get("form_employment", EmploymentStatus.UNKNOWN.value))
    for m in validated_members:
        if m.relationship == Relationship.HEAD and m.employment_status != EmploymentStatus.UNKNOWN:
            head_emp = m.employment_status
            break

    bisp_cat = (
        BispCategory(state.get("form_bisp_category", BispCategory.UNKNOWN.value))
        if should_show_bisp_category(bisp_bool)
        else BispCategory.UNKNOWN
    )
    final_plot_details = plot_details_val or None if should_show_plot_details(plot_bool) else None

    try:
        profile = FamilyProfile(
            preferred_language=Language(language),
            province=Province(province_val),
            district=district_val,
            city=city_val,
            area_type=AreaType(area_val),
            household_size=household_size,
            earning_members=earning_members,
            monthly_income_pkr=monthly_income_int,
            income_source=IncomeSource(state.get("form_income_source", IncomeSource.UNKNOWN.value)),
            housing_status=HousingStatus(state.get("form_housing_status", HousingStatus.UNKNOWN.value)),
            employment_status=head_emp,
            members=validated_members,
            is_female_headed=True if widow_bool is True else bool(state.get("form_female_head", False)),
            has_widow=widow_bool,
            receives_bisp_support=bisp_bool,
            bisp_category=bisp_cat,
            has_person_with_disability=has_disability_bool,
            disability_member_indices=disability_indices,
            has_elderly_member=True if has_elderly_derived else bool(state.get("form_elderly", False)),
            has_student=True if has_student_derived else bool(state.get("form_student", False)),
            highest_student_education=highest_edu,
            needs_educational_support=edu_support_bool,
            owns_agricultural_land=bool(state.get("form_agri_land", False)),
            owns_residential_plot=plot_bool,
            residential_plot_details=final_plot_details,
            additional_notes=notes_val or None,
        )
        return profile, []
    except ValidationError:
        return None, [t("validation_general_error", language)]


def get_member_display_label(idx: int, member: FamilyMember, language: str) -> str:
    """Return a friendly localized display name for a family member."""
    if member.name:
        return member.name
    return t("member_unnamed_fallback", language).format(num=idx + 1)


def _format_tri(value: Optional[bool], language: str) -> str:
    if value is True:
        return t("opt_yes", language)
    if value is False:
        return t("opt_no", language)
    return t("opt_not_sure", language)


# ---------------------------------------------------------------------------
# UI Renderers
# ---------------------------------------------------------------------------


def render_progress_indicator(active_stage: str, language: str) -> None:
    """Render the sleek 4-stage horizontal progress indicator."""
    active_idx = ASSESSMENT_STAGES.index(active_stage) if active_stage in ASSESSMENT_STAGES else 0
    labels = [
        ("1", t("stage_1_label", language)),
        ("2", t("stage_2_label", language)),
        ("3", t("stage_3_label", language)),
        ("4", t("stage_4_label", language)),
    ]
    pills = []
    for idx, (num, label) in enumerate(labels):
        if idx < active_idx:
            cls = "hd-step-pill hd-step-pill-done"
            circle = "&#10003;"
        elif idx == active_idx:
            cls = "hd-step-pill hd-step-pill-active"
            circle = num
        else:
            cls = "hd-step-pill"
            circle = num
        pills.append(
            f'<div class="{cls}">'
            f'<span class="hd-step-circle">{circle}</span>'
            f'<span class="hd-step-text">{_esc(label)}</span>'
            f"</div>"
        )
    st.markdown(f'<div class="hd-stepper">{"".join(pills)}</div>', unsafe_allow_html=True)


def _render_section_header(title_key: str, desc_key: str, language: str) -> None:
    st.markdown(
        f"""
        <div class="hd-form-sec-head">
            <h3>{_esc(t(title_key, language))}</h3>
            <p>{_esc(t(desc_key, language))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _wkey(base: str, language: str = "") -> str:
    """Build a versioned widget key isolated from canonical session_state keys."""
    ver = int(st.session_state.get("widget_version", 0))
    return f"{base}_{language}_v{ver}" if language else f"{base}_v{ver}"


def _sync_selectbox(
    state_key: str,
    widget_prefix: str,
    label_key: str,
    options: List[str],
    format_prefix: str,
    language: str,
) -> str:
    """Render a language-keyed selectbox synced to a canonical session_state key."""
    current = st.session_state.get(state_key, options[0])
    if current not in options:
        current = options[0]
    selected = st.selectbox(
        t(label_key, language),
        options=options,
        index=options.index(current),
        format_func=lambda v: t(f"{format_prefix}{v}", language),
        key=_wkey(widget_prefix, language),
    )
    st.session_state[state_key] = selected
    return selected


def _sync_tri_select(
    state_key: str,
    widget_prefix: str,
    label_key: str,
    language: str,
) -> Optional[bool]:
    """Render an optional Yes / No / Not provided selector."""
    current = st.session_state.get(state_key, "unknown")
    if current not in TRI_OPTIONS:
        current = "unknown"
    selected = st.selectbox(
        t(label_key, language),
        options=list(TRI_OPTIONS),
        index=TRI_OPTIONS.index(current),
        format_func=lambda v: t(
            "opt_yes" if v == "yes" else ("opt_no" if v == "no" else "opt_not_sure"),
            language,
        ),
        key=_wkey(widget_prefix, language),
    )
    st.session_state[state_key] = selected
    return _tri_to_bool(selected)


def _sync_text(state_key: str, label: str, placeholder: str = "", max_chars: int = 100) -> str:
    val = st.text_input(
        label,
        value=str(st.session_state.get(state_key, "")),
        placeholder=placeholder,
        max_chars=max_chars,
        key=_wkey(f"w_{state_key}"),
    )
    st.session_state[state_key] = val
    return val


def _sync_textarea(state_key: str, label: str, placeholder: str = "", max_chars: int = 1000) -> str:
    val = st.text_area(
        label,
        value=str(st.session_state.get(state_key, "")),
        placeholder=placeholder,
        max_chars=max_chars,
        key=_wkey(f"w_{state_key}"),
    )
    st.session_state[state_key] = val
    return val


def _sync_number(state_key: str, label: str, min_value: int = 0, step: int = 1) -> int:
    val = int(
        st.number_input(
            label,
            min_value=min_value,
            value=max(min_value, int(st.session_state.get(state_key, min_value))),
            step=step,
            key=_wkey(f"w_{state_key}"),
        )
    )
    st.session_state[state_key] = val
    return val


def _sync_checkbox(state_key: str, label: str) -> bool:
    val = bool(
        st.checkbox(
            label,
            value=bool(st.session_state.get(state_key, False)),
            key=_wkey(f"w_{state_key}"),
        )
    )
    st.session_state[state_key] = val
    return val


def render_clear_all_control(language: str, key_prefix: str = "stage") -> None:
    """Render Clear All Information with an explicit confirmation prompt."""
    if st.session_state.get("confirm_clear_pending", False):
        st.markdown(
            f"""
            <div class="hd-confirm-danger">
                <strong>{_esc(t('clear_confirm_title', language))}</strong>
                <p>{_esc(t('clear_confirm_body', language))}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        c1, c2, _ = st.columns([1.2, 1.0, 2.0])
        with c1:
            if st.button(
                t("clear_confirm_yes", language),
                key=f"{key_prefix}_clear_confirm_yes",
                type="primary",
                use_container_width=True,
            ):
                clear_assessment_state(st.session_state)
                st.rerun()
        with c2:
            if st.button(
                t("clear_confirm_cancel", language),
                key=f"{key_prefix}_clear_confirm_cancel",
                use_container_width=True,
            ):
                st.session_state["confirm_clear_pending"] = False
                st.rerun()
    else:
        if st.button(
            t("btn_clear_all", language),
            key=f"{key_prefix}_clear_all_btn",
        ):
            st.session_state["confirm_clear_pending"] = True
            st.rerun()


def _render_extraction_preview(extraction: ExtractedProfileResponse, language: str) -> None:
    """Render the extracted information preview card with Accept / Discard controls."""
    profile = extraction.profile
    items: List[Tuple[str, str]] = []
    if profile.province != Province.UNKNOWN:
        items.append((t("province_label", language), t(f"province_{profile.province.value}", language)))
    if profile.district:
        items.append((t("district_label", language), profile.district))
    if profile.city:
        items.append((t("city_label", language), profile.city))
    if profile.area_type != AreaType.UNKNOWN:
        items.append((t("area_type_label", language), t(f"area_{profile.area_type.value}", language)))
    if profile.household_size is not None:
        items.append((t("household_size_label", language), str(profile.household_size)))
    if profile.earning_members is not None:
        items.append((t("earning_members_label", language), str(profile.earning_members)))
    if profile.monthly_income_pkr is not None:
        items.append((t("monthly_income_label", language), f"PKR {profile.monthly_income_pkr:,}"))
    if profile.income_source != IncomeSource.UNKNOWN:
        items.append((t("income_source_label", language), t(f"income_{profile.income_source.value}", language)))
    if profile.housing_status != HousingStatus.UNKNOWN:
        items.append((t("housing_status_label", language), t(f"housing_{profile.housing_status.value}", language)))
    if profile.has_widow is not None:
        items.append((t("review_widow_headed", language), _format_tri(profile.has_widow, language)))
    if profile.receives_bisp_support is not None:
        bisp_val = _format_tri(profile.receives_bisp_support, language)
        if profile.bisp_category != BispCategory.UNKNOWN:
            bisp_val = f"{bisp_val} — {t(f'bisp_{profile.bisp_category.value}', language)}"
        items.append((t("review_bisp_label", language), bisp_val))
    if profile.has_person_with_disability is not None:
        items.append((t("review_disability_info", language), _format_tri(profile.has_person_with_disability, language)))
    if profile.needs_educational_support is not None:
        items.append((t("review_edu_support", language), _format_tri(profile.needs_educational_support, language)))
    if profile.owns_residential_plot is not None:
        items.append((t("review_plot", language), _format_tri(profile.owns_residential_plot, language)))

    if items:
        cells = "".join(
            f'<div><div class="hd-review-label">{_esc(lbl)}</div>'
            f'<div class="hd-review-value">{_esc(val)}</div></div>'
            for lbl, val in items
        )
        summary_html = f'<div class="hd-review-grid">{cells}</div>'
    else:
        summary_html = f'<p class="hd-member-review-meta">{_esc(t("describe_no_details_extracted", language))}</p>'

    st.markdown(
        f"""
        <div class="hd-review-card">
            <div class="hd-review-card-title">{_esc(t('describe_preview_title', language))}</div>
            <p class="hd-member-review-meta" style="margin-bottom:0.75rem;">{_esc(t('describe_extracted_summary', language))}</p>
            {summary_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

    if profile.members:
        st.markdown(f"**{t('describe_members_preview', language)}**")
        for idx, mem in enumerate(profile.members):
            name = get_member_display_label(idx, mem, language)
            edu = t(f"edustatus_{mem.education_status.value}", language)
            if mem.education_level not in (EducationLevel.UNKNOWN, EducationLevel.NONE):
                edu = f"{edu} ({t(f'edu_{mem.education_level.value}', language)})"
            st.write(
                f"- **{name}** — {t('review_member_age', language)}: {mem.age}, "
                f"{t('review_member_relationship', language)}: {t(f'rel_{mem.relationship.value}', language)}, "
                f"{t('review_member_education', language)}: {edu}"
            )

    if extraction.extraction_warnings:
        st.warning(
            f"**{t('describe_warnings_title', language)}:** "
            + " · ".join(extraction.extraction_warnings)
        )

    if extraction.uncertain_fields:
        st.info(
            f"**{t('describe_uncertain_title', language)}:** "
            + ", ".join(extraction.uncertain_fields)
        )

    if extraction.missing_fields:
        localized_missing = [
            t(f"field_{f}", language, fallback=f) for f in extraction.missing_fields
        ]
        st.caption(f"**{t('describe_missing_title', language)}:** {', '.join(localized_missing)}")

    follow_ups = (
        extraction.follow_up_questions_ur
        if language == "ur"
        else extraction.follow_up_questions_en
    )
    if follow_ups:
        st.markdown(f"**{t('describe_followups_title', language)}**")
        for q in follow_ups:
            st.write(f"- {q}")

    st.caption(t("describe_merge_note", language))
    ac1, ac2, _ = st.columns([1.4, 1.0, 1.6])
    with ac1:
        if st.button(
            t("describe_accept_btn", language),
            key="ai_accept_fill_btn",
            type="primary",
            use_container_width=True,
        ):
            merge_profile_into_state(st.session_state, profile)
            st.session_state["pending_extraction"] = None
            st.session_state["accepted_extraction_banner"] = True
            st.rerun()
    with ac2:
        if st.button(
            t("describe_discard_btn", language),
            key="ai_discard_preview_btn",
            use_container_width=True,
        ):
            st.session_state["pending_extraction"] = None
            st.rerun()


def _run_extraction_from_text(description: str, language: str, ai_ready: bool) -> None:
    """Invoke structured Gemini extraction on user-confirmed text safely."""
    if not description.strip():
        st.warning(t("ai_error_empty_input", language))
        return
    if not ai_ready:
        st.session_state["ai_last_error"] = True
        st.session_state["ai_error_key"] = "ai_unavailable_note"
        return

    with st.spinner(t("ai_processing", language)):
        try:
            extracted = agents.extract_family_profile(
                description,
                language=language,
                consent_given=True,
            )
        except ConsentRequiredError:
            st.warning(t("ai_consent_required", language))
        except LLMRateLimitError:
            st.session_state["ai_last_error"] = True
            st.session_state["ai_error_key"] = "describe_rate_limit_error"
        except LLMTimeoutError:
            st.session_state["ai_last_error"] = True
            st.session_state["ai_error_key"] = "describe_timeout_error"
        except LLMInvalidResponseError:
            st.session_state["ai_last_error"] = True
            st.session_state["ai_error_key"] = "describe_invalid_response_error"
        except LLMUnavailableError:
            st.session_state["ai_last_error"] = True
            st.session_state["ai_error_key"] = "ai_error_generic"
        else:
            st.session_state["ai_last_error"] = False
            st.session_state["ai_error_key"] = None
            st.session_state["pending_extraction"] = extracted
            st.session_state["follow_ups_en"] = extracted.follow_up_questions_en
            st.session_state["follow_ups_ur"] = extracted.follow_up_questions_ur
            st.rerun()


def _render_voice_input_panel(language: str, ai_ready: bool) -> None:
    """Render browser microphone recording, consent-gated transcription, and editable review."""
    st.caption(t("voice_privacy_note", language))
    st.caption(t("voice_browser_help", language))
    if not ai_ready:
        st.warning(t("voice_offline_note", language))

    if st.session_state.pop("voice_cleared_banner", False):
        st.info(t("voice_transcript_cleared", language))

    spoken_options = ["auto", "ur", "en"]
    spoken_current = st.session_state.get("voice_spoken_lang", "auto")
    if spoken_current not in spoken_options:
        spoken_current = "auto"
    spoken_lang = st.selectbox(
        t("voice_mode_label", language),
        options=spoken_options,
        index=spoken_options.index(spoken_current),
        format_func=lambda v: t(f"voice_mode_{v}", language),
        key=_wkey("w_voice_spoken_lang", language),
    )
    st.session_state["voice_spoken_lang"] = spoken_lang

    rec_ver = int(st.session_state.get("voice_recorder_ver", 0))
    audio_file = st.audio_input(
        t("voice_recorder_label", language),
        sample_rate=16000,
        key=f"voice_audio_input_v{rec_ver}",
    )

    audio_bytes = b""
    audio_mime = "audio/wav"
    if audio_file is not None:
        audio_bytes = audio_file.getvalue() or b""
        audio_mime = getattr(audio_file, "type", None) or "audio/wav"

    if audio_bytes:
        size_kb = max(1, round(len(audio_bytes) / 1024))
        st.success(t("voice_status_ready", language).format(size_kb=size_kb))
    else:
        st.caption(t("voice_status_idle", language))

    voice_consent = st.checkbox(
        t("voice_consent_label", language),
        value=bool(st.session_state.get("voice_consent", False)),
        key=_wkey("w_voice_consent"),
    )
    st.session_state["voice_consent"] = voice_consent

    vc1, vc2, vc3 = st.columns([1.3, 1.0, 1.0], gap="small")
    with vc1:
        transcribe_clicked = st.button(
            t("voice_btn_transcribe", language),
            key="voice_transcribe_btn",
            type="primary",
            use_container_width=True,
        )
    with vc2:
        retry_clicked = False
        if st.session_state.get("voice_last_error"):
            retry_clicked = st.button(
                t("voice_btn_retry", language),
                key="voice_retry_btn",
                use_container_width=True,
            )
    with vc3:
        if st.button(
            t("voice_btn_clear", language),
            key="voice_clear_btn",
            use_container_width=True,
        ):
            st.session_state["voice_transcript_text"] = ""
            st.session_state["voice_last_error"] = False
            st.session_state["voice_error_key"] = None
            st.session_state["voice_cnic_redacted"] = False
            st.session_state["voice_recorder_ver"] = rec_ver + 1
            st.session_state["voice_cleared_banner"] = True
            _bump_widget_version(st.session_state)
            st.rerun()

    if transcribe_clicked or retry_clicked:
        if not voice_consent:
            st.warning(t("voice_consent_required", language))
        elif not audio_bytes:
            st.warning(t("voice_empty_audio_error", language))
        elif not ai_ready:
            st.session_state["voice_last_error"] = True
            st.session_state["voice_error_key"] = "voice_offline_note"
        else:
            with st.spinner(t("voice_status_processing", language)):
                try:
                    transcript = agents.transcribe_voice_description(
                        audio_bytes=audio_bytes,
                        mime_type=audio_mime,
                        language=spoken_lang,
                        consent_given=True,
                    )
                except ConsentRequiredError:
                    st.warning(t("voice_consent_required", language))
                except UnsupportedAudioError:
                    st.session_state["voice_last_error"] = True
                    st.session_state["voice_error_key"] = "voice_unsupported_mime_error"
                except LLMRateLimitError:
                    st.session_state["voice_last_error"] = True
                    st.session_state["voice_error_key"] = "voice_rate_limit_error"
                except LLMTimeoutError:
                    st.session_state["voice_last_error"] = True
                    st.session_state["voice_error_key"] = "voice_timeout_error"
                except LLMInvalidResponseError:
                    st.session_state["voice_last_error"] = True
                    st.session_state["voice_error_key"] = "voice_empty_transcript_error"
                except LLMUnavailableError:
                    st.session_state["voice_last_error"] = True
                    st.session_state["voice_error_key"] = "voice_error_generic"
                else:
                    st.session_state["voice_last_error"] = False
                    st.session_state["voice_error_key"] = None
                    st.session_state["voice_transcript_text"] = transcript
                    st.session_state["voice_cnic_redacted"] = "[REDACTED-CNIC]" in transcript
                    _bump_widget_version(st.session_state)
                    st.rerun()

    if st.session_state.get("voice_error_key"):
        st.warning(t(st.session_state["voice_error_key"], language))

    # Editable transcription preview (user MUST confirm before extraction runs!)
    existing_transcript = str(st.session_state.get("voice_transcript_text", ""))
    if existing_transcript:
        st.markdown(f"**{t('voice_transcript_title', language)}**")
        st.caption(t("voice_transcript_help", language))
        if st.session_state.get("voice_cnic_redacted"):
            st.warning(t("voice_cnic_redacted_note", language))
        edited_transcript = st.text_area(
            t("voice_transcript_title", language),
            value=existing_transcript,
            max_chars=1500,
            label_visibility="collapsed",
            key=_wkey("w_voice_transcript"),
        )
        st.session_state["voice_transcript_text"] = edited_transcript
        if st.button(
            t("voice_confirm_extract_btn", language),
            key="voice_confirm_extract_btn",
            type="primary",
            use_container_width=True,
        ):
            if not voice_consent:
                st.warning(t("ai_consent_required", language))
            else:
                _run_extraction_from_text(edited_transcript, language, ai_ready)


def _render_quick_start_helpers(language: str) -> None:
    """Dedicated 'Describe Your Family' card (Type or Record Voice) + Demo Family loader."""
    demo_families = load_demo_families()
    ai_ready = is_ai_available()

    # Dedicated "Describe Your Family" section
    with st.container(border=True):
        _render_section_header("describe_title", "describe_subtitle", language)

        mode_current = st.session_state.get("describe_input_mode", "type")
        m1, m2, _ = st.columns([1.2, 1.2, 1.8], gap="small")
        with m1:
            if st.button(
                t("input_choice_type", language),
                key="describe_mode_type_btn",
                type="primary" if mode_current == "type" else "secondary",
                use_container_width=True,
            ):
                st.session_state["describe_input_mode"] = "type"
                st.rerun()
        with m2:
            if st.button(
                t("input_choice_voice", language),
                key="describe_mode_voice_btn",
                type="primary" if mode_current == "voice" else "secondary",
                use_container_width=True,
            ):
                st.session_state["describe_input_mode"] = "voice"
                st.rerun()

        if mode_current == "voice":
            _render_voice_input_panel(language, ai_ready)
        else:
            st.caption(t("describe_privacy_note", language))
            if not ai_ready:
                st.warning(t("ai_unavailable_note", language))

            description = st.text_area(
                t("text_input_label", language),
                value=str(st.session_state.get("ai_description_text", "")),
                placeholder=t("text_input_placeholder", language),
                max_chars=1500,
                key=_wkey("w_ai_description"),
            )
            st.session_state["ai_description_text"] = description

            consent = st.checkbox(
                t("ai_consent_label", language),
                value=bool(st.session_state.get("ai_consent", False)),
                key=_wkey("w_ai_consent"),
            )
            st.session_state["ai_consent"] = consent

            btn_c1, btn_c2, _ = st.columns([1.3, 1.0, 1.7])
            with btn_c1:
                process_clicked = st.button(
                    t("describe_btn_process", language),
                    key="ai_extract_btn",
                    type="primary",
                    use_container_width=True,
                )
            with btn_c2:
                retry_clicked = False
                if st.session_state.get("ai_last_error"):
                    retry_clicked = st.button(
                        t("ai_retry_button", language),
                        key="ai_retry_btn",
                        use_container_width=True,
                    )

            if process_clicked or retry_clicked:
                if not consent:
                    st.warning(t("ai_consent_required", language))
                else:
                    _run_extraction_from_text(description, language, ai_ready)

        if st.session_state.get("ai_error_key"):
            st.warning(t(st.session_state["ai_error_key"], language))

        if st.session_state.pop("accepted_extraction_banner", False):
            st.success(t("describe_accepted_msg", language))

        pending: Optional[ExtractedProfileResponse] = st.session_state.get("pending_extraction")
        if pending is not None:
            _render_extraction_preview(pending, language)

    # Offline fallback status indicator (honest — never pretends AI ran)
    if not is_ai_available():
        st.warning(t("offline_fallback_banner", language))

    # Demo Mode & Offline Demo Family Profiles
    if st.session_state.pop("demo_exited_banner", False):
        st.info(t("demo_exited_msg", language))

    demo_active = bool(st.session_state.get("demo_mode_active", False))
    applied_demo_id = st.session_state.get("applied_demo_id")
    demo_by_id = {fam.id: fam for fam in demo_families}

    with st.container(border=True):
        d_hdr, d_btn = st.columns([2.8, 1.2], vertical_alignment="center")
        with d_hdr:
            st.markdown(f"### {t('demo_mode_heading', language)}")
            st.caption(t("demo_helper_note", language))
        with d_btn:
            if demo_active:
                if st.button(
                    t("demo_btn_exit", language),
                    key="exit_demo_mode_btn",
                    use_container_width=True,
                ):
                    exit_demo_mode(st.session_state)
                    st.rerun()
            else:
                if st.button(
                    t("demo_btn_enter", language),
                    key="enter_demo_mode_btn",
                    use_container_width=True,
                ):
                    enter_demo_mode(st.session_state)
                    st.rerun()

        if demo_active:
            st.warning(t("demo_mode_active_banner", language))
            selected_id = st.session_state.get("selected_demo_id") or (
                demo_families[0].id if demo_families else None
            )
            if demo_families:
                cols_top = st.columns(2, gap="small")
                cols_bot = st.columns(2, gap="small")
                card_cols = list(cols_top) + list(cols_bot)
                for idx, fam in enumerate(demo_families):
                    col = card_cols[idx % len(card_cols)]
                    fam_label = fam.label_ur if language == "ur" else fam.label_en
                    fam_desc = fam.description_ur if language == "ur" else fam.description_en
                    is_selected = fam.id == selected_id
                    with col:
                        with st.container(border=True):
                            st.markdown(f"**{fam_label}**")
                            if fam_desc:
                                st.caption(fam_desc)
                            btn_lbl = (
                                f"✓ {t('demo_selected_label', language)}"
                                if is_selected
                                else t("demo_btn_select", language)
                            )
                            if st.button(
                                btn_lbl,
                                key=f"select_demo_{fam.id}_{language}",
                                use_container_width=True,
                            ):
                                st.session_state["selected_demo_id"] = fam.id
                                st.rerun()

                pending_overwrite = st.session_state.get("confirm_demo_overwrite_id")
                if pending_overwrite and pending_overwrite in demo_by_id:
                    st.warning(t("demo_overwrite_warning", language))
                    oc1, oc2 = st.columns(2)
                    with oc1:
                        if st.button(
                            t("demo_btn_confirm_overwrite", language),
                            key="confirm_demo_overwrite_btn",
                            type="primary",
                            use_container_width=True,
                        ):
                            load_demo_family_into_state(
                                st.session_state, demo_by_id[pending_overwrite]
                            )
                            st.rerun()
                    with oc2:
                        if st.button(
                            t("btn_cancel", language),
                            key="cancel_demo_overwrite_btn",
                            use_container_width=True,
                        ):
                            st.session_state["confirm_demo_overwrite_id"] = None
                            st.rerun()
                elif selected_id and selected_id in demo_by_id:
                    if st.button(
                        t("demo_btn_load_selected", language),
                        key="load_demo_btn",
                        type="primary",
                        use_container_width=True,
                    ):
                        if has_real_user_assessment_data(st.session_state):
                            st.session_state["confirm_demo_overwrite_id"] = selected_id
                            st.rerun()
                        else:
                            load_demo_family_into_state(st.session_state, demo_by_id[selected_id])
                            st.rerun()

                if applied_demo_id and applied_demo_id in demo_by_id:
                    active_fam = demo_by_id[applied_demo_id]
                    active_lbl = active_fam.label_ur if language == "ur" else active_fam.label_en
                    st.info(t("demo_loaded_badge", language).format(name=active_lbl))


def render_tell_us_stage(language: str, on_back_home: Callable[[], None]) -> None:
    """Render Stage 1: Tell Us (Location, Household, Dynamic Members, Special)."""
    st.caption(t("stage_tell_us_subtitle", language))
    st.info(t("privacy_warning", language))

    if st.session_state.pop("clear_done_banner", False):
        st.success(t("clear_done_msg", language))

    _render_quick_start_helpers(language)

    # A. Location Information
    with st.container(border=True):
        _render_section_header("sec_location_title", "sec_location_desc", language)
        provinces = [p.value for p in Province]
        areas = [a.value for a in AreaType]
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            _sync_selectbox(
                "form_province", "form_province_widget", "province_label", provinces, "province_", language
            )
            _sync_text(
                "form_city",
                t("city_label", language),
                placeholder=t("city_placeholder", language),
            )
        with c2:
            _sync_text(
                "form_district",
                t("district_label", language),
                placeholder=t("district_placeholder", language),
            )
            _sync_selectbox(
                "form_area_type", "form_area_widget", "area_type_label", areas, "area_", language
            )

    # B. Household Information
    with st.container(border=True):
        _render_section_header("sec_household_title", "sec_household_desc", language)
        income_sources = [s.value for s in IncomeSource]
        housing_options = [h.value for h in HousingStatus]
        h1, h2 = st.columns(2, gap="medium")
        with h1:
            _sync_number("form_household_size", t("household_size_label", language), min_value=1, step=1)
            _sync_number("form_monthly_income", t("monthly_income_label", language), min_value=0, step=1000)
            _sync_selectbox(
                "form_housing_status",
                "form_housing_widget",
                "housing_status_label",
                housing_options,
                "housing_",
                language,
            )
        with h2:
            _sync_number("form_earning_members", t("earning_members_label", language), min_value=0, step=1)
            _sync_selectbox(
                "form_income_source",
                "form_income_source_widget",
                "income_source_label",
                income_sources,
                "income_",
                language,
            )

    # C. Dynamic Family Members
    with st.container(border=True):
        _render_section_header("sec_members_title", "sec_members_desc", language)
        members: List[Dict[str, Any]] = st.session_state["assessment_members"]
        genders = [g.value for g in Gender]
        relationships = [r.value for r in Relationship]
        edu_statuses = [e.value for e in EducationStatus]
        edu_levels = [e.value for e in EducationLevel]
        employments = [e.value for e in EmploymentStatus]

        if not members:
            st.caption(t("no_members_added", language))

        remove_idx: Optional[int] = None
        for idx, mem in enumerate(members):
            uid = mem.setdefault("uid", idx + 1)
            with st.container(border=True):
                mh1, mh2 = st.columns([3.0, 1.0], vertical_alignment="center")
                with mh1:
                    st.markdown(f"**{t('member_card_title', language).format(num=idx + 1)}**")
                with mh2:
                    if st.button(
                        t("btn_remove_member", language),
                        key=f"mem_remove_{uid}",
                        use_container_width=True,
                    ):
                        remove_idx = idx

                mc1, mc2, mc3 = st.columns(3, gap="medium")
                with mc1:
                    mem["name"] = st.text_input(
                        t("member_name_label", language),
                        value=mem.get("name", ""),
                        placeholder=t("member_name_placeholder", language),
                        key=_wkey(f"mem_{uid}_name", language),
                    )
                    mem["relationship"] = st.selectbox(
                        t("member_relationship_label", language),
                        options=relationships,
                        index=relationships.index(mem.get("relationship", Relationship.UNKNOWN.value)),
                        format_func=lambda v: t(f"rel_{v}", language),
                        key=_wkey(f"mem_{uid}_rel", language),
                    )
                with mc2:
                    mem["age"] = int(
                        st.number_input(
                            t("member_age_label", language),
                            min_value=0,
                            max_value=120,
                            value=int(mem.get("age", 0)),
                            step=1,
                            key=_wkey(f"mem_{uid}_age", language),
                        )
                    )
                    mem["education_status"] = st.selectbox(
                        t("member_education_status_label", language),
                        options=edu_statuses,
                        index=edu_statuses.index(mem.get("education_status", EducationStatus.UNKNOWN.value)),
                        format_func=lambda v: t(f"edustatus_{v}", language),
                        key=_wkey(f"mem_{uid}_edustatus", language),
                    )
                with mc3:
                    mem["gender"] = st.selectbox(
                        t("member_gender_label", language),
                        options=genders,
                        index=genders.index(mem.get("gender", Gender.UNKNOWN.value)),
                        format_func=lambda v: t(f"gender_{v}", language),
                        key=_wkey(f"mem_{uid}_gender", language),
                    )
                    mem["employment_status"] = st.selectbox(
                        t("member_employment_label", language),
                        options=employments,
                        index=employments.index(mem.get("employment_status", EmploymentStatus.UNKNOWN.value)),
                        format_func=lambda v: t(f"emp_{v}", language),
                        key=_wkey(f"mem_{uid}_emp", language),
                    )

                # Conditional student/education level question
                if should_show_member_education_level(mem["education_status"]):
                    mem["education_level"] = st.selectbox(
                        t("member_education_level_label", language),
                        options=edu_levels,
                        index=edu_levels.index(mem.get("education_level", EducationLevel.UNKNOWN.value)),
                        format_func=lambda v: t(f"edu_{v}", language),
                        key=_wkey(f"mem_{uid}_edulevel", language),
                    )

        if remove_idx is not None:
            members.pop(remove_idx)
            st.rerun()

        if st.button(t("btn_add_member", language), key="add_member_btn"):
            new_mem = default_member_dict()
            new_mem["uid"] = st.session_state["member_next_uid"]
            st.session_state["member_next_uid"] += 1
            members.append(new_mem)
            # Keep total family size sensible without overwriting larger numbers
            if int(st.session_state["form_household_size"]) < len(members):
                st.session_state["form_household_size"] = len(members)
                _bump_widget_version(st.session_state)
            st.rerun()

    # D. Special Household Circumstances (with smart conditional follow-ups)
    with st.container(border=True):
        _render_section_header("sec_special_title", "sec_special_desc", language)
        s1, s2 = st.columns(2, gap="medium")
        with s1:
            _sync_tri_select("form_widow_tri", "form_widow_widget", "widow_headed_label", language)
            bisp_bool = _sync_tri_select(
                "form_bisp_tri", "form_bisp_widget", "bisp_support_label", language
            )
            if should_show_bisp_category(bisp_bool):
                bisp_cats = [b.value for b in BispCategory]
                _sync_selectbox(
                    "form_bisp_category",
                    "form_bisp_cat_widget",
                    "bisp_category_label",
                    bisp_cats,
                    "bisp_",
                    language,
                )
            _sync_tri_select(
                "form_edu_support_tri",
                "form_edu_support_widget",
                "edu_support_need_label",
                language,
            )
        with s2:
            disability_bool = _sync_tri_select(
                "form_disability_tri",
                "form_disability_widget",
                "disability_any_label",
                language,
            )
            if should_show_disability_members(disability_bool):
                if members:
                    st.caption(t("disability_members_label", language))
                    for idx, mem in enumerate(members):
                        uid = mem.setdefault("uid", idx + 1)
                        label = mem.get("name") or t("member_unnamed_fallback", language).format(num=idx + 1)
                        mem["is_disabled"] = st.checkbox(
                            f"{label} ({mem.get('age', 0)} {t('member_age_suffix', language)})",
                            value=bool(mem.get("is_disabled", False)),
                            key=_wkey(f"mem_{uid}_disabled", language),
                        )
                else:
                    st.caption(t("disability_add_member_hint", language))

            plot_bool = _sync_tri_select(
                "form_plot_tri", "form_plot_widget", "residential_plot_label", language
            )
            if should_show_plot_details(plot_bool):
                _sync_text(
                    "form_plot_details",
                    t("residential_plot_details_label", language),
                    placeholder=t("residential_plot_placeholder", language),
                    max_chars=300,
                )

            _sync_checkbox("form_agri_land", t("agri_land_label", language))

        _sync_textarea(
            "form_notes",
            t("notes_label", language),
            placeholder=t("notes_placeholder", language),
            max_chars=1000,
        )

    # Validation & Stage Navigation
    validation_errors: List[str] = st.session_state.get("stage1_errors", [])
    for err in validation_errors:
        st.error(err)

    st.markdown("<div style='height:0.4rem'></div>", unsafe_allow_html=True)
    nav_l, nav_c, nav_r = st.columns([1.0, 1.3, 1.3], gap="medium")
    with nav_l:
        if st.button(t("btn_back", language), key="stage1_back_btn", use_container_width=True):
            on_back_home()
    with nav_c:
        render_clear_all_control(language, key_prefix="stage1")
    with nav_r:
        if st.button(
            t("btn_next_review", language),
            key="stage1_next_review_btn",
            type="primary",
            use_container_width=True,
        ):
            profile, errors = validate_and_build_profile(st.session_state, language=language)
            if errors:
                st.session_state["stage1_errors"] = errors
                st.rerun()
            st.session_state["stage1_errors"] = []
            st.session_state["confirmed_profile"] = profile
            st.session_state["assessment_stage"] = "check_details"
            st.rerun()


def _render_validation_assistant(
    profile: FamilyProfile,
    schemes: List[Scheme],
    language: str,
) -> ProfileValidationReport:
    """Render deterministic Profile Completeness & Validation Assistant in Stage 2.

    Shows completeness status (distinct from eligibility), blocking errors,
    clarifications, conditional follow-ups, optional tips, Re-run Validation,
    Skip Optional, and optional consent-gated read-only AI clarification tips.
    """
    report = validate_family_profile(profile, schemes=schemes)

    status_map = {
        "complete": (t("pval_status_complete", language), "hd-status-green", "hd-border-green"),
        "needs_clarification": (
            t("pval_status_needs_clarification", language),
            "hd-status-blue",
            "hd-border-blue",
        ),
        "incomplete": (t("pval_status_incomplete", language), "hd-status-red", "hd-border-red"),
    }
    status_label, badge_cls, border_cls = status_map[report.completeness_status]

    st.markdown(
        f"""
        <div class="hd-scheme-card {border_cls}" style="margin-bottom:0.85rem;">
            <div class="hd-scheme-header">
                <p class="hd-scheme-title">{_esc(t('pval_section_title', language))}</p>
                <span class="hd-status-badge {badge_cls}">{_esc(status_label)}</span>
            </div>
            <p class="hd-scheme-desc">{_esc(t('pval_section_subtitle', language))}</p>
            <p class="hd-scheme-sub">{_esc(t('pval_completeness_disclaimer', language))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.pop("pval_revalidated_banner", False):
        st.success(t("pval_revalidated_msg", language))
    if st.session_state.get("pval_skipped_optional", False):
        st.info(t("pval_skipped_optional_msg", language))

    if report.errors:
        st.error(f"**{t('pval_errors_title', language)}**")
        for issue in report.errors:
            msg = issue.message_ur if language == "ur" else issue.message_en
            st.write(f"- {msg}")

    if report.clarifications:
        st.warning(f"**{t('pval_clarify_title', language)}**")
        for issue in report.clarifications:
            msg = issue.message_ur if language == "ur" else issue.message_en
            st.write(f"- {msg}")

    if report.follow_up_questions:
        st.markdown(f"**{t('pval_followups_title', language)}**")
        for fq in report.follow_up_questions:
            q_text = fq.question_ur if language == "ur" else fq.question_en
            why_text = fq.why_ur if language == "ur" else fq.why_en
            st.write(f"- **{q_text}**  \n  _{why_text}_")

    if report.optional_suggestions and not st.session_state.get("pval_skipped_optional", False):
        with st.expander(t("pval_optional_title", language), expanded=False):
            st.caption(t("pval_optional_note", language))
            for issue in report.optional_suggestions:
                msg = issue.message_ur if language == "ur" else issue.message_en
                st.write(f"- {msg}")

    # Action controls: Re-run Validation & Skip Optional
    va1, va2, _ = st.columns([1.15, 1.35, 1.5], gap="small")
    with va1:
        if st.button(
            t("pval_btn_revalidate", language),
            key="pval_revalidate_btn",
            use_container_width=True,
        ):
            st.session_state["pval_revalidated_banner"] = True
            st.rerun()
    with va2:
        if report.optional_suggestions and not st.session_state.get("pval_skipped_optional", False):
            if st.button(
                t("pval_btn_skip_optional", language),
                key="pval_skip_optional_btn",
                use_container_width=True,
            ):
                st.session_state["pval_skipped_optional"] = True
                st.rerun()

    # Optional consent-gated read-only Gemini clarification help
    if report.clarifications or report.follow_up_questions or report.missing_scheme_specific:
        with st.expander(t("pval_btn_ai_help", language), expanded=False):
            ai_ready = is_ai_available()
            if not ai_ready:
                st.warning(t("pval_ai_unavailable", language))
            consent = st.checkbox(
                t("pval_ai_consent_label", language),
                value=bool(st.session_state.get("pval_ai_consent", False)),
                key=_wkey("w_pval_ai_consent"),
            )
            st.session_state["pval_ai_consent"] = consent
            if st.button(
                t("pval_btn_ai_help", language),
                key="pval_ai_help_btn",
                use_container_width=True,
            ):
                if not consent:
                    st.warning(t("pval_ai_consent_required", language))
                elif not ai_ready:
                    st.session_state["pval_ai_error_key"] = "pval_ai_unavailable"
                else:
                    with st.spinner(t("ai_processing", language)):
                        try:
                            suggestion = agents.suggest_profile_clarifications(
                                profile=profile,
                                report=report,
                                user_description=str(st.session_state.get("ai_description_text", "")),
                                language=language,
                                consent_given=True,
                            )
                        except ConsentRequiredError:
                            st.warning(t("pval_ai_consent_required", language))
                        except LLMTimeoutError:
                            st.session_state["pval_ai_error_key"] = "pval_ai_timeout"
                        except LLMUnavailableError:
                            st.session_state["pval_ai_error_key"] = "pval_ai_unavailable"
                        else:
                            st.session_state["pval_ai_error_key"] = None
                            st.session_state["pval_ai_suggestions"] = suggestion

            if st.session_state.get("pval_ai_error_key"):
                st.warning(t(st.session_state["pval_ai_error_key"], language))

            ai_sugg: Optional[ClarificationSuggestionResponse] = st.session_state.get(
                "pval_ai_suggestions"
            )
            if ai_sugg is not None:
                st.markdown(f"**{t('pval_ai_title', language)}**")
                st.caption(t("pval_ai_readonly_note", language))
                questions = (
                    ai_sugg.follow_up_questions_ur
                    if language == "ur"
                    else ai_sugg.follow_up_questions_en
                )
                explanations = (
                    ai_sugg.explanations_ur
                    if language == "ur"
                    else ai_sugg.explanations_en
                )
                for q in questions:
                    st.write(f"- {q}")
                for exp in explanations:
                    st.caption(exp)

    return report


def render_check_details_stage(language: str, schemes: List[Scheme]) -> None:
    """Render Stage 2: Professional Review Screen.

    Does NOT run eligibility matching until the user clicks Confirm Details.
    """
    profile: Optional[FamilyProfile] = st.session_state.get("confirmed_profile")
    if profile is None:
        st.session_state["assessment_stage"] = "tell_us"
        st.rerun()
        return

    st.markdown(f"## {t('review_heading', language)}")
    st.caption(t("review_subtitle", language))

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
    location_text = ", ".join(location_parts)
    bisp_text = _format_tri(profile.receives_bisp_support, language)
    if profile.receives_bisp_support is True and profile.bisp_category != BispCategory.UNKNOWN:
        bisp_text = f"{bisp_text} — {t(f'bisp_{profile.bisp_category.value}', language)}"

    # Card 1: HOUSEHOLD SUMMARY
    st.markdown(
        f"""
        <div class="hd-review-card">
            <div class="hd-review-card-title">{_esc(t('review_household_title', language))}</div>
            <div class="hd-review-grid">
                <div>
                    <div class="hd-review-label">{_esc(t('review_location_label', language))}</div>
                    <div class="hd-review-value">{_esc(location_text)}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('review_size_label', language))}</div>
                    <div class="hd-review-value">{_esc(profile.household_size)}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('review_income_label', language))}</div>
                    <div class="hd-review-value"><span class="hd-ltr-token">PKR {profile.monthly_income_pkr or 0:,}</span></div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('review_earning_label', language))}</div>
                    <div class="hd-review-value">{_esc(profile.earning_members if profile.earning_members is not None else 0)}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('review_income_source_label', language))}</div>
                    <div class="hd-review-value">{_esc(t(f'income_{profile.income_source.value}', language))}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('review_bisp_label', language))}</div>
                    <div class="hd-review-value">{_esc(bisp_text)}</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Card 2: FAMILY MEMBERS
    if profile.members:
        member_rows_html = []
        for idx, mem in enumerate(profile.members):
            label = get_member_display_label(idx, mem, language)
            edu_text = t(f"edustatus_{mem.education_status.value}", language)
            if mem.education_level not in (EducationLevel.UNKNOWN, EducationLevel.NONE):
                edu_text = f"{edu_text} ({t(f'edu_{mem.education_level.value}', language)})"
            meta_parts = [
                f"{t('review_member_age', language)}: {mem.age} {t('member_age_suffix', language)}",
                f"{t('review_member_relationship', language)}: {t(f'rel_{mem.relationship.value}', language)}",
                f"{t('review_member_education', language)}: {edu_text}",
                f"{t('review_member_employment', language)}: {t(f'emp_{mem.employment_status.value}', language)}",
            ]
            if mem.gender != Gender.UNKNOWN:
                meta_parts.append(
                    f"{t('review_member_gender', language)}: {t(f'gender_{mem.gender.value}', language)}"
                )
            if mem.is_disabled:
                meta_parts.append(t("review_member_disability", language))
            member_rows_html.append(
                f'<div class="hd-member-review-row">'
                f'<p class="hd-member-review-name">{_esc(label)}</p>'
                f'<p class="hd-member-review-meta">{_esc("  ·  ".join(meta_parts))}</p>'
                f"</div>"
            )
        members_inner = "".join(member_rows_html)
    else:
        members_inner = f'<p class="hd-member-review-meta">{_esc(t("review_no_members", language))}</p>'

    st.markdown(
        f"""
        <div class="hd-review-card">
            <div class="hd-review-card-title">{_esc(t('review_members_title', language))}</div>
            {members_inner}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Card 3: SPECIAL CIRCUMSTANCES
    disability_text = _format_tri(profile.has_person_with_disability, language)
    if profile.disability_member_indices:
        flagged_names = [
            get_member_display_label(i, profile.members[i], language)
            for i in profile.disability_member_indices
            if i < len(profile.members)
        ]
        if flagged_names:
            disability_text = f"{disability_text} ({', '.join(flagged_names)})"

    plot_text = _format_tri(profile.owns_residential_plot, language)
    if profile.owns_residential_plot is True and profile.residential_plot_details:
        plot_text = f"{plot_text} — {profile.residential_plot_details}"

    notes_html = ""
    if profile.additional_notes:
        notes_html = (
            f'<div style="margin-top:0.85rem;padding-top:0.65rem;border-top:1px solid #E1E8E4;">'
            f'<div class="hd-review-label">{_esc(t("review_notes", language))}</div>'
            f'<div class="hd-review-value" style="font-weight:500;">{_esc(profile.additional_notes)}</div>'
            f"</div>"
        )

    st.markdown(
        f"""
        <div class="hd-review-card">
            <div class="hd-review-card-title">{_esc(t('review_special_title', language))}</div>
            <div class="hd-review-grid">
                <div>
                    <div class="hd-review-label">{_esc(t('review_widow_headed', language))}</div>
                    <div class="hd-review-value">{_esc(_format_tri(profile.has_widow, language))}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('review_disability_info', language))}</div>
                    <div class="hd-review-value">{_esc(disability_text)}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('review_edu_support', language))}</div>
                    <div class="hd-review-value">{_esc(_format_tri(profile.needs_educational_support, language))}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('review_housing', language))}</div>
                    <div class="hd-review-value">{_esc(t(f'housing_{profile.housing_status.value}', language))}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('review_plot', language))}</div>
                    <div class="hd-review-value">{_esc(plot_text)}</div>
                </div>
                <div>
                    <div class="hd-review-label">{_esc(t('review_agri_land', language))}</div>
                    <div class="hd-review-value">{_esc(_format_tri(profile.owns_agricultural_land, language))}</div>
                </div>
            </div>
            {notes_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

    report = _render_validation_assistant(profile, schemes, language)

    st.info(t("review_confirm_notice", language))
    if not report.is_valid:
        st.error(t("pval_blocked_matching", language))

    b1, b2, b3 = st.columns([1.2, 1.2, 1.4], gap="medium")
    with b1:
        if st.button(
            t("btn_edit_info", language),
            key="review_edit_btn",
            use_container_width=True,
        ):
            st.session_state["assessment_stage"] = "tell_us"
            st.rerun()
    with b2:
        render_clear_all_control(language, key_prefix="stage2")
    with b3:
        if st.button(
            t("btn_confirm_details", language),
            key="review_confirm_btn",
            type="primary",
            disabled=not report.is_valid,
            use_container_width=True,
        ):
            # Re-verify deterministically in Python before calling matcher.
            final_check = validate_family_profile(profile, schemes=schemes)
            if not final_check.is_valid:
                st.error(t("pval_blocked_matching", language))
                return
            st.session_state["last_profile"] = profile
            st.session_state["last_results"] = match_schemes(profile, schemes)
            st.session_state["assessment_stage"] = "matches"
            st.rerun()


def render_apply_stage(
    language: str,
    generate_pdf_fn: Callable[..., bytes],
) -> None:
    """Render Stage 4: Document checklists and draft application summary PDF."""
    profile: Optional[FamilyProfile] = st.session_state.get("last_profile")
    results: Optional[List[MatchResult]] = st.session_state.get("last_results")
    if profile is None or results is None:
        st.session_state["assessment_stage"] = "tell_us"
        st.rerun()
        return

    st.markdown(f"## {t('apply_heading', language)}")
    st.caption(t("apply_subtitle", language))
    st.warning(t("apply_non_submission_note", language))

    may_qualify = [r for r in results if r.status == MatchStatus.MAY_QUALIFY]
    if not may_qualify:
        st.info(t("apply_no_matches", language))
    else:
        for res in may_qualify:
            name = res.scheme.name_ur if language == "ur" else res.scheme.name_en
            with st.container(border=True):
                st.markdown(f"### {name}")
                if res.scheme.required_documents:
                    st.markdown(f"**{t('checklist_header', language)}**")
                    for doc_item in res.scheme.required_documents:
                        doc_name = doc_item.name_ur if language == "ur" else doc_item.name_en
                        st.write(f"- [ ] {doc_name}")
                else:
                    st.caption(t("no_documents_listed", language))

    pdf_bytes = generate_pdf_fn(profile, results, language=language)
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

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
    b1, _ = st.columns([1.2, 2.8])
    with b1:
        if st.button(t("btn_back_matches", language), key="apply_back_btn", use_container_width=True):
            st.session_state["assessment_stage"] = "matches"
            st.rerun()
