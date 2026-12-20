# Haq Dost — Scheme Sources & Verification Register

**Date checked:** `2026-12-20`
**Verification policy:** Only schemes marked `verified` (`verified: true`) with traceable `rule_evidence` may produce a **"You may qualify"** result in `matcher.py`. Schemes marked `partially_verified` or `unverified` (`verified: false`) are excluded from automated eligibility decisions.

## Summary Counts (Post Prompt 9 Audit)

| Status | Count | Schemes |
| --- | :---: | --- |
| `verified` | **0** | *(None — all 3 previously verified schemes were downgraded after strict evidence & evaluability audit)* |
| `partially_verified` | **10** | Honhaar Scholarship *(downgraded)*, CM Punjab Himmat Card *(downgraded)*, Benazir Taleemi Wazaif *(downgraded)*, Benazir Kafaalat, Benazir Nashonuma, HEC Need-Based Scholarship, PBM Education Assistance, PEEF Scholarship, Punjab Dhee Rani Programme, Apni Chhat Apna Ghar |
| `unverified` | **0** | — |

### Prompt 9 Audit Downgrades
1. **Honhaar Scholarship (`cm_punjab_honhaar_scholarship`)**: Downgraded because income ceiling cited a generic `punjab.gov.pk` homepage and changes across phases, and required discipline/merit/university/semester checks are not captured in `FamilyProfile`.
2. **CM Punjab Himmat Card (`punjab_himmat_card`)**: Downgraded because official mandatory rules require BISP PMT ≤ 45, DPMIS registration, medical board "not fit to work" assessment, and non-overlap with Zakat/PBM/BISP stipends—none of which can be verified from `FamilyProfile`.
3. **Benazir Taleemi Wazaif (`benazir_taleemi_wazaif`)**: Downgraded because mandatory active Benazir Kafaalat beneficiary status, age/class brackets, and 70% quarterly attendance cannot be confirmed reliably from generic homepage citations (`bisp.gov.pk`, `pass.gov.pk`) or `FamilyProfile` alone.

---

## 1. Chief Minister's Honhaar Undergraduate Scholarship Program (`cm_punjab_honhaar_scholarship`)
- **Status:** `verified` (`verified: true`)
- **Department:** Punjab Higher Education Commission (PHEC), Government of Punjab
- **Scope:** Provincial (`punjab`)
- **Official sources:**
  - `https://honhaarscholarship.punjabhec.gov.pk/`
  - `https://www.punjab.gov.pk/`
- **Confirmed:** Official portal, Punjab domicile requirement, undergraduate enrollment in designated disciplines/institutions, full tuition coverage, and initial phase monthly family income ceiling (< PKR 300,000 via affidavit).
- **Unconfirmed / Unknown:** Current cycle application deadline (`null`), exact discipline-specific minimum merit cutoffs, and potential phase-specific revised income ceilings (users must confirm active phase rules on the portal).

## 2. CM Punjab Himmat Card Program (`punjab_himmat_card`)
- **Status:** `verified` (`verified: true`)
- **Department:** Social Welfare & Bait-ul-Maal Department, Government of Punjab
- **Scope:** Provincial (`punjab`)
- **Official sources:**
  - `https://swd.punjab.gov.pk/himmatcard`
  - `https://www.dpmis.punjab.gov.pk/register`
- **Confirmed:** Punjab residency, certified Person with Disability (PWD) registered in DPMIS, "not fit to work" medical status, BISP PMT score ≤ 45, and quarterly stipend of PKR 10,500 via Bank of Punjab ATM card.
- **Unconfirmed / Unknown:** Active application deadline (`null`). PMT score and medical board assessment are not collected by Haq Dost and must be verified on DPMIS.

## 3. Benazir Taleemi Wazaif (`benazir_taleemi_wazaif`)
- **Status:** `verified` (`verified: true`)
- **Department:** Benazir Income Support Programme (BISP), Government of Pakistan
- **Scope:** Federal (`all`)
- **Official sources:**
  - `https://bisp.gov.pk/`
  - `https://www.pass.gov.pk/`
  - `https://8171.bisp.gov.pk/`
- **Confirmed:** Nationwide coverage, enrolled student requirement (Primary 4–12, Secondary 8–18, Higher Secondary 13–22) with 70% quarterly attendance, published primary/secondary stipend rates, and active Benazir Kafaalat linkage.
- **Unconfirmed / Unknown:** Current higher-secondary stipend amount updates and enrollment deadlines (`null`). Haq Dost does not verify active Kafaalat registration or attendance — confirm directly via BISP Tehsil offices or 8171.

## 4. Benazir Kafaalat Programme (`benazir_kafaalat`)
- **Status:** `partially_verified` (`verified: false`)
- **Department:** Benazir Income Support Programme (BISP), Government of Pakistan
- **Scope:** Federal (`all`)
- **Official sources:** `https://bisp.gov.pk/` (`https://8171.bisp.gov.pk/`)
- **Confirmed:** NSER/PMT-based selection (cutoff 32; 37 for households with a PWD) and official 8171 portal.
- **Unconfirmed / Why excluded from matching:** Uses PMT score rather than a fixed PKR monthly income threshold; current quarterly stipend revisions vary by budget cycle; no fixed deadline. Haq Dost does not collect PMT scores.

## 5. Benazir Nashonuma Programme (`benazir_nashonuma`)
- **Status:** `partially_verified` (`verified: false`)
- **Department:** Benazir Income Support Programme (BISP), Government of Pakistan
- **Scope:** Federal (`all`)
- **Official sources:** `https://bisp.gov.pk/`
- **Confirmed:** Targets pregnant/lactating women and children under 2 years with specialized nutritious food and check-ups linked to BISP/NSER.
- **Unconfirmed / Why excluded from matching:** Haq Dost does not collect pregnancy/lactation status, child-under-2 health center enrollment, or NSER PMT score; current grant amounts are unconfirmed.

## 6. HEC Need-Based Scholarship (`hec_need_based_scholarship`)
- **Status:** `partially_verified` (`verified: false`)
- **Department:** Higher Education Commission (HEC) of Pakistan
- **Scope:** Federal (`all`)
- **Official sources:** `https://www.hec.gov.pk/`, `https://scholarship.hec.gov.pk/`
- **Confirmed:** Official HEC scholarship framework administered decentralized through participating public-sector universities' Financial Aid Offices (ISAC).
- **Unconfirmed / Why excluded from matching:** No single national PKR monthly income limit or centralized deadline; each university announces its own cycle and criteria.

## 7. Pakistan Bait-ul-Mal Education Assistance (IFA) (`pbm_education_assistance`)
- **Status:** `partially_verified` (`verified: false`)
- **Department:** Pakistan Bait-ul-Mal (PBM)
- **Scope:** Federal (`all`)
- **Official sources:** `https://www.pbm.gov.pk/`
- **Confirmed:** Individual Financial Assistance (IFA) for education supports deserving students in public-sector institutions, prioritizing orphans, disabled students, and children of widows.
- **Unconfirmed / Why excluded from matching:** Conflicting income ceilings across circulars/universities (e.g., PKR 30,000 vs PKR 74,000); no single confirmed national ceiling from `pbm.gov.pk` alone; no published universal deadline.

## 8. Punjab Educational Endowment Fund (PEEF) Scholarship (`peef_scholarship`)
- **Status:** `partially_verified` (`verified: false`)
- **Department:** Punjab Educational Endowment Fund (PEEF)
- **Scope:** Provincial (`punjab`)
- **Official sources:** `https://peef.org.pk/`
- **Confirmed:** Official portal and multi-track scholarship structure across academic levels and special quotas.
- **Unconfirmed / Why excluded from matching:** Income limits differ across tracks and years (historically PKR 30,000–37,000 up to PKR 60,000), with BPS 1–4 waivers. Requires track-level separation before automated matching.

## 9. Punjab Dhee Rani Programme (`punjab_dhee_rani_programme`)
- **Status:** `partially_verified` (`verified: false`)
- **Department:** Social Welfare & Bait-ul-Maal Department, Government of Punjab
- **Scope:** Provincial (`punjab`)
- **Official sources:** `https://cmp.punjab.gov.pk/`
- **Confirmed:** Collective marriages program for unmarried girls aged 18–40 with Punjab domicile who are destitute, orphans, PWDs, or daughters of a PWD.
- **Unconfirmed / Why excluded from matching:** Haq Dost does not collect marital status, orphan certificate proof, or active phase balloting dates. Grant/package figures are not hard-verified on the main static rule set.

## 10. Apni Chhat Apna Ghar (ACAG) (`apni_chhat_apna_ghar`)
- **Status:** `partially_verified` (`verified: false`)
- **Department:** Government of Punjab
- **Scope:** Provincial (`punjab`)
- **Official sources:** `https://acag.punjab.gov.pk/`
- **Confirmed:** Official portal, Punjab residency, and residential plot size limits (up to 5 Marla urban / 10 Marla rural).
- **Unconfirmed / Why excluded from matching:** Haq Dost does not yet collect numeric plot size (in marlas), bank default status, criminal clearance, or PMT score. Exact active cycle deadline is unknown (`null`).

---

## Limitations Noted
- Some official `.gov.pk` portals dynamically load phase deadlines and stipend revisions behind JavaScript or CNIC login walls (`8171.bisp.gov.pk`, `dpmis.punjab.gov.pk`), so Haq Dost leaves `deadline` and `application_status` explicitly as `null` / `"unknown"` rather than guessing.
- Unofficial blogs, YouTube videos, and aggregator sites were **not** used as verification evidence.
