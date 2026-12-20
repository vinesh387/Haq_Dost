"""ReportLab PDF generators for Haq Dost (English LTR & Urdu RTL).

Provides:
1. `generate_draft_pdf()`  — Backward-compatible multi-scheme draft summary PDF.
2. `generate_scheme_pdf()` — Full personalized Application Preparation PDF for a
   selected government scheme, reusing `roadmap.py` URL security and supporting
   both English (LTR) and Urdu (RTL with embedded Unicode TTF font,
   `arabic-reshaper`, and `python-bidi`).

Privacy & security guarantees:
- Clearly marks every generated PDF as an independent preparation draft,
  NOT an official government application form, approval, or certificate.
- Never includes raw voice recordings, transcripts, private `additional_notes`,
  member personal names, API keys, prompts, or system configuration.
- Masks CNIC-like digit sequences everywhere via `redact_cnic()`.
- Escapes XML markup before inserting any user-provided text into ReportLab.
- Only prints application URLs that pass `is_approved_application_url()` and
  official source URLs that pass `classify_official_url()`.
"""

from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
import re
from typing import Dict, List, Optional, Tuple

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from models import (
    DocumentCategory,
    DocumentStatus,
    FamilyProfile,
    MatchResult,
    MatchStatus,
    OfficialSource,
    RoadmapStage,
    Scheme,
    SchemeRoadmap,
    UrlClassification,
    VerificationStatus,
    redact_cnic,
)
from roadmap import (
    ROADMAP_STAGE_ORDER,
    classify_official_url,
    generate_application_roadmap,
    is_approved_application_url,
)
from texts import t

try:
    import arabic_reshaper  # type: ignore[import-untyped]
    from bidi.algorithm import get_display  # type: ignore[import-untyped]

    _HAS_URDU_SHAPING = True
except Exception:  # pragma: no cover - graceful fallback when optional deps missing
    arabic_reshaper = None
    get_display = None
    _HAS_URDU_SHAPING = False

_URDU_FONT_REGULAR_NAME = "HaqDostUrdu"
_URDU_FONT_BOLD_NAME = "HaqDostUrduBold"
_URDU_FONTS_REGISTERED: Optional[Tuple[Optional[str], Optional[str]]] = None

_APP_DIR = Path(__file__).resolve().parent
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

_CANDIDATE_FONT_PAIRS: Tuple[Tuple[Path, Path], ...] = (
    # Optional bundled fonts (highest priority if supplied in assets/fonts)
    (
        _APP_DIR / "assets" / "fonts" / "NotoNaskhArabic-Regular.ttf",
        _APP_DIR / "assets" / "fonts" / "NotoNaskhArabic-Bold.ttf",
    ),
    (
        _APP_DIR / "assets" / "fonts" / "NotoNastaliqUrdu-Regular.ttf",
        _APP_DIR / "assets" / "fonts" / "NotoNastaliqUrdu-Bold.ttf",
    ),
    # Windows Unicode fonts verified to contain 100% of Urdu letters
    (Path(r"C:\Windows\Fonts\tahoma.ttf"), Path(r"C:\Windows\Fonts\tahomabd.ttf")),
    (Path(r"C:\Windows\Fonts\arial.ttf"), Path(r"C:\Windows\Fonts\arialbd.ttf")),
    (Path(r"C:\Windows\Fonts\segoeui.ttf"), Path(r"C:\Windows\Fonts\segoeuib.ttf")),
    # Common Linux/macOS fallbacks
    (
        Path("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"),
    ),
    (
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ),
)


def find_urdu_font_paths() -> Tuple[Optional[str], Optional[str]]:
    """Return `(regular_path, bold_path)` for the first available Urdu-capable TTF font."""
    for reg_path, bold_path in _CANDIDATE_FONT_PAIRS:
        if reg_path.is_file():
            return str(reg_path), str(bold_path if bold_path.is_file() else reg_path)
    return None, None


def register_urdu_fonts() -> Tuple[Optional[str], Optional[str]]:
    """Register Urdu TTF fonts with ReportLab once and return their registered names."""
    global _URDU_FONTS_REGISTERED
    if _URDU_FONTS_REGISTERED is not None:
        return _URDU_FONTS_REGISTERED

    reg_path, bold_path = find_urdu_font_paths()
    if not reg_path:
        _URDU_FONTS_REGISTERED = (None, None)
        return _URDU_FONTS_REGISTERED

    try:
        if _URDU_FONT_REGULAR_NAME not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(_URDU_FONT_REGULAR_NAME, reg_path))
        if _URDU_FONT_BOLD_NAME not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(_URDU_FONT_BOLD_NAME, bold_path or reg_path))
        _URDU_FONTS_REGISTERED = (_URDU_FONT_REGULAR_NAME, _URDU_FONT_BOLD_NAME)
    except Exception:
        _URDU_FONTS_REGISTERED = (None, None)
    return _URDU_FONTS_REGISTERED


def is_urdu_pdf_supported() -> bool:
    """Return True when both an Urdu TTF font and shaping/BiDi libraries are available."""
    if not _HAS_URDU_SHAPING:
        return False
    reg_name, _ = register_urdu_fonts()
    return reg_name is not None


def shape_urdu_text(text: str) -> str:
    """Reshape Urdu/Arabic ligatures and apply BiDi visual ordering line by line."""
    if not text or not _HAS_URDU_SHAPING or arabic_reshaper is None or get_display is None:
        return text
    lines: List[str] = []
    for line in text.splitlines():
        if not line:
            lines.append("")
            continue
        reshaped = arabic_reshaper.reshape(line)
        lines.append(str(get_display(reshaped, base_dir="R")))
    return "\n".join(lines)


def _xml_escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _safe_text(value: object, language: str = "en") -> str:
    """Redact CNICs, strip control chars, shape Urdu (before XML escape), and escape markup."""
    cleaned = _CONTROL_CHARS_RE.sub("", redact_cnic(str(value)))
    if language == "ur":
        cleaned = shape_urdu_text(cleaned)
    return _xml_escape(cleaned)


def _safe_ltr_token(value: object) -> str:
    """Format URLs, timestamps, and technical tokens safely in LTR without BiDi reversal."""
    cleaned = _CONTROL_CHARS_RE.sub("", redact_cnic(str(value)))
    return _xml_escape(cleaned)


def _format_bool(value: bool | None, lang: str) -> str:
    if value is None:
        return t("pdf_not_provided", lang)
    return t("pdf_yes", lang) if value else t("pdf_no", lang)


def _make_pdf_styles(pdf_lang: str) -> Dict[str, ParagraphStyle]:
    """Create emerald/gold styled ParagraphStyles for English (LTR) or Urdu (RTL)."""
    base = getSampleStyleSheet()
    if pdf_lang == "ur":
        reg_font, bold_font = register_urdu_fonts()
        font_reg = reg_font or "Helvetica"
        font_bold = bold_font or font_reg
        align = TA_RIGHT
    else:
        font_reg = "Helvetica"
        font_bold = "Helvetica-Bold"
        align = TA_LEFT

    return {
        "brand": ParagraphStyle(
            "HdPdfBrand",
            parent=base["Normal"],
            fontName=font_bold,
            fontSize=10,
            textColor=colors.HexColor("#E5B94B"),
            alignment=align,
            spaceAfter=2,
        ),
        "title": ParagraphStyle(
            "HdPdfTitle",
            parent=base["Title"],
            fontName=font_bold,
            fontSize=17,
            leading=22,
            textColor=colors.HexColor("#064E3B"),
            alignment=align,
            spaceAfter=4,
        ),
        "heading": ParagraphStyle(
            "HdPdfHeading",
            parent=base["Heading2"],
            fontName=font_bold,
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#087F5B"),
            alignment=align,
            spaceBefore=12,
            spaceAfter=5,
        ),
        "subheading": ParagraphStyle(
            "HdPdfSubHeading",
            parent=base["Heading3"],
            fontName=font_bold,
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#064E3B"),
            alignment=align,
            spaceBefore=6,
            spaceAfter=3,
        ),
        "disclaimer": ParagraphStyle(
            "HdPdfDisclaimer",
            parent=base["BodyText"],
            fontName=font_reg,
            fontSize=8.5,
            leading=13,
            textColor=colors.HexColor("#7A2E0E"),
            backColor=colors.HexColor("#FFFBF0"),
            borderColor=colors.HexColor("#E5B94B"),
            borderWidth=0.75,
            borderPadding=7,
            alignment=align,
            spaceAfter=10,
        ),
        "body": ParagraphStyle(
            "HdPdfBody",
            parent=base["BodyText"],
            fontName=font_reg,
            fontSize=9.2,
            leading=14,
            textColor=colors.HexColor("#202B27"),
            alignment=align,
            spaceAfter=3,
        ),
        "cell": ParagraphStyle(
            "HdPdfCell",
            parent=base["BodyText"],
            fontName=font_reg,
            fontSize=8.8,
            leading=13,
            textColor=colors.HexColor("#202B27"),
            alignment=align,
        ),
        "cell_bold": ParagraphStyle(
            "HdPdfCellBold",
            parent=base["BodyText"],
            fontName=font_bold,
            fontSize=8.8,
            leading=13,
            textColor=colors.HexColor("#064E3B"),
            alignment=align,
        ),
        "cell_header": ParagraphStyle(
            "HdPdfCellHeader",
            parent=base["BodyText"],
            fontName=font_bold,
            fontSize=9,
            leading=13,
            textColor=colors.white,
            alignment=align,
        ),
        "url": ParagraphStyle(
            "HdPdfUrl",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor("#087F5B"),
            alignment=TA_LEFT,
        ),
        "font_reg_name": font_reg,  # type: ignore[dict-item]
        "font_bold_name": font_bold,  # type: ignore[dict-item]
    }


def _styled_table(rows: List[List[Paragraph]], col_widths: List[float]) -> Table:
    table = Table(rows, colWidths=col_widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#064E3B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D2DDD7")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F8F6")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def _row_pair(
    label: str,
    value: str,
    styles: Dict[str, ParagraphStyle],
    pdf_lang: str,
    ltr_value: bool = False,
) -> List[Paragraph]:
    lbl_p = Paragraph(_safe_text(label, pdf_lang), styles["cell_bold"])
    if ltr_value:
        val_p = Paragraph(_safe_ltr_token(value), styles["url"])
    else:
        val_p = Paragraph(_safe_text(value, pdf_lang), styles["cell"])
    return [val_p, lbl_p] if pdf_lang == "ur" else [lbl_p, val_p]


def generate_scheme_pdf(
    profile: Optional[FamilyProfile],
    scheme: Optional[Scheme],
    roadmap: Optional[SchemeRoadmap] = None,
    match_result: Optional[MatchResult] = None,
    doc_status_map: Optional[Dict[str, str]] = None,
    current_stage: Optional[RoadmapStage] = None,
    language: str = "en",
    strict_urdu_font: bool = False,
    is_demo: bool = False,
) -> bytes:
    """Generate a complete, privacy-safe PDF Application Preparation Guide for one scheme.

    - Supports English (`"en"`, LTR) and Urdu (`"ur"`, RTL with shaping + BiDi).
    - Never includes `additional_notes`, member personal names, raw transcripts, or CNICs.
    - Never prints application URLs that fail `is_approved_application_url()`.
    """
    if scheme is None or not getattr(scheme, "id", "").strip():
        raise ValueError("A valid scheme with a non-empty id is required to generate a PDF.")

    requested_lang = "ur" if language == "ur" else "en"
    if requested_lang == "ur" and not is_urdu_pdf_supported():
        if strict_urdu_font:
            raise RuntimeError("Urdu PDF font or shaping library is unavailable.")
        pdf_lang = "en"
    else:
        pdf_lang = requested_lang

    stage = current_stage or (roadmap.current_stage if roadmap is not None else RoadmapStage.REVIEWING)
    rm = roadmap or generate_application_roadmap(
        profile=profile,
        scheme=scheme,
        match_result=match_result,
        current_stage=stage,
    )
    status_map = doc_status_map or {}
    styles = _make_pdf_styles(pdf_lang)

    scheme_name = rm.scheme_name_ur if pdf_lang == "ur" else rm.scheme_name_en
    scope_label = rm.scope_label_ur if pdf_lang == "ur" else rm.scope_label_en
    summary_text = rm.summary_ur if pdf_lang == "ur" else rm.summary_en
    method_text = rm.application_method_ur if pdf_lang == "ur" else rm.application_method_en
    contact_text = rm.office_contact_ur if pdf_lang == "ur" else rm.office_contact_en
    deadline_text = rm.deadline_note_ur if pdf_lang == "ur" else rm.deadline_note_en
    ver_label = t(f"res_ver_{rm.verification_status.value}", pdf_lang)

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.7 * cm,
        leftMargin=1.7 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        title=f"{t('app_title', 'en')} — {scheme.name_en}",
        author=t("app_title", "en"),
    )

    story = []
    # 1. Branding & Document Title
    story.append(Paragraph(_safe_text(t("app_title", pdf_lang), pdf_lang), styles["brand"]))
    story.append(Paragraph(_safe_text(t("pdf_rm_title", pdf_lang), pdf_lang), styles["title"]))
    story.append(Paragraph(_safe_text(scheme_name, pdf_lang), styles["subheading"]))
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story.append(
        Paragraph(
            f"{_safe_text(t('pdf_date_label', pdf_lang), pdf_lang)}: {_safe_ltr_token(timestamp)}",
            styles["body"],
        )
    )
    story.append(Spacer(1, 6))

    # 2. Disclaimers & Verification Warnings
    if is_demo:
        story.append(Paragraph(_safe_text(t("pdf_demo_banner", pdf_lang), pdf_lang), styles["disclaimer"]))
    disclaimer_text = t("pdf_rm_disclaimer", pdf_lang)
    story.append(Paragraph(_safe_text(disclaimer_text, pdf_lang), styles["disclaimer"]))
    if rm.is_informational_only:
        story.append(Paragraph(_safe_text(t("rm_info_only_banner", pdf_lang), pdf_lang), styles["disclaimer"]))

    # 3. Applicant & Family Profile (Strictly Non-Sensitive Only!)
    story.append(Paragraph(_safe_text(t("pdf_household_heading", pdf_lang), pdf_lang), styles["heading"]))
    not_provided = t("pdf_not_provided", pdf_lang)
    col_widths = [10.6 * cm, 6.8 * cm] if pdf_lang == "ur" else [6.8 * cm, 10.6 * cm]
    hdr_row = (
        [
            Paragraph(_safe_text(t("pdf_col_value", pdf_lang), pdf_lang), styles["cell_header"]),
            Paragraph(_safe_text(t("pdf_col_field", pdf_lang), pdf_lang), styles["cell_header"]),
        ]
        if pdf_lang == "ur"
        else [
            Paragraph(_safe_text(t("pdf_col_field", pdf_lang), pdf_lang), styles["cell_header"]),
            Paragraph(_safe_text(t("pdf_col_value", pdf_lang), pdf_lang), styles["cell_header"]),
        ]
    )

    profile_rows: List[List[Paragraph]] = [hdr_row]
    if profile is None:
        profile_rows.append(_row_pair(t("pdf_rm_profile_status", pdf_lang), not_provided, styles, pdf_lang))
    else:
        profile_rows.extend(
            [
                _row_pair(t("province_label", pdf_lang), t(f"province_{profile.province.value}", pdf_lang), styles, pdf_lang),
                _row_pair(t("district_label", pdf_lang), profile.district or not_provided, styles, pdf_lang),
                _row_pair(t("form_city_label", pdf_lang), profile.city or not_provided, styles, pdf_lang),
                _row_pair(t("form_area_label", pdf_lang), t(f"area_{profile.area_type.value}", pdf_lang), styles, pdf_lang),
                _row_pair(
                    t("household_size_label", pdf_lang),
                    str(profile.household_size) if profile.household_size is not None else not_provided,
                    styles,
                    pdf_lang,
                ),
                _row_pair(
                    t("form_earning_label", pdf_lang),
                    str(profile.earning_members) if profile.earning_members is not None else not_provided,
                    styles,
                    pdf_lang,
                ),
                _row_pair(
                    t("monthly_income_label", pdf_lang),
                    f"{profile.monthly_income_pkr:,}" if profile.monthly_income_pkr is not None else not_provided,
                    styles,
                    pdf_lang,
                ),
                _row_pair(t("form_housing_label", pdf_lang), t(f"housing_{profile.housing_status.value}", pdf_lang), styles, pdf_lang),
                _row_pair(t("employment_label", pdf_lang), t(f"emp_{profile.employment_status.value}", pdf_lang), styles, pdf_lang),
                _row_pair(t("widow_label", pdf_lang), _format_bool(profile.has_widow, pdf_lang), styles, pdf_lang),
                _row_pair(t("form_bisp_label", pdf_lang), _format_bool(profile.receives_bisp_support, pdf_lang), styles, pdf_lang),
                _row_pair(t("disability_label", pdf_lang), _format_bool(profile.has_person_with_disability, pdf_lang), styles, pdf_lang),
                _row_pair(t("student_label", pdf_lang), _format_bool(profile.has_student, pdf_lang), styles, pdf_lang),
                _row_pair(t("education_label", pdf_lang), t(f"edu_{profile.highest_student_education.value}", pdf_lang), styles, pdf_lang),
                _row_pair(t("pdf_rm_members_count", pdf_lang), str(len(profile.members)), styles, pdf_lang),
            ]
        )
    story.append(_styled_table(profile_rows, col_widths))

    # 4. Selected Government Scheme & Eligibility Information
    story.append(Paragraph(_safe_text(t("pdf_rm_scheme_heading", pdf_lang), pdf_lang), styles["heading"]))
    scheme_rows: List[List[Paragraph]] = [
        hdr_row,
        _row_pair(t("pdf_rm_scheme_name", pdf_lang), scheme_name, styles, pdf_lang),
        _row_pair(t("rm_label_department", pdf_lang), rm.department or t("rm_no_dept_listed", pdf_lang), styles, pdf_lang),
        _row_pair(t("res_card_scope", pdf_lang), scope_label, styles, pdf_lang),
        _row_pair(t("res_card_ver_status", pdf_lang), ver_label, styles, pdf_lang),
        _row_pair(t("rm_label_method", pdf_lang), method_text, styles, pdf_lang),
        _row_pair(t("rm_label_contact", pdf_lang), contact_text, styles, pdf_lang),
        _row_pair(t("rm_label_deadline", pdf_lang), deadline_text, styles, pdf_lang),
    ]
    if match_result is not None:
        match_label = t(f"status_{match_result.status.value}", pdf_lang)
        scheme_rows.append(_row_pair(t("pdf_rm_match_status", pdf_lang), match_label, styles, pdf_lang))
    story.append(_styled_table(scheme_rows, col_widths))
    if summary_text:
        story.append(Spacer(1, 4))
        story.append(Paragraph(_safe_text(summary_text, pdf_lang), styles["body"]))

    # 5. Official Application Portal (STRICT URL validation!)
    story.append(Paragraph(_safe_text(t("rm_label_portal", pdf_lang), pdf_lang), styles["heading"]))
    validated_app_url = (
        rm.official_application_url
        if (rm.is_valid_official_url and is_approved_application_url(rm.official_application_url))
        else None
    )
    if validated_app_url:
        cls_label = t(f"rm_url_cls_{classify_official_url(validated_app_url).value}", pdf_lang)
        story.append(Paragraph(_safe_ltr_token(validated_app_url), styles["url"]))
        story.append(Paragraph(_safe_text(cls_label, pdf_lang), styles["body"]))
    else:
        story.append(Paragraph(_safe_text(t("rm_no_official_url", pdf_lang), pdf_lang), styles["body"]))

    # 6. Application Preparation Progress Tracker (6 manual stages)
    story.append(Paragraph(_safe_text(t("rm_tracker_heading", pdf_lang), pdf_lang), styles["heading"]))
    story.append(Paragraph(_safe_text(t("rm_tracker_disclaimer", pdf_lang), pdf_lang), styles["body"]))
    for s_stage in ROADMAP_STAGE_ORDER:
        marker = "[X]" if s_stage == stage else "[ ]"
        label = t(f"rm_stage_{s_stage.value}", pdf_lang)
        story.append(Paragraph(f"{marker} {_safe_text(label, pdf_lang)}", styles["body"]))

    # 7. Required & Provisional Documents Checklist
    story.append(Paragraph(_safe_text(t("rm_docs_heading", pdf_lang), pdf_lang), styles["heading"]))
    if not rm.documents:
        story.append(Paragraph(_safe_text(t("rm_docs_empty", pdf_lang), pdf_lang), styles["body"]))
    else:
        doc_hdr = (
            [
                Paragraph(_safe_text(t("rm_doc_status_label", pdf_lang), pdf_lang), styles["cell_header"]),
                Paragraph(_safe_text(t("pdf_rm_doc_item", pdf_lang), pdf_lang), styles["cell_header"]),
            ]
            if pdf_lang == "ur"
            else [
                Paragraph(_safe_text(t("pdf_rm_doc_item", pdf_lang), pdf_lang), styles["cell_header"]),
                Paragraph(_safe_text(t("rm_doc_status_label", pdf_lang), pdf_lang), styles["cell_header"]),
            ]
        )
        doc_widths = [4.8 * cm, 12.6 * cm] if pdf_lang == "ur" else [12.6 * cm, 4.8 * cm]
        for cat, title_key in (
            (DocumentCategory.CONFIRMED_REQUIRED, "rm_doc_cat_confirmed_required"),
            (DocumentCategory.NEEDS_CONFIRMATION, "rm_doc_cat_needs_confirmation"),
            (DocumentCategory.MAY_BE_REQUESTED, "rm_doc_cat_may_be_requested"),
        ):
            cat_docs = [d for d in rm.documents if d.category == cat]
            if not cat_docs:
                continue
            story.append(Paragraph(_safe_text(t(title_key, pdf_lang), pdf_lang), styles["subheading"]))
            rows: List[List[Paragraph]] = [doc_hdr]
            for d_item in cat_docs:
                d_name = d_item.name_ur if pdf_lang == "ur" else d_item.name_en
                d_note = d_item.notes_ur if pdf_lang == "ur" else d_item.notes_en
                full_text = f"{d_name} — {d_note}" if d_note else d_name
                cur_val = status_map.get(d_item.id, DocumentStatus.NOT_STARTED.value)
                if cur_val not in {s.value for s in DocumentStatus}:
                    cur_val = DocumentStatus.NOT_STARTED.value
                status_text = t(f"rm_doc_status_{cur_val}", pdf_lang)
                item_p = Paragraph(_safe_text(full_text, pdf_lang), styles["cell"])
                stat_p = Paragraph(_safe_text(status_text, pdf_lang), styles["cell_bold"])
                rows.append([stat_p, item_p] if pdf_lang == "ur" else [item_p, stat_p])
            story.append(_styled_table(rows, doc_widths))
            story.append(Spacer(1, 4))

    # 8. Step-by-Step Application Roadmap
    story.append(Paragraph(_safe_text(t("rm_steps_heading", pdf_lang), pdf_lang), styles["heading"]))
    for step in rm.steps:
        s_title = step.title_ur if pdf_lang == "ur" else step.title_en
        s_instr = step.instruction_ur if pdf_lang == "ur" else step.instruction_en
        story.append(Paragraph(_safe_text(f"{step.step_number}. {s_title}", pdf_lang), styles["subheading"]))
        story.append(Paragraph(_safe_text(s_instr, pdf_lang), styles["body"]))

    # 9. Warnings & Validated Official Source References
    story.append(Paragraph(_safe_text(t("rm_warnings_heading", pdf_lang), pdf_lang), styles["heading"]))
    warnings = rm.warnings_ur if pdf_lang == "ur" else rm.warnings_en
    for warn in warnings:
        story.append(Paragraph(f"• {_safe_text(warn, pdf_lang)}", styles["body"]))

    safe_sources: List[OfficialSource] = [
        src
        for src in rm.official_sources
        if classify_official_url(src.url)
        in (UrlClassification.OFFICIAL_GOVERNMENT_PORTAL, UrlClassification.OFFICIAL_PROGRAMME_SITE)
    ]
    if safe_sources:
        story.append(Paragraph(_safe_text(t("rm_label_sources", pdf_lang), pdf_lang), styles["heading"]))
        for src in safe_sources:
            story.append(Paragraph(_safe_text(src.organization, pdf_lang), styles["body"]))
            story.append(Paragraph(_safe_ltr_token(src.url), styles["url"]))

    doc.build(story)
    return buffer.getvalue()


def generate_draft_pdf(
    profile: FamilyProfile,
    results: List[MatchResult],
    explanation: str = "",
    language: str = "en",
    is_demo: bool = False,
) -> bytes:
    """Generate a draft multi-scheme summary PDF (backward-compatible API)."""
    _ = language  # Preserved for backward compatibility with existing draft summary callers.
    pdf_lang = "en"

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title=t("pdf_title", pdf_lang),
        author=t("app_title", pdf_lang),
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "HaqDostTitle",
        parent=styles["Title"],
        fontSize=18,
        textColor=colors.HexColor("#064E3B"),
        spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        "HaqDostHeading",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#087F5B"),
        spaceBefore=12,
        spaceAfter=6,
    )
    disclaimer_style = ParagraphStyle(
        "HaqDostDisclaimer",
        parent=styles["BodyText"],
        fontSize=8.5,
        textColor=colors.HexColor("#7A2E0E"),
        backColor=colors.HexColor("#FFFBF0"),
        borderColor=colors.HexColor("#E5B94B"),
        borderWidth=0.75,
        borderPadding=6,
        spaceAfter=12,
    )
    body_style = ParagraphStyle(
        "HaqDostBody",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=13,
    )

    story = []
    story.append(Paragraph(_safe_text(t("pdf_title", pdf_lang)), title_style))
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story.append(
        Paragraph(
            f"{_safe_text(t('pdf_date_label', pdf_lang))}: {_safe_ltr_token(timestamp)}",
            body_style,
        )
    )
    story.append(Spacer(1, 8))
    if is_demo:
        story.append(Paragraph(_safe_text(t("pdf_demo_banner", pdf_lang)), disclaimer_style))
    story.append(Paragraph(_safe_text(t("pdf_disclaimer", pdf_lang)), disclaimer_style))

    story.append(Paragraph(_safe_text(t("pdf_household_heading", pdf_lang)), heading_style))
    not_provided = t("pdf_not_provided", pdf_lang)
    rows = [
        [t("pdf_col_field", pdf_lang), t("pdf_col_value", pdf_lang)],
        [t("province_label", pdf_lang), _safe_text(t(f"province_{profile.province.value}", pdf_lang))],
        [t("district_label", pdf_lang), _safe_text(profile.district or not_provided)],
        [
            t("household_size_label", pdf_lang),
            _safe_text(profile.household_size if profile.household_size is not None else not_provided),
        ],
        [
            t("monthly_income_label", pdf_lang),
            _safe_text(
                f"{profile.monthly_income_pkr:,}"
                if profile.monthly_income_pkr is not None
                else not_provided
            ),
        ],
        [t("employment_label", pdf_lang), _safe_text(t(f"emp_{profile.employment_status.value}", pdf_lang))],
        [t("female_head_label", pdf_lang), _safe_text(_format_bool(profile.is_female_headed, pdf_lang))],
        [t("widow_label", pdf_lang), _safe_text(_format_bool(profile.has_widow, pdf_lang))],
        [t("disability_label", pdf_lang), _safe_text(_format_bool(profile.has_person_with_disability, pdf_lang))],
        [t("elderly_label", pdf_lang), _safe_text(_format_bool(profile.has_elderly_member, pdf_lang))],
        [t("student_label", pdf_lang), _safe_text(_format_bool(profile.has_student, pdf_lang))],
        [t("education_label", pdf_lang), _safe_text(t(f"edu_{profile.highest_student_education.value}", pdf_lang))],
        [t("agri_land_label", pdf_lang), _safe_text(_format_bool(profile.owns_agricultural_land, pdf_lang))],
    ]
    table = Table(rows, colWidths=[7.2 * cm, 9.8 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#064E3B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F8F6")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(table)

    may_qualify = [r for r in results if r.status == MatchStatus.MAY_QUALIFY]
    story.append(Paragraph(_safe_text(t("pdf_matched_heading", pdf_lang)), heading_style))
    if not may_qualify:
        story.append(Paragraph(_safe_text(t("pdf_no_matches", pdf_lang)), body_style))
    else:
        for idx, res in enumerate(may_qualify, start=1):
            story.append(
                Paragraph(
                    f"<b>{idx}. {_safe_text(res.scheme.name_en)}</b> — "
                    f"<i>{_safe_text(t('pdf_may_qualify_tag', pdf_lang))}</i>",
                    body_style,
                )
            )
            if res.scheme.required_documents:
                story.append(Paragraph(_safe_text(t("pdf_doc_checklist_label", pdf_lang)), body_style))
                for doc_item in res.scheme.required_documents:
                    story.append(Paragraph(f"• [ ] {_safe_text(doc_item.name_en)}", body_style))
            else:
                story.append(Paragraph(f"• {_safe_text(t('pdf_no_docs', pdf_lang))}", body_style))
            story.append(Spacer(1, 6))

    if explanation.strip():
        story.append(Paragraph(_safe_text(t("pdf_notes_heading", pdf_lang)), heading_style))
        story.append(Paragraph(_safe_text(explanation), body_style))

    unverified = [r for r in results if r.status == MatchStatus.UNVERIFIED]
    if unverified:
        story.append(Paragraph(_safe_text(t("pdf_unverified_heading", pdf_lang)), heading_style))
        for res in unverified:
            story.append(
                Paragraph(
                    f"• {_safe_text(res.scheme.name_en)} "
                    f"({_safe_text(t('pdf_unverified_tag', pdf_lang))})",
                    body_style,
                )
            )

    doc.build(story)
    return buffer.getvalue()
