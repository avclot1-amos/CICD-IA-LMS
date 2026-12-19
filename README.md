# Project Amos — synthetic BCLS/AED LMS and CI/CD assurance lab

**Start here:** [Step-by-step setup](docs/SETUP.md). Read [Validation status](docs/VALIDATION.md) before relying on the package. This is a reviewable research starter project, not a production assurance claim, an accredited LMS or a clinical training curriculum.

## What is included
- PHP / JavaScript / CSS LMS; MySQL schema; 30 synthetic users, 25 learner enrolments and eight cross-department findings.
- Learner, trainer, registrar, risk-owner, auditor and management views. Server-side certificate gates and independent CAPA retest/closure.
- CSRF, prepared SQL, contextual output encoding, CSP, secure session configuration, rate limiting, CAPTCHA and password-plus-FIDO2 authentication.
- Docker Compose; Jenkins build, protected release and periodic monitor pipelines; GitHub Actions CI, protected SSH hosting deployment and pull-request templates.
- Unit, PHP lint, HTTP functional/regression, database integration, Selenium desktop/mobile, virtual FIDO2, k6 load/stress, ZAP, Semgrep, Trivy and SonarQube integration.
- Encrypted backup, integrity checking, isolated restoration, local release packaging and rollback; retention/disposal dry-run.
- Audit working papers, RACI, acceptance criteria, OWASP mappings and all 34 Annex A.8 controls mapped to implementation or explicit external responsibilities.

**Deployment target:** `https://quizquestapp.com/Cn7000_lms/`. The GitHub **Deploy Hostinger** workflow can deploy real application files after all quality gates and protected-environment approval. It first runs read-only host preflight, creates an encrypted database/code snapshot, switches the code pointer, and checks the exact live release. It never imports a database schema or seeds live records. Existing unmanaged LMS folders are refused. This ZIP has not been deployed or pushed to GitHub.

Read [GITHUB_DEPLOYMENT.md](docs/GITHUB_DEPLOYMENT.md) before uploading anything. Upload repository contents to GitHub, including `.github`; do **not** upload this repository into `public_html`. Optional `Jenkinsfile.release` remains a local simulation only.

## Quick local start (Ubuntu / WSL2)
Install Docker Engine/Compose v2, PHP 8.3+ with required extensions, Composer 2, Python 3.11+ and Git first.

```bash
unzip Amos_LMS_GitHub_Hostinger_Deploy.zip
cd amos-lms
python3 scripts/init-env.py
composer install
python3 scripts/lock-images.py
export COMPOSE_FILE=compose.yaml:compose.lock.yaml
docker compose up -d --build --wait
read -rs -p 'Choose a synthetic user password (16+ characters): ' SEED_PASSWORD
export SEED_PASSWORD
docker compose exec -T -e SEED_PASSWORD app php scripts/seed.php
unset SEED_PASSWORD
docker compose exec -T app php scripts/enrol-token.php learner@example.test
```
Open `http://localhost:8080/Cn7000_lms/`. Enter the chosen password, arithmetic answer, then enrol a passkey with the one-time token. Repeat token issuance for each demo role you need. Tokens expire after 15 minutes. Never paste tokens or passwords into Git, tickets or screenshots.

For a password-only **isolated lab** demonstration, deliberately change `AUTH_MODE=lab_password` in `.env` and recreate the app container. Production configuration refuses that mode. Return to `AUTH_MODE=passkey` before MFA testing. Arithmetic CAPTCHA is a lab placeholder only; production requires server-verified Turnstile and a privacy/availability assessment.

## Example workflow
1. `learner@example.test` completes the five administrative learning questions.
2. `trainer@example.test` records observed attendance and a synthetic practical pass.
3. `registrar@example.test` approves a synthetic certificate only when every gate passes.
4. `risk_owner@example.test` supplies correction evidence and submits an assigned finding for retest.
5. `auditor@example.test` independently verifies a fresh retest and records closure evidence.
6. `manager@example.test` reviews statuses and the event register.

Every seeded account initially uses your privately chosen seed password for convenience. This is a lab convention only. Additional learners have random unknown passwords. Eight findings share the demo IT risk owner to keep the walkthrough short; real deployment needs separately appointed departmental owners.

## Repository map
| Path | Purpose |
|---|---|
| `public/` | Only web-exposed directory; PHP entry points and CSS/JS |
| `src/` | Sessions, access checks, data rules, CAPTCHA and passkeys |
| `database/` | MySQL schema; runtime account has no audit delete or DDL |
| `scripts/` | Environment setup, seed, CI, backup, release, monitoring |
| `tests/` | Executable checks; lab-only negative and load tests |
| `security/` | Scanner rules, reviewed image tags, digest lock procedure |
| `Jenkinsfile*` | Build, trusted release, read-only monitoring |
| `.github/` | GitHub Actions, reviewers and PR evidence template |
| `deploy/` | SSH transport, encrypted snapshots, release verification and rollback |
| `docs/` | Setup, architecture, mappings, test plan, working papers |

References are linked in [SOURCES.md](docs/SOURCES.md). Public source checks dated 18 December 2026. Verify dependency support and vulnerability results when you install; an older pinned version is reproducible, not automatically safe.
