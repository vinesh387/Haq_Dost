"""Deterministic Family Profile Validation and Missing Information Assistant.

Responsibilities (100% pure Python — zero AI/LLM calls):
- Categorize existing FamilyProfile fields into basic-required, verified-scheme-specific,
  and optional fields without making every field mandatory.
- Detect missing, out-of-range, inconsistent, ambiguous, and contradictory values
  between household-level fields and dynamic FamilyMember entries.
- Generate conditional follow-up questions ONLY when relevant to the family's
  circumstances or an available verified scheme.
- Never convert unknown values into zero, false, or assumed answers.
- Never treat profile completeness as scheme eligibility.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from models import (
    AreaType,
    BispCategory,
    EducationLevel,
    EducationStatus,
    FamilyProfile,
    FollowUpQuestion,
    HousingStatus,
    IncomeSource,
    ProfileValidationReport,
    Province,
    Scheme,
    ValidationIssue,
    ValidationSeverity,
    contains_cnic,
)
from texts import t

# Basic fields required to identify a household profile cleanly before matching.
BASIC_REQUIRED_FIELDS = (
    "province",
    "district",
    "city",
    "area_type",
    "household_size",
)

# Optional fields that can enrich context without ever blocking matching.
OPTIONAL_PROFILE_FIELDS = (
    "earning_members",
    "income_source",
    "housing_status",
    "receives_bisp_support",
    "needs_educational_support",
    "owns_agricultural_land",
    "owns_residential_plot",
)


def _issue(
    field_name: str,
    severity: ValidationSeverity,
    message_key: str,
    scheme_names: Optional[List[str]] = None,
    **fmt_kwargs: object,
) -> ValidationIssue:
    msg_en = t(message_key, "en")
    msg_ur = t(message_key, "ur")
    if fmt_kwargs:
        msg_en = msg_en.format(**fmt_kwargs)
        msg_ur = msg_ur.format(**fmt_kwargs)
    return ValidationIssue(
        field=field_name,
        severity=severity,
        message_key=message_key,
        message_en=msg_en,
        message_ur=msg_ur,
        scheme_names=list(scheme_names or []),
    )


def _follow_up(
    field: str,
    question_key: str,
    why_key: str,
    related_schemes: Optional[List[str]] = None,
    is_optional: bool = True,
) -> FollowUpQuestion:
    return FollowUpQuestion(
        field=field,
        question_key=question_key,
        question_en=t(question_key, "en"),
        question_ur=t(question_key, "ur"),
        why_en=t(why_key, "en"),
        why_ur=t(why_key, "ur"),
        related_schemes=list(related_schemes or []),
        is_optional=is_optional,
    )


def get_verified_scheme_required_fields(schemes: List[Scheme]) -> Dict[str, List[str]]:
    """Map each required FamilyProfile field to the verified schemes that need it.

    Unverified schemes (`verified=False`) are intentionally ignored so the
    assistant never invents or enforces unverified government requirements.
    """
    mapping: Dict[str, List[str]] = {}

    def _add(field_name: str, scheme_name: str) -> None:
        bucket = mapping.setdefault(field_name, [])
        if scheme_name not in bucket:
            bucket.append(scheme_name)

    for scheme in schemes:
        if not scheme.verified:
            continue
        rules = scheme.eligibility_rules
        name = scheme.name_en
        if rules.allowed_provinces:
            _add("province", name)
        if rules.max_monthly_income_pkr is not None:
            _add("monthly_income_pkr", name)
        if rules.min_household_size is not None:
            _add("household_size", name)
        if rules.requires_female_head:
            _add("is_female_headed", name)
        if rules.requires_widow_in_household:
            _add("has_widow", name)
        if rules.requires_disability_in_household:
            _add("has_person_with_disability", name)
        if rules.requires_student_in_household:
            _add("has_student", name)
        if rules.requires_elderly_in_household:
            _add("has_elderly_member", name)
        if rules.min_education_level is not None:
            _add("highest_student_education", name)

    return mapping


def _is_field_missing_on_profile(profile: FamilyProfile, field_name: str) -> bool:
    """Return True only when a field is genuinely unknown/unset (never treats 0/False as missing)."""
    val = getattr(profile, field_name, None)
    if val is None:
        return True
    if field_name == "province":
        return val == Province.UNKNOWN
    if field_name == "area_type":
        return val == AreaType.UNKNOWN
    if field_name == "income_source":
        return val == IncomeSource.UNKNOWN
    if field_name == "housing_status":
        return val == HousingStatus.UNKNOWN
    if field_name == "highest_student_education":
        return val == EducationLevel.UNKNOWN
    if isinstance(val, str):
        return not val.strip()
    return False


def validate_family_profile(
    profile: FamilyProfile,
    schemes: Optional[List[Scheme]] = None,
) -> ProfileValidationReport:
    """Deterministically validate completeness, consistency, and conditional follow-ups."""
    scheme_list = list(schemes or [])
    verified_req_map = get_verified_scheme_required_fields(scheme_list)

    errors: List[ValidationIssue] = []
    clarifications: List[ValidationIssue] = []
    optional_suggestions: List[ValidationIssue] = []
    follow_ups: List[FollowUpQuestion] = []

    missing_required: List[str] = []
    missing_scheme_specific: List[str] = []
    missing_optional: List[str] = []
    ambiguous_fields: List[str] = []

    # 1. Basic required fields
    basic_msg_keys = {
        "province": "val_province_required",
        "district": "val_district_required",
        "city": "val_city_required",
        "area_type": "val_area_required",
        "household_size": "val_household_size_required",
    }
    for field_name in BASIC_REQUIRED_FIELDS:
        if _is_field_missing_on_profile(profile, field_name):
            missing_required.append(field_name)
            errors.append(_issue(field_name, ValidationSeverity.ERROR, basic_msg_keys[field_name]))

    # 2. Numeric & range consistency checks
    if profile.household_size is not None and profile.household_size < 1:
        errors.append(_issue("household_size", ValidationSeverity.ERROR, "val_household_size_required"))
    if profile.monthly_income_pkr is not None and profile.monthly_income_pkr < 0:
        errors.append(_issue("monthly_income_pkr", ValidationSeverity.ERROR, "val_income_negative"))
    if profile.earning_members is not None and profile.earning_members < 0:
        errors.append(_issue("earning_members", ValidationSeverity.ERROR, "val_earning_negative"))
    if (
        profile.earning_members is not None
        and profile.household_size is not None
        and profile.earning_members > profile.household_size
    ):
        errors.append(_issue("earning_members", ValidationSeverity.ERROR, "val_earning_exceeds_size"))
    if (
        profile.members
        and profile.household_size is not None
        and len(profile.members) > profile.household_size
    ):
        errors.append(
            _issue(
                "members",
                ValidationSeverity.ERROR,
                "val_members_exceed_size",
                added=len(profile.members),
                total=profile.household_size,
            )
        )

    # 3. Member-level & cross-field consistency checks
    has_disabled_member = any(m.is_disabled for m in profile.members)
    has_studying_member = any(m.education_status == EducationStatus.STUDYING for m in profile.members)
    has_elderly_member_row = any(m.age >= 60 for m in profile.members)

    for idx, member in enumerate(profile.members, start=1):
        if member.age < 0 or member.age > 120:
            errors.append(
                _issue("members", ValidationSeverity.ERROR, "val_member_age_invalid", num=idx)
            )
        if member.education_status == EducationStatus.STUDYING and member.education_level in (
            EducationLevel.UNKNOWN,
            EducationLevel.NONE,
        ):
            errors.append(
                _issue(
                    "members",
                    ValidationSeverity.ERROR,
                    "val_student_education_required",
                    num=idx,
                )
            )
        if contains_cnic(member.name):
            errors.append(_issue("members", ValidationSeverity.ERROR, "val_cnic_detected"))

    # Contradictory disability answers (blocking error)
    if profile.has_person_with_disability is False and has_disabled_member:
        errors.append(
            _issue(
                "has_person_with_disability",
                ValidationSeverity.ERROR,
                "pval_conflict_disability_false",
            )
        )
    elif profile.has_person_with_disability is True and profile.members and not has_disabled_member:
        ambiguous_fields.append("has_person_with_disability")
        clarifications.append(
            _issue(
                "has_person_with_disability",
                ValidationSeverity.CLARIFY,
                "pval_clarify_disability_member",
            )
        )

    # Contradictory student answers (blocking error)
    if profile.has_student is False and has_studying_member:
        errors.append(
            _issue("has_student", ValidationSeverity.ERROR, "pval_conflict_student_false")
        )

    # Contradictory elderly answer (blocking error)
    if profile.has_elderly_member is False and has_elderly_member_row:
        errors.append(
            _issue("has_elderly_member", ValidationSeverity.ERROR, "pval_conflict_elderly_false")
        )

    # CNIC guard across free text fields
    for text_field in ("district", "city", "residential_plot_details", "additional_notes"):
        if contains_cnic(getattr(profile, text_field, None)):
            errors.append(_issue(text_field, ValidationSeverity.ERROR, "val_cnic_detected"))

    # 4. Missing fields required by currently VERIFIED schemes
    for field_name, req_schemes in verified_req_map.items():
        if _is_field_missing_on_profile(profile, field_name):
            if field_name not in missing_scheme_specific:
                missing_scheme_specific.append(field_name)
            clarifications.append(
                _issue(
                    field_name,
                    ValidationSeverity.CLARIFY,
                    "pval_missing_for_verified_scheme",
                    scheme_names=req_schemes,
                    field=t(f"field_{field_name}", "en", fallback=field_name),
                    count=len(req_schemes),
                )
            )
            # Localize field name cleanly for Urdu
            clarifications[-1].message_ur = t("pval_missing_for_verified_scheme", "ur").format(
                field=t(f"field_{field_name}", "ur", fallback=field_name),
                count=len(req_schemes),
            )

    # 5. Conditional follow-up questions (triggered ONLY when relevant)
    if profile.monthly_income_pkr is None:
        if "monthly_income_pkr" not in ambiguous_fields:
            ambiguous_fields.append("monthly_income_pkr")
        income_schemes = verified_req_map.get("monthly_income_pkr", [])
        follow_ups.append(
            _follow_up(
                "monthly_income_pkr",
                "pval_fq_income",
                "pval_fq_income_why",
                related_schemes=income_schemes,
                is_optional=not bool(income_schemes),
            )
        )

    if profile.has_person_with_disability is True:
        disability_schemes = verified_req_map.get("has_person_with_disability", [])
        if disability_schemes:
            follow_ups.append(
                _follow_up(
                    "has_person_with_disability",
                    "pval_fq_disability_cert",
                    "pval_fq_disability_cert_why",
                    related_schemes=disability_schemes,
                    is_optional=True,
                )
            )
        if profile.members and not has_disabled_member:
            follow_ups.append(
                _follow_up(
                    "disability_member_indices",
                    "pval_fq_disability_which_member",
                    "pval_fq_disability_which_member_why",
                    related_schemes=disability_schemes,
                    is_optional=True,
                )
            )

    if (profile.has_student is True or has_studying_member) and (
        profile.highest_student_education == EducationLevel.UNKNOWN
    ):
        edu_schemes = verified_req_map.get("highest_student_education", [])
        follow_ups.append(
            _follow_up(
                "highest_student_education",
                "pval_fq_student_edu",
                "pval_fq_student_edu_why",
                related_schemes=edu_schemes,
                is_optional=not bool(edu_schemes),
            )
        )

    if profile.receives_bisp_support is True and profile.bisp_category == BispCategory.UNKNOWN:
        ambiguous_fields.append("bisp_category")
        clarifications.append(
            _issue("bisp_category", ValidationSeverity.CLARIFY, "pval_clarify_bisp_category")
        )
        follow_ups.append(
            _follow_up(
                "bisp_category",
                "pval_fq_bisp_cat",
                "pval_fq_bisp_cat_why",
                is_optional=True,
            )
        )

    if profile.owns_residential_plot is True and not (profile.residential_plot_details or "").strip():
        plot_schemes = [
            s.name_en
            for s in scheme_list
            if s.verified and s.category.value == "housing"
        ]
        if plot_schemes:
            follow_ups.append(
                _follow_up(
                    "residential_plot_details",
                    "pval_fq_plot_details",
                    "pval_fq_plot_details_why",
                    related_schemes=plot_schemes,
                    is_optional=True,
                )
            )

    if profile.has_widow is True and profile.is_female_headed is False:
        ambiguous_fields.append("is_female_headed")
        clarifications.append(
            _issue(
                "is_female_headed",
                ValidationSeverity.CLARIFY,
                "pval_clarify_widow_head",
            )
        )

    # 6. Optional fields that could improve matching context (never block)
    for opt_field in OPTIONAL_PROFILE_FIELDS:
        if _is_field_missing_on_profile(profile, opt_field):
            missing_optional.append(opt_field)
            optional_suggestions.append(
                _issue(
                    opt_field,
                    ValidationSeverity.OPTIONAL,
                    "pval_optional_field_tip",
                    field=t(f"field_{opt_field}", "en", fallback=opt_field),
                )
            )
            optional_suggestions[-1].message_ur = t("pval_optional_field_tip", "ur").format(
                field=t(f"field_{opt_field}", "ur", fallback=opt_field)
            )

    is_valid = len(errors) == 0
    if not is_valid:
        completeness_status = "incomplete"
    elif clarifications or ambiguous_fields or missing_scheme_specific:
        completeness_status = "needs_clarification"
    else:
        completeness_status = "complete"

    return ProfileValidationReport(
        is_valid=is_valid,
        completeness_status=completeness_status,
        missing_required=sorted(set(missing_required)),
        missing_scheme_specific=sorted(set(missing_scheme_specific)),
        missing_optional=sorted(set(missing_optional)),
        ambiguous_fields=sorted(set(ambiguous_fields)),
        errors=errors,
        clarifications=clarifications,
        optional_suggestions=optional_suggestions,
        follow_up_questions=follow_ups,
    )


def validate_raw_assessment_state(
    state: Dict[str, Any],
    schemes: Optional[List[Scheme]] = None,
) -> ProfileValidationReport:
    """Validate raw session state directly (catches invalid numbers/ages/conflicts before Pydantic).

    Used by the UI and tests to guarantee invalid or contradictory state values
    are surfaced clearly without discarding any user input.
    """
    errors: List[ValidationIssue] = []
    missing_required: List[str] = []

    province_val = state.get("form_province", Province.UNKNOWN.value)
    district_val = (state.get("form_district") or "").strip()
    city_val = (state.get("form_city") or "").strip()
    area_val = state.get("form_area_type", AreaType.UNKNOWN.value)

    if province_val == Province.UNKNOWN.value:
        missing_required.append("province")
        errors.append(_issue("province", ValidationSeverity.ERROR, "val_province_required"))
    if not district_val:
        missing_required.append("district")
        errors.append(_issue("district", ValidationSeverity.ERROR, "val_district_required"))
    if not city_val:
        missing_required.append("city")
        errors.append(_issue("city", ValidationSeverity.ERROR, "val_city_required"))
    if area_val == AreaType.UNKNOWN.value:
        missing_required.append("area_type")
        errors.append(_issue("area_type", ValidationSeverity.ERROR, "val_area_required"))

    household_size = int(state.get("form_household_size") or 0)
    earning_members = state.get("form_earning_members")
    monthly_income = state.get("form_monthly_income")

    if household_size < 1:
        missing_required.append("household_size")
        errors.append(_issue("household_size", ValidationSeverity.ERROR, "val_household_size_required"))
    if monthly_income is not None and int(monthly_income) < 0:
        errors.append(_issue("monthly_income_pkr", ValidationSeverity.ERROR, "val_income_negative"))
    if earning_members is not None and int(earning_members) < 0:
        errors.append(_issue("earning_members", ValidationSeverity.ERROR, "val_earning_negative"))
    if (
        earning_members is not None
        and household_size >= 1
        and int(earning_members) > household_size
    ):
        errors.append(_issue("earning_members", ValidationSeverity.ERROR, "val_earning_exceeds_size"))

    raw_members = list(state.get("assessment_members") or [])
    if household_size >= 1 and len(raw_members) > household_size:
        errors.append(
            _issue(
                "members",
                ValidationSeverity.ERROR,
                "val_members_exceed_size",
                added=len(raw_members),
                total=household_size,
            )
        )

    for idx, mem in enumerate(raw_members, start=1):
        age = int(mem.get("age", -1))
        if age < 0 or age > 120:
            errors.append(
                _issue("members", ValidationSeverity.ERROR, "val_member_age_invalid", num=idx)
            )
        if mem.get("education_status") == EducationStatus.STUDYING.value and mem.get(
            "education_level", EducationLevel.UNKNOWN.value
        ) in (EducationLevel.UNKNOWN.value, EducationLevel.NONE.value):
            errors.append(
                _issue("members", ValidationSeverity.ERROR, "val_student_education_required", num=idx)
            )
        if contains_cnic(mem.get("name")):
            errors.append(_issue("members", ValidationSeverity.ERROR, "val_cnic_detected"))

    plot_details_val = (state.get("form_plot_details") or "").strip()
    notes_val = (state.get("form_notes") or "").strip()
    if any(contains_cnic(txt) for txt in (district_val, city_val, plot_details_val, notes_val)):
        errors.append(_issue("additional_notes", ValidationSeverity.ERROR, "val_cnic_detected"))

    return ProfileValidationReport(
        is_valid=len(errors) == 0,
        completeness_status="incomplete" if errors else "complete",
        missing_required=sorted(set(missing_required)),
        errors=errors,
    )
