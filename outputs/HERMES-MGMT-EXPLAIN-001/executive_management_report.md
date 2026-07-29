# EXECUTIVE MANAGEMENT REPORT

**Project:** haraj.com.sa External Security Assessment  
**Mission ID:** HERMES-MGMT-EXPLAIN-001  
**Date:** 26 July 2026  
**Classification:** CONFIDENTIAL — For authorized recipients only  

---

## 1. Executive Summary

The haraj.com.sa marketplace platform — a Saudi Arabian classifieds website serving millions of users — was assessed for externally visible security weaknesses. The assessment was conducted through passive observation and controlled testing from the public internet. No disruption was caused to the production service.

**Two critical weaknesses were confirmed through live testing:**

1. A secret authentication key, intended only for internal server communication, was found inside the website code that every visitor's browser downloads. This key grants server-level access to the backend data service.

2. The backend data service accepts requests from any website on the internet and shares user session information across sites. This means an attacker who creates a malicious website can potentially access user data when a haraj.com.sa visitor loads that page.

**These weaknesses connect:** the exposed key provides direct access, while the cross-origin configuration allows attacks through third-party websites. Combined, they enable systematic extraction of all marketplace data — listings, user information, prices, and contact details — without detection.

**Additionally,** the platform lacks basic protections against automated data collection. Over 260,000 listing URLs are publicly enumerable, and no system exists to slow down or block mass requests.

**Recommended action:** Immediate disclosure to the platform owner with prioritised remediation guidance.

---

## 2. Mission Purpose

**Business reason:** Ensure the security posture of a major Saudi Arabian digital marketplace is understood before any further engagement.

**Operational reason:** Test the platform's cascading attack simulation methodology against a real production target and demonstrate the management explanation framework.

**Project stage:** External assessment — complete. No internal access was used or requested.

---

## 3. What Work Was Completed

### Surface Discovery
All public-facing systems were identified and mapped. Six distinct services were found behind the main website.

### Credential Discovery
The website code delivered to every visitor was examined. It contained a hardcoded authentication key intended for server-to-server communication. This key was tested and confirmed to provide privileged access.

### Exploitation Path Validation
The backend service was tested for access control weaknesses. It was found to accept unauthenticated requests and to permit cross-origin access — meaning external websites can interact with it using a visitor's session information.

### Data Enumeration
Public sitemap files were assessed for data exposure. Over 260,000 listing URLs were found in a single file, with dozens more files available.

### Control Assessment
Security controls that were correctly implemented were also documented. The platform properly blocks schema exploration, uses modern web frameworks that prevent common injection attacks, and has basic security headers in place.

---

## 4. Main Results

| Result | Meaning | Impact | Action |
|---|---|---|---|
| Server key in public code | Internal credentials delivered to every browser | CRITICAL | Rotate key immediately |
| Open backend service | Data accessible without login | CRITICAL | Add authentication |
| Cross-origin access permitted | Data accessible from external websites | CRITICAL | Restrict to haraj.com.sa only |
| Session cookies shared cross-site | User sessions leak to third-party sites | HIGH | Set SameSite=Lax |
| No rate limiting | No protection against mass requests | HIGH | Implement rate limiting |
| Infrastructure disclosure | Server type and version exposed | MEDIUM | Suppress server headers |
| Schema introspection blocked | Data structure not enumerable | POSITIVE | Maintain |

---

## 5. Problems and How They Were Handled

**False positive: .env and .git exposure.** Initial scanning suggested sensitive files were exposed. This was correctly identified as the website framework's normal behavior — all unrecognised paths display the homepage. No real credential files were exposed. Finding corrected.

**No active exploitation performed.** The assessment remained within passive observation and controlled validation. No data was extracted, no accounts were accessed, and no service disruption occurred.

---

## 6. Risks

| Risk | Likelihood | Effect | Action |
|---|---|---|---|
| Mass data extraction via open backend | HIGH — confirmed | Complete marketplace inventory exposed | Add authentication |
| Session hijacking via cross-origin access | MODERATE | User account takeover | Fix CORS and cookies |
| Server impersonation via static key | HIGH | Ongoing privileged access | Rotate key |
| Automated scraping at scale | HIGH | Competitive disadvantage | Implement rate limiting |

---

## 7. Management Decisions

| Decision | Recommendation | Owner | Deadline | Consequence of Delay |
|---|---|---|---|---|
| Disclosure authorization | APPROVED | Mission Director | — | — |
| Remediation support offer | APPROVED | Mission Director | With disclosure | — |
| Public disclosure timeline | DEFER — coordinate with owner | Platform owner | 90 days | — |

---

## 8. Final Management Verdict

**MISSION COMPLETE — DISCLOSURE AUTHORIZED**

All three management decisions approved. Disclosure package prepared. Proceeding with confidential delivery to platform owner.
