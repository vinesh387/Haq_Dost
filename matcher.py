"""Deterministic Python eligibility matching engine and JSON data loaders.

Architecture rules enforced here:
- Zero AI/LLM calls.
- Only schemes with `verified=True` AND `verification_status='verified'` are
  evaluated; all unverified or partially_verified schemes return
  `MatchStatus.UNVERIFIED`.
- Every mandatory rule produces a transparent `RuleEvaluation` record with
  outcome in {`passed`, `failed`, `unknown`, `not_applicable`}.
- Unknown values (`None`, `UNKNOWN`, missing) NEVER pass a rule.
- `MatchStatus.MAY_QUALIFY` is returned ONLY when zero mandatory rules fail
  and zero mandatory rules are unknown.
- Matching schemes return `MatchStatus.MAY_QUALIFY` (never "approved" or
  "definitely eligible").
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from models import (
    EDUCATION_ORDER,
    DemoFamily,
    DemoFamilyCatalog,
    FamilyProfile,
    MatchResult,
    MatchStatus,
    Province,
    RuleEvaluation,
    RuleOutcome,
    Scheme,
    SchemeCatalog,
    VerificationStatus,
)

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_SCHEMES_PATH = BASE_DIR / "data" / "schemes.json"
DEFAULT_DEMO_FAMILIES_PATH = BASE_DIR / "data" / "demo_families.json"


def load_schemes(path: Optional[Path] = None) -> List[Scheme]:
    """Load and Pydantic-validate schemes from JSON."""
    target = Path(path) if path else DEFAULT_SCHEMES_PATH
    raw = json.loads(target.read_text(encoding="utf-8"))
    catalog = SchemeCatalog.model_validate(raw)
    return catalog.schemes


def load_demo_families(path: Optional[Path] = None) -> List[DemoFamily]:
    """Load and Pydantic-validate fictional demo families from JSON."""
    target = Path(path) if path else DEFAULT_DEMO_FAMILIES_PATH
    raw = json.loads(target.read_text(encoding="utf-8"))
    catalog = DemoFamilyCatalog.model_validate(raw)
    return catalog.families


def _evidence_map(scheme: Scheme) -> Dict[str, str]:
    """Map rule field names to their documented official source URL."""
    return {ev.field: ev.source_url for ev in scheme.rule_evidence}


def evaluate_scheme(profile: FamilyProfile, scheme: Scheme) -> MatchResult:
    """Deterministically evaluate a single scheme against a household profile."""
    if not scheme.verified or scheme.verification_status != VerificationStatus.VERIFIED:
        if scheme.verification_status == VerificationStatus.PARTIALLY_VERIFIED:
            reason_en = (
                "This scheme is partially verified from official sources, but key eligibility "
                "thresholds or cycle details remain unconfirmed — excluded from eligibility matching."
            )
            reason_ur = (
                "یہ اسکیم سرکاری ذرائع سے جزوی طور پر تصدیق شدہ ہے، مگر اہم شرائط یا مرحلے کی "
                "تفصیلات غیر مصدقہ ہیں — اہلیت کی جانچ میں شامل نہیں ہے۔"
            )
        else:
            reason_en = (
                "This scheme is marked unverified and is excluded from eligibility matching."
            )
            reason_ur = "یہ اسکیم غیر تصدیق شدہ ہے اور اہلیت کی جانچ میں شامل نہیں ہے۔"
        return MatchResult(
            scheme=scheme,
            status=MatchStatus.UNVERIFIED,
            unmet_reasons_en=[reason_en],
            unmet_reasons_ur=[reason_ur],
        )

    rules = scheme.eligibility_rules
    ev_urls = _evidence_map(scheme)
    evaluations: List[RuleEvaluation] = []
    matched_en: List[str] = []
    matched_ur: List[str] = []
    unmet_en: List[str] = []
    unmet_ur: List[str] = []
    unknown_en: List[str] = []
    unknown_ur: List[str] = []
    missing_fields: List[str] = []

    def _record(ev: RuleEvaluation) -> None:
        evaluations.append(ev)
        if ev.outcome == RuleOutcome.PASSED:
            matched_en.append(ev.explanation_en)
            matched_ur.append(ev.explanation_ur)
        elif ev.outcome == RuleOutcome.FAILED:
            unmet_en.append(ev.explanation_en)
            unmet_ur.append(ev.explanation_ur)
        elif ev.outcome == RuleOutcome.UNKNOWN:
            unknown_en.append(ev.explanation_en)
            unknown_ur.append(ev.explanation_ur)
            missing_fields.append(ev.field)

    # 1. Province / geographic restriction
    if rules.allowed_provinces:
        allowed_str = ", ".join(p.value for p in rules.allowed_provinces)
        if profile.province == Province.UNKNOWN:
            _record(
                RuleEvaluation(
                    rule_name="Province / Region",
                    field="province",
                    outcome=RuleOutcome.UNKNOWN,
                    user_value="unknown",
                    required_condition=f"province in [{allowed_str}]",
                    explanation_en="Province is unknown — cannot verify provincial coverage.",
                    explanation_ur="صوبہ درج نہیں — صوبائی دائرہ کار کی تصدیق ممکن نہیں۔",
                    evidence_url=ev_urls.get("allowed_provinces"),
                )
            )
        elif profile.province in rules.allowed_provinces:
            _record(
                RuleEvaluation(
                    rule_name="Province / Region",
                    field="province",
                    outcome=RuleOutcome.PASSED,
                    user_value=profile.province.value,
                    required_condition=f"province in [{allowed_str}]",
                    explanation_en=f"Province matches ({profile.province.value}).",
                    explanation_ur=f"صوبہ مطابق ہے ({profile.province.value})۔",
                    evidence_url=ev_urls.get("allowed_provinces"),
                )
            )
        else:
            _record(
                RuleEvaluation(
                    rule_name="Province / Region",
                    field="province",
                    outcome=RuleOutcome.FAILED,
                    user_value=profile.province.value,
                    required_condition=f"province in [{allowed_str}]",
                    explanation_en="Province is outside this scheme's listed coverage.",
                    explanation_ur="صوبہ اس اسکیم کے درج دائرہ کار سے باہر ہے۔",
                    evidence_url=ev_urls.get("allowed_provinces"),
                )
            )
    else:
        evaluations.append(
            RuleEvaluation(
                rule_name="Province / Region",
                field="province",
                outcome=RuleOutcome.NOT_APPLICABLE,
                user_value=profile.province.value,
                required_condition="federal / nationwide",
                explanation_en="No provincial restriction applies to this scheme.",
                explanation_ur="اس اسکیم پر صوبائی پابندی لاگو نہیں ہوتی۔",
                evidence_url=ev_urls.get("allowed_provinces"),
            )
        )

    # 2. Maximum monthly income
    if rules.max_monthly_income_pkr is not None:
        limit = rules.max_monthly_income_pkr
        if profile.monthly_income_pkr is None:
            _record(
                RuleEvaluation(
                    rule_name="Maximum Monthly Income",
                    field="monthly_income_pkr",
                    outcome=RuleOutcome.UNKNOWN,
                    user_value="unknown",
                    required_condition=f"<= PKR {limit:,}",
                    explanation_en="Monthly income is unknown — cannot verify income limit.",
                    explanation_ur="ماہانہ آمدنی درج نہیں — آمدنی کی حد کی تصدیق ممکن نہیں۔",
                    evidence_url=ev_urls.get("max_monthly_income_pkr"),
                )
            )
        elif profile.monthly_income_pkr <= limit:
            _record(
                RuleEvaluation(
                    rule_name="Maximum Monthly Income",
                    field="monthly_income_pkr",
                    outcome=RuleOutcome.PASSED,
                    user_value=f"PKR {profile.monthly_income_pkr:,}",
                    required_condition=f"<= PKR {limit:,}",
                    explanation_en=(
                        f"Monthly income (PKR {profile.monthly_income_pkr:,}) is within the listed limit "
                        f"(PKR {limit:,})."
                    ),
                    explanation_ur=(
                        f"ماہانہ آمدنی (روپے {profile.monthly_income_pkr:,}) درج حد "
                        f"(روپے {limit:,}) کے اندر ہے۔"
                    ),
                    evidence_url=ev_urls.get("max_monthly_income_pkr"),
                )
            )
        else:
            _record(
                RuleEvaluation(
                    rule_name="Maximum Monthly Income",
                    field="monthly_income_pkr",
                    outcome=RuleOutcome.FAILED,
                    user_value=f"PKR {profile.monthly_income_pkr:,}",
                    required_condition=f"<= PKR {limit:,}",
                    explanation_en=(
                        f"Monthly income (PKR {profile.monthly_income_pkr:,}) exceeds the listed limit "
                        f"(PKR {limit:,})."
                    ),
                    explanation_ur=(
                        f"ماہانہ آمدنی (روپے {profile.monthly_income_pkr:,}) درج حد "
                        f"(روپے {limit:,}) سے زیادہ ہے۔"
                    ),
                    evidence_url=ev_urls.get("max_monthly_income_pkr"),
                )
            )

    # 3. Minimum household size
    if rules.min_household_size is not None:
        min_size = rules.min_household_size
        if profile.household_size is None:
            _record(
                RuleEvaluation(
                    rule_name="Minimum Household Size",
                    field="household_size",
                    outcome=RuleOutcome.UNKNOWN,
                    user_value="unknown",
                    required_condition=f">= {min_size}",
                    explanation_en="Household size is unknown — cannot verify minimum size.",
                    explanation_ur="خاندان کے افراد کی تعداد درج نہیں۔",
                    evidence_url=ev_urls.get("min_household_size"),
                )
            )
        elif profile.household_size >= min_size:
            _record(
                RuleEvaluation(
                    rule_name="Minimum Household Size",
                    field="household_size",
                    outcome=RuleOutcome.PASSED,
                    user_value=str(profile.household_size),
                    required_condition=f">= {min_size}",
                    explanation_en=(
                        f"Household size ({profile.household_size}) meets the minimum ({min_size})."
                    ),
                    explanation_ur=(
                        f"خاندان کے افراد ({profile.household_size}) کم از کم حد ({min_size}) کے مطابق ہیں۔"
                    ),
                    evidence_url=ev_urls.get("min_household_size"),
                )
            )
        else:
            _record(
                RuleEvaluation(
                    rule_name="Minimum Household Size",
                    field="household_size",
                    outcome=RuleOutcome.FAILED,
                    user_value=str(profile.household_size),
                    required_condition=f">= {min_size}",
                    explanation_en=(
                        f"Household size ({profile.household_size}) is below the minimum ({min_size})."
                    ),
                    explanation_ur=(
                        f"خاندان کے افراد ({profile.household_size}) کم از کم حد ({min_size}) سے کم ہیں۔"
                    ),
                    evidence_url=ev_urls.get("min_household_size"),
                )
            )

    # 4. Boolean household flags
    bool_checks = [
        (
            "Female-Headed Household",
            "requires_female_head",
            rules.requires_female_head,
            profile.is_female_headed,
            "is_female_headed",
            "Female-headed household requirement met.",
            "خاتون سربراہ خاندان کی شرط پوری ہوئی۔",
            "Requires a female-headed household.",
            "خاتون سربراہ خاندان ضروری ہے۔",
            "Female-headed household status is unknown.",
            "خاتون سربراہ خاندان کی حیثیت درج نہیں۔",
        ),
        (
            "Widow in Household",
            "requires_widow_in_household",
            rules.requires_widow_in_household,
            profile.has_widow,
            "has_widow",
            "Household includes a widow.",
            "خاندان میں بیوہ موجود ہے۔",
            "Requires a widow in the household.",
            "خاندان میں بیوہ کی موجودگی ضروری ہے۔",
            "Widow status in household is unknown.",
            "خاندان میں بیوہ کی حیثیت درج نہیں۔",
        ),
        (
            "Person with Disability",
            "requires_disability_in_household",
            rules.requires_disability_in_household,
            profile.has_person_with_disability,
            "has_person_with_disability",
            "Household includes a person with disability.",
            "خاندان میں معذور فرد موجود ہے۔",
            "Requires a person with disability in the household.",
            "خاندان میں معذور فرد کی موجودگی ضروری ہے۔",
            "Disability status in household is unknown.",
            "خاندان میں معذور فرد کی حیثیت درج نہیں۔",
        ),
        (
            "Student in Household",
            "requires_student_in_household",
            rules.requires_student_in_household,
            profile.has_student,
            "has_student",
            "Household includes a student.",
            "خاندان میں طالب علم موجود ہے۔",
            "Requires a student in the household.",
            "خاندان میں طالب علم کی موجودگی ضروری ہے۔",
            "Student status in household is unknown.",
            "خاندان میں طالب علم کی حیثیت درج نہیں۔",
        ),
        (
            "Elderly Member",
            "requires_elderly_in_household",
            rules.requires_elderly_in_household,
            profile.has_elderly_member,
            "has_elderly_member",
            "Household includes an elderly member.",
            "خاندان میں بزرگ فرد موجود ہے۔",
            "Requires an elderly member in the household.",
            "خاندان میں بزرگ فرد کی موجودگی ضروری ہے۔",
            "Elderly member status in household is unknown.",
            "خاندان میں بزرگ فرد کی حیثیت درج نہیں۔",
        ),
    ]

    for (
        rule_label,
        ev_key,
        required,
        actual,
        field_name,
        ok_en,
        ok_ur,
        fail_en,
        fail_ur,
        unk_en,
        unk_ur,
    ) in bool_checks:
        if not required:
            continue
        if actual is None:
            _record(
                RuleEvaluation(
                    rule_name=rule_label,
                    field=field_name,
                    outcome=RuleOutcome.UNKNOWN,
                    user_value="unknown",
                    required_condition="true",
                    explanation_en=unk_en,
                    explanation_ur=unk_ur,
                    evidence_url=ev_urls.get(ev_key),
                )
            )
        elif actual:
            _record(
                RuleEvaluation(
                    rule_name=rule_label,
                    field=field_name,
                    outcome=RuleOutcome.PASSED,
                    user_value="yes",
                    required_condition="true",
                    explanation_en=ok_en,
                    explanation_ur=ok_ur,
                    evidence_url=ev_urls.get(ev_key),
                )
            )
        else:
            _record(
                RuleEvaluation(
                    rule_name=rule_label,
                    field=field_name,
                    outcome=RuleOutcome.FAILED,
                    user_value="no",
                    required_condition="true",
                    explanation_en=fail_en,
                    explanation_ur=fail_ur,
                    evidence_url=ev_urls.get(ev_key),
                )
            )

    # 5. Minimum student education level
    if rules.min_education_level is not None:
        required_rank = EDUCATION_ORDER[rules.min_education_level]
        actual_rank = EDUCATION_ORDER[profile.highest_student_education]
        if actual_rank < 0:
            _record(
                RuleEvaluation(
                    rule_name="Minimum Education Level",
                    field="highest_student_education",
                    outcome=RuleOutcome.UNKNOWN,
                    user_value="unknown",
                    required_condition=f">= {rules.min_education_level.value}",
                    explanation_en="Student education level is unknown — cannot verify education requirement.",
                    explanation_ur="تعلیمی سطح درج نہیں — تعلیمی شرط کی تصدیق ممکن نہیں۔",
                    evidence_url=ev_urls.get("min_education_level"),
                )
            )
        elif actual_rank >= required_rank:
            _record(
                RuleEvaluation(
                    rule_name="Minimum Education Level",
                    field="highest_student_education",
                    outcome=RuleOutcome.PASSED,
                    user_value=profile.highest_student_education.value,
                    required_condition=f">= {rules.min_education_level.value}",
                    explanation_en=(
                        f"Education level ({profile.highest_student_education.value}) meets the minimum "
                        f"({rules.min_education_level.value})."
                    ),
                    explanation_ur=(
                        f"تعلیمی سطح ({profile.highest_student_education.value}) کم از کم حد "
                        f"({rules.min_education_level.value}) کے مطابق ہے۔"
                    ),
                    evidence_url=ev_urls.get("min_education_level"),
                )
            )
        else:
            _record(
                RuleEvaluation(
                    rule_name="Minimum Education Level",
                    field="highest_student_education",
                    outcome=RuleOutcome.FAILED,
                    user_value=profile.highest_student_education.value,
                    required_condition=f">= {rules.min_education_level.value}",
                    explanation_en=(
                        f"Education level ({profile.highest_student_education.value}) is below the minimum "
                        f"({rules.min_education_level.value})."
                    ),
                    explanation_ur=(
                        f"تعلیمی سطح ({profile.highest_student_education.value}) کم از کم حد "
                        f"({rules.min_education_level.value}) سے کم ہے۔"
                    ),
                    evidence_url=ev_urls.get("min_education_level"),
                )
            )

    if unmet_en:
        status = MatchStatus.DOES_NOT_MATCH
    elif unknown_en or missing_fields:
        status = MatchStatus.NEEDS_MORE_INFO
    else:
        status = MatchStatus.MAY_QUALIFY

    return MatchResult(
        scheme=scheme,
        status=status,
        rule_evaluations=evaluations,
        matched_reasons_en=matched_en,
        matched_reasons_ur=matched_ur,
        unmet_reasons_en=unmet_en,
        unmet_reasons_ur=unmet_ur,
        unknown_reasons_en=unknown_en,
        unknown_reasons_ur=unknown_ur,
        missing_fields=sorted(set(missing_fields)),
    )


def match_schemes(profile: FamilyProfile, schemes: List[Scheme]) -> List[MatchResult]:
    """Evaluate all schemes deterministically and return sorted results."""
    results = [evaluate_scheme(profile, scheme) for scheme in schemes]
    priority = {
        MatchStatus.MAY_QUALIFY: 0,
        MatchStatus.NEEDS_MORE_INFO: 1,
        MatchStatus.DOES_NOT_MATCH: 2,
        MatchStatus.UNVERIFIED: 3,
    }
    results.sort(key=lambda r: (priority[r.status], r.scheme.name_en.lower()))
    return results


def split_verified_results(
    results: List[MatchResult],
) -> Tuple[List[MatchResult], List[MatchResult]]:
    """Separate verified evaluations from unverified/partially-verified records."""
    verified = [r for r in results if r.status != MatchStatus.UNVERIFIED]
    unverified = [r for r in results if r.status == MatchStatus.UNVERIFIED]
    return verified, unverified
