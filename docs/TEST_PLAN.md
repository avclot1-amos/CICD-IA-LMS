# Test plan, baseline and acceptance criteria

The following are proposed organisation-specific gates, not numerical requirements imposed by ISO. Freeze and approve them before baseline collection. Missing results mean **not tested**, never pass.

| Test | Implementation / evidence | Proposed gate | Schedule and impact |
|---|---|---|---|
| PHP syntax | `ci.sh unit`, php-lint.txt | All files parse | Every commit; offline |
| Unit/business rules | PHPUnit, phpunit.xml, coverage.xml | All assertions pass; coverage scoped to measured source | Every commit; offline |
| Functional and regression | test_http.py; http.xml | 100% specified expected outcomes | Before release, isolated DB |
| Database/software integration | integration.php | Seed relationships, rollback, privilege denial and HMAC checks pass | Before release; isolated DB |
| Selenium desktop/mobile | test_ui.py; screenshots/ui.xml | Role view, no executable stored XSS, no page overflow at 390/1440 px | Before release; synthetic users |
| FIDO2 | test_passkey.py and test_webauthn_protocol.py | Password alone gives no dashboard; UV enrolment and subsequent assertion succeed | Before release; virtual authenticator |
| SAST | Semgrep local rules + SonarQube | No configured blocking rules; Sonar quality gate OK | Every commit / protected release |
| Dependencies | Composer audit; Trivy FS | No unreviewed advisories; no HIGH/CRITICAL finding | Every release and scheduled dependency review |
| Container | Trivy image report and image ID | No HIGH/CRITICAL vulnerabilities under the selected gate | Before release; no live target |
| DAST | ZAP full scan HTML/JSON | Zero untriaged WARN/FAIL; scanner error blocks | Isolated staging only |
| Performance/load | k6, load.json | p95 <1000 ms; errors <1%; checks >99% | Before release; 5 VUs |
| Stress | k6, stress.json | Same gate at peak 80 VUs in example | Isolated capacity exercise only |
| Baseline comparison | compare-baseline.py | <=20% p95 regression and absolute gate | Compare equivalent frozen runs |
| Filesystem | check-files.py and HTTP negative paths | No secret/private files exposed or world-writable public files | Every build; hosting permissions separately verified |
| Backup/restore | backup-restore.sh, restore.json, hashes | Encrypted integrity-verified backup; complete logical dump match; example restore <=300 s | Before release, weekly isolated exercise |
| Deployment simulation | release.sha256, approvals.json, deployment.json | Exact reviewed commit; two identities; known artifact | After all release gates |
| Live smoke | smoke.py | Three HTTP 200s, healthy DB probe, security header present | After authorised deployment, then every 30 min |
| Retention/disposal | disposal.py; custody record | Holds checked and dual approval before actual deletion | Monthly inventory; no automatic destruction |

## Before, during live operation and after
**Before:** freeze SHA, objectives, scope, risk ownership, sample data and acceptance criteria. Run all invasive tests only in the disposable lab. Get peer approval before merge and independent release approval before promotion. Restore the candidate backup before deployment.

**During live operation:** read-only GET smoke, passive log/SIEM review, backup-age alerts, TLS-expiry monitoring and access review. The provided smoke script limits itself to three requests, uses timeouts and refuses redirects. Any check can consume resources; tune frequency and coordinate maintenance windows. Do not run ZAP active scans, brute-force attempts, load/stress or destructive restore/disposal against the live service.

**After:** compare the expected artifact/version and service health, verify alert delivery, inspect logs and backup success. Roll back or forward-fix according to the change plan. Repeat failed tests against corrected code and preserve both outputs. Close CAPA only with independently verified effectiveness evidence.

## Scope limits and additional manual tests
The automated suite is targeted, not exhaustive. Record these as open validation items until performed:
- Physical Android/Chrome, iOS/Safari and Windows passkeys, accessibility, lost-key and revoked-user scenarios.
- The software-authenticator test covers wrong origin, missing UV, altered signatures and challenge replay. Add wrong-RP/malformed-object fixtures, physical-device behaviour and independent fixture review.
- Real hosting Apache/PHP-FPM configuration, HTTPS redirects, secure-cookie flags, database TLS, credential recovery and backup key loss.
- Authenticated DAST across every role; allowlist scope so third-party CAPTCHA or other tenants are excluded.
- Full learning-transaction capacity, prolonged soak, resource exhaustion and recovery after stress.
- Representative full-system recovery: files + database + environment + keys, application smoke against restored service, and measured RPO. The supplied restore test proves a lab logical DB round trip only.
- Real deployment rollback, compatibility with schema migrations, alert routing, external log tamper/deletion detection and provider disposal.

## Safe baseline defect demonstration
Do not expose an intentionally vulnerable copy of this LMS. To demonstrate a failed certificate gate, temporarily change the copied domain rule in a private offline branch (for example omit the practical requirement), run GatesTest, preserve the expected failing result, then restore the rule and rerun. Label the result a deliberate mutation experiment, not an incident or production vulnerability. The supplied `scripts/mutation-demo.py` automates this offline experiment in a temporary directory.

## Audit record for each run
Run ID; commit SHA; branch/MR; tool versions and image digests; test scope; environment; seeded dataset version/count; start/end UTC; operator; expected/actual results; errors and exclusions; raw artifact hashes; findings; reviewer; risk-owner decision; retest link; closure approver. Hashes support integrity checks, not authenticity by themselves. Store signed or access-controlled manifests and CI logs in an independently managed archive.
