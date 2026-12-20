# Haq Dost (حق دوست)

**Haq Dost** is a bilingual (**English LTR & Urdu RTL**) AI-assisted web application that helps Pakistani families discover government welfare schemes and scholarships they **may qualify** for, review transparent eligibility checks, prepare document checklists, follow step-by-step application roadmaps, and download privacy-safe preparation PDFs.

> **Important Disclaimer:** Haq Dost is an **independent information platform** and is **NOT a government service**. It is not operated, endorsed, or approved by any government department. It never collects CNIC numbers, never guarantees eligibility or approval, and never submits applications.

## Main Features

- **Full Bilingual UI (English LTR & Urdu RTL):** Centralized `texts.py` dictionary with **601 English / 601 Urdu** matching keys (`0` missing, `0` duplicates) and session-persistent language switching.
- **4-Stage Family Assessment:** Structured manual form (**Tell Us → Check Details → Your Matches → Apply**) with dynamic family members, conditional questions, and strict Pydantic validation.
- **Optional Gemini AI Text & Voice Input:** Explicit user consent required before external requests; CNIC-like sequences redacted before leaving the app; deterministic extraction preview before populating the form.
- **Deterministic Eligibility Engine (`matcher.py`):** Pure Python rules only. AI never decides or overrides eligibility. Unknown values never pass mandatory rules.
- **Transparent Scheme Results (`results.py`):** Separates `MAY_QUALIFY`, `NEEDS_MORE_INFO`, `DOES_NOT_MATCH`, and informational-only `UNVERIFIED` / `PARTIALLY_VERIFIED` schemes with plain-language rule explanations.
- **Application Roadmap & Document Checklist (`roadmap.py`):** Strict dataset-backed HTTPS URL validation, 6-stage visual progress tracker, categorized document checklist (`confirmed_required` / `needs_confirmation` / `may_be_requested`), and zero fabricated deadlines or fees.
- **Bilingual PDF Generator (`documents.py`):** Per-scheme **English LTR** and **Urdu RTL** (with `arabic-reshaper`, `python-bidi`, and embedded Unicode TTF font) preparation PDFs with CNIC masking, XML escaping, privacy exclusions, and `DEMO DATA` banners when generated in Demo Mode.
- **Demo Mode & Offline Fallback:** 4 fictional `DEMO DATA` family profiles covering rural low-income, female-headed/widow, urban student, and urban disability households. Works completely without a `GEMINI_API_KEY` or internet connection.

## Technologies Used

- Python 3.14+ & Streamlit
- Pydantic v2
- Google Gemini API (`google-genai`, optional)
- ReportLab + `arabic-reshaper` + `python-bidi`
- JSON datasets (`data/schemes.json`, `data/demo_families.json`)
- Python `unittest` & Streamlit `AppTest`

## Project Structure

```text
Haq_Dost/
├── app.py                  # Streamlit entry point & navigation/stage recovery
├── assessment.py           # 4-stage assessment, validation UI, voice/AI text & Demo Mode
├── results.py              # Results page, visual 6-stage roadmap & PDF export UI
├── roadmap.py              # URL allowlist security, checklist & step-by-step generator
├── components.py           # Navbar, hero, feature cards, scheme cards & footer
├── styles.py               # Emerald/gold design tokens, RTL rules & responsive CSS
├── documents.py            # English LTR & Urdu RTL ReportLab PDF generators
├── matcher.py              # Deterministic Python eligibility engine & JSON loaders
├── validator.py            # Family profile completeness & consistency validator
├── agents.py               # Scoped Gemini orchestration & offline fallbacks
├── llm.py                  # Sole Gemini client wrapper with secret-safe errors
├── models.py               # Strict Pydantic v2 schemas & CNIC redaction
├── texts.py                # Centralized English/Urdu translations (601/601 keys)
├── data/
│   ├── schemes.json        # 10 researched Pakistani programmes (all partially_verified)
│   ├── scheme_sources.md   # Official source evidence register
│   └── demo_families.json  # 4 fictional DEMO DATA households
└── tests/                  # 16 unit & Streamlit AppTest suites (148 tests)
```

## Windows PowerShell Installation & Execution

```powershell
cd Haq_Dost
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Optional Gemini API Configuration

Haq Dost works fully **offline** in manual and Demo Mode without an API key. To enable optional AI text/voice extraction:

```powershell
Copy-Item .env.example .env
# Edit .env and set GEMINI_API_KEY=your_actual_key_here
```

Never commit `.env` or expose API keys.

### Run the Application

```powershell
python -m streamlit run app.py
```

### Run the Complete Test Suite

```powershell
python -m unittest discover -s tests -t . -v
```

## Recommended Hackathon Demo Sequence

1. Open the **Haq Dost** Home page and briefly explain its mission and independent-platform disclaimer.
2. Toggle **English (LTR) ↔ Urdu (RTL)** in the top bar to showcase full bilingual mirroring.
3. Click **Enter Demo Mode** directly from the Home hero (or inside Find Schemes).
4. Review the 4 clearly labeled fictional `DEMO DATA` family cards and load one.
5. Walk through **Tell Us → Check Details** showing validation and explicit user confirmation.
6. Confirm details to open **Your Matches** and explain why all 10 currently `partially_verified` schemes are shown honestly as informational-only.
7. Click **View Application Roadmap** to show the visual 6-stage tracker, categorized document checklist, and validated official portal badge.
8. Click **Generate PDF** → **Download Preparation PDF** (demonstrating both English and Urdu RTL PDF output stamped with `DEMO DATA`).
9. Point out the **Offline / AI-Unavailable Mode** banner confirming core functionality runs without Gemini or internet.
10. Click **Exit Demo Mode** to show complete session-state isolation and cleanup.

## Current Limitations

- All 10 schemes in `data/schemes.json` remain `partially_verified` / `verified: false`, so zero `MAY_QUALIFY` matches are emitted until official eligibility rules are independently verified.
- Assessment, roadmap progress, checklist statuses, and cached PDFs live in Streamlit session state only (not persisted across full browser reloads).
- Urdu PDF generation relies on system Unicode TTF fonts (`tahoma.ttf`, `arial.ttf`, `segoeui.ttf`, or Linux Noto/DejaVu) and gracefully falls back to English labels if no Urdu TTF font is installed.
