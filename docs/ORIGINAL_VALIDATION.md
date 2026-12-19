# Validation performed for this delivery

Checked 18 December 2026. Results are supplied in the separate audit/evidence ZIP. No connection or deployment to the real quizquestapp.com service was made.

## Passed here
- PHP 8.4.27 syntax checks for application, CLI and test PHP files.
- PHPUnit 11.5.58: **5 tests, 30 assertions passed**.
- Composer JSON validation and locked dependency audit: **no advisories reported at this check**. This is time-dependent and not a future guarantee.
- Local MariaDB 11.8.9 integration: 30 users/25 enrolments, transaction rollback, denied runtime DDL/audit deletion and event HMAC verification.
- HTTP suite: **6 tests passed**, covering CSRF/origin rejection, SQL-injection login rejection, learner restrictions, certificate prerequisites, CAPA transitions, private-path checks and login throttling.
- WebAuthn server protocol: **1 scenario passed** using a locally generated P-256 software authenticator. It exercises token-gated enrolment, denial of password-only access, signed assertion acceptance, wrong-origin rejection, missing-user-verification rejection, altered-signature rejection and old-challenge replay rejection.
- Read-only local smoke: three successful GETs.
- JavaScript syntax, shell syntax, Python syntax, YAML parsing and document-root inventory checks.
- Offline mutation demonstration: omitting the practical prerequisite was detected; the original rule passed.
- Backup MAC unit check: original data accepted and modified ciphertext rejected.

## Not run / not established here
- Docker build, Docker Compose/MySQL 8.4 deployment and the exact container test environment. Local database testing used MariaDB and PHP's development server, not Apache.
- Jenkins/GitLab server execution, Groovy compilation, branch-protection enforcement, reviewer identity configuration and SonarQube quality gate.
- Selenium desktop/mobile and browser-driven virtual passkeys. A local Chromium launch was attempted but blocked by the environment's Unix-socket restrictions; no browser pass is claimed. Physical-device FIDO2 has not been tested.
- ZAP, Semgrep, Trivy container scans, k6 load/stress, full encrypted MySQL dump/restore and real-host rollback.
- Actual production TLS, CAPTCHA provider credentials, DB TLS, shared-hosting paths, external logging, notifications, retention enforcement or disposal.
- ISO conformity, accredited training, clinical competence or certification-body acceptance.

The generated image-digest locks must be resolved and reviewed on your Docker host before full CI will run. Scanner findings or missing mandatory evidence deliberately block release. Do not mark these not-run checks as passed.

## Preserved initial failure
The first local HTTP run failed because the extracted local PHP runtime pointed at a nonexistent session directory. That initial XML is retained in the evidence pack. The test environment was given a private writable session directory; the application was also changed to fail explicitly if session storage cannot start. Subsequent HTTP and protocol runs passed. This was an environment setup defect, not a bypass of the CSRF control.

## Interpretation
These tests support a research demonstration. They do not establish exhaustive security. Source mappings distinguish implemented code, partially implemented controls and external organisational responsibilities. Evidence hashes are inventory/integrity aids, not independent signatures.
