"""AI orchestration layer for Haq Dost.

Strictly enforces separation of concerns:
- Gemini may ONLY parse household descriptions, identify missing/uncertain fields,
  ask follow-up questions, and explain deterministic results in plain Urdu or English.
- Gemini NEVER makes eligibility decisions; those come exclusively from `matcher.py`.
- All AI outputs are validated with Pydantic models from `models.py`.
- User consent is REQUIRED before sending any household description to Gemini.
- CNIC-like sequences are redacted before any external request.
- Raw household messages are NEVER logged.
- Offline fallbacks work cleanly when no GEMINI_API_KEY is configured.
"""

from __future__ import annotations

from typing import List, Optional

from llm import GeminiClient, LLMUnavailableError
from models import (
    AreaType,
    ClarificationSuggestionResponse,
    ExplanationResponse,
    ExtractedProfileResponse,
    FamilyProfile,
    Language,
    MatchResult,
    MatchStatus,
    ProfileValidationReport,
    Province,
    contains_cnic,
    redact_cnic,
)
from texts import normalize_language, t

EXTRACTION_SYSTEM_PROMPT = (
    "You extract structured Pakistani household details from user text in English or Urdu for Haq Dost.\n"
    "CRITICAL RULES:\n"
    "1. NEVER invent or guess missing information.\n"
    "2. NEVER assume province, district, city, or rural/urban area.\n"
    "3. NEVER assume a household receives BISP support.\n"
    "4. NEVER assume the age or gender of family members.\n"
    "5. NEVER convert an uncertain statement into a confirmed fact; list it in uncertain_fields.\n"
    "6. Keep missing information as null or 'unknown' and list key gaps in missing_fields.\n"
    "7. Do NOT confuse total household members with dependent children "
    "(e.g., 'I have 4 children' does NOT mean household_size=4 if the parent is also in the household).\n"
    "8. Distinguish education levels accurately: university -> 'undergraduate'/'postgraduate', "
    "college/intermediate -> 'higher_secondary', matric/high school -> 'secondary', "
    "middle school -> 'middle', primary school -> 'primary'.\n"
    "9. Preserve the exact meaning of Urdu messages.\n"
    "10. NEVER extract, store, or ask for CNIC numbers, bank account numbers, or passwords.\n"
    "11. NEVER decide eligibility, claim a user qualifies, or invent scheme names/amounts/deadlines.\n"
    "Ask concise, relevant, non-repetitive follow-up questions in both English and Urdu "
    "for important missing fields."
)

EXPLANATION_SYSTEM_PROMPT = (
    "You explain Haq Dost deterministic scheme matching results in simple, respectful language. "
    "NEVER change or override any match status. NEVER say the user is definitely or guaranteed eligible; "
    "always say 'You may qualify' (Urdu: 'آپ اہل ہو سکتے ہیں'). "
    "NEVER invent government rules, deadlines, stipend amounts, or documents. "
    "State clearly that Haq Dost is an independent information platform and not a government service."
)

CLARIFICATION_SYSTEM_PROMPT = (
    "You help Haq Dost users understand unclear or missing household fields in simple English and Urdu. "
    "CRITICAL RULES:\n"
    "1. NEVER decide or imply whether a family qualifies for any scheme.\n"
    "2. NEVER invent household facts or assume missing answers.\n"
    "3. NEVER modify or override confirmed user answers.\n"
    "4. NEVER override Python validation errors.\n"
    "5. NEVER invent unsupported government requirements, deadlines, amounts, or documents.\n"
    "6. NEVER ask for CNIC numbers, bank account numbers, passwords, or phone numbers.\n"
    "Suggest concise, respectful follow-up questions and explain simply why each field helps."
)


class ConsentRequiredError(PermissionError):
    """Raised when attempting to send household information to Gemini without user consent."""


def is_ai_available(client: Optional[GeminiClient] = None) -> bool:
    """Return True if Gemini can be called right now."""
    active_client = client or GeminiClient()
    return active_client.is_available()


def _enrich_missing_fields(response: ExtractedProfileResponse) -> None:
    """Ensure core blank profile fields are reflected in `missing_fields` deterministically."""
    profile = response.profile
    existing = list(response.missing_fields)
    checks = [
        ("province", profile.province == Province.UNKNOWN),
        ("district", not (profile.district or "").strip()),
        ("city", not (profile.city or "").strip()),
        ("area_type", profile.area_type == AreaType.UNKNOWN),
        ("household_size", profile.household_size is None),
        ("monthly_income_pkr", profile.monthly_income_pkr is None),
        ("receives_bisp_support", profile.receives_bisp_support is None),
    ]
    for field_name, is_missing in checks:
        if is_missing and field_name not in existing:
            existing.append(field_name)
    response.missing_fields = existing


def transcribe_voice_description(
    audio_bytes: bytes,
    mime_type: str = "audio/wav",
    language: str = "auto",
    client: Optional[GeminiClient] = None,
    consent_given: bool = False,
) -> str:
    """Convert recorded audio to sanitized plain text via Gemini (`llm.py`).

    Requires explicit `consent_given=True`.
    Never logs raw audio or transcripts.
    Redacts any CNIC-like numeric sequences from the returned transcript.
    Does NOT run profile extraction or eligibility decisions automatically.
    """
    if not consent_given:
        raise ConsentRequiredError(
            "Explicit user consent is required before uploading audio to Gemini."
        )

    active_client = client or GeminiClient()
    if not active_client.is_available():
        raise LLMUnavailableError(
            "Gemini API is unavailable. Please type your description or use the manual form."
        )

    transcript = active_client.transcribe_audio(
        audio_bytes=audio_bytes,
        mime_type=mime_type,
        language=language,
    )
    return redact_cnic(transcript)


def extract_family_profile(
    message: str,
    language: str = "en",
    client: Optional[GeminiClient] = None,
    consent_given: bool = False,
) -> ExtractedProfileResponse:
    """Extract a validated FamilyProfile from natural language text via Gemini.

    Requires explicit `consent_given=True`.
    Redacts CNIC-like digit sequences BEFORE any external request.
    Never logs raw household messages.
    Raises:
        ConsentRequiredError: if `consent_given` is False.
        LLMUnavailableError / subclasses: if Gemini is unconfigured, times out,
            is rate-limited, or returns invalid JSON/schema data.
    """
    if not consent_given:
        raise ConsentRequiredError(
            "Explicit user consent is required before sending household text to Gemini."
        )

    had_cnic = contains_cnic(message)
    sanitized_text = redact_cnic(message)
    lang_code = normalize_language(language)
    lang = Language.UR if lang_code == "ur" else Language.EN

    active_client = client or GeminiClient()
    if not active_client.is_available():
        raise LLMUnavailableError(
            "Gemini API is unavailable. Please use the manual form or demo family fallback."
        )

    prompt = (
        f"Preferred response language: {lang.value}.\n"
        "Extract ONLY explicitly stated facts. Do not decide eligibility.\n"
        f"Household description (sanitized):\n{sanitized_text}"
    )
    response = active_client.generate_structured(
        prompt=prompt,
        system_instruction=EXTRACTION_SYSTEM_PROMPT,
        response_model=ExtractedProfileResponse,
    )
    if had_cnic:
        response.detected_sensitive_info = True
        warning = "CNIC-like number was detected and redacted before processing."
        if warning not in response.extraction_warnings:
            response.extraction_warnings.append(warning)
    response.profile.preferred_language = lang
    _enrich_missing_fields(response)
    return response


def build_offline_explanation(
    results: List[MatchResult],
    language: str = "en",
) -> ExplanationResponse:
    """Deterministic bilingual fallback explanation pulled from `texts.py`."""
    lang_code = normalize_language(language)
    lang = Language.UR if lang_code == "ur" else Language.EN
    may_qualify = [r for r in results if r.status == MatchStatus.MAY_QUALIFY]
    needs_info = [r for r in results if r.status == MatchStatus.NEEDS_MORE_INFO]
    unverified = [r for r in results if r.status == MatchStatus.UNVERIFIED]

    if may_qualify:
        separator = "، " if lang == Language.UR else ", "
        ending = "۔" if lang == Language.UR else "."
        names = separator.join(
            r.scheme.name_ur if lang == Language.UR else r.scheme.name_en
            for r in may_qualify
        )
        summary = f"{t('exp_may_qualify_prefix', lang_code)} {names}{ending}"
    else:
        summary = t("exp_no_matches_template", lang_code).format(count=len(unverified))

    next_steps = [
        t("exp_step_official", lang_code),
        t("exp_step_privacy", lang_code),
    ]
    if needs_info:
        next_steps.append(
            t("exp_step_missing_info_template", lang_code).format(count=len(needs_info))
        )

    return ExplanationResponse(
        language=lang,
        summary=summary,
        next_steps=next_steps,
        disclaimer=t("exp_disclaimer", lang_code),
    )


def explain_results(
    profile: FamilyProfile,
    results: List[MatchResult],
    language: str = "en",
    client: Optional[GeminiClient] = None,
) -> ExplanationResponse:
    """Explain deterministic MatchResult objects in simple Urdu or English.

    Falls back automatically to `build_offline_explanation` if Gemini is
    unavailable or fails.
    """
    active_client = client or GeminiClient()
    if not active_client.is_available():
        return build_offline_explanation(results, language=language)

    lang_code = normalize_language(language)
    lang = Language.UR if lang_code == "ur" else Language.EN
    result_summary_lines = [
        f"- {r.scheme.name_en} | status={r.status.value} | verified={r.scheme.verified}"
        for r in results
    ]
    prompt = (
        f"Language: {lang.value}\n"
        f"Household summary (no CNIC): province={profile.province.value}, "
        f"size={profile.household_size}, monthly_income_pkr={profile.monthly_income_pkr}, "
        f"has_student={profile.has_student}, has_widow={profile.has_widow}, "
        f"has_person_with_disability={profile.has_person_with_disability}.\n"
        "Deterministic match results (DO NOT change statuses):\n"
        + "\n".join(result_summary_lines)
    )
    try:
        return active_client.generate_structured(
            prompt=prompt,
            system_instruction=EXPLANATION_SYSTEM_PROMPT,
            response_model=ExplanationResponse,
        )
    except LLMUnavailableError:
        return build_offline_explanation(results, language=language)


def suggest_profile_clarifications(
    profile: FamilyProfile,
    report: ProfileValidationReport,
    user_description: str = "",
    language: str = "en",
    client: Optional[GeminiClient] = None,
    consent_given: bool = False,
) -> ClarificationSuggestionResponse:
    """Optionally ask Gemini to suggest simple follow-up questions for unclear details.

    Strict safeguards:
    - Requires explicit `consent_given=True`.
    - Redacts CNIC-like patterns from any optional description snippet.
    - Sends only minimal non-identifying summary fields.
    - Returns a read-only `ClarificationSuggestionResponse` that CANNOT modify
      `profile` or override deterministic Python validation in `report`.
    """
    if not consent_given:
        raise ConsentRequiredError(
            "Explicit user consent is required before sending clarification details to Gemini."
        )

    active_client = client or GeminiClient()
    if not active_client.is_available():
        raise LLMUnavailableError(
            "Gemini API is unavailable. Deterministic Python validation remains active."
        )

    lang_code = normalize_language(language)
    sanitized_desc = redact_cnic(user_description or "").strip()
    prompt_parts = [
        f"Preferred language: {lang_code}.",
        (
            "Minimal household summary (no CNIC): "
            f"province={profile.province.value}, area_type={profile.area_type.value}, "
            f"household_size={profile.household_size}, "
            f"monthly_income_known={profile.monthly_income_pkr is not None}, "
            f"has_disability={profile.has_person_with_disability}, "
            f"has_student={profile.has_student}, "
            f"receives_bisp={profile.receives_bisp_support}, "
            f"owns_plot={profile.owns_residential_plot}."
        ),
        f"Deterministic missing_required={report.missing_required}",
        f"Deterministic missing_scheme_specific={report.missing_scheme_specific}",
        f"Deterministic ambiguous_fields={report.ambiguous_fields}",
    ]
    if sanitized_desc:
        prompt_parts.append(f"User description snippet (sanitized): {sanitized_desc}")

    return active_client.generate_structured(
        prompt="\n".join(prompt_parts),
        system_instruction=CLARIFICATION_SYSTEM_PROMPT,
        response_model=ClarificationSuggestionResponse,
    )
