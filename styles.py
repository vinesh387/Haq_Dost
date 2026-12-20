"""Design system CSS and theme tokens for Haq Dost.

Visual identity:
- Primary   : Deep emerald green (#087F5B)
- Secondary : Dark green (#064E3B)
- Accent    : Warm gold (#E5B94B)
- Background: Soft off-white (#F8FAF9)
- Cards     : White (#FFFFFF)
- Text      : Dark charcoal (#202B27)
"""

from __future__ import annotations

import streamlit as st

from texts import get_direction, get_text_align, normalize_language

COLORS = {
    "primary": "#087F5B",
    "secondary": "#064E3B",
    "accent": "#E5B94B",
    "bg": "#F8FAF9",
    "card": "#FFFFFF",
    "text": "#202B27",
    "muted": "#52635D",
    "border": "#E1E8E4",
}


def inject_theme(language: str = "en", active_page: str = "home") -> None:
    """Inject modern responsive CSS with proper Urdu RTL typography support."""
    lang = normalize_language(language)
    is_ur = lang == "ur"
    direction = get_direction(lang)
    text_align = get_text_align(lang)
    font_family = (
        "'Noto Nastaliq Urdu', 'Noto Naskh Arabic', 'Segoe UI', Tahoma, sans-serif"
        if is_ur
        else "'Plus Jakarta Sans', 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif"
    )
    heading_line_height = "1.7" if is_ur else "1.18"
    body_line_height = "1.95" if is_ur else "1.62"
    border_accent_side = "border-right" if is_ur else "border-left"

    css = f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Naskh+Arabic:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');

    :root {{
        --hd-primary: #087F5B;
        --hd-secondary: #064E3B;
        --hd-accent: #E5B94B;
        --hd-bg: #F8FAF9;
        --hd-card: #FFFFFF;
        --hd-text: #202B27;
        --hd-muted: #52635D;
        --hd-border: #E1E8E4;
        --hd-radius: 14px;
        --hd-shadow: 0 2px 12px rgba(6, 78, 59, 0.06);
        --hd-shadow-hover: 0 8px 24px rgba(6, 78, 59, 0.10);
    }}

    /* Hide default Streamlit chrome for a polished web-app feel */
    #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
    [data-testid="stHeaderActionElements"] {{
        display: none !important;
        visibility: hidden !important;
        height: 0 !important;
    }}
    header[data-testid="stHeader"] {{
        display: none !important;
        height: 0 !important;
    }}
    [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {{
        display: none !important;
    }}

    html, body, [data-testid="stAppViewContainer"], .stApp {{
        background-color: var(--hd-bg) !important;
        color: var(--hd-text) !important;
        font-family: {font_family} !important;
        direction: {direction};
        text-align: {text_align};
        accent-color: var(--hd-primary);
    }}

    .main .block-container, [data-testid="stMainBlockContainer"] {{
        max-width: 1180px;
        padding-top: 0.85rem !important;
        padding-bottom: 2.2rem !important;
        padding-left: 1.5rem !important;
        padding-right: 1.5rem !important;
    }}

    /* Emerald brand checkbox styling */
    [data-testid="stCheckbox"] input:checked + div,
    [data-testid="stCheckbox"] div[aria-checked="true"],
    [data-baseweb="checkbox"] input:checked + div {{
        background-color: var(--hd-primary) !important;
        border-color: var(--hd-primary) !important;
    }}
    [data-testid="stCheckbox"] label p {{
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: unset !important;
    }}

    /* Keep numbers, dates, URLs, and mixed-direction text readable in RTL */
    .stTextArea textarea, .stTextInput input {{
        unicode-bidi: plaintext;
    }}
    .hd-ltr-token {{
        direction: ltr;
        unicode-bidi: isolate;
        display: inline-block;
    }}
    .stNumberInput input {{
        direction: ltr !important;
        text-align: {text_align} !important;
    }}
    div[data-baseweb="select"] > div {{
        line-height: {body_line_height};
    }}
    .hd-dash-banner p {{
        font-size: {"1.02rem" if is_ur else "0.97rem"} !important;
        line-height: {"1.9" if is_ur else "1.6"} !important;
    }}

    h1, h2, h3, h4, .hd-heading {{
        color: var(--hd-secondary) !important;
        font-family: {font_family} !important;
        line-height: {heading_line_height} !important;
        letter-spacing: {"0" if is_ur else "-0.02em"};
    }}

    p, li, span, label, div {{
        line-height: {body_line_height};
    }}

    /* Top Navigation Container */
    .hd-nav-brand {{
        display: flex;
        align-items: center;
        gap: 0.65rem;
        padding: 0.25rem 0;
    }}
    .hd-logo-mark {{
        width: 38px;
        height: 38px;
        border-radius: 10px;
        background-color: var(--hd-secondary);
        color: #FFFFFF;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-weight: 800;
        font-size: 0.95rem;
        letter-spacing: 0.03em;
        border: 2px solid var(--hd-accent);
        flex-shrink: 0;
    }}
    .hd-brand-text {{
        display: flex;
        flex-direction: column;
        line-height: 1.2 !important;
    }}
    .hd-brand-title {{
        font-weight: 800;
        font-size: 1.05rem;
        color: var(--hd-secondary);
        letter-spacing: {"0" if is_ur else "0.06em"};
    }}
    .hd-brand-sub {{
        font-size: 0.72rem;
        color: var(--hd-muted);
        font-weight: 500;
    }}
    .hd-nav-divider {{
        border: none;
        border-top: 1px solid var(--hd-border);
        margin: 0.55rem 0 1.4rem 0;
    }}

    /* Restyle Streamlit buttons globally */
    .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {{
        border-radius: 10px !important;
        font-family: {font_family} !important;
        font-weight: 600 !important;
        font-size: 0.92rem !important;
        padding: 0.5rem 1.05rem !important;
        transition: all 0.18s ease !important;
        border: 1px solid var(--hd-border) !important;
        background-color: #FFFFFF !important;
        color: var(--hd-secondary) !important;
        box-shadow: 0 1px 3px rgba(6, 78, 59, 0.05) !important;
        min-height: 2.55rem !important;
    }}
    .stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover {{
        border-color: var(--hd-primary) !important;
        color: var(--hd-primary) !important;
        box-shadow: 0 4px 12px rgba(8, 127, 91, 0.12) !important;
    }}
    .stButton > button[kind="primary"],
    .stFormSubmitButton > button[kind="primary"],
    .stDownloadButton > button[kind="primary"] {{
        background-color: var(--hd-primary) !important;
        color: #FFFFFF !important;
        border-color: var(--hd-primary) !important;
    }}
    .stButton > button[kind="primary"]:hover,
    .stFormSubmitButton > button[kind="primary"]:hover,
    .stDownloadButton > button[kind="primary"]:hover {{
        background-color: var(--hd-secondary) !important;
        border-color: var(--hd-secondary) !important;
        color: #FFFFFF !important;
    }}

    /* Clean secondary button appearance for text-like nav tabs */
    .stButton > button[kind="tertiary"] {{
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: var(--hd-text) !important;
        padding: 0.45rem 0.55rem !important;
        white-space: nowrap !important;
        font-size: 0.88rem !important;
    }}
    .stButton > button[kind="tertiary"]:hover {{
        color: var(--hd-primary) !important;
        background-color: #ECF5F1 !important;
        box-shadow: none !important;
    }}

    /* Exact active nav highlight using Streamlit's keyed button wrapper */
    .st-key-nav_{active_page} .stButton > button,
    .st-key-nav_{active_page} .stButton > button[kind="tertiary"],
    div[class*="st-key-nav_{active_page}"] button {{
        color: var(--hd-primary) !important;
        background-color: #E6F4EE !important;
        font-weight: 700 !important;
        border-radius: 10px !important;
    }}

    /* Hero section */
    .hd-eyebrow {{
        display: inline-block;
        background-color: #E6F4EE;
        color: var(--hd-secondary);
        border: 1px solid #C6E3D7;
        border-radius: 999px;
        padding: 0.25rem 0.85rem;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: {"0" if is_ur else "0.04em"};
        text-transform: {"none" if is_ur else "uppercase"};
        margin-bottom: 1rem;
    }}
    .hd-hero-title {{
        font-size: {"2.45rem" if is_ur else "2.75rem"} !important;
        font-weight: 800 !important;
        color: var(--hd-secondary) !important;
        margin: 0 0 1rem 0 !important;
        line-height: {heading_line_height} !important;
    }}
    .hd-hero-subtitle {{
        font-size: 1.08rem;
        color: var(--hd-muted);
        margin: 0 0 1.35rem 0;
        max-width: 560px;
    }}
    .hd-trust-strip {{
        margin-top: 1.15rem;
        font-size: 0.83rem;
        font-weight: 600;
        color: var(--hd-muted);
        padding-top: 0.85rem;
        border-top: 1px solid var(--hd-border);
    }}
    .hd-hero-frame {{
        background: #FFFFFF;
        border: 1px solid var(--hd-border);
        border-radius: 18px;
        padding: 0.7rem;
        box-shadow: var(--hd-shadow);
    }}
    .hd-hero-frame img {{
        border-radius: 12px !important;
        width: 100%;
    }}

    /* Section Header */
    .hd-section-head {{
        margin-top: 2.4rem;
        margin-bottom: 1.25rem;
        text-align: center;
    }}
    .hd-section-head h2 {{
        font-size: 1.85rem !important;
        font-weight: 800 !important;
        margin: 0 0 0.4rem 0 !important;
        color: var(--hd-secondary) !important;
    }}
    .hd-section-head p {{
        font-size: 0.98rem;
        color: var(--hd-muted);
        margin: 0 auto;
        max-width: 660px;
    }}
    .hd-accent-bar {{
        width: 44px;
        height: 4px;
        border-radius: 99px;
        background-color: var(--hd-accent);
        margin: 0.65rem auto 0 auto;
    }}

    /* Cards */
    .hd-card {{
        background-color: var(--hd-card);
        border: 1px solid var(--hd-border);
        border-radius: var(--hd-radius);
        padding: 1.45rem 1.35rem;
        box-shadow: var(--hd-shadow);
        min-height: 205px;
        display: flex;
        flex-direction: column;
        justify-content: flex-start;
        text-align: {text_align};
    }}
    .hd-card-about {{
        min-height: 162px;
    }}
    .hd-card h3 {{
        font-size: 1.12rem !important;
        font-weight: 700 !important;
        color: var(--hd-secondary) !important;
        margin: 0.4rem 0 0.45rem 0 !important;
    }}
    .hd-card p {{
        font-size: 0.92rem;
        color: var(--hd-muted);
        margin: 0;
    }}
    .hd-icon-badge {{
        width: 40px;
        height: 40px;
        border-radius: 10px;
        background-color: #E6F4EE;
        color: var(--hd-primary);
        border: 1px solid #CBE5D9;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-weight: 800;
        font-size: 0.95rem;
        margin-bottom: 0.55rem;
    }}
    .hd-step-num {{
        display: inline-block;
        font-size: 0.78rem;
        font-weight: 800;
        color: var(--hd-secondary);
        background-color: #FBF3DC;
        border: 1px solid #EBD494;
        border-radius: 999px;
        padding: 0.16rem 0.65rem;
        margin-bottom: 0.6rem;
    }}

    /* Callout / Info / Warning bars */
    .hd-callout {{
        background-color: #FFFFFF;
        border: 1px solid var(--hd-border);
        {border_accent_side}: 4px solid var(--hd-primary);
        border-radius: 12px;
        padding: 1rem 1.2rem;
        margin: 1rem 0;
        box-shadow: var(--hd-shadow);
        text-align: {text_align};
    }}
    .hd-callout-gold {{
        background-color: #FFFBF0;
        border: 1px solid #F0DFAD;
        {border_accent_side}: 4px solid var(--hd-accent);
    }}
    .hd-callout strong {{
        color: var(--hd-secondary);
        font-size: 0.94rem;
    }}
    .hd-callout p {{
        color: var(--hd-muted);
        font-size: 0.9rem;
        margin: 0.25rem 0 0 0;
    }}

    /* Dashboard Panel */
    .hd-dash-banner {{
        background-color: var(--hd-secondary);
        color: #FFFFFF;
        border-radius: 16px;
        padding: 1.6rem 1.75rem;
        margin-bottom: 1.25rem;
        border-bottom: 4px solid var(--hd-accent);
        text-align: {text_align};
    }}
    .hd-dash-banner h1 {{
        color: #FFFFFF !important;
        font-size: 1.9rem !important;
        font-weight: 800 !important;
        margin: 0 0 0.45rem 0 !important;
    }}
    .hd-dash-banner p {{
        color: #DCEAE4 !important;
        font-size: 0.97rem;
        margin: 0;
        max-width: 720px;
    }}

    /* Scheme Cards */
    .hd-scheme-card {{
        background-color: #FFFFFF;
        border: 1px solid var(--hd-border);
        border-radius: 14px;
        padding: 1.25rem 1.35rem;
        margin-top: 0.75rem;
        margin-bottom: 0.4rem;
        box-shadow: var(--hd-shadow);
        text-align: {text_align};
    }}
    .hd-scheme-header {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: flex-start;
        gap: 0.65rem;
        margin-bottom: 0.6rem;
    }}
    .hd-scheme-title {{
        font-size: 1.08rem;
        font-weight: 700;
        color: var(--hd-secondary);
        margin: 0;
    }}
    .hd-scheme-meta {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        margin-bottom: 0.65rem;
    }}
    .hd-chip {{
        display: inline-block;
        font-size: 0.75rem;
        font-weight: 600;
        padding: 0.16rem 0.62rem;
        border-radius: 999px;
        background-color: #F0F5F2;
        color: var(--hd-muted);
        border: 1px solid var(--hd-border);
    }}
    .hd-status-badge {{
        display: inline-block;
        font-size: 0.78rem;
        font-weight: 700;
        padding: 0.24rem 0.75rem;
        border-radius: 999px;
        white-space: nowrap;
    }}
    /* 5 Distinct Status Styles */
    .hd-status-green {{
        background-color: #E6F4EE;
        color: #065F46;
        border: 1px solid #A7D7C5;
    }}
    .hd-status-yellow {{
        background-color: #FEF7E0;
        color: #8A5A00;
        border: 1px solid #F0D27A;
    }}
    .hd-status-blue {{
        background-color: #E8F2FC;
        color: #164E8A;
        border: 1px solid #B6D4F4;
    }}
    .hd-status-gray {{
        background-color: #F1F3F2;
        color: #4A5550;
        border: 1px solid #D5DDD9;
    }}
    .hd-status-red {{
        background-color: #FDECEC;
        color: #8C1D18;
        border: 1px solid #F3B8B5;
    }}
    .hd-border-green {{ {border_accent_side}: 4px solid #087F5B; }}
    .hd-border-yellow {{ {border_accent_side}: 4px solid #E5B94B; }}
    .hd-border-blue {{ {border_accent_side}: 4px solid #2563EB; }}
    .hd-border-gray {{ {border_accent_side}: 4px solid #6B7280; }}
    .hd-border-red {{ {border_accent_side}: 4px solid #C53030; }}

    .hd-scheme-desc {{
        font-size: 0.92rem;
        color: var(--hd-text);
        margin: 0 0 0.65rem 0;
    }}
    .hd-scheme-sub {{
        font-size: 0.83rem;
        color: var(--hd-muted);
        margin: 0.25rem 0;
    }}
    .hd-source-link {{
        display: inline-block;
        font-size: 0.82rem;
        font-weight: 600;
        color: var(--hd-primary);
        text-decoration: none;
        border-bottom: 1px solid #A7D7C5;
        margin-top: 0.35rem;
    }}
    .hd-source-link:hover {{
        color: var(--hd-secondary);
        border-bottom-color: var(--hd-secondary);
    }}

    /* Form card styling */
    div[data-testid="stForm"], div[data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: #FFFFFF;
        border: 1px solid var(--hd-border) !important;
        border-radius: var(--hd-radius) !important;
        padding: 1.35rem 1.45rem 1.2rem 1.45rem !important;
        box-shadow: var(--hd-shadow);
    }}
    div[data-testid="stExpander"] {{
        background-color: #FFFFFF;
        border: 1px solid var(--hd-border);
        border-radius: 10px;
        margin-bottom: 0.85rem;
        box-shadow: none;
    }}

    /* Inputs */
    .stTextInput input, .stTextArea textarea, .stNumberInput input, div[data-baseweb="select"] > div {{
        border-radius: 10px !important;
        border-color: #D2DDD7 !important;
        background-color: #FCFDFC !important;
        font-family: {font_family} !important;
        color: var(--hd-text) !important;
        text-align: {text_align};
    }}
    .stTextInput input:focus, .stTextArea textarea:focus {{
        border-color: var(--hd-primary) !important;
        box-shadow: 0 0 0 2px rgba(8, 127, 91, 0.14) !important;
    }}

    /* Status Legend Row */
    .hd-legend {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        margin: 0.75rem 0 1rem 0;
        align-items: center;
    }}

    /* 4-Stage Assessment Progress Indicator */
    .hd-stepper {{
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 0.65rem;
        margin: 0.85rem 0 1.4rem 0;
    }}
    .hd-step-pill {{
        background-color: #FFFFFF;
        border: 1px solid var(--hd-border);
        border-radius: 12px;
        padding: 0.65rem 0.75rem;
        display: flex;
        align-items: center;
        gap: 0.55rem;
        box-shadow: 0 1px 4px rgba(6, 78, 59, 0.04);
    }}
    .hd-step-pill-active {{
        background-color: #E6F4EE;
        border: 2px solid var(--hd-primary);
    }}
    .hd-step-pill-done {{
        background-color: var(--hd-secondary);
        border: 1px solid var(--hd-secondary);
        color: #FFFFFF;
    }}
    .hd-step-circle {{
        width: 26px;
        height: 26px;
        border-radius: 999px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 0.78rem;
        font-weight: 800;
        flex-shrink: 0;
        background-color: #EDF3F0;
        color: var(--hd-muted);
    }}
    .hd-step-pill-active .hd-step-circle {{
        background-color: var(--hd-primary);
        color: #FFFFFF;
    }}
    .hd-step-pill-done .hd-step-circle {{
        background-color: var(--hd-accent);
        color: var(--hd-secondary);
    }}
    .hd-step-text {{
        font-size: 0.84rem;
        font-weight: 700;
        color: var(--hd-muted);
    }}
    .hd-step-pill-active .hd-step-text {{
        color: var(--hd-secondary);
    }}
    .hd-step-pill-done .hd-step-text {{
        color: #FFFFFF;
    }}

    /* Form Section Headers */
    .hd-form-sec-head {{
        margin: 0 0 0.75rem 0;
        padding-bottom: 0.5rem;
        border-bottom: 1px solid var(--hd-border);
        text-align: {text_align};
    }}
    .hd-form-sec-head h3 {{
        font-size: 1.08rem !important;
        font-weight: 700 !important;
        color: var(--hd-secondary) !important;
        margin: 0 0 0.15rem 0 !important;
    }}
    .hd-form-sec-head p {{
        font-size: 0.85rem;
        color: var(--hd-muted);
        margin: 0;
    }}

    /* Review Details Summary Cards */
    .hd-review-card {{
        background-color: #FFFFFF;
        border: 1px solid var(--hd-border);
        {border_accent_side}: 4px solid var(--hd-primary);
        border-radius: 14px;
        padding: 1.25rem 1.4rem;
        margin-bottom: 1rem;
        box-shadow: var(--hd-shadow);
        text-align: {text_align};
    }}
    .hd-review-card-title {{
        font-size: 0.8rem;
        font-weight: 800;
        letter-spacing: {"0" if is_ur else "0.07em"};
        color: var(--hd-primary);
        margin: 0 0 0.85rem 0;
        padding-bottom: 0.45rem;
        border-bottom: 1px solid var(--hd-border);
    }}
    .hd-review-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
        gap: 0.85rem 1.1rem;
    }}
    .hd-review-label {{
        font-size: 0.76rem;
        font-weight: 600;
        color: var(--hd-muted);
        margin-bottom: 0.1rem;
    }}
    .hd-review-value {{
        font-size: 0.94rem;
        font-weight: 700;
        color: var(--hd-text);
    }}
    .hd-member-review-row {{
        background-color: #F8FAF9;
        border: 1px solid var(--hd-border);
        border-radius: 10px;
        padding: 0.75rem 0.95rem;
        margin-bottom: 0.6rem;
    }}
    .hd-member-review-name {{
        font-size: 0.94rem;
        font-weight: 700;
        color: var(--hd-secondary);
        margin: 0 0 0.25rem 0;
    }}
    .hd-member-review-meta {{
        font-size: 0.84rem;
        color: var(--hd-muted);
        margin: 0;
    }}
    .hd-confirm-danger {{
        background-color: #FFF5F5;
        border: 1px solid #F3B8B5;
        {border_accent_side}: 4px solid #C53030;
        border-radius: 12px;
        padding: 0.95rem 1.15rem;
        margin: 0.75rem 0;
        text-align: {text_align};
    }}
    .hd-confirm-danger strong {{
        color: #8C1D18;
    }}
    .hd-confirm-danger p {{
        color: #5C2B29;
        margin: 0.2rem 0 0 0;
        font-size: 0.88rem;
    }}

    /* Results overview metric cards */
    .hd-stat-grid {{
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 0.75rem;
        margin: 0.9rem 0 1.25rem 0;
    }}
    .hd-stat-card {{
        background-color: #FFFFFF;
        border: 1px solid var(--hd-border);
        border-top: 3px solid var(--hd-primary);
        border-radius: 12px;
        padding: 0.95rem 1.05rem;
        box-shadow: var(--hd-shadow);
        text-align: {text_align};
    }}
    .hd-stat-card-gold {{ border-top-color: var(--hd-accent); }}
    .hd-stat-card-blue {{ border-top-color: #2563EB; }}
    .hd-stat-card-gray {{ border-top-color: #6B7280; }}
    .hd-stat-num {{
        font-size: 1.75rem;
        font-weight: 800;
        color: var(--hd-secondary);
        line-height: 1.15 !important;
        margin: 0 0 0.2rem 0;
    }}
    .hd-stat-label {{
        font-size: 0.8rem;
        font-weight: 600;
        color: var(--hd-muted);
        margin: 0;
    }}
    .hd-rule-row {{
        background-color: #F8FAF9;
        border: 1px solid var(--hd-border);
        border-radius: 9px;
        padding: 0.65rem 0.85rem;
        margin-bottom: 0.45rem;
        text-align: {text_align};
    }}
    .hd-rule-head {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.5rem;
        margin-bottom: 0.2rem;
    }}
    .hd-rule-title {{
        font-size: 0.88rem;
        font-weight: 700;
        color: var(--hd-secondary);
    }}
    .hd-rule-body {{
        font-size: 0.83rem;
        color: var(--hd-text);
        margin: 0;
    }}

    /* Application Roadmap (Prompt 11) */
    .hd-roadmap-panel {{
        background-color: #FFFFFF;
        border: 1px solid var(--hd-border);
        border-top: 4px solid var(--hd-primary);
        border-radius: 14px;
        padding: 1.35rem 1.45rem;
        margin: 1rem 0 1.4rem 0;
        box-shadow: var(--hd-shadow);
        text-align: {text_align};
    }}
    .hd-roadmap-panel-gold {{
        border-top-color: var(--hd-accent);
    }}
    .hd-roadmap-step {{
        background-color: #F8FAF9;
        border: 1px solid var(--hd-border);
        {border_accent_side}: 3px solid var(--hd-primary);
        border-radius: 10px;
        padding: 0.75rem 0.95rem;
        margin-bottom: 0.55rem;
        text-align: {text_align};
    }}
    .hd-roadmap-step-head {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.5rem;
        margin-bottom: 0.25rem;
    }}
    .hd-roadmap-progress-track {{
        width: 100%;
        height: 10px;
        background-color: #E6ECE9;
        border-radius: 999px;
        overflow: hidden;
        margin: 0.5rem 0 0.75rem 0;
    }}
    .hd-roadmap-progress-fill {{
        height: 100%;
        background-color: var(--hd-primary);
        border-radius: 999px;
        transition: width 0.25s ease;
    }}

    /* Footer */
    .hd-footer {{
        margin-top: 3.2rem;
        background-color: var(--hd-secondary);
        color: #E6F0EC;
        border-radius: 16px;
        padding: 2rem 1.75rem 1.5rem 1.75rem;
        border-top: 4px solid var(--hd-accent);
        text-align: {text_align};
    }}
    .hd-footer-brand {{
        font-size: 1.22rem;
        font-weight: 800;
        color: #FFFFFF;
        letter-spacing: {"0" if is_ur else "0.08em"};
        margin: 0 0 0.25rem 0;
    }}
    .hd-footer-tag {{
        font-size: 0.9rem;
        color: #CBE0D7;
        margin: 0 0 1rem 0;
    }}
    .hd-footer-links {{
        display: flex;
        flex-wrap: wrap;
        gap: 1.25rem;
        font-size: 0.86rem;
        font-weight: 600;
        color: var(--hd-accent);
        padding-bottom: 1rem;
        margin-bottom: 1rem;
        border-bottom: 1px solid rgba(255, 255, 255, 0.15);
    }}
    .hd-footer-disclaimer {{
        font-size: 0.8rem;
        color: #BFD4CC;
        margin: 0;
        line-height: 1.55;
    }}

    /* 6-Stage Roadmap Visual Stepper */
    .hd-rm-stages {{
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 0.5rem;
        margin: 0.65rem 0 0.75rem 0;
    }}
    .hd-rm-stage-pill {{
        border: 1px solid var(--hd-border);
        border-radius: 10px;
        padding: 0.5rem 0.65rem;
        font-size: 0.8rem;
        font-weight: 600;
        background-color: #FFFFFF;
        color: var(--hd-muted);
        display: flex;
        align-items: center;
        gap: 0.45rem;
        overflow-wrap: anywhere;
    }}
    .hd-rm-stage-done {{
        background-color: var(--hd-secondary);
        border-color: var(--hd-secondary);
        color: #FFFFFF;
    }}
    .hd-rm-stage-active {{
        background-color: #E6F4EE;
        border: 2px solid var(--hd-primary);
        color: var(--hd-secondary);
        font-weight: 700;
    }}
    button:focus-visible, a:focus-visible {{
        outline: 2px solid var(--hd-primary) !important;
        outline-offset: 2px !important;
    }}

    /* Responsive adjustments for mobile / narrow screens */
    @media (max-width: 768px) {{
        .main .block-container {{
            padding-left: 0.9rem;
            padding-right: 0.9rem;
        }}
        .hd-stepper, .hd-rm-stages {{
            grid-template-columns: repeat(2, 1fr);
        }}
        .hd-stat-grid {{
            grid-template-columns: repeat(2, 1fr);
        }}
        .hd-hero-title {{
            font-size: 1.85rem !important;
        }}
        .hd-dash-banner {{
            padding: 1.25rem 1.15rem;
        }}
        .hd-scheme-header {{
            flex-direction: column;
        }}
        .hd-footer {{
            padding: 1.4rem 1.15rem;
        }}
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)
