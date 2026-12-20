"""Pydantic models for Haq Dost family profiles, schemes, matches, and AI outputs.

Safety guarantees enforced at schema level:
- Extra/unexpected fields (such as `cnic`) are forbidden on FamilyProfile and FamilyMember.
- Free-text fields reject CNIC-like numeric patterns.
- All AI responses are validated through dedicated Pydantic models.
"""

from __future__ import annotations

import re
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# Matches Pakistan CNIC formats such as 12345-1234567-1 or 1234512345671.
CNIC_PATTERN = re.compile(r"\b\d{5}-?\d{7}-?\d\b")


def contains_cnic(text: Optional[str]) -> bool:
    """Return True if text appears to contain a Pakistani CNIC number."""
    if not text:
        return False
    return bool(CNIC_PATTERN.search(text))


def redact_cnic(text: str) -> str:
    """Mask any CNIC-like digit sequences before sending text to an LLM or UI."""
    return CNIC_PATTERN.sub("[REDACTED-CNIC]", text)


class Language(str, Enum):
    EN = "en"
    UR = "ur"


class Province(str, Enum):
    PUNJAB = "punjab"
    SINDH = "sindh"
    KPK = "kpk"
    BALOCHISTAN = "balochistan"
    ISLAMABAD = "islamabad"
    GILGIT_BALTISTAN = "gilgit_baltistan"
    AJK = "ajk"
    UNKNOWN = "unknown"


class AreaType(str, Enum):
    URBAN = "urban"
    RURAL = "rural"
    UNKNOWN = "unknown"


class IncomeSource(str, Enum):
    SALARIED = "salaried"
    BUSINESS = "business"
    DAILY_WAGE = "daily_wage"
    AGRICULTURE = "agriculture"
    REMITTANCE = "remittance"
    PENSION = "pension"
    AID_SUPPORT = "aid_support"
    OTHER = "other"
    UNKNOWN = "unknown"


class HousingStatus(str, Enum):
    OWNED = "owned"
    RENTED = "rented"
    OTHER = "other"
    UNKNOWN = "unknown"


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"
    UNKNOWN = "unknown"


class Relationship(str, Enum):
    HEAD = "head"
    SPOUSE = "spouse"
    CHILD = "child"
    PARENT = "parent"
    SIBLING = "sibling"
    GRANDPARENT = "grandparent"
    OTHER = "other"
    UNKNOWN = "unknown"


class EducationStatus(str, Enum):
    STUDYING = "studying"
    COMPLETED = "completed"
    NOT_ENROLLED = "not_enrolled"
    UNKNOWN = "unknown"


class BispCategory(str, Enum):
    KAFAALAT = "kafaalat"
    TALEEMI_WAZAIF = "taleemi_wazaif"
    NASHONUMA = "nashonuma"
    OTHER = "other"
    UNKNOWN = "unknown"


class EmploymentStatus(str, Enum):
    EMPLOYED = "employed"
    SELF_EMPLOYED = "self_employed"
    DAILY_WAGE = "daily_wage"
    UNEMPLOYED = "unemployed"
    STUDENT = "student"
    RETIRED = "retired"
    UNKNOWN = "unknown"


class EducationLevel(str, Enum):
    NONE = "none"
    PRIMARY = "primary"
    MIDDLE = "middle"
    SECONDARY = "secondary"
    HIGHER_SECONDARY = "higher_secondary"
    UNDERGRADUATE = "undergraduate"
    POSTGRADUATE = "postgraduate"
    UNKNOWN = "unknown"


EDUCATION_ORDER = {
    EducationLevel.UNKNOWN: -1,
    EducationLevel.NONE: 0,
    EducationLevel.PRIMARY: 1,
    EducationLevel.MIDDLE: 2,
    EducationLevel.SECONDARY: 3,
    EducationLevel.HIGHER_SECONDARY: 4,
    EducationLevel.UNDERGRADUATE: 5,
    EducationLevel.POSTGRADUATE: 6,
}


class SchemeCategory(str, Enum):
    WELFARE = "welfare"
    SCHOLARSHIP = "scholarship"
    HEALTH = "health"
    LIVELIHOOD = "livelihood"
    HOUSING = "housing"
    OTHER = "other"


class MatchStatus(str, Enum):
    """Result states returned by the deterministic matcher.

    Note: There is intentionally NO `eligible` / `guaranteed` status.
    """

    MAY_QUALIFY = "may_qualify"
    NEEDS_MORE_INFO = "needs_more_info"
    DOES_NOT_MATCH = "does_not_match"
    UNVERIFIED = "unverified"


class FamilyMember(BaseModel):
    """Individual household member stored inside FamilyProfile.

    CNIC numbers and sensitive identifiers are strictly forbidden.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: Optional[str] = Field(default=None, max_length=80)
    age: int = Field(ge=0, le=120)
    gender: Gender = Gender.UNKNOWN
    relationship: Relationship = Relationship.UNKNOWN
    education_level: EducationLevel = EducationLevel.UNKNOWN
    education_status: EducationStatus = EducationStatus.UNKNOWN
    employment_status: EmploymentStatus = EmploymentStatus.UNKNOWN
    is_disabled: bool = False

    @field_validator("name")
    @classmethod
    def reject_cnic_in_name(cls, value: Optional[str]) -> Optional[str]:
        if contains_cnic(value):
            raise ValueError(
                "CNIC numbers are not collected by Haq Dost. Please remove any CNIC number."
            )
        return value

    @model_validator(mode="after")
    def validate_student_consistency(self) -> "FamilyMember":
        if (
            self.education_status == EducationStatus.STUDYING
            and self.education_level == EducationLevel.NONE
        ):
            raise ValueError("student_education_inconsistent")
        return self


class FamilyProfile(BaseModel):
    """Structured household profile used by the assessment flow and deterministic matcher.

    CNIC numbers, bank account numbers, passwords, and personal IDs are strictly excluded.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    preferred_language: Language = Language.EN
    # A. Location Information
    province: Province = Province.UNKNOWN
    district: Optional[str] = Field(default=None, max_length=100)
    city: Optional[str] = Field(default=None, max_length=100)
    area_type: AreaType = AreaType.UNKNOWN
    # B. Household Information
    household_size: Optional[int] = Field(default=None, ge=1)
    earning_members: Optional[int] = Field(default=None, ge=0)
    monthly_income_pkr: Optional[int] = Field(default=None, ge=0)
    income_source: IncomeSource = IncomeSource.UNKNOWN
    housing_status: HousingStatus = HousingStatus.UNKNOWN
    employment_status: EmploymentStatus = EmploymentStatus.UNKNOWN
    # C. Family Members
    members: List[FamilyMember] = Field(default_factory=list)
    # D. Special Household Circumstances
    is_female_headed: Optional[bool] = None
    has_widow: Optional[bool] = None
    receives_bisp_support: Optional[bool] = None
    bisp_category: BispCategory = BispCategory.UNKNOWN
    has_person_with_disability: Optional[bool] = None
    disability_member_indices: List[int] = Field(default_factory=list)
    has_elderly_member: Optional[bool] = None
    has_student: Optional[bool] = None
    highest_student_education: EducationLevel = EducationLevel.UNKNOWN
    needs_educational_support: Optional[bool] = None
    owns_agricultural_land: Optional[bool] = None
    owns_residential_plot: Optional[bool] = None
    residential_plot_details: Optional[str] = Field(default=None, max_length=300)
    additional_notes: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("district", "city", "residential_plot_details", "additional_notes")
    @classmethod
    def reject_cnic_numbers(cls, value: Optional[str]) -> Optional[str]:
        if contains_cnic(value):
            raise ValueError(
                "CNIC numbers are not collected by Haq Dost. Please remove any CNIC number."
            )
        return value

    @model_validator(mode="after")
    def validate_household_consistency(self) -> "FamilyProfile":
        if (
            self.earning_members is not None
            and self.household_size is not None
            and self.earning_members > self.household_size
        ):
            raise ValueError("earning_exceeds_size")
        if (
            self.members
            and self.household_size is not None
            and len(self.members) > self.household_size
        ):
            raise ValueError("members_exceed_size")
        return self


class EligibilityRules(BaseModel):
    """Deterministic rule fields evaluated strictly by Python code."""

    model_config = ConfigDict(extra="forbid")

    max_monthly_income_pkr: Optional[int] = Field(default=None, ge=0)
    min_household_size: Optional[int] = Field(default=None, ge=1)
    allowed_provinces: List[Province] = Field(default_factory=list)
    requires_female_head: bool = False
    requires_widow_in_household: bool = False
    requires_disability_in_household: bool = False
    requires_student_in_household: bool = False
    requires_elderly_in_household: bool = False
    min_education_level: Optional[EducationLevel] = None


class RequiredDocument(BaseModel):
    """A single document item for a scheme checklist."""

    model_config = ConfigDict(extra="forbid")

    name_en: str = Field(min_length=1)
    name_ur: str = Field(min_length=1)
    notes_en: Optional[str] = None
    notes_ur: Optional[str] = None


class VerificationStatus(str, Enum):
    """Strict three-tier source verification status for government schemes."""

    VERIFIED = "verified"
    PARTIALLY_VERIFIED = "partially_verified"
    UNVERIFIED = "unverified"


class ApplicationStatus(str, Enum):
    """Published cycle status for a scheme (never guessed when unavailable)."""

    ACTIVE = "active"
    CLOSED = "closed"
    UPCOMING = "upcoming"
    UNKNOWN = "unknown"


class OfficialSource(BaseModel):
    """A primary official government or institutional source record."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    organization: str = Field(min_length=1)
    url: str = Field(min_length=1)
    confirms: str = Field(min_length=1)
    date_checked: str = Field(min_length=1)


class RuleEvidence(BaseModel):
    """Traceable official evidence supporting a single deterministic eligibility rule."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    field: str = Field(min_length=1)
    condition: str = Field(min_length=1)
    value: str = Field(min_length=1)
    source_url: str = Field(min_length=1)
    explanation: str = Field(min_length=1)


class Scheme(BaseModel):
    """Government welfare or scholarship scheme metadata."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str = Field(min_length=1, max_length=100)
    name_en: str = Field(min_length=1)
    name_ur: str = Field(min_length=1)
    category: SchemeCategory
    level: str = Field(pattern=r"^(federal|provincial|local)$")
    province: str = Field(default="all")
    provinces: List[str] = Field(default_factory=list)
    department: Optional[str] = None
    target_beneficiaries_en: Optional[str] = None
    target_beneficiaries_ur: Optional[str] = None
    verified: bool = False
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    application_status: ApplicationStatus = ApplicationStatus.UNKNOWN
    application_url: Optional[str] = None
    benefits_en: Optional[str] = None
    benefits_ur: Optional[str] = None
    official_sources: List[OfficialSource] = Field(default_factory=list)
    rule_evidence: List[RuleEvidence] = Field(default_factory=list)
    source_url: Optional[str] = None
    last_verified_date: Optional[str] = None
    verification_note: Optional[str] = None
    summary_en: str = ""
    summary_ur: str = ""
    stipend_amount_pkr: Optional[int] = Field(default=None, ge=0)
    deadline: Optional[str] = None
    eligibility_rules: EligibilityRules = Field(default_factory=EligibilityRules)
    required_documents: List[RequiredDocument] = Field(default_factory=list)

    @model_validator(mode="after")
    def sync_verification_consistency(self) -> "Scheme":
        # Backward compatibility: if an older fixture sets verified=True without
        # explicitly setting verification_status, treat it as VERIFIED.
        if self.verified and self.verification_status == VerificationStatus.UNVERIFIED:
            self.verification_status = VerificationStatus.VERIFIED
        # Only VerificationStatus.VERIFIED may have verified=True.
        if self.verification_status != VerificationStatus.VERIFIED and self.verified:
            raise ValueError("Only verification_status='verified' may set verified=True.")
        if self.source_url is None and self.official_sources:
            self.source_url = self.official_sources[0].url
        return self


class SchemeCatalog(BaseModel):
    """Top-level schema for data/schemes.json."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str
    disclaimer: str
    schemes: List[Scheme] = Field(default_factory=list)


class DemoFamily(BaseModel):
    """A fictional household entry stored in data/demo_families.json."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    label_en: str = Field(min_length=1)
    label_ur: str = Field(min_length=1)
    description_en: str = ""
    description_ur: str = ""
    is_demo: bool = True
    profile: FamilyProfile


class DemoFamilyCatalog(BaseModel):
    """Top-level schema for data/demo_families.json."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str
    note: str
    families: List[DemoFamily] = Field(default_factory=list)


class RuleOutcome(str, Enum):
    """Transparent outcome state for a single deterministic eligibility rule."""

    PASSED = "passed"
    FAILED = "failed"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"


class RuleEvaluation(BaseModel):
    """Traceable evaluation record for one deterministic scheme rule."""

    model_config = ConfigDict(extra="forbid")

    rule_name: str
    field: str
    outcome: RuleOutcome
    user_value: str
    required_condition: str
    explanation_en: str
    explanation_ur: str
    evidence_url: Optional[str] = None


class MatchResult(BaseModel):
    """Deterministic evaluation result for a single scheme."""

    model_config = ConfigDict(extra="forbid")

    scheme: Scheme
    status: MatchStatus
    rule_evaluations: List[RuleEvaluation] = Field(default_factory=list)
    matched_reasons_en: List[str] = Field(default_factory=list)
    matched_reasons_ur: List[str] = Field(default_factory=list)
    unmet_reasons_en: List[str] = Field(default_factory=list)
    unmet_reasons_ur: List[str] = Field(default_factory=list)
    unknown_reasons_en: List[str] = Field(default_factory=list)
    unknown_reasons_ur: List[str] = Field(default_factory=list)
    missing_fields: List[str] = Field(default_factory=list)


class ExtractedProfileResponse(BaseModel):
    """Validated structured output returned by Gemini when parsing user text.

    Extra/unexpected fields (such as `eligible` or `matched_schemes`) are forbidden.
    """

    model_config = ConfigDict(extra="forbid")

    profile: FamilyProfile
    missing_fields: List[str] = Field(default_factory=list)
    uncertain_fields: List[str] = Field(default_factory=list)
    follow_up_questions_en: List[str] = Field(default_factory=list)
    follow_up_questions_ur: List[str] = Field(default_factory=list)
    extraction_warnings: List[str] = Field(default_factory=list)
    detected_sensitive_info: bool = False


class ExplanationResponse(BaseModel):
    """Validated structured output returned by Gemini for plain-language explanations."""

    model_config = ConfigDict(extra="forbid")

    language: Language
    summary: str = Field(min_length=1, max_length=2000)
    next_steps: List[str] = Field(default_factory=list)
    disclaimer: str = Field(
        default=(
            "Haq Dost is an independent information platform, not a government service. "
            "You may qualify based on stated rules, but only the relevant authority makes final decisions."
        )
    )


class ValidationSeverity(str, Enum):
    """Severity level for profile validation findings."""

    ERROR = "error"
    CLARIFY = "clarify"
    OPTIONAL = "optional"


class ValidationIssue(BaseModel):
    """A single structured validation finding from deterministic Python checks."""

    model_config = ConfigDict(extra="forbid")

    field: str
    severity: ValidationSeverity
    message_key: str
    message_en: str
    message_ur: str
    scheme_names: List[str] = Field(default_factory=list)


class FollowUpQuestion(BaseModel):
    """A conditional follow-up question triggered only when relevant."""

    model_config = ConfigDict(extra="forbid")

    field: str
    question_key: str
    question_en: str
    question_ur: str
    why_en: str
    why_ur: str
    related_schemes: List[str] = Field(default_factory=list)
    is_optional: bool = True


class ProfileValidationReport(BaseModel):
    """Deterministic completeness and consistency report for a FamilyProfile.

    Note: Profile completeness is strictly NOT scheme eligibility.
    """

    model_config = ConfigDict(extra="forbid")

    is_valid: bool
    completeness_status: str = Field(
        pattern=r"^(complete|needs_clarification|incomplete)$"
    )
    missing_required: List[str] = Field(default_factory=list)
    missing_scheme_specific: List[str] = Field(default_factory=list)
    missing_optional: List[str] = Field(default_factory=list)
    ambiguous_fields: List[str] = Field(default_factory=list)
    errors: List[ValidationIssue] = Field(default_factory=list)
    clarifications: List[ValidationIssue] = Field(default_factory=list)
    optional_suggestions: List[ValidationIssue] = Field(default_factory=list)
    follow_up_questions: List[FollowUpQuestion] = Field(default_factory=list)


class ClarificationSuggestionResponse(BaseModel):
    """Validated structured output from Gemini for optional clarification help.

    Gemini may explain why information helps and suggest simple follow-up
    questions, but extra fields (such as `eligible` or `updated_profile`)
    are strictly forbidden so AI cannot override confirmed user answers.
    """

    model_config = ConfigDict(extra="forbid")

    unclear_notes: List[str] = Field(default_factory=list)
    follow_up_questions_en: List[str] = Field(default_factory=list)
    follow_up_questions_ur: List[str] = Field(default_factory=list)
    explanations_en: List[str] = Field(default_factory=list)
    explanations_ur: List[str] = Field(default_factory=list)


class DocumentCategory(str, Enum):
    """Distinguishes verified required documents from provisional suggestions."""

    CONFIRMED_REQUIRED = "confirmed_required"
    MAY_BE_REQUESTED = "may_be_requested"
    NEEDS_CONFIRMATION = "needs_confirmation"


class DocumentStatus(str, Enum):
    """User-tracked preparation status for a single checklist document."""

    NOT_STARTED = "not_started"
    READY = "ready"
    NEEDS_CONFIRMATION = "needs_confirmation"


class RoadmapStage(str, Enum):
    """Manual 6-stage application preparation tracker."""

    REVIEWING = "reviewing"
    PREPARING_DOCUMENTS = "preparing_documents"
    CONFIRMING_REQUIREMENTS = "confirming_requirements"
    READY_TO_APPLY = "ready_to_apply"
    APPLICATION_SUBMITTED = "application_submitted"
    AWAITING_RESPONSE = "awaiting_response"


class ChecklistDocument(BaseModel):
    """A single document item inside a scheme application roadmap checklist."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    name_en: str = Field(min_length=1)
    name_ur: str = Field(min_length=1)
    category: DocumentCategory
    is_mandatory: bool = False
    notes_en: Optional[str] = None
    notes_ur: Optional[str] = None


class ApplicationStep(BaseModel):
    """A single step in a scheme's bilingual application preparation guide."""

    model_config = ConfigDict(extra="forbid")

    step_number: int = Field(ge=1)
    title_en: str = Field(min_length=1)
    title_ur: str = Field(min_length=1)
    instruction_en: str = Field(min_length=1)
    instruction_ur: str = Field(min_length=1)
    is_verified: bool = False


class UrlClassification(str, Enum):
    """Strict trust classification for scheme application and source URLs."""

    OFFICIAL_GOVERNMENT_PORTAL = "official_government_portal"
    OFFICIAL_PROGRAMME_SITE = "official_programme_site"
    INFORMATIONAL_SOURCE = "informational_source"
    REJECTED = "rejected"


class SchemeRoadmap(BaseModel):
    """Personalized, non-sensitive application roadmap for a single scheme."""

    model_config = ConfigDict(extra="forbid")

    scheme_id: str = Field(min_length=1)
    scheme_name_en: str = Field(min_length=1)
    scheme_name_ur: str = Field(min_length=1)
    department: Optional[str] = None
    verification_status: VerificationStatus
    is_informational_only: bool = True
    scope_label_en: str
    scope_label_ur: str
    summary_en: str = ""
    summary_ur: str = ""
    application_method_en: str
    application_method_ur: str
    official_application_url: Optional[str] = None
    is_valid_official_url: bool = False
    application_url_classification: UrlClassification = UrlClassification.REJECTED
    office_contact_en: str
    office_contact_ur: str
    deadline_note_en: str
    deadline_note_ur: str
    warnings_en: List[str] = Field(default_factory=list)
    warnings_ur: List[str] = Field(default_factory=list)
    unverified_notes_en: List[str] = Field(default_factory=list)
    unverified_notes_ur: List[str] = Field(default_factory=list)
    documents: List[ChecklistDocument] = Field(default_factory=list)
    steps: List[ApplicationStep] = Field(default_factory=list)
    official_sources: List[OfficialSource] = Field(default_factory=list)
    current_stage: RoadmapStage = RoadmapStage.REVIEWING
