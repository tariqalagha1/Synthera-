# Security Assessment Disclosure — haraj.com.sa

**To:** haraj.com.sa Platform Owner / Security Team  
**From:** Security Assessment Team  
**Date:** 26 July 2026  
**Classification:** CONFIDENTIAL — Responsible Disclosure  

---

## What We Found

During a routine external security assessment of haraj.com.sa, we identified several security weaknesses that we believe you should address. This report explains what we found in plain language, why it matters, and how to fix it.

**We did not:** access any user accounts, extract any data, or cause any disruption to your service.

---

## Finding 1: Server Authentication Key Exposed in Public Code

### What it is
A secret key (`haraj_server_8472965246285103`) intended only for communication between your website server and your backend data service was included in the JavaScript code file `fetcher-BajzJEUD.js`. This file is downloaded by every visitor's browser.

### Why it matters
Anyone who views your website source code can extract this key. They can then impersonate your server and send commands to your backend data service as if they were your own infrastructure.

### How to fix it
- **Immediately:** Remove the key from the client-side code. Move it to a server-side environment variable.
- **Immediately:** Rotate the key — the current value is now known.
- **Long-term:** Ensure no secrets are included in any file served to browsers. Use a build process that strips server-only code from client bundles.

---

## Finding 2: Backend Data Service Accessible Without Authentication

### What it is
Your GraphQL backend service at `graphql.haraj.com.sa` accepts queries without requiring any login or authentication. We confirmed this by sending test queries that returned data without credentials.

### Why it matters
Anyone can directly query your backend for structured data about listings, users, and transactions. This bypasses all frontend controls and enables mass data extraction.

### How to fix it
- Add authentication to the GraphQL endpoint so that only authenticated requests are processed.
- Consider requiring the user's session token for all data queries.

---

## Finding 3: Cross-Origin Access Permitted

### What it is
Your backend service is configured to accept requests from any website (`Access-Control-Allow-Origin: *`) while also sharing session cookies (`Access-Control-Allow-Credentials: true`).

### Why it matters
A malicious website can make requests to your backend using a visitor's session. If a haraj.com.sa user visits a compromised site, that site could potentially access the user's data.

### How to fix it
- Change `Access-Control-Allow-Origin` from `*` to `https://haraj.com.sa` only.
- If `*` must remain for public data, disable `Access-Control-Allow-Credentials`.

---

## Finding 4: Session Cookies Shared Across Websites

### What it is
Your session cookies are configured with `SameSite=None`. This means the browser sends them even when the request comes from a different website.

### Why it matters
Combined with Finding 3, this enables cross-site attacks that can hijack user sessions.

### How to fix it
- Set cookies to `SameSite=Lax` (or `Strict`). This prevents browsers from sending cookies on cross-site requests while maintaining normal functionality.

---

## Finding 5: No Rate Limiting

### What it is
Your service does not limit how many requests can be made in a short period. We sent five rapid requests without any restriction.

### Why it matters
Automated tools can extract your entire marketplace database in hours. Competitors can harvest pricing data, and attackers can brute-force user IDs.

### How to fix it
- Implement rate limiting on search, listing, and GraphQL endpoints.
- Start with reasonable limits (e.g., 60 requests per minute per IP) and adjust based on legitimate usage patterns.

---

## Finding 6: Server Information Disclosure

### What it is
Your backend service reveals its software version in error messages: `Apache/2.4.68 (Debian)`.

### Why it matters
Attackers use version information to target known vulnerabilities. While this version is not currently known to have critical issues, revealing it helps attackers narrow their approach.

### How to fix it
- Configure Apache with `ServerTokens Prod` to suppress the version string.
- Apply the same to nginx with `server_tokens off;`.

---

## What Is Already Working Well

- Your website framework (React) correctly prevents common injection attacks.
- Your backend correctly blocks schema exploration, making it harder to discover all available data types.
- Basic security headers are present (X-Frame-Options, X-Content-Type-Options, X-XSS-Protection).

---

## Remediation Priority

| Priority | Finding | Effort |
|---|---|---|
| P0 — Today | Remove and rotate the exposed server key | 1 hour |
| P0 — Today | Fix CORS configuration | 30 minutes |
| P0 — Today | Add GraphQL authentication | 2-4 hours |
| P1 — This week | Fix cookie SameSite settings | 30 minutes |
| P1 — This week | Implement rate limiting | 1-2 days |
| P2 — This sprint | Suppress server version headers | 15 minutes |

---

## Contact

We are available to discuss these findings in detail and assist with remediation. Please respond to coordinate a call or provide a secure channel for follow-up.

**Disclosure timeline:** We follow a 90-day responsible disclosure policy. We will not share these findings publicly until remediation is confirmed or 90 days have passed, whichever comes first.
