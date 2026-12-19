# Architecture and trust boundaries

```mermaid
flowchart TD
  A[Feature branch] --> B[GitLab peer approval]
  A --> C[Isolated Jenkins tests]
  B --> D[Protected main]
  C --> D
  D --> E[Trusted release tests and Sonar gate]
  E --> F[Two release reviewers]
  F --> G[Local simulated promotion]
  G --> H[Read-only monitoring]
  H --> I[Finding and independent CAPA retest]
```

```mermaid
flowchart TD
  A[Browser] --> B[PHP public endpoints]
  B --> C[Password and passkey verification]
  B --> D[Role and business rule checks]
  D --> E[MySQL application account]
  E --> F[Audit event register]
  F --> G[Protected external evidence archive]
```

The external archive is an operational requirement; the starter does not provision an immutable storage service. Event HMACs detect altered content when the key is safe, but a privileged DB administrator can remove entire rows. Export event sequences to an independently managed append-only/WORM destination with access logs and retention controls. Protect and back up the HMAC key separately.

The browser is untrusted. Scores are computed on the server, roles are re-read from the database, and approval updates lock rows inside transactions. Display uses textContent or HTML escaping. Request methods and CSRF tokens are enforced; Origin is checked when present. Prepared statements bind all request-supplied SQL values. Session IDs rotate at authentication. Idle timeout is 15 minutes and absolute lifetime eight hours.

A correct password creates a pending session only. The server verifies the credential signature, challenge, expected type, RP ID, exact origin, user presence and required user verification through the WebAuthn library. Challenges expire after 90 seconds and are consumed before verification. Enrolment requires a privately issued expiring token. No secret recovery bypass is provided.

Runtime DB privileges deliberately omit audit modification/deletion and schema changes. An operations account must perform reviewed maintenance, rate-limit row pruning and retention. Rate limiting uses atomic counters by account and source IP in 15-minute buckets; distributed edge-level controls and trusted-proxy handling are additional hosting responsibilities. The app uses REMOTE_ADDR and does not trust arbitrary X-Forwarded-For headers.

Lab HTTP does not encrypt DB traffic. Production must use a private network plus verified database TLS where offered; add PDO CA verification options specific to your provider. Full at-rest DB encryption, endpoint security, network segmentation, IAM lifecycle and SIEM are external controls. This project does not imply every Annex A control is implemented by PHP.
