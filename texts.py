"""Centralized bilingual (English and Urdu) translation system for Haq Dost.

Single source of truth for all UI copy, disclaimers, PDF labels, AI status
messages, and localized direction helpers.

Public helpers:
- `t(key, language="en", fallback="")` : safe lookup, never exposes raw keys.
- `get_text(key, language="en")`       : backward-compatible alias for `t()`.
- `get_direction(language)`            : returns "rtl" for Urdu, "ltr" otherwise.
- `get_text_align(language)`           : returns "right" for Urdu, "left" otherwise.
"""

from __future__ import annotations

from typing import Dict, List

SUPPORTED_LANGUAGES = ("en", "ur")

TEXTS: Dict[str, Dict[str, str]] = {
    "en": {
        # A. Brand & Navigation
        "app_title": "Haq Dost",
        "brand_upper": "HAQ DOST",
        "brand_tagline": "Your Friend in Finding Your Rights",
        "app_subtitle": "Discover welfare schemes and scholarships you may qualify for.",
        "page_title": "Haq Dost | Your Friend in Finding Your Rights",
        "nav_home": "Home",
        "nav_find": "Find Schemes",
        "nav_how": "How It Works",
        "nav_about": "About",
        "nav_get_started": "Get Started",
        "lang_switch_to_ur": "اردو",
        "lang_switch_to_en": "English",
        "language_label": "Language / زبان",
        # Banners & Safety
        "independent_banner": (
            "Independent Information Platform: Haq Dost is NOT a government service, "
            "NOT affiliated with any government agency, and does NOT guarantee eligibility. "
            "Always confirm final details with official government offices or portals."
        ),
        "privacy_warning": (
            "Privacy notice: Never enter CNIC numbers, bank details, passwords, or phone numbers."
        ),
        "deterministic_badge": (
            "Eligibility engine: Fixed Python rules — AI never makes eligibility decisions."
        ),
        # B. Landing Page / Hero Section
        "hero_eyebrow": "Independent Social-Impact Platform",
        "hero_heading": "Your Rights. Your Opportunities. Your Future.",
        "hero_subtitle": (
            "Discover government schemes and scholarships that may support your family. "
            "Simple, accessible and available in Urdu and English."
        ),
        "hero_cta_primary": "Find Schemes",
        "hero_cta_secondary": "How It Works",
        "hero_trust_note": "No CNIC collected  |  No login required  |  Works offline",
        "hero_image_alt": "Illustration of a Pakistani family accessing education and welfare opportunities",
        # Three Feature Cards
        "features_heading": "Built for Clarity, Dignity, and Trust",
        "features_subtitle": "Everything a family needs to understand potential support options in one calm place.",
        "feat_1_title": "Discover Opportunities",
        "feat_1_desc": (
            "Explore welfare programs, health coverage, and student scholarships structured clearly "
            "for Pakistani households."
        ),
        "feat_2_title": "Understand Your Eligibility",
        "feat_2_desc": (
            "Fixed Python rules check your household profile transparently—never guessing, never "
            "relying on AI for eligibility decisions."
        ),
        "feat_3_title": "Prepare Your Documents",
        "feat_3_desc": (
            "Review clear document checklists and download a draft preparation summary PDF before "
            "visiting an official office."
        ),
        # How It Works (4-step journey)
        "how_heading": "How It Works",
        "how_subtitle": "Four simple steps to understand schemes your family may qualify for.",
        "step_1_num": "01",
        "step_1_title": "Tell Us",
        "step_1_desc": "Describe your family through voice or text—or use the manual form or a demo household.",
        "step_2_num": "02",
        "step_2_title": "Check Details",
        "step_2_desc": "Review the household details extracted by AI and edit anything before matching.",
        "step_3_num": "03",
        "step_3_title": "Your Matches",
        "step_3_desc": "Discover schemes matched through fixed Python eligibility rules with clear reasons.",
        "step_4_num": "04",
        "step_4_title": "Prepare to Apply",
        "step_4_desc": "Get your document checklist and download a draft application summary PDF.",
        "how_disclaimer_title": "Important Note",
        "how_disclaimer": (
            "Haq Dost does NOT submit applications on your behalf and does NOT collect CNIC numbers. "
            "Always apply directly through official government offices or portals."
        ),
        # About Section
        "about_heading": "About Haq Dost",
        "about_subtitle": (
            "An independent informational tool helping families in Pakistan navigate welfare and "
            "scholarship information with confidence."
        ),
        "about_mission_title": "Our Mission",
        "about_mission_desc": (
            "Public support programs are often scattered across circulars and complex portals. "
            "Haq Dost organizes key facts in plain English and Urdu so families can explore options fairly."
        ),
        "about_privacy_title": "Privacy by Design",
        "about_privacy_desc": (
            "Haq Dost never asks for CNIC numbers, bank accounts, passwords, or phone numbers. "
            "CNIC-like patterns are actively blocked and redacted."
        ),
        "about_rules_title": "Transparent Rule Matching",
        "about_rules_desc": (
            "AI only assists with understanding descriptions and writing simple explanations. "
            "Eligibility evaluation runs strictly in deterministic Python code."
        ),
        "about_honesty_title": "Verified Data Commitment",
        "about_honesty_desc": (
            "Unverified schemes are never shown as confirmed opportunities and are excluded from "
            "eligibility decisions until checked against official government sources."
        ),
        "about_contact_title": "Contact & Feedback",
        "about_contact_desc": (
            "Haq Dost is a hackathon project built as an independent civic-tech prototype. "
            "For official scheme queries, always consult the relevant government department directly."
        ),
        # C. Family Assessment & Dashboard
        "dash_welcome": "Find Schemes for Your Family",
        "dash_subtitle": (
            "Choose how you would like to begin. All assessments stay private, require no CNIC, "
            "and work even without an internet connection or API key."
        ),
        "dash_btn_new": "Start New Assessment",
        "dash_btn_demo": "Demo Family",
        "dash_btn_manual": "Manual Form",
        "dash_info_title": "How this workspace works",
        "dash_info_body": (
            "Use Start New Assessment to describe your household in text (when Gemini is configured), "
            "load a fictional Demo Family to explore instantly, or complete the Manual Form offline. "
            "Unverified schemes in our data catalog are clearly labeled and excluded from matching decisions."
        ),
        "btn_next": "Next",
        "btn_back": "Back",
        "mode_label": "Input Mode",
        "mode_manual": "Manual Form (Offline Fallback)",
        "mode_demo": "Demo Family (Offline Fallback)",
        "mode_ai_text": "Describe Household (AI Text)",
        "demo_select_label": "Select a fictional demo family",
        "offline_fallback_banner": (
            "Offline / AI-Unavailable Mode: Gemini AI is currently unavailable (missing key, timeout, quota, or connection error). "
            "Profile validation, deterministic rule-based matching, document checklists, roadmaps, and PDF generation continue to work normally without AI."
        ),
        "demo_mode_heading": "Demo Family Mode (Offline Practice)",
        "demo_btn_enter": "Enter Demo Mode",
        "demo_btn_exit": "Exit Demo Mode",
        "demo_btn_select": "Select Demo Family",
        "demo_selected_label": "Selected",
        "demo_btn_load_selected": "Load Selected Demo Profile",
        "demo_btn_confirm_overwrite": "Confirm Replace With Demo Data",
        "demo_mode_active_banner": (
            "DEMO DATA MODE ACTIVE — You are viewing fictional demonstration data. "
            "Do NOT treat this as a real household assessment or official government application."
        ),
        "demo_overwrite_warning": (
            "You already have entered household information. Loading a demo profile will replace your current assessment data. Confirm to continue."
        ),
        "demo_loaded_badge": "Active Demo Profile: {name}",
        "demo_exited_msg": "Exited Demo Mode. All demo data, roadmap progress, and temporary PDFs have been cleared.",
        "pdf_demo_banner": (
            "DEMO DATA — DEMONSTRATION DOCUMENT ONLY. Generated from a fictional demo household profile. "
            "NOT a real applicant record or government application."
        ),
        "demo_helper_note": (
            "Demo profiles are completely fictional and contain no real personal data. "
            "Review or adjust the details below before checking schemes."
        ),
        "manual_form_header": "Household Profile",
        "manual_form_subtitle": "Enter approximate details only—never include CNIC numbers.",
        "province_label": "Province / Region",
        "district_label": "District / City (optional)",
        "district_placeholder": "e.g., Lahore, Karachi, Peshawar",
        "household_size_label": "Household size (number of people)",
        "monthly_income_label": "Estimated monthly household income (PKR)",
        "employment_label": "Primary employment status",
        "female_head_label": "Female-headed household",
        "widow_label": "Includes a widow",
        "disability_label": "Includes a person with disability",
        "elderly_label": "Includes an elderly member (60+)",
        "student_label": "Includes a student",
        "education_label": "Highest current student education level",
        "agri_land_label": "Owns agricultural land",
        "notes_label": "Additional notes (no CNIC)",
        "notes_placeholder": "Share helpful context such as student level or work type (do not include CNIC).",
        "form_section_basics": "Location & Income",
        "form_section_members": "Household Circumstances",
        "check_button": "Check Matching Schemes",
        "validation_general_error": "Please review your entries and try again. Ensure no CNIC number is included.",
        "validation_household_size": "Household size must be between 1 and 50.",
        "validation_income_negative": "Monthly income cannot be negative.",
        "cnic_blocked_error": "CNIC-like number detected and rejected. Please remove any CNIC numbers before continuing.",
        # D. AI Interaction
        "ai_unavailable_note": (
            "Gemini API key is not configured or unavailable. "
            "You can continue seamlessly with the Manual Form or Demo Family offline options."
        ),
        "ai_available_note": (
            "Gemini AI extraction is active for text understanding only. "
            "Eligibility decisions remain 100% deterministic Python."
        ),
        "text_input_label": "Describe your household (do NOT include CNIC numbers)",
        "text_input_placeholder": (
            "Example: We are a family of 5 in Lahore earning 35,000 PKR per month on daily wages. "
            "One child is in university."
        ),
        "extract_button": "Extract Household Details",
        "ai_processing": "Reading your household description...",
        "ai_error_empty_input": "Please write a short description of your household before extracting details.",
        "ai_error_generic": "Could not reach the AI service right now. Please retry or use the Manual Form below.",
        "ai_retry_button": "Retry Extraction",
        "ai_missing_info_title": "Additional details would help",
        "ai_missing_info_body": "Please answer these brief questions or complete the missing fields in the form below.",
        "ai_offline_fallback_hint": "You can complete the Manual Form or choose a Demo Family without any API key.",
        "extracted_success": "Details extracted below. Please review and adjust before matching.",
        "follow_up_header": "Follow-up Questions",
        # E. Results & Scheme Cards
        "results_header": "Scheme Matching Results",
        "status_may_qualify": "You may qualify",
        "status_worth_checking": "Worth checking with the office",
        "status_needs_info": "More information needed",
        "status_closed": "This round is closed",
        "status_does_not_match": "Not a match",
        "status_unverified": "Unverified — excluded from eligibility matching",
        "card_unverified_tag": "Unverified record — not a confirmed opportunity",
        "card_level_label": "Level",
        "card_docs_preview": "Required Documents",
        "card_official_source": "Official Source",
        "card_no_source": "Official source pending verification",
        "card_view_details": "View Details",
        "card_matched_label": "Matched rules",
        "card_unmet_label": "Notes / Unmet rules",
        "card_missing_label": "Missing fields",
        "card_deadline_label": "Deadline",
        "card_stipend_label": "Listed amount (PKR)",
        "card_status_legend_title": "Status Guide",
        "unverified_section_title": "Unverified Schemes (Not Used for Decisions)",
        "unverified_section_note": (
            "The entries below are marked unverified in schemes.json and are NOT used "
            "to make eligibility decisions until verified against official government sources."
        ),
        "catalog_preview_title": "Schemes Currently in Catalog",
        "catalog_preview_subtitle": (
            "Honest preview of all records loaded from data/schemes.json. "
            "Run an assessment above to evaluate verified rules."
        ),
        "no_verified_matches": (
            "No verified schemes currently match this profile. "
            "Add officially verified entries to data/schemes.json to enable live rule matching."
        ),
        "explanation_header": "Simple Explanation",
        "checklist_header": "Document Checklist",
        "no_documents_listed": "No officially verified documents listed yet.",
        # Offline Explanation Templates (agents.py)
        "exp_may_qualify_prefix": "Based on fixed Python rules, you may qualify for:",
        "exp_no_matches_template": (
            "No verified schemes currently match your profile. "
            "{count} unverified scheme(s) were excluded from eligibility matching."
        ),
        "exp_step_official": "Confirm current rules, documents, and deadlines directly on official government sources.",
        "exp_step_privacy": "Do not share CNIC numbers on unofficial platforms.",
        "exp_step_missing_info_template": "Provide missing details to check {count} additional verified scheme(s).",
        "exp_disclaimer": (
            "Haq Dost is an independent information platform, not a government service. "
            "You may qualify based on listed rules; final eligibility is decided by the relevant authority."
        ),
        # F. PDF & Draft Application
        "pdf_button": "Download Draft Application Summary (PDF)",
        "pdf_note": "The generated PDF is an informational draft only — not an official government application form.",
        "pdf_urdu_font_note": (
            "Note: Standard PDF export uses English labels so text displays clearly without broken script glyphs."
        ),
        "pdf_filename": "haq_dost_draft_summary.pdf",
        "pdf_title": "Haq Dost — Draft Application Summary",
        "pdf_rm_title": "Application Preparation Package",
        "pdf_rm_disclaimer": (
            "IMPORTANT DISCLAIMER: Haq Dost is an independent information platform and NOT a government "
            "service. This document is a preparation draft only — NOT an official application form, approval, "
            "or certificate. Haq Dost does NOT submit applications. Only the relevant government department "
            "determines final eligibility and approval. Never write CNIC numbers on unverified copies."
        ),
        "pdf_rm_profile_status": "Family profile",
        "pdf_rm_members_count": "Listed household members (names omitted for privacy)",
        "pdf_rm_scheme_heading": "Selected Government Scheme & Status",
        "pdf_rm_scheme_name": "Scheme Name",
        "pdf_rm_match_status": "Deterministic Match Status",
        "pdf_rm_doc_item": "Document Item & Guidance",
        "pdf_rm_section_heading": "Generate Preparation PDF",
        "pdf_rm_section_sub": "Create a privacy-safe PDF containing your non-sensitive profile, scheme details, checklist, and roadmap.",
        "pdf_rm_btn_generate": "Generate PDF",
        "pdf_rm_btn_download": "Download Preparation PDF",
        "pdf_rm_success": "Your preparation PDF is ready to download ({kb} KB, language: {lang}).",
        "pdf_rm_preview_heading": "Included in this PDF",
        "pdf_rm_error": "Unable to generate the PDF right now. Your assessment and roadmap remain safe.",
        "pdf_rm_urdu_active": "Urdu RTL shaping and Unicode font embedding are active for Urdu PDF export.",
        "pdf_rm_urdu_fallback": "Urdu font/shaping is unavailable in this environment; PDF export will use English labels so text stays readable.",
        "pdf_date_label": "Generated",
        "pdf_disclaimer": (
            "DISCLAIMER: Haq Dost is an independent information platform and is NOT a government "
            "service. This document is a draft summary for preparation only — NOT an official "
            "application form. Matching indicates only that 'you may qualify' based on verified "
            "rules. Final eligibility decisions belong solely to the relevant authorities. "
            "Do NOT write CNIC numbers on unverified copies."
        ),
        "pdf_household_heading": "Household Summary (No CNIC Collected)",
        "pdf_col_field": "Field",
        "pdf_col_value": "Value",
        "pdf_not_provided": "Not provided",
        "pdf_yes": "Yes",
        "pdf_no": "No",
        "pdf_matched_heading": "Verified Schemes Where You May Qualify",
        "pdf_no_matches": (
            "No verified schemes currently match this profile. "
            "Unverified placeholder schemes are excluded from eligibility decisions."
        ),
        "pdf_may_qualify_tag": "You may qualify",
        "pdf_doc_checklist_label": "Document checklist:",
        "pdf_no_docs": "No verified document checklist recorded yet.",
        "pdf_notes_heading": "Summary Notes",
        "pdf_unverified_heading": "Unverified Schemes Excluded From Matching",
        "pdf_unverified_tag": "unverified — not used for eligibility",
        # G. Footer
        "footer_brand": "HAQ DOST",
        "footer_tagline": "Helping families discover opportunities and understand their rights.",
        "footer_about": "About Haq Dost",
        "footer_how": "How It Works",
        "footer_privacy": "Privacy",
        "footer_contact": "Contact",
        "footer_disclaimer": (
            "Haq Dost is an independent information platform, not a government service. "
            "Final eligibility and application approval are determined by the relevant government department."
        ),
        "footer_text": "Haq Dost — Independent informational tool | No CNIC collected.",
        # Option labels
        "level_federal": "Federal",
        "level_provincial": "Provincial",
        "level_local": "Local",
        "cat_welfare": "Welfare",
        "cat_scholarship": "Scholarship",
        "cat_health": "Health",
        "cat_livelihood": "Livelihood",
        "cat_housing": "Housing",
        "cat_other": "Other",
        "province_punjab": "Punjab",
        "province_sindh": "Sindh",
        "province_kpk": "Khyber Pakhtunkhwa",
        "province_balochistan": "Balochistan",
        "province_islamabad": "Islamabad (ICT)",
        "province_gilgit_baltistan": "Gilgit-Baltistan",
        "province_ajk": "Azad Jammu & Kashmir",
        "province_unknown": "Not specified",
        "emp_employed": "Salaried / Employed",
        "emp_self_employed": "Self-employed",
        "emp_daily_wage": "Daily wage worker",
        "emp_unemployed": "Currently unemployed",
        "emp_student": "Student",
        "emp_retired": "Retired",
        "emp_unknown": "Not specified",
        "edu_none": "None",
        "edu_primary": "Primary",
        "edu_middle": "Middle",
        "edu_secondary": "Secondary (Matric)",
        "edu_higher_secondary": "Higher Secondary (Inter)",
        "edu_undergraduate": "Undergraduate",
        "edu_postgraduate": "Postgraduate",
        "edu_unknown": "Not specified",
        "field_province": "Province",
        "field_monthly_income_pkr": "Monthly income",
        "field_household_size": "Household size",
        "field_is_female_headed": "Female-headed household",
        "field_has_widow": "Widow in household",
        "field_has_person_with_disability": "Person with disability",
        "field_has_student": "Student in household",
        "field_has_elderly_member": "Elderly member",
        "field_highest_student_education": "Student education level",
        # Prompt 4: 4-Stage Family Assessment & Review
        "stage_1_label": "Tell Us",
        "stage_2_label": "Check Details",
        "stage_3_label": "Your Matches",
        "stage_4_label": "Apply",
        "stage_label_fmt": "{num}. {label}",
        "stage_tell_us_subtitle": "Share basic, approximate household details. No CNIC, bank details, or passwords are ever asked.",
        "sec_location_title": "A. Location Information",
        "sec_location_desc": "Tell us where your family lives so provincial and regional programs can be identified accurately.",
        "city_label": "City / Town / Village",
        "city_placeholder": "e.g., Quetta, Multan, Mithi, Swat",
        "area_type_label": "Area type",
        "area_urban": "Urban",
        "area_rural": "Rural",
        "area_unknown": "Select area type",
        "sec_household_title": "B. Household Information",
        "sec_household_desc": "Provide approximate family size, income, and housing status.",
        "earning_members_label": "Number of earning members",
        "income_source_label": "Main source of income",
        "income_salaried": "Salaried job",
        "income_business": "Small business / self-employed",
        "income_daily_wage": "Daily wage labor",
        "income_agriculture": "Agriculture / farming",
        "income_remittance": "Remittances",
        "income_pension": "Pension",
        "income_aid_support": "Family / social aid support",
        "income_other": "Other",
        "income_unknown": "Not specified",
        "housing_status_label": "Housing status",
        "housing_owned": "Owned",
        "housing_rented": "Rented",
        "housing_other": "Other",
        "housing_unknown": "Not specified",
        "sec_members_title": "C. Family Members",
        "sec_members_desc": "Add children, students, adults, and elderly members as needed. Names are optional.",
        "btn_add_member": "Add Member",
        "btn_remove_member": "Remove Member",
        "no_members_added": "No individual members added yet. Click 'Add Member' to include household members.",
        "member_card_title": "Family Member {num}",
        "member_name_label": "Optional display name",
        "member_name_placeholder": "e.g., Older daughter, Grandfather",
        "member_age_label": "Age (years)",
        "member_gender_label": "Gender (optional)",
        "gender_male": "Male",
        "gender_female": "Female",
        "gender_other": "Other",
        "gender_prefer_not_to_say": "Prefer not to say",
        "gender_unknown": "Not specified",
        "member_relationship_label": "Relationship with household head",
        "rel_head": "Household head",
        "rel_spouse": "Spouse",
        "rel_child": "Child",
        "rel_parent": "Parent",
        "rel_sibling": "Sibling",
        "rel_grandparent": "Grandparent",
        "rel_other": "Other",
        "rel_unknown": "Not specified",
        "member_education_status_label": "Current education status",
        "edustatus_studying": "Currently studying",
        "edustatus_completed": "Completed / former student",
        "edustatus_not_enrolled": "Not enrolled / no schooling",
        "edustatus_unknown": "Not specified",
        "member_education_level_label": "Education level",
        "member_employment_label": "Employment status",
        "member_disability_label": "Living with a disability",
        "member_unnamed_fallback": "Member {num}",
        "member_age_suffix": "yrs",
        "sec_special_title": "D. Special Household Information",
        "sec_special_desc": "Optional details that help check targeted welfare and education support programs.",
        "opt_not_sure": "Not provided",
        "opt_yes": "Yes",
        "opt_no": "No",
        "widow_headed_label": "Is the household headed by a widow?",
        "bisp_support_label": "Does the household receive BISP support?",
        "bisp_category_label": "Relevant BISP support category",
        "bisp_kafaalat": "BISP Kafaalat",
        "bisp_taleemi_wazaif": "BISP Taleemi Wazaif",
        "bisp_nashonuma": "BISP Nashonuma",
        "bisp_other": "Other BISP category",
        "bisp_unknown": "Not specified",
        "disability_any_label": "Is any family member living with a disability?",
        "disability_members_label": "Select family member(s) living with a disability",
        "disability_add_member_hint": "Optional: add family members in Section C above to identify the relevant member here.",
        "edu_support_need_label": "Does any family member need educational financial support?",
        "residential_plot_label": "Does the family own a residential plot?",
        "residential_plot_details_label": "Residential plot details (approximate size / area, optional)",
        "residential_plot_placeholder": "e.g., 3-marla plot in hometown (no document or CNIC numbers)",
        "ai_consent_label": "I consent to send my sanitized description text above (no CNIC) to Google Gemini for detail extraction only.",
        "ai_consent_required": "Please check the consent box before sending text to Gemini, or use the manual form.",
        "ai_optional_expander": "Optional: Fill details from text using AI",
        "demo_optional_expander": "Optional: Load a fictional Demo Family",
        "btn_next_review": "Next: Review Details",
        "btn_clear_all": "Clear All Information",
        "clear_confirm_title": "Clear all entered information?",
        "clear_confirm_body": "This will remove all household details, family members, and assessment results from this session.",
        "clear_confirm_yes": "Yes, Clear Everything",
        "clear_confirm_cancel": "Cancel",
        "clear_done_msg": "All assessment information has been cleared from this session.",
        # Validation messages
        "val_province_required": "Please select a province or region.",
        "val_district_required": "Please enter your district.",
        "val_city_required": "Please enter your city, town, or village.",
        "val_area_required": "Please select whether your area is Rural or Urban.",
        "val_household_size_required": "Total family members must be at least 1.",
        "val_income_negative": "Monthly household income cannot be negative.",
        "val_earning_negative": "Number of earning members cannot be negative.",
        "val_earning_exceeds_size": "Earning members cannot be greater than total family members.",
        "val_members_exceed_size": "Added family members ({added}) exceed total family members ({total}). Increase total family members or remove extra entries.",
        "val_member_age_invalid": "Family member #{num}: Age must be between 0 and 120 years.",
        "val_student_education_required": "Family member #{num}: Please select a valid education level for a member who is currently studying.",
        "val_cnic_detected": "CNIC-like numbers are strictly blocked. Please remove any CNIC numbers before continuing.",
        # Stage 2: Check Details / Review screen
        "review_heading": "Review Your Family Details",
        "review_subtitle": "Please verify everything below before running eligibility matching. No schemes are evaluated until you confirm.",
        "review_household_title": "HOUSEHOLD SUMMARY",
        "review_members_title": "FAMILY MEMBERS",
        "review_special_title": "SPECIAL CIRCUMSTANCES",
        "review_location_label": "Location",
        "review_size_label": "Household size",
        "review_income_label": "Monthly income",
        "review_earning_label": "Earning members",
        "review_income_source_label": "Main source of income",
        "review_bisp_label": "BISP support",
        "review_bisp_cat_label": "BISP category",
        "review_no_members": "No individual family members were added.",
        "review_member_age": "Age",
        "review_member_gender": "Gender",
        "review_member_relationship": "Relationship",
        "review_member_education": "Education",
        "review_member_employment": "Employment",
        "review_member_disability": "Disability reported",
        "review_widow_headed": "Widow-headed household",
        "review_disability_info": "Disability information",
        "review_edu_support": "Educational financial support needed",
        "review_housing": "Housing status",
        "review_plot": "Residential plot owned",
        "review_plot_details": "Plot details",
        "review_agri_land": "Agricultural land owned",
        "review_notes": "Additional notes",
        "review_confirm_notice": "Eligibility matching runs only after you press Confirm Details.",
        "btn_edit_info": "Edit Information",
        "btn_confirm_details": "Confirm Details",
        # Stage 3 & Stage 4
        "btn_back_review": "Back to Review Details",
        "btn_next_apply": "Next: Apply & Prepare PDF",
        "btn_back_matches": "Back to Matches",
        "apply_heading": "Prepare Your Application",
        "apply_subtitle": "Review your document checklist and download your draft preparation PDF before visiting an official office.",
        "apply_no_matches": "No verified schemes currently match your profile. Unverified entries are excluded from checklists and decisions.",
        "apply_non_submission_note": "Reminder: Haq Dost does NOT submit applications. Always apply directly through official government offices or portals.",
        # Prompt 5: Describe Your Family (Gemini AI Extraction & Preview)
        "describe_title": "Describe Your Family",
        "describe_subtitle": (
            "Write naturally in English or Urdu instead of filling every field manually. "
            "Gemini only extracts details—it never decides eligibility."
        ),
        "describe_privacy_note": (
            "External AI processing notice: When you give consent, your text (with any CNIC-like numbers redacted) "
            "is sent to Google Gemini solely to extract structured details. Do not include CNIC, bank, or password info."
        ),
        "describe_btn_process": "Process with AI",
        "describe_preview_title": "Extracted Information Preview",
        "describe_extracted_summary": "Review what AI extracted below before filling the form. Nothing is confirmed or matched yet.",
        "describe_missing_title": "Missing Information",
        "describe_uncertain_title": "Uncertain Details (Please Verify)",
        "describe_warnings_title": "Extraction Warnings",
        "describe_followups_title": "Suggested Follow-up Questions",
        "describe_members_preview": "Extracted Family Members",
        "describe_accept_btn": "Accept and Fill Form",
        "describe_discard_btn": "Discard Preview",
        "describe_accepted_msg": "Extracted details merged into the form below. Previously entered valid values were preserved. Please review before continuing.",
        "describe_merge_note": "Accepting fills missing/updated fields only; previously entered valid information is preserved.",
        "describe_rate_limit_error": "AI rate limit or quota reached right now. Your message is preserved—please retry shortly or use the manual form below.",
        "describe_timeout_error": "The AI request timed out. Your message is preserved—please retry or use the manual form below.",
        "describe_invalid_response_error": "AI returned an unexpected or invalid format. Your existing form information was NOT changed. Please retry or fill manually.",
        "describe_no_details_extracted": "No specific household details could be extracted from that message. Try adding location, income, or children's schooling details.",
        "field_district": "District",
        "field_city": "City / Town / Village",
        "field_area_type": "Area type (Rural/Urban)",
        "field_receives_bisp_support": "BISP support status",
        # Prompt 6: Voice Recording & Speech-to-Text
        "input_choice_label": "How would you like to describe your family?",
        "input_choice_type": "Type Description",
        "input_choice_voice": "Record Voice",
        "voice_mode_label": "Spoken language",
        "voice_mode_auto": "Auto-detect (Urdu / English)",
        "voice_mode_ur": "Urdu",
        "voice_mode_en": "English",
        "voice_recorder_label": "Click the microphone to start or stop recording",
        "voice_browser_help": (
            "Your browser will ask for microphone permission only when you click record. "
            "If permission is denied or your browser is unsupported, use Type Description or the Manual Form."
        ),
        "voice_privacy_note": (
            "Audio privacy notice: When you give consent, temporary audio is sent to Google Gemini "
            "solely to convert speech to text. Audio is NOT permanently stored and is discarded when "
            "you clear or reset. Do not speak CNIC numbers, bank details, or passwords."
        ),
        "voice_consent_label": "I consent to send this temporary audio recording to Google Gemini for speech-to-text transcription only.",
        "voice_consent_required": "Please check the consent box before uploading audio for transcription.",
        "voice_status_idle": "No recording yet. Click the microphone button to begin speaking.",
        "voice_status_ready": "Audio recorded ({size_kb} KB) — ready to transcribe.",
        "voice_status_processing": "Converting your speech to text...",
        "voice_btn_transcribe": "Transcribe Audio",
        "voice_btn_retry": "Retry Transcription",
        "voice_btn_clear": "Clear Recording",
        "voice_empty_audio_error": "No audio was captured. Please record again or type your description.",
        "voice_unsupported_mime_error": "This audio format is not supported. Please record again in a modern browser or type your description.",
        "voice_empty_transcript_error": "No clear speech was detected in the recording. Please retry speaking closer to the microphone or type your description.",
        "voice_transcript_title": "Transcribed Text Preview",
        "voice_transcript_help": "Review and edit the transcription below if needed, then click Confirm to extract family details.",
        "voice_confirm_extract_btn": "Confirm Transcription & Extract Details",
        "voice_transcript_cleared": "Temporary recording and transcription cleared.",
        "voice_error_generic": "Could not transcribe audio right now. Your existing profile and typed description are safe—please retry or type manually.",
        "voice_rate_limit_error": "AI rate limit reached during transcription. Please retry shortly or type your description.",
        "voice_timeout_error": "Audio transcription timed out. Please try a shorter recording or type your description.",
        "voice_offline_note": "Gemini API key is not configured or unavailable. Voice transcription requires Gemini; you can still type your description or use the Manual Form.",
        "voice_cnic_redacted_note": "A CNIC-like digit sequence was redacted from the transcription for your privacy.",
        # Prompt 7: Profile Validation & Missing Information Assistant
        "pval_section_title": "Profile Completeness & Validation Assistant",
        "pval_section_subtitle": "Deterministic Python checks review your profile before matching. Completeness is NOT scheme eligibility.",
        "pval_status_complete": "Complete & Consistent",
        "pval_status_needs_clarification": "Ready (Optional Clarifications Available)",
        "pval_status_incomplete": "Needs Fixes Before Matching",
        "pval_errors_title": "Validation Errors (Must Fix)",
        "pval_clarify_title": "Information That Needs Clarification",
        "pval_optional_title": "Optional Details That Could Help",
        "pval_optional_note": "You will NOT be blocked by optional fields—you may skip them or leave them as unknown.",
        "pval_followups_title": "Relevant Follow-up Questions",
        "pval_missing_required_label": "Missing required fields",
        "pval_missing_scheme_label": "Needed for verified scheme(s)",
        "pval_missing_optional_label": "Optional fields left blank",
        "pval_conflict_disability_false": "Contradiction: You answered 'No' to household disability, but a family member is marked as living with a disability.",
        "pval_clarify_disability_member": "You indicated a disability in the household, but none of the listed family members is marked yet. You can identify them in Section C or leave it unspecified.",
        "pval_conflict_student_false": "Contradiction: Household student status is 'No', but a listed family member is marked as currently studying.",
        "pval_conflict_elderly_false": "Contradiction: Elderly member status is 'No', but a listed family member is age 60 or older.",
        "pval_missing_for_verified_scheme": "{field} is not yet provided and is checked by {count} verified scheme(s).",
        "pval_clarify_bisp_category": "You reported receiving BISP support, but the category is not yet selected.",
        "pval_clarify_widow_head": "You indicated a widow in the household while female-headed household is unchecked. Please confirm if the household is headed by a widow.",
        "pval_optional_field_tip": "{field} is optional and can improve scheme context if known.",
        "pval_fq_income": "What is your approximate monthly household income (PKR)?",
        "pval_fq_income_why": "Income is left blank rather than assumed to be zero so income-based checks stay accurate.",
        "pval_fq_disability_cert": "Does the family member with a disability have an official disability certificate?",
        "pval_fq_disability_cert_why": "Some verified disability programs may ask for official documentation when applying.",
        "pval_fq_disability_which_member": "Which listed family member is living with a disability?",
        "pval_fq_disability_which_member_why": "Identifying the relevant member helps keep household details accurate.",
        "pval_fq_student_edu": "What is the current education level of the student(s) in your household?",
        "pval_fq_student_edu_why": "Education level helps match verified scholarship programs accurately.",
        "pval_fq_bisp_cat": "Which BISP support category does your household receive?",
        "pval_fq_bisp_cat_why": "Knowing the category helps avoid confusion when reviewing welfare options.",
        "pval_fq_plot_details": "Can you share approximate details of the residential plot (size or general area)?",
        "pval_fq_plot_details_why": "Housing programs sometimes review basic plot information. Do not enter CNIC or document numbers.",
        "pval_btn_revalidate": "Re-run Validation",
        "pval_btn_skip_optional": "Skip Optional & Keep Unknown",
        "pval_btn_ai_help": "Ask AI for Simple Clarification Help",
        "pval_ai_consent_label": "I consent to send a minimal, non-identifying profile summary (no CNIC) to Gemini for clarification tips only.",
        "pval_ai_consent_required": "Please check the consent box before asking Gemini for clarification help.",
        "pval_ai_unavailable": "AI clarification help is unavailable right now. Deterministic Python validation remains active.",
        "pval_ai_timeout": "AI clarification request timed out. Python validation results above remain valid.",
        "pval_ai_title": "Optional AI Clarification Suggestions (Read-Only)",
        "pval_ai_readonly_note": "These suggestions cannot modify your confirmed answers or override Python validation.",
        "pval_blocked_matching": "Please fix the validation errors listed above before proceeding to scheme matching.",
        "pval_completeness_disclaimer": "Reminder: A complete profile does NOT mean your family is eligible for any scheme. Only the deterministic matcher evaluates verified rules, and relevant authorities make final decisions.",
        "pval_revalidated_msg": "Validation refreshed with your latest answers.",
        "pval_skipped_optional_msg": "Optional questions skipped—unknown values remain untouched (never assumed zero or false).",
        "field_earning_members": "Earning members",
        "field_income_source": "Main source of income",
        "field_housing_status": "Housing status",
        "field_needs_educational_support": "Educational financial support need",
        "field_owns_agricultural_land": "Agricultural land ownership",
        "field_owns_residential_plot": "Residential plot ownership",
        # Prompt 10: Professional Results Experience
        "res_greeting": "Here are your family's scheme results",
        "res_greeting_sub": "Based on the details you confirmed. All checks run deterministically in Python—never by AI.",
        "res_profile_summary_title": "Your Confirmed Summary (Non-Sensitive)",
        "res_stat_evaluated": "Schemes Evaluated",
        "res_stat_potential": "Verified Potential Matches",
        "res_stat_more_info": "Need More Information",
        "res_stat_informational": "Informational Only",
        "res_sec_potential_title": "Potential Matches",
        "res_sec_potential_sub": "A potential match is NOT government approval or guaranteed eligibility. Final decisions belong to the relevant government department.",
        "res_sec_potential_empty": "No verified scheme matches are currently available. We can still show you government programmes and their official information, but we cannot confirm eligibility automatically.",
        "res_sec_more_info_title": "Needs More Information",
        "res_sec_more_info_sub": "We cannot confirm whether you may qualify until these missing details are provided. Update your profile to check these rules.",
        "res_sec_not_qualified_title": "Not Qualified Under Documented Rules",
        "res_sec_not_qualified_sub": "Based on the information provided, at least one documented rule is not currently satisfied. This is only informational—circumstances can change.",
        "res_sec_info_title": "Informational Government Programmes",
        "res_sec_info_sub": "These programmes are documented from official sources but are partially verified or require details we do not collect automatically. They are NOT counted as potential matches.",
        "res_no_province_schemes": "No verified schemes are currently available for your selected province.",
        "res_data_load_error": "Scheme data could not be loaded right now. Please try again later or check data/schemes.json.",
        "res_why_may_qualify": "Why your family may qualify",
        "res_limitations_label": "Remaining limitations",
        "res_rules_heading": "Rule-by-Rule Check",
        "res_rule_passed_label": "Passed",
        "res_rule_failed_label": "Failed",
        "res_rule_unknown_label": "Unknown",
        "res_rule_na_label": "Not applicable",
        "res_rule_passed_simple": "Your provided information satisfies this documented requirement.",
        "res_rule_failed_simple": "Your provided information does not satisfy this documented requirement.",
        "res_rule_unknown_simple": "We need more information to check this requirement.",
        "res_rule_na_simple": "This requirement does not apply to this scheme.",
        "res_rule_condition_label": "Required condition",
        "res_rule_evidence_label": "Official evidence",
        "res_card_department": "Department",
        "res_card_scope": "Scope",
        "res_card_scope_federal": "Federal (Nationwide)",
        "res_card_ver_status": "Verification",
        "res_ver_verified": "Verified",
        "res_ver_partially_verified": "Partially verified (informational only)",
        "res_ver_unverified": "Unverified (informational only)",
        "res_card_apply_link": "Open Official Portal",
        "res_card_no_apply_link": "No verified online application link published.",
        "res_card_source_link": "Official Source",
        "res_app_status_unknown": "Cycle status unconfirmed — check official portal.",
        "res_btn_edit_profile": "Edit Family Details",
        "res_btn_recheck": "Recheck Schemes",
        "res_btn_return_home": "Return to Home",
        "res_btn_new_assessment": "Start a New Assessment",
        "res_rechecked_msg": "Schemes rechecked using your latest validated profile.",
        "res_new_confirm_title": "Start a completely new assessment?",
        "res_new_confirm_body": "This will clear your current confirmed family profile and results from this session.",
        "res_new_confirm_yes": "Yes, Start New",
        "res_new_confirm_cancel": "Cancel",
        "res_no_ai_disclaimer": "Independent Information Platform: Haq Dost is not a government service. Final eligibility and approval belong solely to the administering government department.",
        # Prompt 11: Application Roadmap & Document Checklist
        "rm_btn_view": "View Application Roadmap",
        "rm_btn_close": "Close Roadmap",
        "rm_heading": "Personalized Application Roadmap",
        "rm_subtitle": "A step-by-step preparation guide and provisional checklist tailored to your non-sensitive profile details.",
        "rm_info_only_banner": "Informational Only: This scheme is not fully verified for automated eligibility matching. You may use this roadmap to research official details and prepare a provisional checklist, but Haq Dost does NOT claim you are eligible or approved.",
        "rm_verified_banner": "Preparation Guide: Haq Dost helps you prepare documents and understand official steps. Only the relevant government department determines final eligibility and approval.",
        "rm_unverified_reqs_title": "Unverified Requirements & Notes",
        "rm_confirm_official": "Please confirm with the official department.",
        "rm_label_department": "Administering Department",
        "rm_label_method": "Application Method",
        "rm_label_portal": "Official Application Portal",
        "rm_label_contact": "Office / Contact Information",
        "rm_label_deadline": "Application Deadline / Fee / Processing Time",
        "rm_label_sources": "Official Source References",
        "rm_no_official_url": "No verified official government portal URL is available for direct linking. Please confirm with the official department.",
        "rm_invalid_url_warning": "A listed link did not pass official government domain validation and was hidden for your safety.",
        "rm_docs_heading": "Document Checklist",
        "rm_docs_privacy_note": "Privacy reminder: Mark your preparation progress below. Never upload or enter actual CNIC numbers, bank details, passwords, or document images.",
        "rm_doc_cat_confirmed_required": "Officially Confirmed Required Documents",
        "rm_doc_cat_may_be_requested": "Documents That May Be Requested (Subject to Official Confirmation)",
        "rm_doc_cat_needs_confirmation": "Documents Needing Confirmation From the Relevant Office",
        "rm_doc_status_label": "Preparation status",
        "rm_doc_status_not_started": "Not Started",
        "rm_doc_status_ready": "Ready",
        "rm_doc_status_needs_confirmation": "Needs Confirmation",
        "rm_doc_summary": "{ready} of {total} marked Ready",
        "rm_docs_empty": "No verified document items are recorded for this scheme yet. Please confirm with the official department.",
        "rm_steps_heading": "Step-by-Step Application Guidance",
        "rm_step_badge_verified": "Official source",
        "rm_step_badge_general": "General preparation",
        "rm_warnings_heading": "Important Warnings",
        "rm_tracker_heading": "Application Progress Tracker",
        "rm_tracker_disclaimer": "Haq Dost does NOT submit applications to government departments and cannot verify actual government application status. Progress below is tracked manually for your session only.",
        "rm_tracker_select_label": "Update your current preparation stage",
        "rm_stage_reviewing": "1. Reviewing Scheme Information",
        "rm_stage_preparing_documents": "2. Preparing Documents",
        "rm_stage_confirming_requirements": "3. Confirming Requirements",
        "rm_stage_ready_to_apply": "4. Ready to Apply",
        "rm_stage_application_submitted": "5. Application Submitted",
        "rm_stage_awaiting_response": "6. Awaiting Government Response",
        "rm_tracker_progress_fmt": "Stage {num} of 6 — {label}",
        "rm_no_dept_listed": "Please confirm the administering department with official government channels.",
        "rm_method_online_portal": "Official online portal — confirm current submission steps directly on the portal.",
        "rm_method_office_confirm": "Please confirm with the official department whether applications are accepted online or in person.",
        "rm_warning_no_cnic": "Never enter CNIC numbers, bank account details, or passwords on unofficial websites or messages.",
        "rm_warning_no_fees": "Never pay unofficial agents or unverified fees. Confirm any official process directly with the government department.",
        "rm_warning_no_guarantee": "Preparing documents does not guarantee approval or eligibility. Haq Dost does not submit applications.",
        "rm_warning_guidance_only": "This roadmap is preparation guidance only, not an eligibility decision. Provisional document suggestions are not confirmed requirements.",
        "rm_warning_reqs_may_change": "Official departments may change their eligibility rules, deadlines, fees, or required documents at any time.",
        "rm_url_cls_official_government_portal": "Official government portal",
        "rm_url_cls_official_programme_site": "Recognized official programme website",
        "rm_url_cls_informational_source": "Informational source",
        "rm_url_cls_rejected": "Unverified or unapproved URL",
    },
    "ur": {
        # A. Brand & Navigation
        "app_title": "حق دوست",
        "brand_upper": "حق دوست",
        "brand_tagline": "آپ کے حقوق جاننے میں آپ کا ساتھی",
        "app_subtitle": "ان فلاحی اسکیموں اور وظائف کے بارے میں جانیں جن کے لیے آپ اہل ہو سکتے ہیں۔",
        "page_title": "حق دوست | آپ کے حقوق جاننے میں آپ کا ساتھی",
        "nav_home": "ہوم",
        "nav_find": "اسکیمیں تلاش کریں",
        "nav_how": "یہ کیسے کام کرتا ہے",
        "nav_about": "تعارف",
        "nav_get_started": "شروع کریں",
        "lang_switch_to_ur": "اردو",
        "lang_switch_to_en": "English",
        "language_label": "زبان / Language",
        # Banners & Safety
        "independent_banner": (
            "آزاد معلوماتی پلیٹ فارم: حق دوست کوئی سرکاری سروس نہیں ہے، "
            "کسی سرکاری ادارے سے منسلک نہیں، اور اہلیت کی ضمانت نہیں دیتا۔ "
            "حتمی معلومات کی تصدیق ہمیشہ سرکاری دفاتر یا پورٹلز سے کریں۔"
        ),
        "privacy_warning": (
            "رازداری کی اطلاع: شناختی کارڈ (CNIC) نمبر، بینک تفصیلات، پاس ورڈ یا فون نمبر ہرگز درج نہ کریں۔"
        ),
        "deterministic_badge": (
            "اہلیت کا انجن: پائتھن کے طے شدہ اصول — AI اہلیت کا فیصلہ نہیں کرتا۔"
        ),
        # B. Landing Page / Hero Section
        "hero_eyebrow": "آزاد سماجی فلاحی پلیٹ فارم",
        "hero_heading": "آپ کے حقوق، آپ کے مواقع، آپ کا مستقبل",
        "hero_subtitle": (
            "ان سرکاری اسکیموں اور وظائف کو تلاش کریں جو آپ کے خاندان کی مدد کر سکتے ہیں۔ "
            "آسان، قابل رسائی، اور اردو و انگریزی دونوں زبانوں میں دستیاب۔"
        ),
        "hero_cta_primary": "اسکیمیں تلاش کریں",
        "hero_cta_secondary": "یہ کیسے کام کرتا ہے",
        "hero_trust_note": "کوئی CNIC نہیں  |  لاگ ان ضروری نہیں  |  آف لائن کام کرتا ہے",
        "hero_image_alt": "تعلیم اور فلاحی مواقع تک رسائی حاصل کرنے والے پاکستانی خاندان کی تصویر",
        # Three Feature Cards
        "features_heading": "آسانی، احترام اور اعتماد کے لیے بنایا گیا",
        "features_subtitle": "ممکنہ مدد کے مواقع سمجھنے کے لیے تمام بنیادی معلومات ایک آسان جگہ پر۔",
        "feat_1_title": "مواقع تلاش کریں",
        "feat_1_desc": (
            "پاکستانی خاندانوں کے لیے فلاحی پروگرام، صحت کی سہولتیں اور تعلیمی وظائف آسان انداز میں دیکھیں۔"
        ),
        "feat_2_title": "اپنی اہلیت سمجھیں",
        "feat_2_desc": (
            "طے شدہ پائتھن اصول آپ کے خاندان کی معلومات کا شفاف جائزہ لیتے ہیں۔ AI اہلیت کا فیصلہ نہیں کرتا۔"
        ),
        "feat_3_title": "دستاویزات تیار کریں",
        "feat_3_desc": (
            "سرکاری دفتر جانے سے پہلے دستاویزات کی فہرست دیکھیں اور ڈرافٹ خلاصہ PDF ڈاؤن لوڈ کریں۔"
        ),
        # How It Works (4-step journey)
        "how_heading": "یہ کیسے کام کرتا ہے",
        "how_subtitle": "چار آسان مراحل میں جانیں کہ آپ کا خاندان کن اسکیموں کے لیے اہل ہو سکتا ہے۔",
        "step_1_num": "01",
        "step_1_title": "ہمیں بتائیں",
        "step_1_desc": "اپنے خاندان کی تفصیل آواز یا تحریر سے بتائیں—یا دستی فارم یا نمونہ خاندان استعمال کریں۔",
        "step_2_num": "02",
        "step_2_title": "تفصیلات چیک کریں",
        "step_2_desc": "AI سے حاصل کردہ معلومات کا جائزہ لیں اور میچنگ سے پہلے ضروری تبدیلی کریں۔",
        "step_3_num": "03",
        "step_3_title": "آپ کے نتائج",
        "step_3_desc": "طے شدہ پائتھن اصولوں سے واضح وجوہات کے ساتھ ملنے والی اسکیمیں دیکھیں۔",
        "step_4_num": "04",
        "step_4_title": "درخواست کی تیاری",
        "step_4_desc": "دستاویزات کی فہرست حاصل کریں اور ڈرافٹ درخواست خلاصہ PDF ڈاؤن لوڈ کریں۔",
        "how_disclaimer_title": "اہم اطلاع",
        "how_disclaimer": (
            "حق دوست آپ کی جانب سے درخواست جمع نہیں کرواتا اور نہ ہی CNIC نمبر جمع کرتا ہے۔ "
            "درخواست ہمیشہ براہ راست سرکاری دفاتر یا سرکاری پورٹلز پر جمع کروائیں۔"
        ),
        # About Section
        "about_heading": "حق دوست کے بارے میں",
        "about_subtitle": (
            "ایک آزاد معلوماتی ٹول جو پاکستانی خاندانوں کو فلاحی اور تعلیمی وظائف کی معلومات "
            "آسانی اور اعتماد کے ساتھ سمجھنے میں مدد دیتا ہے۔"
        ),
        "about_mission_title": "ہمارا مقصد",
        "about_mission_desc": (
            "سرکاری امدادی پروگرام اکثر مختلف نوٹسز اور ویب سائٹس پر بکھرے ہوتے ہیں۔ "
            "حق دوست اہم معلومات کو سادہ اردو اور انگریزی میں ایک جگہ جمع کرتا ہے۔"
        ),
        "about_privacy_title": "رازداری کا تحفظ",
        "about_privacy_desc": (
            "حق دوست کبھی CNIC نمبر، بینک تفصیلات، پاس ورڈ یا فون نمبر نہیں مانگتا۔ "
            "CNIC جیسے نمبرز کو خودکار طور پر روکا اور چھپایا جاتا ہے۔"
        ),
        "about_rules_title": "شفاف اصولی جانچ",
        "about_rules_desc": (
            "AI صرف تفصیل سمجھنے اور آسان وضاحت لکھنے میں مدد دیتا ہے۔ "
            "اہلیت کی جانچ مکمل طور پر پائتھن کوڈ میں ہوتی ہے۔"
        ),
        "about_honesty_title": "تصدیق شدہ معلومات کا عزم",
        "about_honesty_desc": (
            "غیر تصدیق شدہ اسکیمیں کبھی حتمی موقع کے طور پر نہیں دکھائی جاتیں اور سرکاری تصدیق تک "
            "اہلیت کے فیصلے سے باہر رکھی جاتی ہیں۔"
        ),
        "about_contact_title": "رابطہ اور رائے",
        "about_contact_desc": (
            "حق دوست ایک آزاد ہیکاتھون پروجیکٹ ہے۔ سرکاری اسکیموں کی تصدیق اور رہنمائی کے لیے "
            "ہمیشہ متعلقہ سرکاری محکمے سے براہ راست رابطہ کریں۔"
        ),
        # C. Family Assessment & Dashboard
        "dash_welcome": "اپنے خاندان کے لیے اسکیمیں تلاش کریں",
        "dash_subtitle": (
            "شروع کرنے کا طریقہ منتخب کریں۔ تمام معلومات نجی رہتی ہیں، CNIC کی ضرورت نہیں، "
            "اور یہ انٹرنیٹ یا API کلید کے بغیر بھی کام کرتا ہے۔"
        ),
        "dash_btn_new": "نیا جائزہ شروع کریں",
        "dash_btn_demo": "نمونہ خاندان",
        "dash_btn_manual": "دستی فارم",
        "dash_info_title": "یہ ڈیش بورڈ کیسے کام کرتا ہے",
        "dash_info_body": (
            "جیمنی دستیاب ہونے پر اپنے خاندان کی تفصیل لکھنے کے لیے نیا جائزہ شروع کریں، "
            "فوری تجربے کے لیے فرضی نمونہ خاندان منتخب کریں، یا آف لائن دستی فارم پُر کریں۔ "
            "غیر تصدیق شدہ اسکیمیں واضح طور پر نشان زد ہوتی ہیں اور اہلیت کے فیصلے میں شامل نہیں کی جاتیں۔"
        ),
        "btn_next": "آگے بڑھیں",
        "btn_back": "واپس",
        "mode_label": "ان پٹ کا طریقہ",
        "mode_manual": "دستی فارم (آف لائن متبادل)",
        "mode_demo": "نمونہ خاندان (آف لائن متبادل)",
        "mode_ai_text": "خاندان کی تفصیل لکھیں (AI ٹیکسٹ)",
        "demo_select_label": "فرضی نمونہ خاندان منتخب کریں",
        "offline_fallback_banner": (
            "آف لائن / AI غیر دستیاب موڈ: جیمنی AI فی الحال دستیاب نہیں (کی غائب، ٹائم آؤٹ، کوٹہ یا انٹرنیٹ خرابی)۔ "
            "پروفائل کی جانچ، اصولوں پر مبنی میچنگ، دستاویزات کی فہرست، روڈ میپ اور PDF کی تیاری AI کے بغیر معمول کے مطابق کام کر رہے ہیں۔"
        ),
        "demo_mode_heading": "نمونہ خاندان موڈ (آف لائن پریکٹس)",
        "demo_btn_enter": "ڈیمو موڈ شروع کریں",
        "demo_btn_exit": "ڈیمو موڈ بند کریں",
        "demo_btn_select": "نمونہ خاندان منتخب کریں",
        "demo_selected_label": "منتخب شدہ",
        "demo_btn_load_selected": "منتخب نمونہ پروفائل لوڈ کریں",
        "demo_btn_confirm_overwrite": "ڈیمو ڈیٹا سے تبدیل کرنے کی تصدیق کریں",
        "demo_mode_active_banner": (
            "ڈیمو ڈیٹا موڈ فعال ہے — آپ فرضی نمونہ معلومات دیکھ رہے ہیں۔ "
            "اسے حقیقی خاندانی جانچ یا سرکاری درخواست نہ سمجھیں۔"
        ),
        "demo_overwrite_warning": (
            "آپ پہلے ہی اپنی گھریلو معلومات درج کر چکے ہیں۔ نمونہ پروفائل لوڈ کرنے سے موجودہ ڈیٹا تبدیل ہو جائے گا۔ تصدیق کریں۔"
        ),
        "demo_loaded_badge": "فعال نمونہ پروفائل: {name}",
        "demo_exited_msg": "ڈیمو موڈ بند کر دیا گیا۔ تمام نمونہ ڈیٹا، روڈ میپ پیش رفت اور عارضی PDF صاف کر دیے گئے ہیں۔",
        "pdf_demo_banner": (
            "ڈیمو ڈیٹا — صرف نمائشی دستاویز۔ یہ فرضی نمونہ خاندان سے تیار کی گئی ہے۔ "
            "یہ کوئی حقیقی درخواست یا سرکاری ریکارڈ نہیں ہے۔"
        ),
        "demo_helper_note": (
            "نمونہ خاندان مکمل طور پر فرضی ہیں اور ان میں کوئی حقیقی ذاتی ڈیٹا نہیں۔ "
            "میچنگ سے پہلے نیچے تفصیلات کا جائزہ لیں یا تبدیلی کریں۔"
        ),
        "manual_form_header": "خاندان کی معلومات",
        "manual_form_subtitle": "صرف اندازاً معلومات درج کریں — CNIC نمبر ہرگز نہ لکھیں۔",
        "province_label": "صوبہ / علاقہ",
        "district_label": "ضلع / شہر (اختیاری)",
        "district_placeholder": "مثلاً: لاہور، کراچی، پشاور",
        "household_size_label": "خاندان کے افراد کی تعداد",
        "monthly_income_label": "اندازاً ماہانہ گھریلو آمدنی (روپے)",
        "employment_label": "بنیادی روزگار کی حیثیت",
        "female_head_label": "گھر کی سربراہ خاتون ہے",
        "widow_label": "خاندان میں بیوہ موجود ہے",
        "disability_label": "خاندان میں معذور فرد موجود ہے",
        "elderly_label": "خاندان میں بزرگ فرد (60+) موجود ہے",
        "student_label": "خاندان میں طالب علم موجود ہے",
        "education_label": "طالب علم کی موجودہ تعلیمی سطح",
        "agri_land_label": "زرعی زمین ملکیت میں ہے",
        "notes_label": "مزید نوٹس (بغیر CNIC)",
        "notes_placeholder": "مفید معلومات جیسے تعلیمی سطح یا روزگار کی قسم لکھیں (CNIC نہ لکھیں)۔",
        "form_section_basics": "مقام اور آمدنی",
        "form_section_members": "خاندان کے حالات",
        "check_button": "ممکنہ اسکیمیں چیک کریں",
        "validation_general_error": "براہ کرم درج کردہ معلومات چیک کریں۔ CNIC نمبر شامل نہ کریں۔",
        "validation_household_size": "خاندان کے افراد کی تعداد 1 سے 50 کے درمیان ہونی چاہیے۔",
        "validation_income_negative": "ماہانہ آمدنی منفی نہیں ہو سکتی۔",
        "cnic_blocked_error": "شناختی کارڈ جیسا نمبر پایا گیا اور روک دیا گیا۔ براہ کرم آگے بڑھنے سے پہلے CNIC نمبر ہٹا دیں۔",
        # D. AI Interaction
        "ai_unavailable_note": (
            "جیمنی API کلید موجود نہیں یا دستیاب نہیں۔ "
            "آپ دستی فارم یا نمونہ خاندان کے آف لائن متبادل سے آسانی سے آگے بڑھ سکتے ہیں۔"
        ),
        "ai_available_note": (
            "جیمنی صرف معلومات سمجھنے کے لیے فعال ہے۔ اہلیت کا فیصلہ مکمل طور پر پائتھن اصولوں سے ہوتا ہے۔"
        ),
        "text_input_label": "اپنے خاندان کی تفصیل لکھیں (شناختی کارڈ نمبر نہ لکھیں)",
        "text_input_placeholder": (
            "مثال: ہم لاہور میں 5 افراد کا خاندان ہیں، ماہانہ آمدنی تقریباً 35,000 روپے ہے۔ "
            "ایک بچہ یونیورسٹی میں پڑھتا ہے۔"
        ),
        "extract_button": "خاندان کی معلومات اخذ کریں",
        "ai_processing": "آپ کے خاندان کی تفصیل سمجھی جا رہی ہے...",
        "ai_error_empty_input": "براہ کرم معلومات نکالنے سے پہلے اپنے خاندان کی مختصر تفصیل لکھیں۔",
        "ai_error_generic": "اس وقت AI سروس دستیاب نہیں۔ براہ کرم دوبارہ کوشش کریں یا نیچے دستی فارم پُر کریں۔",
        "ai_retry_button": "دوبارہ کوشش کریں",
        "ai_missing_info_title": "مزید معلومات مفید ہوں گی",
        "ai_missing_info_body": "براہ کرم ان مختصر سوالات کے جواب دیں یا نیچے فارم میں خالی خانے پُر کریں۔",
        "ai_offline_fallback_hint": "آپ API کلید کے بغیر بھی دستی فارم یا نمونہ خاندان استعمال کر سکتے ہیں۔",
        "extracted_success": "معلومات نیچے اخذ کر دی گئی ہیں۔ میچنگ سے پہلے جائزہ لیں۔",
        "follow_up_header": "مزید سوالات",
        # E. Results & Scheme Cards
        "results_header": "اسکیموں کے نتائج",
        "status_may_qualify": "آپ اہل ہو سکتے ہیں",
        "status_worth_checking": "متعلقہ دفتر سے تصدیق کریں",
        "status_needs_info": "مزید معلومات درکار ہیں",
        "status_closed": "یہ مرحلہ بند ہو چکا ہے",
        "status_does_not_match": "مطابقت نہیں رکھتی",
        "status_unverified": "غیر تصدیق شدہ — اہلیت کے فیصلے میں شامل نہیں",
        "card_unverified_tag": "غیر تصدیق شدہ اندراج — حتمی موقع نہیں",
        "card_level_label": "سطح",
        "card_docs_preview": "مطلوبہ دستاویزات",
        "card_official_source": "سرکاری ماخذ",
        "card_no_source": "سرکاری ماخذ کی تصدیق باقی ہے",
        "card_view_details": "تفصیلات دیکھیں",
        "card_matched_label": "مطابق اصول",
        "card_unmet_label": "نوٹس / نامکمل شرائط",
        "card_missing_label": "غیر فراہم کردہ معلومات",
        "card_deadline_label": "آخری تاریخ",
        "card_stipend_label": "درج رقم (روپے)",
        "card_status_legend_title": "اسٹیٹس کی رہنمائی",
        "unverified_section_title": "غیر تصدیق شدہ اسکیمیں (فیصلے میں استعمال نہیں کی جاتیں)",
        "unverified_section_note": (
            "ذیل میں درج اسکیمیں schemes.json میں غیر تصدیق شدہ ہیں اور سرکاری تصدیق سے پہلے "
            "اہلیت جانچنے کے لیے استعمال نہیں کی جاتیں۔"
        ),
        "catalog_preview_title": "کیٹلاگ میں موجود اسکیمیں",
        "catalog_preview_subtitle": (
            "data/schemes.json میں موجود تمام اندراجات کی شفاف جھلک۔ "
            "تصدیق شدہ اصول جانچنے کے لیے اوپر جائزہ چلائیں۔"
        ),
        "no_verified_matches": (
            "فی الحال اس خاندان کے لیے کوئی تصدیق شدہ اسکیم مطابقت نہیں رکھتی۔ "
            "لائیو میچنگ کے لیے data/schemes.json میں تصدیق شدہ اندراجات شامل کریں۔"
        ),
        "explanation_header": "آسان وضاحت",
        "checklist_header": "دستاویزات کی فہرست",
        "no_documents_listed": "ابھی تک کوئی سرکاری تصدیق شدہ دستاویز درج نہیں۔",
        # Offline Explanation Templates (agents.py)
        "exp_may_qualify_prefix": "طے شدہ پائتھن اصولوں کے مطابق آپ ان اسکیموں کے لیے اہل ہو سکتے ہیں:",
        "exp_no_matches_template": (
            "فی الحال کسی تصدیق شدہ اسکیم سے مکمل مطابقت نہیں ملی۔ "
            "{count} غیر تصدیق شدہ اسکیمیں اہلیت کی جانچ سے باہر رکھی گئی ہیں۔"
        ),
        "exp_step_official": "حتمی تصدیق کے لیے متعلقہ سرکاری دفتر یا سرکاری ویب سائٹ سے رابطہ کریں۔",
        "exp_step_privacy": "شناختی کارڈ (CNIC) نمبر کسی غیر سرکاری پلیٹ فارم پر درج نہ کریں۔",
        "exp_step_missing_info_template": "{count} اضافی تصدیق شدہ اسکیموں کے لیے مزید معلومات فراہم کریں۔",
        "exp_disclaimer": (
            "حق دوست ایک آزاد معلوماتی پلیٹ فارم ہے، سرکاری سروس نہیں۔ "
            "آپ صرف اصولوں کے مطابق اہل ہو سکتے ہیں؛ حتمی فیصلہ متعلقہ ادارہ کرتا ہے۔"
        ),
        # F. PDF & Draft Application
        "pdf_button": "ڈرافٹ درخواست خلاصہ ڈاؤن لوڈ کریں (PDF)",
        "pdf_note": "یہ PDF صرف ایک معلوماتی ڈرافٹ ہے — سرکاری درخواست فارم نہیں۔",
        "pdf_urdu_font_note": (
            "نوٹ: صاف پڑھنے اور ٹوٹے ہوئے حروف سے بچنے کے لیے ڈرافٹ PDF انگریزی لیبلز کے ساتھ تیار کی جاتی ہے۔"
        ),
        "pdf_filename": "haq_dost_draft_summary.pdf",
        "pdf_title": "حق دوست — ڈرافٹ درخواست خلاصہ",
        "pdf_rm_title": "درخواست کی تیاری کا پیکج",
        "pdf_rm_disclaimer": (
            "اہم وضاحت: حق دوست ایک آزاد معلوماتی پلیٹ فارم ہے، سرکاری سروس نہیں۔ "
            "یہ دستاویز صرف تیاری کے لیے ڈرافٹ ہے — سرکاری درخواست فارم، منظوری یا سرٹیفکیٹ نہیں۔ "
            "حق دوست درخواست جمع نہیں کرواتا۔ حتمی اہلیت اور منظوری کا فیصلہ صرف متعلقہ سرکاری محکمہ کرتا ہے۔ "
            "غیر تصدیق شدہ کاپیوں پر CNIC نمبر درج نہ کریں۔"
        ),
        "pdf_rm_profile_status": "خاندان کا پروفائل",
        "pdf_rm_members_count": "درج افراد کی تعداد (رازداری کے لیے نام شامل نہیں)",
        "pdf_rm_scheme_heading": "منتخب سرکاری اسکیم اور حیثیت",
        "pdf_rm_scheme_name": "اسکیم کا نام",
        "pdf_rm_match_status": "میچنگ کی حیثیت",
        "pdf_rm_doc_item": "دستاویز اور رہنمائی",
        "pdf_rm_section_heading": "تیاری کا PDF تیار کریں",
        "pdf_rm_section_sub": "اپنی غیر حساس معلومات، اسکیم کی تفصیلات، دستاویزات کی فہرست اور روڈ میپ پر مشتمل محفوظ PDF تیار کریں۔",
        "pdf_rm_btn_generate": "PDF تیار کریں",
        "pdf_rm_btn_download": "تیاری کا PDF ڈاؤن لوڈ کریں",
        "pdf_rm_success": "آپ کا PDF ڈاؤن لوڈ کے لیے تیار ہے ({kb} KB، زبان: {lang})۔",
        "pdf_rm_preview_heading": "اس PDF میں شامل تفصیلات",
        "pdf_rm_error": "اس وقت PDF تیار نہیں ہو سکا۔ آپ کی معلومات اور روڈ میپ محفوظ ہیں۔",
        "pdf_rm_urdu_active": "اردو PDF کے لیے دائیں سے بائیں (RTL) ترتیب اور یونی کوڈ فونٹ فعال ہیں۔",
        "pdf_rm_urdu_fallback": "اس سسٹم پر اردو فونٹ دستیاب نہیں، اس لیے صاف متن کے لیے PDF انگریزی میں تیار ہو گا۔",
        "pdf_date_label": "تاریخ تیاری",
        "pdf_disclaimer": (
            "وضاحت: حق دوست ایک آزاد معلوماتی پلیٹ فارم ہے، سرکاری سروس نہیں۔ "
            "یہ دستاویز صرف تیاری کے لیے ڈرافٹ خلاصہ ہے — سرکاری درخواست فارم نہیں۔ "
            "CNIC نمبر اس کاپی پر درج نہ کریں۔"
        ),
        "pdf_household_heading": "خاندان کا خلاصہ (بغیر CNIC)",
        "pdf_col_field": "معلومات",
        "pdf_col_value": "تفصیل",
        "pdf_not_provided": "درج نہیں",
        "pdf_yes": "ہاں",
        "pdf_no": "نہیں",
        "pdf_matched_heading": "تصدیق شدہ اسکیمیں جن کے لیے آپ اہل ہو سکتے ہیں",
        "pdf_no_matches": "فی الحال کسی تصدیق شدہ اسکیم سے مطابقت نہیں ملی۔",
        "pdf_may_qualify_tag": "آپ اہل ہو سکتے ہیں",
        "pdf_doc_checklist_label": "دستاویزات کی فہرست:",
        "pdf_no_docs": "ابھی تک کوئی تصدیق شدہ دستاویز درج نہیں۔",
        "pdf_notes_heading": "خلاصہ نوٹس",
        "pdf_unverified_heading": "اہلیت کی جانچ سے باہر غیر تصدیق شدہ اسکیمیں",
        "pdf_unverified_tag": "غیر تصدیق شدہ — اہلیت میں شامل نہیں",
        # G. Footer
        "footer_brand": "حق دوست",
        "footer_tagline": "خاندانوں کو مواقع تلاش کرنے اور اپنے حقوق سمجھنے میں مدد دینے والا پلیٹ فارم۔",
        "footer_about": "حق دوست کا تعارف",
        "footer_how": "یہ کیسے کام کرتا ہے",
        "footer_privacy": "رازداری",
        "footer_contact": "رابطہ",
        "footer_disclaimer": (
            "حق دوست ایک آزاد معلوماتی پلیٹ فارم ہے، سرکاری سروس نہیں۔ "
            "حتمی اہلیت اور درخواست کی منظوری کا فیصلہ متعلقہ سرکاری محکمہ کرتا ہے۔"
        ),
        "footer_text": "حق دوست — آزاد معلوماتی ٹول | CNIC جمع نہیں کیا جاتا۔",
        # Option labels
        "level_federal": "وفاقی",
        "level_provincial": "صوبائی",
        "level_local": "مقامی",
        "cat_welfare": "فلاح و بہبود",
        "cat_scholarship": "وظیفہ",
        "cat_health": "صحت",
        "cat_livelihood": "روزگار",
        "cat_housing": "رہائش",
        "cat_other": "دیگر",
        "province_punjab": "پنجاب",
        "province_sindh": "سندھ",
        "province_kpk": "خیبر پختونخوا",
        "province_balochistan": "بلوچستان",
        "province_islamabad": "اسلام آباد",
        "province_gilgit_baltistan": "گلگت بلتستان",
        "province_ajk": "آزاد جموں و کشمیر",
        "province_unknown": "درج نہیں",
        "emp_employed": "ملازمت پیشہ",
        "emp_self_employed": "ذاتی کاروبار",
        "emp_daily_wage": "دیہاڑی دار",
        "emp_unemployed": "فی الحال بے روزگار",
        "emp_student": "طالب علم",
        "emp_retired": "ریٹائرڈ",
        "emp_unknown": "درج نہیں",
        "edu_none": "کوئی نہیں",
        "edu_primary": "پرائمری",
        "edu_middle": "مڈل",
        "edu_secondary": "میٹرک",
        "edu_higher_secondary": "انٹرمیڈیٹ",
        "edu_undergraduate": "انڈر گریجویٹ",
        "edu_postgraduate": "پوسٹ گریجویٹ",
        "edu_unknown": "درج نہیں",
        "field_province": "صوبہ",
        "field_monthly_income_pkr": "ماہانہ آمدنی",
        "field_household_size": "خاندان کے افراد",
        "field_is_female_headed": "خاتون سربراہ خاندان",
        "field_has_widow": "خاندان میں بیوہ",
        "field_has_person_with_disability": "معذور فرد",
        "field_has_student": "طالب علم",
        "field_has_elderly_member": "بزرگ فرد",
        "field_highest_student_education": "طالب علم کی تعلیمی سطح",
        # Prompt 4: 4-Stage Family Assessment & Review
        "stage_1_label": "ہمیں بتائیں",
        "stage_2_label": "تفصیلات چیک کریں",
        "stage_3_label": "آپ کے نتائج",
        "stage_4_label": "درخواست کی تیاری",
        "stage_label_fmt": "{num}. {label}",
        "stage_tell_us_subtitle": "اپنے خاندان کی بنیادی اور اندازاً معلومات درج کریں۔ CNIC، بینک تفصیلات یا پاس ورڈ ہرگز نہیں مانگا جاتا۔",
        "sec_location_title": "الف۔ مقام کی معلومات",
        "sec_location_desc": "بتائیں آپ کا خاندان کہاں رہتا ہے تاکہ صوبائی اور علاقائی پروگرام درست طور پر دیکھے جا سکیں۔",
        "city_label": "شہر / قصبہ / گاؤں",
        "city_placeholder": "مثلاً: کوئٹہ، ملتان، مٹھی، سوات",
        "area_type_label": "علاقے کی قسم",
        "area_urban": "شہری",
        "area_rural": "دیہی",
        "area_unknown": "علاقے کی قسم منتخب کریں",
        "sec_household_title": "ب۔ گھرانے کی معلومات",
        "sec_household_desc": "خاندان کے افراد کی تعداد، اندازاً آمدنی اور رہائش کی حیثیت درج کریں۔",
        "earning_members_label": "کمانے والے افراد کی تعداد",
        "income_source_label": "آمدنی کا بنیادی ذریعہ",
        "income_salaried": "تنخواہ دار ملازمت",
        "income_business": "چھوٹا کاروبار / ذاتی کام",
        "income_daily_wage": "دیہاڑی / مزدوری",
        "income_agriculture": "زراعت / کھیتی باڑی",
        "income_remittance": "بیرون ملک سے رقم",
        "income_pension": "پنشن",
        "income_aid_support": "خاندانی / امدادی تعاون",
        "income_other": "دیگر",
        "income_unknown": "درج نہیں",
        "housing_status_label": "رہائش کی حیثیت",
        "housing_owned": "ذاتی مکان",
        "housing_rented": "کرایہ پر",
        "housing_other": "دیگر",
        "housing_unknown": "درج نہیں",
        "sec_members_title": "ج۔ خاندان کے افراد",
        "sec_members_desc": "بچے، طلبہ، بالغ اور بزرگ افراد شامل کریں۔ نام لکھنا اختیاری ہے۔",
        "btn_add_member": "فرد شامل کریں",
        "btn_remove_member": "فرد ہٹائیں",
        "no_members_added": "ابھی تک کوئی فرد الگ سے شامل نہیں کیا گیا۔ شامل کرنے کے لیے 'فرد شامل کریں' پر کلک کریں۔",
        "member_card_title": "خاندان کا فرد {num}",
        "member_name_label": "اختیاری نام",
        "member_name_placeholder": "مثلاً: بڑی بیٹی، دادا جان",
        "member_age_label": "عمر (سال)",
        "member_gender_label": "جنس (اختیاری)",
        "gender_male": "مرد",
        "gender_female": "خاتون",
        "gender_other": "دیگر",
        "gender_prefer_not_to_say": "بتانا نہیں چاہتے",
        "gender_unknown": "درج نہیں",
        "member_relationship_label": "گھر کے سربراہ سے رشتہ",
        "rel_head": "گھر کا سربراہ",
        "rel_spouse": "شریک حیات",
        "rel_child": "بچہ / اولاد",
        "rel_parent": "والد / والدہ",
        "rel_sibling": "بہن / بھائی",
        "rel_grandparent": "دادا / دادی / نانا / نانی",
        "rel_other": "دیگر",
        "rel_unknown": "درج نہیں",
        "member_education_status_label": "موجودہ تعلیمی حیثیت",
        "edustatus_studying": "زیر تعلیم",
        "edustatus_completed": "تعلیم مکمل / سابق طالب علم",
        "edustatus_not_enrolled": "داخلہ نہیں / کوئی تعلیم نہیں",
        "edustatus_unknown": "درج نہیں",
        "member_education_level_label": "تعلیمی سطح",
        "member_employment_label": "روزگار کی حیثیت",
        "member_disability_label": "معذوری کے ساتھ زندگی گزار رہے ہیں",
        "member_unnamed_fallback": "فرد {num}",
        "member_age_suffix": "سال",
        "sec_special_title": "د۔ گھرانے کی خاص صورتحال",
        "sec_special_desc": "اختیاری معلومات جو مخصوص فلاحی اور تعلیمی اسکیمیں چیک کرنے میں مدد دیتی ہیں۔",
        "opt_not_sure": "درج نہیں",
        "opt_yes": "ہاں",
        "opt_no": "نہیں",
        "widow_headed_label": "کیا گھر کی سربراہ بیوہ ہے؟",
        "bisp_support_label": "کیا گھرانہ بے نظیر انکم سپورٹ پروگرام (BISP) سے مدد لے رہا ہے؟",
        "bisp_category_label": "متعلقہ BISP زمرہ",
        "bisp_kafaalat": "BISP کفالت",
        "bisp_taleemi_wazaif": "BISP تعلیمی وظائف",
        "bisp_nashonuma": "BISP نشوونما",
        "bisp_other": "دیگر BISP زمرہ",
        "bisp_unknown": "درج نہیں",
        "disability_any_label": "کیا خاندان کا کوئی فرد معذوری کے ساتھ زندگی گزار رہا ہے؟",
        "disability_members_label": "معذور فرد / افراد منتخب کریں",
        "disability_add_member_hint": "اختیاری: متعلقہ فرد کی نشاندہی کے لیے اوپر سیکشن ج میں خاندان کے افراد شامل کریں۔",
        "edu_support_need_label": "کیا خاندان کے کسی فرد کو تعلیمی مالی مدد کی ضرورت ہے؟",
        "residential_plot_label": "کیا خاندان کی ملکیت میں رہائشی پلاٹ ہے؟",
        "residential_plot_details_label": "رہائشی پلاٹ کی تفصیل (اندازاً رقبہ / علاقہ، اختیاری)",
        "residential_plot_placeholder": "مثلاً: آبائی شہر میں 3 مرلہ پلاٹ (کوئی دستاویز یا CNIC نمبر نہ لکھیں)",
        "ai_consent_label": "میں اجازت دیتا/دیتی ہوں کہ اوپر لکھا گیا متن (بغیر CNIC) صرف معلومات اخذ کرنے کے لیے Google Gemini کو بھیجا جائے۔",
        "ai_consent_required": "براہ کرم Gemini کو متن بھیجنے سے پہلے رضامندی کا باکس منتخب کریں یا دستی فارم استعمال کریں۔",
        "ai_optional_expander": "اختیاری: AI کی مدد سے متن سے معلومات پُر کریں",
        "demo_optional_expander": "اختیاری: فرضی نمونہ خاندان لوڈ کریں",
        "btn_next_review": "آگے بڑھیں: تفصیلات چیک کریں",
        "btn_clear_all": "تمام معلومات صاف کریں",
        "clear_confirm_title": "کیا آپ واقعی تمام درج کردہ معلومات صاف کرنا چاہتے ہیں؟",
        "clear_confirm_body": "اس سے موجودہ سیشن میں درج تمام گھریلو تفصیلات، خاندان کے افراد اور نتائج حذف ہو جائیں گے۔",
        "clear_confirm_yes": "ہاں، سب صاف کر دیں",
        "clear_confirm_cancel": "منسوخ کریں",
        "clear_done_msg": "اس سیشن کی تمام معلومات صاف کر دی گئی ہیں۔",
        # Validation messages
        "val_province_required": "براہ کرم صوبہ یا علاقہ منتخب کریں۔",
        "val_district_required": "براہ کرم اپنا ضلع درج کریں۔",
        "val_city_required": "براہ کرم اپنا شہر، قصبہ یا گاؤں درج کریں۔",
        "val_area_required": "براہ کرم منتخب کریں کہ علاقہ دیہی ہے یا شہری۔",
        "val_household_size_required": "خاندان کے کل افراد کم از کم 1 ہونا ضروری ہے۔",
        "val_income_negative": "ماہانہ گھریلو آمدنی منفی نہیں ہو سکتی۔",
        "val_earning_negative": "کمانے والے افراد کی تعداد منفی نہیں ہو سکتی۔",
        "val_earning_exceeds_size": "کمانے والے افراد خاندان کے کل افراد سے زیادہ نہیں ہو سکتے۔",
        "val_members_exceed_size": "شامل کردہ افراد ({added}) کل افراد ({total}) سے زیادہ ہیں۔ کل تعداد بڑھائیں یا اضافی اندراج ہٹائیں۔",
        "val_member_age_invalid": "خاندان کا فرد #{num}: عمر 0 سے 120 سال کے درمیان ہونی چاہیے۔",
        "val_student_education_required": "خاندان کا فرد #{num}: زیر تعلیم فرد کے لیے درست تعلیمی سطح منتخب کریں۔",
        "val_cnic_detected": "CNIC جیسے نمبرز سختی سے ممنوع ہیں۔ براہ کرم آگے بڑھنے سے پہلے CNIC نمبر ہٹا دیں۔",
        # Stage 2: Check Details / Review screen
        "review_heading": "اپنے خاندان کی تفصیلات کا جائزہ لیں",
        "review_subtitle": "اہلیت کی جانچ شروع کرنے سے پہلے نیچے تمام معلومات چیک کریں۔ آپ کی تصدیق کے بغیر کوئی اسکیم جانچی نہیں جاتی۔",
        "review_household_title": "گھرانے کا خلاصہ",
        "review_members_title": "خاندان کے افراد",
        "review_special_title": "خاص حالات",
        "review_location_label": "مقام",
        "review_size_label": "خاندان کے افراد",
        "review_income_label": "ماہانہ آمدنی",
        "review_earning_label": "کمانے والے افراد",
        "review_income_source_label": "آمدنی کا ذریعہ",
        "review_bisp_label": "BISP امداد",
        "review_bisp_cat_label": "BISP زمرہ",
        "review_no_members": "کوئی فرد الگ سے شامل نہیں کیا گیا۔",
        "review_member_age": "عمر",
        "review_member_gender": "جنس",
        "review_member_relationship": "رشتہ",
        "review_member_education": "تعلیم",
        "review_member_employment": "روزگار",
        "review_member_disability": "معذوری درج کی گئی",
        "review_widow_headed": "بیوہ سربراہ گھرانہ",
        "review_disability_info": "معذوری کی معلومات",
        "review_edu_support": "تعلیمی مالی مدد کی ضرورت",
        "review_housing": "رہائش کی حیثیت",
        "review_plot": "رہائشی پلاٹ کی ملکیت",
        "review_plot_details": "پلاٹ کی تفصیل",
        "review_agri_land": "زرعی زمین کی ملکیت",
        "review_notes": "مزید نوٹس",
        "review_confirm_notice": "اہلیت کی جانچ صرف 'تفصیلات کی تصدیق کریں' پر کلک کرنے کے بعد چلے گی۔",
        "btn_edit_info": "معلومات میں ترمیم کریں",
        "btn_confirm_details": "تفصیلات کی تصدیق کریں",
        # Stage 3 & Stage 4
        "btn_back_review": "جائزہ اسکرین پر واپس",
        "btn_next_apply": "آگے: درخواست اور PDF",
        "btn_back_matches": "نتائج پر واپس",
        "apply_heading": "اپنی درخواست کی تیاری کریں",
        "apply_subtitle": "سرکاری دفتر جانے سے پہلے دستاویزات کی فہرست چیک کریں اور ڈرافٹ خلاصہ PDF ڈاؤن لوڈ کریں۔",
        "apply_no_matches": "فی الحال اس پروفائل کے مطابق کوئی تصدیق شدہ اسکیم موجود نہیں۔ غیر تصدیق شدہ اندراجات فیصلے میں شامل نہیں کیے جاتے۔",
        "apply_non_submission_note": "یاد دہانی: حق دوست درخواست جمع نہیں کرواتا۔ ہمیشہ براہ راست سرکاری دفتر یا سرکاری پورٹل پر درخواست دیں۔",
        # Prompt 5: Describe Your Family (Gemini AI Extraction & Preview)
        "describe_title": "اپنے خاندان کی تفصیل لکھیں",
        "describe_subtitle": (
            "ہر خانہ دستی طور پر پُر کرنے کے بجائے اردو یا انگریزی میں قدرتی انداز میں لکھیں۔ "
            "جیمنی صرف معلومات اخذ کرتا ہے—اہلیت کا فیصلہ کبھی نہیں کرتا۔"
        ),
        "describe_privacy_note": (
            "بیرونی AI پروسیسنگ کی اطلاع: آپ کی اجازت کے بعد آپ کا متن (بغیر CNIC نمبرز کے) "
            "صرف تفصیلات نکالنے کے لیے Google Gemini کو بھیجا جاتا ہے۔ CNIC، بینک یا پاس ورڈ ہرگز نہ لکھیں۔"
        ),
        "describe_btn_process": "AI سے معلومات نکالیں",
        "describe_preview_title": "اخذ شدہ معلومات کا جائزہ",
        "describe_extracted_summary": "فارم پُر کرنے سے پہلے نیچے اخذ شدہ معلومات دیکھیں۔ ابھی کچھ بھی حتمی نہیں ہوا اور نہ ہی میچنگ چلی ہے۔",
        "describe_missing_title": "غیر فراہم کردہ معلومات",
        "describe_uncertain_title": "غیر واضح تفصیلات (براہ کرم تصدیق کریں)",
        "describe_warnings_title": "انتباہات",
        "describe_followups_title": "مزید سوالات",
        "describe_members_preview": "اخذ شدہ خاندان کے افراد",
        "describe_accept_btn": "قبول کریں اور فارم پُر کریں",
        "describe_discard_btn": "جائزہ ختم کریں",
        "describe_accepted_msg": "اخذ شدہ معلومات نیچے فارم میں شامل کر دی گئی ہیں۔ پہلے سے درج درست معلومات محفوظ ہیں۔ براہ کرم آگے بڑھنے سے پہلے جائزہ لیں۔",
        "describe_merge_note": "قبول کرنے پر صرف خالی یا نئی معلومات بھری جائیں گی؛ پہلے سے درج درست معلومات محفوظ رہیں گی۔",
        "describe_rate_limit_error": "اس وقت AI سروس کی حد مکمل ہو چکی ہے۔ آپ کا پیغام محفوظ ہے—تھوڑی دیر بعد دوبارہ کوشش کریں یا دستی فارم استعمال کریں۔",
        "describe_timeout_error": "AI درخواست میں زیادہ وقت لگ گیا۔ آپ کا پیغام محفوظ ہے—دوبارہ کوشش کریں یا دستی فارم استعمال کریں۔",
        "describe_invalid_response_error": "AI کا جواب درست فارمیٹ میں نہیں آیا۔ آپ کی موجودہ معلومات تبدیل نہیں کی گئیں۔ دوبارہ کوشش کریں یا دستی فارم استعمال کریں۔",
        "describe_no_details_extracted": "اس پیغام سے کوئی واضح گھریلو معلومات نہیں ملیں۔ براہ کرم علاقہ، آمدنی یا بچوں کی تعلیم کی تفصیل شامل کریں۔",
        "field_district": "ضلع",
        "field_city": "شہر / قصبہ / گاؤں",
        "field_area_type": "علاقے کی قسم (دیہی/شہری)",
        "field_receives_bisp_support": "BISP امداد کی حیثیت",
        # Prompt 6: Voice Recording & Speech-to-Text
        "input_choice_label": "آپ اپنے خاندان کی تفصیل کیسے بتانا چاہتے ہیں؟",
        "input_choice_type": "تحریر لکھیں",
        "input_choice_voice": "آواز ریکارڈ کریں",
        "voice_mode_label": "بولی جانے والی زبان",
        "voice_mode_auto": "خودکار شناخت (اردو / انگریزی)",
        "voice_mode_ur": "اردو",
        "voice_mode_en": "انگریزی",
        "voice_recorder_label": "ریکارڈنگ شروع یا بند کرنے کے لیے مائیکروفون پر کلک کریں",
        "voice_browser_help": (
            "جب آپ ریکارڈنگ پر کلک کریں گے تبھی براؤزر مائیکروفون کی اجازت مانگے گا۔ "
            "اگر اجازت مسترد ہو یا براؤزر سپورٹ نہ کرے تو تحریر لکھیں یا دستی فارم استعمال کریں۔"
        ),
        "voice_privacy_note": (
            "آڈیو رازداری کی اطلاع: آپ کی اجازت کے بعد عارضی آڈیو صرف آواز کو تحریر میں بدلنے کے لیے "
            "Google Gemini کو بھیجی جاتی ہے۔ آڈیو مستقل محفوظ نہیں کی جاتی اور صاف کرنے پر حذف ہو جاتی ہے۔ "
            "CNIC، بینک تفصیلات یا پاس ورڈ مت بولیں۔"
        ),
        "voice_consent_label": "میں اجازت دیتا/دیتی ہوں کہ یہ عارضی آڈیو صرف تحریر (speech-to-text) میں بدلنے کے لیے Google Gemini کو بھیجی جائے۔",
        "voice_consent_required": "آڈیو بھیجنے سے پہلے براہ کرم رضامندی کا باکس منتخب کریں۔",
        "voice_status_idle": "ابھی کوئی ریکارڈنگ نہیں ہوئی۔ بولنا شروع کرنے کے لیے مائیکروفون پر کلک کریں۔",
        "voice_status_ready": "آڈیو ریکارڈ ہو گئی ({size_kb} KB) — تحریر میں بدلنے کے لیے تیار۔",
        "voice_status_processing": "آپ کی آواز کو تحریر میں بدلا جا رہا ہے...",
        "voice_btn_transcribe": "آڈیو کو تحریر میں بدلیں",
        "voice_btn_retry": "دوبارہ کوشش کریں",
        "voice_btn_clear": "ریکارڈنگ صاف کریں",
        "voice_empty_audio_error": "کوئی آڈیو ریکارڈ نہیں ہوئی۔ براہ کرم دوبارہ ریکارڈ کریں یا تحریر لکھیں۔",
        "voice_unsupported_mime_error": "یہ آڈیو فارمیٹ سپورٹ نہیں ہے۔ براہ کرم دوبارہ ریکارڈ کریں یا تحریر لکھیں۔",
        "voice_empty_transcript_error": "ریکارڈنگ میں واضح آواز نہیں ملی۔ براہ کرم مائیک کے قریب بولیں یا تحریر لکھیں۔",
        "voice_transcript_title": "لکھی ہوئی تفصیل (ٹرانسکرپشن)",
        "voice_transcript_help": "اگر ضرورت ہو تو نیچے تحریر میں ترمیم کریں، پھر معلومات نکالنے کے لیے تصدیق پر کلک کریں۔",
        "voice_confirm_extract_btn": "تحریر کی تصدیق کریں اور معلومات نکالیں",
        "voice_transcript_cleared": "عارضی ریکارڈنگ اور تحریر صاف کر دی گئی۔",
        "voice_error_generic": "اس وقت آڈیو کو تحریر میں نہیں بدلا جا سکا۔ آپ کی موجودہ معلومات محفوظ ہیں—دوبارہ کوشش کریں یا دستی فارم استعمال کریں۔",
        "voice_rate_limit_error": "آڈیو ٹرانسکرپشن کے دوران AI کی حد مکمل ہو گئی۔ تھوڑی دیر بعد کوشش کریں یا تحریر لکھیں۔",
        "voice_timeout_error": "آڈیو ٹرانسکرپشن میں زیادہ وقت لگ گیا۔ مختصر ریکارڈنگ آزمائیں یا تحریر لکھیں۔",
        "voice_offline_note": "جیمنی API کلید موجود نہیں یا دستیاب نہیں۔ صوتی ٹرانسکرپشن کے لیے جیمنی ضروری ہے؛ آپ تحریر یا دستی فارم استعمال کر سکتے ہیں۔",
        "voice_cnic_redacted_note": "رازداری کے تحفظ کے لیے تحریر میں سے CNIC جیسا نمبر چھپا دیا گیا ہے۔",
        # Prompt 7: Profile Validation & Missing Information Assistant
        "pval_section_title": "پروفائل کی تکمیل اور جانچ اسسٹنٹ",
        "pval_section_subtitle": "میچنگ سے پہلے پائتھن اصول آپ کی معلومات چیک کرتے ہیں۔ پروفائل مکمل ہونے کا مطلب اسکیم کی اہلیت نہیں۔",
        "pval_status_complete": "مکمل اور درست",
        "pval_status_needs_clarification": "تیار (اختیاری وضاحت دستیاب ہے)",
        "pval_status_incomplete": "میچنگ سے پہلے درستگی درکار ہے",
        "pval_errors_title": "درست کرنے والی غلطیاں",
        "pval_clarify_title": "مزید وضاحت درکار معلومات",
        "pval_optional_title": "اختیاری معلومات جو مدد دے سکتی ہیں",
        "pval_optional_note": "اختیاری خانوں کی وجہ سے آپ کو روکا نہیں جائے گا—آپ انہیں چھوڑ سکتے ہیں یا 'درج نہیں' رہنے دے سکتے ہیں۔",
        "pval_followups_title": "متعلقہ مزید سوالات",
        "pval_missing_required_label": "لازمی غیر فراہم کردہ معلومات",
        "pval_missing_scheme_label": "تصدیق شدہ اسکیم کے لیے درکار",
        "pval_missing_optional_label": "خالی اختیاری خانے",
        "pval_conflict_disability_false": "تضاد: آپ نے گھرانے میں معذوری کو 'نہیں' منتخب کیا ہے، مگر ایک فرد کے لیے معذوری درج ہے۔",
        "pval_clarify_disability_member": "آپ نے گھرانے میں معذوری درج کی ہے لیکن کسی خاص فرد کو منتخب نہیں کیا۔ آپ سیکشن ج میں نشاندہی کر سکتے ہیں یا اسے غیر واضح چھوڑ سکتے ہیں۔",
        "pval_conflict_student_false": "تضاد: طالب علم کی حیثیت 'نہیں' ہے، مگر ایک فرد زیر تعلیم درج ہے۔",
        "pval_conflict_elderly_false": "تضاد: بزرگ فرد کی حیثیت 'نہیں' ہے، مگر ایک فرد کی عمر 60 سال یا اس سے زیادہ ہے۔",
        "pval_missing_for_verified_scheme": "{field} ابھی درج نہیں اور {count} تصدیق شدہ اسکیم/اسکیموں میں جانچا جاتا ہے۔",
        "pval_clarify_bisp_category": "آپ نے BISP امداد درج کی ہے لیکن زمرہ منتخب نہیں کیا گیا۔",
        "pval_clarify_widow_head": "آپ نے خاندان میں بیوہ درج کی ہے مگر خاتون سربراہ منتخب نہیں۔ براہ کرم تصدیق کریں کہ آیا گھر کی سربراہ بیوہ ہے۔",
        "pval_optional_field_tip": "{field} اختیاری ہے اور دستیاب ہونے پر نتائج کو واضح کرنے میں مدد دیتا ہے۔",
        "pval_fq_income": "آپ کی اندازاً ماہانہ گھریلو آمدنی (روپے میں) کیا ہے؟",
        "pval_fq_income_why": "آمدنی کو صفر فرض کرنے کے بجائے خالی رکھا گیا ہے تاکہ آمدنی پر مبنی جانچ درست رہے۔",
        "pval_fq_disability_cert": "کیا معذور فرد کے پاس سرکاری معذوری کا سرٹیفکیٹ موجود ہے؟",
        "pval_fq_disability_cert_why": "کچھ تصدیق شدہ معذوری اسکیموں میں درخواست کے وقت سرکاری دستاویز درکار ہو سکتی ہے۔",
        "pval_fq_disability_which_member": "درج افراد میں سے کون سا فرد معذوری کے ساتھ زندگی گزار رہا ہے؟",
        "pval_fq_disability_which_member_why": "متعلقہ فرد کی نشاندہی سے گھرانے کی معلومات درست رہتی ہیں۔",
        "pval_fq_student_edu": "آپ کے گھرانے میں زیر تعلیم طالب علم کی تعلیمی سطح کیا ہے؟",
        "pval_fq_student_edu_why": "تعلیمی سطح تصدیق شدہ وظیفہ اسکیمیں درست طور پر دیکھنے میں مدد دیتی ہے۔",
        "pval_fq_bisp_cat": "آپ کا خاندان BISP کی کون سی مدد حاصل کر رہا ہے؟",
        "pval_fq_bisp_cat_why": "زمرہ معلوم ہونے سے فلاحی معلومات سمجھنے میں الجھن نہیں ہوتی۔",
        "pval_fq_plot_details": "کیا آپ رہائشی پلاٹ کی اندازاً تفصیل (رقبہ یا علاقہ) بتا سکتے ہیں؟",
        "pval_fq_plot_details_why": "رہائشی اسکیموں میں کبھی پلاٹ کی بنیادی تفصیل دیکھی جاتی ہے۔ CNIC یا دستاویز نمبر نہ لکھیں۔",
        "pval_btn_revalidate": "دوبارہ جانچ کریں",
        "pval_btn_skip_optional": "اختیاری چھوڑ دیں اور آگے بڑھیں",
        "pval_btn_ai_help": "AI سے آسان وضاحت حاصل کریں",
        "pval_ai_consent_label": "میں اجازت دیتا/دیتی ہوں کہ بغیر CNIC مختصر خلاصہ صرف وضاحتی تجاویز کے لیے Gemini کو بھیجا جائے۔",
        "pval_ai_consent_required": "براہ کرم AI سے مدد لینے سے پہلے رضامندی کا باکس منتخب کریں۔",
        "pval_ai_unavailable": "اس وقت AI وضاحتی مدد دستیاب نہیں۔ پائتھن اصولوں کی جانچ فعال ہے۔",
        "pval_ai_timeout": "AI وضاحتی درخواست میں زیادہ وقت لگ گیا۔ اوپر پائتھن نتائج درست ہیں۔",
        "pval_ai_title": "اختیاری AI وضاحتی تجاویز (صرف پڑھنے کے لیے)",
        "pval_ai_readonly_note": "یہ تجاویز آپ کے تصدیق شدہ جوابات یا پائتھن جانچ کو تبدیل نہیں کر سکتیں۔",
        "pval_blocked_matching": "اسکیم میچنگ سے پہلے براہ کرم اوپر درج غلطیاں درست کریں۔",
        "pval_completeness_disclaimer": "یاد دہانی: پروفائل مکمل ہونے کا مطلب کسی اسکیم کی اہلیت نہیں۔ صرف پائتھن اصول تصدیق شدہ اسکیمیں جانچتے ہیں اور حتمی فیصلہ متعلقہ ادارہ کرتا ہے۔",
        "pval_revalidated_msg": "آپ کے تازہ ترین جوابات کے ساتھ جانچ دوبارہ مکمل ہو گئی۔",
        "pval_skipped_optional_msg": "اختیاری سوالات چھوڑ دیے گئے—نامعلوم معلومات کو صفر یا نہیں فرض نہیں کیا گیا۔",
        "field_earning_members": "کمانے والے افراد",
        "field_income_source": "آمدنی کا ذریعہ",
        "field_housing_status": "رہائش کی حیثیت",
        "field_needs_educational_support": "تعلیمی مالی مدد کی ضرورت",
        "field_owns_agricultural_land": "زرعی زمین کی ملکیت",
        "field_owns_residential_plot": "رہائشی پلاٹ کی ملکیت",
        # Prompt 10: Professional Results Experience
        "res_greeting": "آپ کے خاندان کے لیے اسکیموں کے نتائج",
        "res_greeting_sub": "آپ کی تصدیق شدہ معلومات کی بنیاد پر۔ تمام جانچ صرف پائتھن اصولوں سے ہوتی ہے—AI فیصلہ نہیں کرتا۔",
        "res_profile_summary_title": "آپ کا تصدیق شدہ خلاصہ (بغیر حساس معلومات)",
        "res_stat_evaluated": "جانچی گئی اسکیمیں",
        "res_stat_potential": "تصدیق شدہ ممکنہ مطابقت",
        "res_stat_more_info": "مزید معلومات درکار",
        "res_stat_informational": "صرف معلوماتی",
        "res_sec_potential_title": "ممکنہ مطابقت",
        "res_sec_potential_sub": "ممکنہ مطابقت کا مطلب سرکاری منظوری یا حتمی اہلیت نہیں۔ حتمی فیصلہ متعلقہ سرکاری محکمہ کرتا ہے۔",
        "res_sec_potential_empty": "فی الحال کوئی تصدیق شدہ اسکیم مطابقت دستیاب نہیں۔ ہم آپ کو سرکاری پروگرام اور ان کی سرکاری معلومات دکھا سکتے ہیں، لیکن ہم خودکار طور پر اہلیت کی تصدیق نہیں کر سکتے۔",
        "res_sec_more_info_title": "مزید معلومات درکار ہیں",
        "res_sec_more_info_sub": "ان خالی معلومات کے بغیر ہم تصدیق نہیں کر سکتے کہ آپ اہل ہو سکتے ہیں یا نہیں۔ براہ کرم اپنا پروفائل اپ ڈیٹ کریں۔",
        "res_sec_not_qualified_title": "درج اصولوں کے مطابق مطابقت نہیں",
        "res_sec_not_qualified_sub": "فراہم کردہ معلومات کے مطابق کم از کم ایک درج شرط پوری نہیں ہوتی۔ یہ صرف معلوماتی رہنمائی ہے—حالات بدل سکتے ہیں۔",
        "res_sec_info_title": "معلوماتی سرکاری پروگرام",
        "res_sec_info_sub": "یہ پروگرام سرکاری ذرائع سے درج ہیں مگر جزوی طور پر تصدیق شدہ ہیں یا ان کے لیے ایسی معلومات درکار ہیں جو ہم خودکار طور پر جمع نہیں کرتے۔ یہ ممکنہ مطابقت میں شامل نہیں۔",
        "res_no_province_schemes": "آپ کے منتخب کردہ صوبے کے لیے فی الحال کوئی تصدیق شدہ اسکیم دستیاب نہیں۔",
        "res_data_load_error": "اس وقت اسکیموں کا ڈیٹا لوڈ نہیں ہو سکا۔ براہ کرم دوبارہ کوشش کریں یا data/schemes.json چیک کریں۔",
        "res_why_may_qualify": "آپ کا خاندان کیوں اہل ہو سکتا ہے",
        "res_limitations_label": "باقی حدود / وضاحت",
        "res_rules_heading": "اصول بہ اصول جانچ",
        "res_rule_passed_label": "پورا ہوا",
        "res_rule_failed_label": "پورا نہیں ہوا",
        "res_rule_unknown_label": "نامعلوم",
        "res_rule_na_label": "لاگو نہیں",
        "res_rule_passed_simple": "آپ کی فراہم کردہ معلومات اس درج شرط پر پوری اترتی ہیں۔",
        "res_rule_failed_simple": "آپ کی فراہم کردہ معلومات اس درج شرط پر پوری نہیں اترتیں۔",
        "res_rule_unknown_simple": "اس شرط کو جانچنے کے لیے مزید معلومات درکار ہیں۔",
        "res_rule_na_simple": "یہ شرط اس اسکیم پر لاگو نہیں ہوتی۔",
        "res_rule_condition_label": "مطلوبہ شرط",
        "res_rule_evidence_label": "سرکاری حوالہ",
        "res_card_department": "محکمہ",
        "res_card_scope": "دائرہ کار",
        "res_card_scope_federal": "وفاقی (ملک بھر میں)",
        "res_card_ver_status": "تصدیقی حیثیت",
        "res_ver_verified": "تصدیق شدہ",
        "res_ver_partially_verified": "جزوی تصدیق شدہ (صرف معلوماتی)",
        "res_ver_unverified": "غیر تصدیق شدہ (صرف معلوماتی)",
        "res_card_apply_link": "سرکاری پورٹل کھولیں",
        "res_card_no_apply_link": "کوئی تصدیق شدہ آن لائن درخواست لنک دستیاب نہیں۔",
        "res_card_source_link": "سرکاری ماخذ",
        "res_app_status_unknown": "مرحلے کی حیثیت غیر مصدقہ — سرکاری پورٹل سے تصدیق کریں۔",
        "res_btn_edit_profile": "خاندان کی تفصیلات میں ترمیم کریں",
        "res_btn_recheck": "اسکیمیں دوبارہ چیک کریں",
        "res_btn_return_home": "ہوم پر واپس جائیں",
        "res_btn_new_assessment": "نیا جائزہ شروع کریں",
        "res_rechecked_msg": "آپ کے تازہ ترین تصدیق شدہ پروفائل کے ساتھ اسکیمیں دوبارہ جانچی گئیں۔",
        "res_new_confirm_title": "کیا آپ بالکل نیا جائزہ شروع کرنا چاہتے ہیں؟",
        "res_new_confirm_body": "اس سے موجودہ سیشن کی تصدیق شدہ معلومات اور نتائج صاف ہو جائیں گے۔",
        "res_new_confirm_yes": "ہاں، نیا شروع کریں",
        "res_new_confirm_cancel": "منسوخ کریں",
        "res_no_ai_disclaimer": "آزاد معلوماتی پلیٹ فارم: حق دوست کوئی سرکاری سروس نہیں۔ حتمی اہلیت اور منظوری کا فیصلہ متعلقہ سرکاری محکمہ کرتا ہے۔",
        # Prompt 11: Application Roadmap & Document Checklist
        "rm_btn_view": "درخواست کا روڈ میپ دیکھیں",
        "rm_btn_close": "روڈ میپ بند کریں",
        "rm_heading": "ذاتی درخواست روڈ میپ",
        "rm_subtitle": "آپ کی غیر حساس معلومات کی بنیاد پر مرحلہ وار تیاری کا رہنما اور عارضی دستاویزات کی فہرست۔",
        "rm_info_only_banner": "صرف معلوماتی: یہ اسکیم خودکار اہلیت کی جانچ کے لیے مکمل طور پر تصدیق شدہ نہیں ہے۔ آپ اس روڈ میپ سے سرکاری تفصیلات دیکھ سکتے ہیں اور عارضی فہرست تیار کر سکتے ہیں، لیکن حق دوست اہلیت یا منظوری کا دعویٰ نہیں کرتا۔",
        "rm_verified_banner": "تیاری کی رہنمائی: حق دوست دستاویزات کی تیاری اور سرکاری مراحل سمجھنے میں مدد دیتا ہے۔ حتمی اہلیت اور منظوری کا فیصلہ صرف متعلقہ سرکاری محکمہ کرتا ہے۔",
        "rm_unverified_reqs_title": "غیر تصدیق شدہ شرائط اور وضاحت",
        "rm_confirm_official": "براہ کرم متعلقہ سرکاری محکمے سے تصدیق کریں۔",
        "rm_label_department": "متعلقہ سرکاری محکمہ",
        "rm_label_method": "درخواست کا طریقہ",
        "rm_label_portal": "سرکاری درخواست پورٹل",
        "rm_label_contact": "دفتر / رابطہ کی معلومات",
        "rm_label_deadline": "آخری تاریخ / فیس / کارروائی کا وقت",
        "rm_label_sources": "سرکاری حوالہ جات",
        "rm_no_official_url": "براہ راست لنک کے لیے کوئی تصدیق شدہ سرکاری پورٹل URL دستیاب نہیں۔ براہ کرم متعلقہ سرکاری محکمے سے تصدیق کریں۔",
        "rm_invalid_url_warning": "ایک درج لنک سرکاری ڈومین کی تصدیق پر پورا نہیں اترا اور آپ کی حفاظت کے لیے چھپا دیا گیا۔",
        "rm_docs_heading": "دستاویزات کی فہرست",
        "rm_docs_privacy_note": "رازداری کی یاد دہانی: نیچے صرف تیاری کی حیثیت نشان زد کریں۔ اصلی CNIC نمبر، بینک تفصیلات، پاس ورڈ یا دستاویزات کی تصاویر ہرگز اپ لوڈ یا درج نہ کریں۔",
        "rm_doc_cat_confirmed_required": "سرکاری طور پر تصدیق شدہ لازمی دستاویزات",
        "rm_doc_cat_may_be_requested": "ممکنہ طور پر مانگی جانے والی دستاویزات (سرکاری تصدیق سے مشروط)",
        "rm_doc_cat_needs_confirmation": "متعلقہ دفتر سے تصدیق طلب دستاویزات",
        "rm_doc_status_label": "تیاری کی حیثیت",
        "rm_doc_status_not_started": "شروع نہیں کیا",
        "rm_doc_status_ready": "تیار ہے",
        "rm_doc_status_needs_confirmation": "تصدیق درکار ہے",
        "rm_doc_summary": "{total} میں سے {ready} دستاویزات تیار نشان زد ہیں",
        "rm_docs_empty": "اس اسکیم کے لیے ابھی کوئی تصدیق شدہ دستاویز درج نہیں۔ براہ کرم متعلقہ سرکاری محکمے سے تصدیق کریں۔",
        "rm_steps_heading": "مرحلہ وار درخواست کی رہنمائی",
        "rm_step_badge_verified": "سرکاری ماخذ",
        "rm_step_badge_general": "عمومی تیاری",
        "rm_warnings_heading": "اہم انتباہات",
        "rm_tracker_heading": "درخواست کی پیش رفت ٹریکر",
        "rm_tracker_disclaimer": "حق دوست سرکاری محکموں کو درخواست جمع نہیں کرواتا اور نہ ہی اصل سرکاری حیثیت کی تصدیق کر سکتا ہے۔ نیچے پیش رفت صرف آپ کے موجودہ سیشن میں دستی طور پر رکھی جاتی ہے۔",
        "rm_tracker_select_label": "اپنا موجودہ تیاری کا مرحلہ منتخب کریں",
        "rm_stage_reviewing": "1. اسکیم کی معلومات کا جائزہ",
        "rm_stage_preparing_documents": "2. دستاویزات کی تیاری",
        "rm_stage_confirming_requirements": "3. شرائط کی تصدیق",
        "rm_stage_ready_to_apply": "4. درخواست کے لیے تیار",
        "rm_stage_application_submitted": "5. درخواست جمع کروا دی گئی",
        "rm_stage_awaiting_response": "6. سرکاری جواب کا انتظار",
        "rm_tracker_progress_fmt": "مرحلہ {num} از 6 — {label}",
        "rm_no_dept_listed": "براہ کرم سرکاری ذرائع سے متعلقہ محکمے کی تصدیق کریں۔",
        "rm_method_online_portal": "سرکاری آن لائن پورٹل — درخواست جمع کروانے کے موجودہ مراحل براہ راست پورٹل پر تصدیق کریں۔",
        "rm_method_office_confirm": "براہ کرم متعلقہ سرکاری محکمے سے تصدیق کریں کہ درخواست آن لائن ہے یا دفتر میں جمع ہو گی۔",
        "rm_warning_no_cnic": "غیر سرکاری ویب سائٹس یا پیغامات پر CNIC نمبر، بینک تفصیلات یا پاس ورڈ ہرگز درج نہ کریں۔",
        "rm_warning_no_fees": "غیر سرکاری ایجنٹوں یا غیر مصدقہ فیسوں کی ادائیگی ہرگز نہ کریں۔ کسی بھی سرکاری طریقے کی براہ راست محکمے سے تصدیق کریں۔",
        "rm_warning_no_guarantee": "دستاویزات کی تیاری اہلیت یا منظوری کی ضمانت نہیں ہے۔ حق دوست درخواستیں جمع نہیں کرواتا۔",
        "rm_warning_guidance_only": "یہ روڈ میپ صرف تیاری کی رہنمائی ہے، اہلیت کا فیصلہ نہیں۔ عارضی دستاویزات کی تجاویز تصدیق شدہ لازمی شرائط نہیں ہیں۔",
        "rm_warning_reqs_may_change": "سرکاری محکمے کسی بھی وقت اپنی اہلیت کی شرائط، آخری تاریخ، فیس یا مطلوبہ دستاویزات تبدیل کر سکتے ہیں۔",
        "rm_url_cls_official_government_portal": "سرکاری ویب پورٹل",
        "rm_url_cls_official_programme_site": "تسلیم شدہ سرکاری پروگرام ویب سائٹ",
        "rm_url_cls_informational_source": "معلوماتی ذریعہ",
        "rm_url_cls_rejected": "غیر تصدیق شدہ یا غیر منظور شدہ لنک",
    },
}


def normalize_language(language: str | None) -> str:
    """Return a supported language code ('en' or 'ur'), defaulting to 'en'."""
    if language in SUPPORTED_LANGUAGES:
        return str(language)
    return "en"


def t(key: str, language: str = "en", fallback: str = "") -> str:
    """Return localized UI text without ever exposing raw translation keys.

    Lookup order:
    1. Requested language (`en` or `ur`).
    2. English fallback if missing from requested language.
    3. Provided `fallback` string (defaults to empty string `""`).
    """
    lang = normalize_language(language)
    value = TEXTS[lang].get(key)
    if value is not None:
        return value
    english_value = TEXTS["en"].get(key)
    if english_value is not None:
        return english_value
    return fallback


def get_text(key: str, language: str = "en") -> str:
    """Backward-compatible alias for `t(key, language)`."""
    return t(key, language)


def get_direction(language: str = "en") -> str:
    """Return CSS text direction ('rtl' for Urdu, 'ltr' for English)."""
    return "rtl" if normalize_language(language) == "ur" else "ltr"


def get_text_align(language: str = "en") -> str:
    """Return CSS horizontal text alignment ('right' for Urdu, 'left' for English)."""
    return "right" if normalize_language(language) == "ur" else "left"


def get_missing_keys() -> Dict[str, List[str]]:
    """Return keys present in one language dictionary but missing in the other."""
    en_keys = set(TEXTS["en"].keys())
    ur_keys = set(TEXTS["ur"].keys())
    return {
        "missing_in_ur": sorted(en_keys - ur_keys),
        "missing_in_en": sorted(ur_keys - en_keys),
    }
