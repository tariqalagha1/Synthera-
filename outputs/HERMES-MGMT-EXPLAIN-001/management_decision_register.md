# Management Decision Register

**Mission:** HERMES-MGMT-EXPLAIN-001 — haraj.com.sa Security Assessment  
**Generated:** 26 July 2026  

---

| Decision ID | Title | Recommendation | Owner | Status | Deadline |
|---|---|---|---|---|---|
| DEC-001 | Authorize Confidential Disclosure | APPROVE | Mission Director | APPROVED | 28 Jul 2026 |
| DEC-002 | Offer Remediation Support | APPROVE | Mission Director | APPROVED | With disclosure |
| DEC-003 | Public Disclosure Timeline | DEFER — 90 days | Owner + Director | DEFERRED | 24 Oct 2026 |

---

## Decision: DEC-001 — Authorize Confidential Disclosure

**Status:** ✅ APPROVED

**What was decided:** Proceed with immediate confidential disclosure of all findings to the haraj.com.sa platform owner. The disclosure package includes a plain-language summary, technical details, prioritised remediation steps, and a contact offer.

**Rationale:** The server key is visible in public code delivered to every browser. Every hour of delay is an hour an independent actor could discover and exploit the same weakness.

**Executed by:** Security Assessment Team  
**Artifact:** `/outputs/HERMES-MGMT-EXPLAIN-001/disclosure_report_haraj.md`

---

## Decision: DEC-002 — Offer Remediation Support

**Status:** ✅ APPROVED

**What was decided:** Offer technical guidance to the platform owner on the architectural root cause — the misplaced trust boundary between the CDN and the backend. This is offered pro bono as part of responsible disclosure.

**Rationale:** The fix requires understanding that the CDN is the trust boundary, not an internal network. Guidance on this architectural concept can prevent incomplete remediation.

**Executed by:** Included in disclosure package

---

## Decision: DEC-003 — Public Disclosure Timeline

**Status:** ⏸️ DEFERRED

**What was decided:** Default to a 90-day responsible disclosure window, but defer final timeline to coordinate with the platform owner after initial contact.

**Rationale:** Industry-standard practice. Platform owner receives time to remediate before findings become public knowledge.

**Next check:** Coordinate after platform owner responds to initial disclosure.
