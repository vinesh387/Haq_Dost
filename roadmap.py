"""Personalized Application Roadmap & Document Checklist generator for Haq Dost.

Design guarantees:
- Zero AI/LLM calls and zero modification of `matcher.py` eligibility rules.
- Never claims government eligibility, approval, or guaranteed acceptance.
- Strictly validates official government URLs (HTTPS + confirmed official domains).
- Never fabricates deadlines, phone numbers, office addresses, fees, or processing times.
- Never exposes CNIC numbers, raw family notes, or audio transcripts.
- Distinguishes between:
  1. `confirmed_required` : officially listed on a `verified=True` scheme.
  2. `may_be_requested`   : provisional context-based suggestion (NOT mandatory).
  3. `needs_confirmation` : listed on a non-verified scheme; requires office confirmation.
"""

from __future__ import annotations

import ipaddress
import re
from typing import Dict, List, Optional
from urllib.parse import urlparse

from models import (
    ApplicationStep,
    ChecklistDocument,
    DocumentCategory,
    FamilyProfile,
    MatchResult,
    OfficialSource,
    RoadmapStage,
    Scheme,
    SchemeRoadmap,
    UrlClassification,
    VerificationStatus,
)
from texts import t

# Explicitly approved hostnames backed ONLY by `data/schemes.json` official evidence.
# Do NOT treat arbitrary `*.gov.pk` or `*.edu.pk` websites as official application portals.
APPROVED_GOVERNMENT_APPLICATION_HOSTS = frozenset(
    {
        "8171.bisp.gov.pk",
        "bisp.gov.pk",
        "acag.punjab.gov.pk",
        "cmp.punjab.gov.pk",
        "honhaarscholarship.punjabhec.gov.pk",
        "scholarship.hec.gov.pk",
        "dpmis.punjab.gov.pk",
        "pbm.gov.pk",
    }
)

APPROVED_PROGRAMME_APPLICATION_HOSTS = frozenset(
    {
        "peef.org.pk",
    }
)

# Official source-only hostnames documented in `data/schemes.json`.
# These are valid for official source references, NOT automatically application portals.
APPROVED_GOVERNMENT_SOURCE_HOSTS = frozenset(
    {
        "swd.punjab.gov.pk",
        "hec.gov.pk",
        "pass.gov.pk",
        "punjab.gov.pk",
    }
)

_LOCAL_HOST_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home.arpa")
_HOSTNAME_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")

ROADMAP_STAGE_ORDER: tuple[RoadmapStage, ...] = (
    RoadmapStage.REVIEWING,
    RoadmapStage.PREPARING_DOCUMENTS,
    RoadmapStage.CONFIRMING_REQUIREMENTS,
    RoadmapStage.READY_TO_APPLY,
    RoadmapStage.APPLICATION_SUBMITTED,
    RoadmapStage.AWAITING_RESPONSE,
)


def _normalize_safe_https_host(url: Optional[str]) -> Optional[str]:
    """Parse and strictly validate HTTPS URL structure, returning normalized hostname or None."""
    if not url or not isinstance(url, str):
        return None
    cleaned = url.strip()
    if not cleaned:
        return None
    if any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in cleaned):
        return None
    try:
        parsed = urlparse(cleaned)
        port = parsed.port  # raises ValueError on malformed ports
    except ValueError:
        return None

    if parsed.scheme.lower() != "https":
        return None
    # Reject embedded credentials (user:pass@host)
    if parsed.username is not None or parsed.password is not None:
        return None
    # Reject unexpected ports (only default/443 permitted)
    if port is not None and port != 443:
        return None

    raw_host = parsed.hostname
    if not raw_host:
        return None
    host = raw_host.lower().rstrip(".")
    if not host or "." not in host or ".." in host:
        return None
    if host == "localhost" or any(host.endswith(suffix) for suffix in _LOCAL_HOST_SUFFIXES):
        return None

    # Reject IPv4 / IPv6 address hosts
    try:
        ipaddress.ip_address(host)
        return None
    except ValueError:
        pass

    # Strict DNS label validation
    if not all(_HOSTNAME_LABEL_RE.match(label) for label in host.split(".")):
        return None

    return host


def _matches_allowed_host(host: str, allowed_hosts: frozenset[str]) -> bool:
    """Return True only for exact match or genuine DNS subdomain of an allowed host."""
    return any(host == allowed or host.endswith(f".{allowed}") for allowed in allowed_hosts)


def classify_official_url(url: Optional[str]) -> UrlClassification:
    """Classify a URL strictly into one of the four trust tiers."""
    host = _normalize_safe_https_host(url)
    if host is None:
        return UrlClassification.REJECTED
    if _matches_allowed_host(host, APPROVED_GOVERNMENT_APPLICATION_HOSTS) or _matches_allowed_host(
        host, APPROVED_GOVERNMENT_SOURCE_HOSTS
    ):
        return UrlClassification.OFFICIAL_GOVERNMENT_PORTAL
    if _matches_allowed_host(host, APPROVED_PROGRAMME_APPLICATION_HOSTS):
        return UrlClassification.OFFICIAL_PROGRAMME_SITE
    return UrlClassification.REJECTED


def is_approved_application_url(url: Optional[str]) -> bool:
    """Return True only when `url` is explicitly approved as an official application portal."""
    host = _normalize_safe_https_host(url)
    if host is None:
        return False
    return _matches_allowed_host(host, APPROVED_GOVERNMENT_APPLICATION_HOSTS) or _matches_allowed_host(
        host, APPROVED_PROGRAMME_APPLICATION_HOSTS
    )


def validate_official_application_url(url: Optional[str]) -> bool:
    """Return True only when `url` passes strict HTTPS validation as an approved application portal."""
    return is_approved_application_url(url)


def get_roadmap_status(stage: RoadmapStage, language: str = "en") -> Dict[str, object]:
    """Return structured display metadata for a manual RoadmapStage."""
    idx = ROADMAP_STAGE_ORDER.index(stage) if stage in ROADMAP_STAGE_ORDER else 0
    step_num = idx + 1
    total = len(ROADMAP_STAGE_ORDER)
    label = t(f"rm_stage_{stage.value}", language)
    percent = round((step_num / total) * 100)
    return {
        "stage": stage.value,
        "step_number": step_num,
        "total_steps": total,
        "percent": percent,
        "label": label,
        "summary": t("rm_tracker_progress_fmt", language).format(num=step_num, label=label),
    }


def _scope_labels(scheme: Scheme) -> tuple[str, str]:
    if scheme.level == "federal" or scheme.province == "all":
        return t("res_card_scope_federal", "en"), t("res_card_scope_federal", "ur")
    provs = scheme.provinces or [scheme.province]
    en_parts = [t(f"province_{p}", "en", fallback=p) for p in provs]
    ur_parts = [t(f"province_{p}", "ur", fallback=p) for p in provs]
    return ", ".join(en_parts), "، ".join(ur_parts)


def get_scheme_document_checklist(
    scheme: Scheme,
    profile: Optional[FamilyProfile] = None,
) -> List[ChecklistDocument]:
    """Build a categorized checklist that never presents unverified items as mandatory."""
    docs: List[ChecklistDocument] = []
    seen_ids: set[str] = set()

    def _add(doc: ChecklistDocument) -> None:
        if doc.id not in seen_ids:
            seen_ids.add(doc.id)
            docs.append(doc)

    # 1. Documents recorded on the Scheme itself
    is_scheme_verified = (
        scheme.verified and scheme.verification_status == VerificationStatus.VERIFIED
    )
    for idx, item in enumerate(scheme.required_documents, start=1):
        category = (
            DocumentCategory.CONFIRMED_REQUIRED
            if is_scheme_verified
            else DocumentCategory.NEEDS_CONFIRMATION
        )
        _add(
            ChecklistDocument(
                id=f"{scheme.id}_listed_{idx}",
                name_en=item.name_en,
                name_ur=item.name_ur,
                category=category,
                is_mandatory=is_scheme_verified,
                notes_en=item.notes_en or (None if is_scheme_verified else t("rm_confirm_official", "en")),
                notes_ur=item.notes_ur or (None if is_scheme_verified else t("rm_confirm_official", "ur")),
            )
        )

    # 2. Provisional suggestions tailored to scheme/profile (NEVER marked mandatory!)
    def _suggest(doc_id: str, name_en: str, name_ur: str, note_en: str, note_ur: str) -> None:
        # Avoid duplicating an already-listed item with very similar wording.
        lower_en = name_en.lower()
        if any(lower_en in d.name_en.lower() or d.name_en.lower() in lower_en for d in docs):
            return
        _add(
            ChecklistDocument(
                id=f"{scheme.id}_suggest_{doc_id}",
                name_en=name_en,
                name_ur=name_ur,
                category=DocumentCategory.MAY_BE_REQUESTED,
                is_mandatory=False,
                notes_en=note_en,
                notes_ur=note_ur,
            )
        )

    confirm_en = "Subject to official confirmation. Do NOT upload or enter numbers in Haq Dost."
    confirm_ur = "سرکاری تصدیق سے مشروط۔ حق دوست میں نمبر یا تصویر درج نہ کریں۔"

    _suggest(
        "identity",
        "CNIC or Child B-Form (for official office verification only)",
        "شناختی کارڈ (CNIC) یا بچے کا ب فارم (صرف سرکاری دفتر میں تصدیق کے لیے)",
        confirm_en,
        confirm_ur,
    )

    if scheme.level == "provincial" and scheme.province != "all":
        prov_en, prov_ur = _scope_labels(scheme)
        _suggest(
            "domicile",
            f"{prov_en} Domicile / Proof of Residence",
            f"{prov_ur} ڈومیسائل / رہائش کا ثبوت",
            "Provincial programmes commonly check residency. Please confirm with the official department.",
            "صوبائی پروگراموں میں عموماً رہائش کی تصدیق ہوتی ہے۔ براہ کرم متعلقہ سرکاری محکمے سے تصدیق کریں۔",
        )

    if scheme.category.value == "scholarship" or (profile is not None and profile.has_student is True):
        _suggest(
            "education_records",
            "Educational certificates / enrollment verification",
            "تعلیمی اسناد / داخلے کی تصدیق",
            "May be requested for scholarship or education programmes. Please confirm with the official department.",
            "وظیفے یا تعلیمی پروگرام کے لیے مانگی جا سکتی ہے۔ براہ کرم متعلقہ سرکاری محکمے سے تصدیق کریں۔",
        )

    if scheme.eligibility_rules.max_monthly_income_pkr is not None or (
        profile is not None and profile.monthly_income_pkr is not None
    ):
        _suggest(
            "income_cert",
            "Income certificate or affidavit (if requested)",
            "آمدنی کا سرٹیفکیٹ یا حلف نامہ (اگر مانگا جائے)",
            "Only prepare after confirming whether the official department requires it.",
            "صرف متعلقہ محکمے سے تصدیق کے بعد تیار کریں۔",
        )

    if scheme.eligibility_rules.requires_disability_in_household or (
        profile is not None and profile.has_person_with_disability is True
    ):
        _suggest(
            "disability_cert",
            "Official Disability Certificate (if applicable)",
            "سرکاری معذوری سرٹیفکیٹ (اگر لاگو ہو)",
            "May be requested for disability-related support. Please confirm with the official department.",
            "معذوری سے متعلق امداد میں مانگا جا سکتا ہے۔ براہ کرم متعلقہ سرکاری محکمے سے تصدیق کریں۔",
        )

    _suggest(
        "official_form",
        "Official programme-specific application form",
        "متعلقہ پروگرام کا سرکاری درخواست فارم",
        "Obtain ONLY from the official government portal or designated office.",
        "صرف سرکاری پورٹل یا مجاز سرکاری دفتر سے حاصل کریں۔",
    )

    return docs


def get_application_steps(
    scheme: Scheme,
    profile: Optional[FamilyProfile] = None,
) -> List[ApplicationStep]:
    """Generate honest, bilingual step-by-step preparation guidance.

    Never invents deadlines, fees, phone numbers, addresses, or processing times.
    """
    is_scheme_verified = (
        scheme.verified and scheme.verification_status == VerificationStatus.VERIFIED
    )
    has_valid_url = validate_official_application_url(scheme.application_url)
    scope_en, scope_ur = _scope_labels(scheme)

    location_hint_en = ""
    location_hint_ur = ""
    if profile is not None and profile.district:
        location_hint_en = f" near your district ({profile.district})"
        location_hint_ur = f" اپنے ضلع ({profile.district}) کے قریب"

    steps: List[ApplicationStep] = [
        ApplicationStep(
            step_number=1,
            title_en="Review official scheme scope and status",
            title_ur="اسکیم کا سرکاری دائرہ کار اور حیثیت چیک کریں",
            instruction_en=(
                f"Confirm that this {scope_en} programme applies to your household and verify whether "
                "applications are currently open. Please confirm with the official department."
            ),
            instruction_ur=(
                f"تصدیق کریں کہ یہ {scope_ur} پروگرام آپ کے خاندان پر لاگو ہوتا ہے اور آیا درخواستیں "
                "اس وقت کھلی ہیں۔ براہ کرم متعلقہ سرکاری محکمے سے تصدیق کریں۔"
            ),
            is_verified=is_scheme_verified,
        ),
        ApplicationStep(
            step_number=2,
            title_en="Confirm exact eligibility rules directly",
            title_ur="اہلیت کی درست شرائط براہ راست تصدیق کریں",
            instruction_en=(
                "Check all current requirements, thresholds, and exclusions on official government "
                "publications before submitting anything. Do not rely on unofficial agents or social media."
            ),
            instruction_ur=(
                "درخواست جمع کروانے سے پہلے تمام موجودہ شرائط اور پابندیاں سرکاری اعلانات سے چیک کریں۔ "
                "غیر سرکاری ایجنٹوں یا سوشل میڈیا پر انحصار نہ کریں۔"
            ),
            is_verified=is_scheme_verified,
        ),
        ApplicationStep(
            step_number=3,
            title_en="Prepare only officially requested documents",
            title_ur="صرف سرکاری طور پر مطلوبہ دستاویزات تیار کریں",
            instruction_en=(
                "Use the document checklist below to track preparation. Never upload or enter CNIC numbers, "
                "bank account details, or document photos inside Haq Dost."
            ),
            instruction_ur=(
                "نیچے دی گئی فہرست سے تیاری کا جائزہ لیں۔ حق دوست میں اصلی CNIC نمبر، بینک تفصیلات "
                "یا دستاویزات کی تصاویر ہرگز اپ لوڈ نہ کریں۔"
            ),
            is_verified=False,
        ),
        ApplicationStep(
            step_number=4,
            title_en="Verify fees, deadlines, and submission channel",
            title_ur="فیس، آخری تاریخ اور جمع کروانے کا طریقہ تصدیق کریں",
            instruction_en=(
                (
                    f"Visit the validated official portal ({scheme.application_url}) or an authorized "
                    f"government office{location_hint_en} to confirm whether online or in-person submission "
                    "is open. Deadlines, fees, and processing times are not listed here — please confirm with the official department."
                )
                if has_valid_url
                else (
                    f"Contact an authorized government office{location_hint_en} to confirm the official "
                    "application method, deadline, fees, and processing time. Please confirm with the official department."
                )
            ),
            instruction_ur=(
                (
                    f"تصدیق شدہ سرکاری پورٹل ({scheme.application_url}) یا مجاز سرکاری دفتر"
                    f"{location_hint_ur} سے آن لائن یا دفتر میں جمع کروانے کا طریقہ چیک کریں۔ "
                    "آخری تاریخ، فیس یا کارروائی کا وقت یہاں درج نہیں — براہ کرم متعلقہ سرکاری محکمے سے تصدیق کریں۔"
                )
                if has_valid_url
                else (
                    f"درخواست کے سرکاری طریقے، آخری تاریخ، فیس اور وقت کی تصدیق کے لیے مجاز سرکاری دفتر"
                    f"{location_hint_ur} سے رابطہ کریں۔ براہ کرم متعلقہ سرکاری محکمے سے تصدیق کریں۔"
                )
            ),
            is_verified=has_valid_url,
        ),
        ApplicationStep(
            step_number=5,
            title_en="Submit directly and keep your official receipt",
            title_ur="براہ راست جمع کروائیں اور سرکاری رسید محفوظ رکھیں",
            instruction_en=(
                "Haq Dost does NOT submit applications. After applying directly through official channels, "
                "keep your official tracking receipt safely and track updates only through official sources."
            ),
            instruction_ur=(
                "حق دوست درخواست جمع نہیں کرواتا۔ سرکاری طریقے سے درخواست جمع کروانے کے بعد اپنی سرکاری "
                "رسید محفوظ رکھیں اور صورتحال صرف سرکاری ذرائع سے معلوم کریں۔"
            ),
            is_verified=False,
        ),
    ]
    return steps


def generate_application_roadmap(
    profile: Optional[FamilyProfile],
    scheme: Scheme,
    match_result: Optional[MatchResult] = None,
    current_stage: RoadmapStage = RoadmapStage.REVIEWING,
) -> SchemeRoadmap:
    """Build a complete, privacy-safe SchemeRoadmap without calling Gemini or matcher rules."""
    is_scheme_verified = (
        scheme.verified and scheme.verification_status == VerificationStatus.VERIFIED
    )
    is_info_only = not is_scheme_verified
    valid_app_url = is_approved_application_url(scheme.application_url)
    app_url_cls = (
        classify_official_url(scheme.application_url)
        if valid_app_url
        else UrlClassification.REJECTED
    )
    safe_app_url = scheme.application_url.strip() if (valid_app_url and scheme.application_url) else None

    safe_sources: List[OfficialSource] = [
        src
        for src in scheme.official_sources
        if classify_official_url(src.url)
        in (UrlClassification.OFFICIAL_GOVERNMENT_PORTAL, UrlClassification.OFFICIAL_PROGRAMME_SITE)
    ]

    scope_en, scope_ur = _scope_labels(scheme)

    warnings_en = [
        t("rm_warning_guidance_only", "en"),
        t("rm_warning_reqs_may_change", "en"),
        t("rm_warning_no_cnic", "en"),
        t("rm_warning_no_fees", "en"),
        t("rm_warning_no_guarantee", "en"),
    ]
    warnings_ur = [
        t("rm_warning_guidance_only", "ur"),
        t("rm_warning_reqs_may_change", "ur"),
        t("rm_warning_no_cnic", "ur"),
        t("rm_warning_no_fees", "ur"),
        t("rm_warning_no_guarantee", "ur"),
    ]
    if scheme.application_url and not valid_app_url:
        warnings_en.append(t("rm_invalid_url_warning", "en"))
        warnings_ur.append(t("rm_invalid_url_warning", "ur"))

    unverified_notes_en: List[str] = []
    unverified_notes_ur: List[str] = []
    if is_info_only and scheme.verification_note:
        unverified_notes_en.append(scheme.verification_note)
        unverified_notes_ur.append(scheme.verification_note)
    if match_result is not None and match_result.missing_fields:
        fields_en = ", ".join(t(f"field_{f}", "en", fallback=f) for f in match_result.missing_fields)
        fields_ur = "، ".join(t(f"field_{f}", "ur", fallback=f) for f in match_result.missing_fields)
        unverified_notes_en.append(f"Missing details for matching: {fields_en}.")
        unverified_notes_ur.append(f"میچنگ کے لیے غیر فراہم کردہ معلومات: {fields_ur}۔")

    # Never invent deadlines, fees, phone numbers, office addresses, or processing times.
    deadline_note_en = (
        f"Published deadline: {scheme.deadline}. Fees & processing time: {t('rm_confirm_official', 'en')}"
        if (is_scheme_verified and scheme.deadline)
        else t("rm_confirm_official", "en")
    )
    deadline_note_ur = (
        f"درج آخری تاریخ: {scheme.deadline}۔ فیس اور وقت: {t('rm_confirm_official', 'ur')}"
        if (is_scheme_verified and scheme.deadline)
        else t("rm_confirm_official", "ur")
    )

    return SchemeRoadmap(
        scheme_id=scheme.id,
        scheme_name_en=scheme.name_en,
        scheme_name_ur=scheme.name_ur,
        department=scheme.department,
        verification_status=scheme.verification_status,
        is_informational_only=is_info_only,
        scope_label_en=scope_en,
        scope_label_ur=scope_ur,
        summary_en=scheme.summary_en,
        summary_ur=scheme.summary_ur,
        application_method_en=(
            t("rm_method_online_portal", "en")
            if safe_app_url
            else t("rm_method_office_confirm", "en")
        ),
        application_method_ur=(
            t("rm_method_online_portal", "ur")
            if safe_app_url
            else t("rm_method_office_confirm", "ur")
        ),
        official_application_url=safe_app_url,
        is_valid_official_url=valid_app_url,
        application_url_classification=app_url_cls,
        office_contact_en=t("rm_confirm_official", "en"),
        office_contact_ur=t("rm_confirm_official", "ur"),
        deadline_note_en=deadline_note_en,
        deadline_note_ur=deadline_note_ur,
        warnings_en=warnings_en,
        warnings_ur=warnings_ur,
        unverified_notes_en=unverified_notes_en,
        unverified_notes_ur=unverified_notes_ur,
        documents=get_scheme_document_checklist(scheme, profile=profile),
        steps=get_application_steps(scheme, profile=profile),
        official_sources=safe_sources,
        current_stage=current_stage,
    )
