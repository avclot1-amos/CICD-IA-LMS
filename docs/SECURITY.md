# Security implementation and limitations

See OWASP_TOP10_2025.csv for all ten categories, evidence and outstanding responsibilities. The 2025 list is used because it is the current published OWASP awareness list; a 2021 relationship column helps compare earlier dissertation work. This is not a complete ASVS assessment.

| Concern | Included protection | Important boundary |
|---|---|---|
| CSRF | Server token, constant-time comparison, same-site cookie, Origin checking | Every future mutation endpoint must use bootstrap and POST |
| XSS | HTML escaping, DOM textContent, CSP | JSON is still untrusted when displayed by another system |
| SQL injection | Native PDO prepared statements | Future dynamic identifiers require explicit allowlists |
| Hotlinking | Apache Referer deterrent and same-origin policy | Referer is forgeable; confidential files require authentication, not hotlink rules |
| Brute force | Atomic account and IP counters, CAPTCHA | No durable multi-region/edge defence; legitimate lockout risk needs review |
| MFA/FIDO2 | Password then signature-verified passkey with UV | One key/user; recovery and multi-device governance remain tasks |
| CAPTCHA | Lab arithmetic; production Turnstile server verification | Arithmetic is not bot protection; provider outages fail closed |
| Sessions | ID rotation, HttpOnly, strict SameSite, production Secure, timeouts | Reverse proxy and session storage need hosting design |
| Files | Only public/ exposed; no upload feature; restrictive app ownership | Validate actual shared-hosting paths and backup locations |
| Secrets | Environment/private configuration; generated passwords | No automated enterprise vault or rotation service supplied |
| Audit | HMAC event content, runtime no-delete privileges | External archive needed for deletion/reordering detection |
| Exceptional conditions | Fail-closed authentication, bounded requests and generic errors | Resource exhaustion and dependency-outage exercises remain |

Do not add remote fetch/download endpoints without an SSRF design: fixed allowlisted destinations, private/link-local network rejection, redirect controls and egress restrictions. The only outbound application call here is a fixed Turnstile endpoint with timeout and certificate verification.

Semgrep rules supplied are deliberately local and reviewable, but cover only selected dangerous patterns. SonarQube and a maintained reviewed community/enterprise PHP rule set broaden coverage. None replaces manual access-control and business-logic review. Record false positives, evidence and time-limited exceptions through change control; the supplied release pipeline has no automatic scanner-waiver switch.

No learner medical records, NRICs, payment card data or real assessment certificates are supplied. This is an administrative demonstration; review actual clinical curriculum and accreditation separately with the appropriate training authority.
