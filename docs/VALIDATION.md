# Validation for GitHub deployment revision

19 December 2026. Target repository: avclot1-amos/CICD-IA-LMS.

## Passed in this workspace
- 10 deployment tests: safe extraction and permissions; transport/inventory validation; archive traversal/link rejection; immutable staged releases; existing folder protection; read-only plan; failed-health rollback; first-deployment cleanup; real OpenSSL encrypted backup/decryption readback and HMAC validation with a synthetic dump fixture.
- PHP 8.4.27 lint: 14 application, test and deployment PHP files.
- PHPUnit 11.5.58: 5 tests / 30 assertions, no coverage collection in this local run.
- 19 Python source files parsed; 5 Bash scripts syntax checked; 6 GitHub YAML files parsed.
- Public document-root inventory/permissions check passed.

## Not run here
- GitHub Actions execution, environment/branch rules and live reviewer identity enforcement.
- Docker image build/full integrated suite; Selenium, ZAP, Semgrep, Trivy, k6 and Sonar release gates.
- Real hosting SSH, PHP-FPM/symlink compatibility, live database snapshot/import, TLS/CAPTCHA/passkey browser acceptance or real-host rollback.
- Live deployment or GitHub push. No authenticated GitHub session or hosting SSH connection was available. The supplied repository URL could not be inspected through the public browsing tool; no repository contents were merged or overwritten.

The OpenSSL backup test uses a synthetic mysqldump executable; it verifies streaming encryption/readback/integrity plumbing, not actual MySQL restoration. Deployment smoke failures are mocked to exercise rollback. ORIGINAL_VALIDATION.md preserves the attachment's earlier lab claims, which are historical and were not all rerun for this revision. No separate original evidence ZIP is included here.

Missing reviewed image locks intentionally block full CI until generated on a trusted Docker host. Mandatory gates must pass before deployment; these local results do not establish security certification or production readiness.
