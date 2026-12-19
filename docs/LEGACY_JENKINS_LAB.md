# Optional original Jenkins lab instructions

Historical lab workflow only. GitHub production deployment follows GITHUB_DEPLOYMENT.md. GitLab-specific setup below is obsolete and not needed.

# Step-by-step setup and operation

## 1. Separate the environments and people
Use an isolated Ubuntu VM or disposable Jenkins agent for CI. Docker daemon access is effectively host administration: do not put untrusted merge requests on a production server or an agent with production secrets. On Windows, use WSL2 with Docker integration. A four-core / 16 GB test VM is a useful starting point; Selenium, SonarQube and scanners may require more RAM than the PHP app. Your CPU-only laptop can run the app; run heavy stages sequentially or move CI to a separate VM.

Keep GitLab, Jenkins controller, SonarQube, CI agents and production credentials separately administered. No builds run on the Jenkins controller. Configure TLS, trusted certificates, NTP, RBAC, restricted network access and protected backups on those services. Review remote audit access, retention, incident reporting and subprocessors.

## 2. Install the host prerequisites
Use the vendors' official installation instructions linked in SOURCES.md. The build agent needs:

- Git; Docker Engine and Compose v2 with `up --wait`; Python 3.11+ and venv; OpenSSL; curl.
- PHP 8.3 or 8.4 CLI with PDO MySQL, OpenSSL, mbstring, curl, DOM, XML/XMLWriter, tokenizer, zip and Phar.
- Composer 2. Xdebug or PCOV enabled for unit coverage. Composer installs from the supplied lock.
- SonarScanner CLI in PATH on the **trusted release** agent. A configured SonarQube project and quality gate.
- Enough storage for MySQL, Chrome, scanner databases and container images; outbound allowlisting for the required registries and vulnerability feeds.

Do not disable TLS verification to work around network errors. Configure your organisation's CA bundle where needed.

## 3. Unpack, initialise and review dependencies
Run the README quick-start commands. `init-env.py` creates random database/root passwords and an audit HMAC key. `.env` is mode 0600 and ignored by Git. Do not upload `.env`.

Run `composer validate --strict` and `composer audit --locked`. Review the dependency and licence report. `lock-images.py` resolves supplied image tags to immutable digests and writes `security/images.lock.json` plus `compose.lock.yaml`. Commit those two files after scanning them. The full Jenkins pipeline intentionally stops if image locks are absent. To update images, use a dependency-review branch, replace the lock in that branch, scan and retest, then seek approval.

The Docker base is pinned by the generated lock override; apt OS packages still depend on the repository at build time. Archive the resulting image digest and SBOM/scan report. Promote the built image/artifact rather than rebuild after approval. For strict rebuild reproducibility, add a maintained apt snapshot/internal mirror and signed image provenance.

`composer.lock` pins PHP dependencies. Python test dependencies are version-pinned but not wheel-hash-pinned; an internal vetted wheelhouse with hashes is a deployment hardening task. Review old tool tags before accepting them. A security gate may correctly block this initial example until dependency updates are approved.

## 4. Start the synthetic LMS
MySQL is not published on a host port. The web app binds only to `127.0.0.1:8080`. Only `public/` is web-accessible. PHP sessions use their default container session directory; it is not a shared multi-node session store. Restarting the container ends sessions.

Seed only an empty lab database using `SEED_PASSWORD`. The script refuses production mode or a non-empty user table. Data volumes persist through `docker compose down`; use `down --volumes` only on a disposable lab you intend to destroy.

Passkey requirements:
- Local browser: `APP_ORIGIN=http://localhost:8080`, `RP_ID=localhost`, secure-context exception for localhost.
- Intended HTTPS deployment: `APP_ORIGIN=https://quizquestapp.com`, `RP_ID=quizquestapp.com`, `BASE_PATH=/Cn7000_lms`.
- Case matters for `/Cn7000_lms`. WebAuthn RP IDs are hostnames, never full URLs or paths.
- Issue the enrolment token from a trusted CLI after verifying the person's identity. Password verification alone does not authorise first-key enrolment.
- This starter supports one enrolled credential per user and no self-service recovery. Lost-key recovery must be an independently approved administrative procedure, with identity verification, revocation and audit evidence. Do not add a password-only fallback.
- Synced passkeys may use zero/non-monotonic counters; verify your authenticator behaviour against the library policy. For stronger assurance, require approved hardware authenticators and maintain inventory. No certified authenticator policy or attestation trust store is supplied.

## 5. Create the GitLab project and branches
Create an empty **private** GitLab project without initial files. Then:

```bash
git init -b main
git add .
git status --short
git commit -m "Add synthetic LMS and assurance pipeline"
git remote add origin git@gitlab.com:YOUR_GROUP/amos-lms.git
git push -u origin main
git switch -c feature/certificate-gate-review
# Make a reviewed change, add tests, then:
git add src tests docs
git commit -m "Strengthen certificate acceptance checks"
git push -u origin feature/certificate-gate-review
```

Before the first push, inspect staged files for secrets. Never force-add `.env`, `vendor`, backups or tokens. The ZIP contains no configured GitLab account or remote.

Set branch rules for `main`: direct push **No one**, force push disabled, merge by designated maintainers. Require a successful pipeline, resolved discussions and independent review. Replace `.gitlab/CODEOWNERS` placeholder groups. Configure required Code Owner / MR approval rules, prevent author self-approval, reset approvals after new commits and restrict approval-rule changes where your GitLab tier supports them. Protect release tags.

Required approval enforcement depends on GitLab tier. A CODEOWNERS file alone is not an approval gate. On a tier without enforceable approval rules, document the gap and use a separately controlled merge service or a higher tier before claiming the criterion is technically enforced. Do not label a comment-only review as equivalent.

The supplied `.gitlab-ci.yml` runs lightweight validation. Configure the Jenkins integration/webhook and external commit status so the full Jenkins result is also required before merge. Test a deliberately failing MR: it must be blocked. Test that the author cannot approve or directly push to main. Record screenshots/settings exports with timestamps. The archive does not configure GitLab server settings automatically.

## 6. Configure Jenkins
Install and patch Pipeline, Git, GitLab integration/branch-source as appropriate, Credentials Binding, JUnit, Pipeline Utility Steps (`writeJSON`), and SonarQube Scanner plugins. Configure HTTPS, authenticated access, role-based administration and folder permissions. Verify webhook secrets; never allow unauthenticated arbitrary builds.

Create three separate jobs:
1. **Build/MR**: multibranch job, `Jenkinsfile`, disposable agent label `amos-disposable-lab`, no production/Sonar credentials. Prevent fork-controlled builds from accessing trusted agents or credentials.
2. **Protected release**: Pipeline from SCM using only protected `main`, `Jenkinsfile.release`, label `amos-trusted-release`, separate trusted folder. Users must not choose a branch, edit pipeline scripts or replay with altered code. The job re-runs all mandatory tests at the exact protected SHA.
3. **Monitor**: trusted job using `Jenkinsfile.monitor`, label `amos-monitor`. Create it only after authorising read-only requests to the real HTTPS service. Its cron runs every 30 minutes with a staggered Jenkins schedule.

Each CI agent is dedicated to one build because ports 8080/4444 are fixed. Use disposable VMs/containers or add dynamic ports before sharing an agent. The pipeline generates a random lab password and backup key. It does not use real LMS credentials. Cleaning a build removes only its unique Compose lab and workspace. For a persistent developer environment, use a different Compose project name.

In Jenkins global configuration, name the SonarQube server `AmosSonar`, set its URL and folder-scoped token. Install SonarScanner on the release agent. Configure a project quality gate such as no blocker/critical issues, all security hotspots reviewed, and new-code coverage at least 80% with an agreed new-code baseline. Coverage here initially measures domain functions; it must not be interpreted as full application security coverage. `sonar.qualitygate.wait=true` makes a failed/missing gate fail the release. Set the scanner version and plugin inventory in change control.

Create real `release-approvers` and `auditors` groups. Two different identities must approve the same release evidence. Exclude change authors from those approvals by identity governance; the example checks reviewer-versus-verifier distinction, not a GitLab-to-Jenkins identity federation. Administrators can override Jenkins input restrictions, so privileged actions need independent monitoring. Record settings and emergency overrides.

## 7. Run and retain the baseline
Run the full build on a frozen initial commit. Label it `baseline-YYYYMMDD-SHA`. Keep failures as baseline evidence; do not rewrite failed outputs to appear green. Record tool versions, image digests, seed counts, machine capacity, scan scope, thresholds and time. Do not deploy a baseline with failed mandatory gates.

Fix one issue in a feature branch, reproduce its failing test, then run the identical suite against the revised SHA. Copy the baseline k6 summary from protected CI artifacts and compare:

```bash
python3 scripts/compare-baseline.py /approved/baseline/load.json reports/load.json
```

A p95 rise over 20% or p95 over 1 second fails this example policy. Calibrate those proposed thresholds against a repeatable local workload before adopting them. The load test measures health endpoint capacity only; add authenticated quiz/assessment transactions and representative database volumes for a full capacity assessment.

Before creating a release, save the approved baseline k6 `load.json` as Jenkins secret-file credential `amos-approved-load-baseline` in the trusted release folder. The release job requires it and applies the comparison gate automatically. Replace it only through an independently approved capacity-baseline change; never silently reset it to make a regression pass.

Review ZAP warnings instead of using `|| true` or disabling the gate. ZAP here crawls/scans unauthenticated pages; functional and browser suites cover selected authenticated workflows. A reviewed authenticated ZAP context is a future extension. Remote CAPTCHA endpoints are not scan targets. Active scanning is lab-only.

## 8. Review, simulate promotion and rehearse rollback
The trusted release job rechecks protected main, runs tests/scans/restore, waits for SonarQube, archives evidence and asks two different reviewers to approve. It copies the already-built container's application into a SHA-named release and updates a **local** `releases/current` symlink. No real-domain upload occurs. A post-release smoke check checks the running lab image, not a separately hosted copy of the extracted artifact; record that scope limitation.

For a local manual rehearsal, preserve two release directories and run `scripts/rollback-simulation.sh PREVIOUS_40_CHARACTER_SHA`. Verify the symlink, artifact hashes and application smoke after serving that release. Database rollback is not automatically safe after a schema change. Use expand/contract migrations and a separately tested restore/forward-fix plan. A rollback button or pointer change alone is not recovery evidence.

## 9. Hosting adaptation for the intended URL
This is a checklist for a later separately approved deployment, not a claim that hosting was changed.

- Back up the existing `/Cn7000_lms` application/database; verify an isolated restore first. Preserve current production evidence and legal holds.
- Shared hosting normally cannot run Jenkins, Docker, Selenium or scanners; run them on your CI VM. Upload the reviewed production artifact only.
- Place private `src`, `vendor`, configuration, logs and backups **outside `public_html`**. Copy only `public/` into `public_html/Cn7000_lms`. Adapt the two PHP entry-point bootstrap paths to the actual private absolute directory and run regression checks on that host. Do not blindly upload the repository root.
- Use `AMOS_PRIVATE_CONFIG` via PHP-FPM environment, or a locally reviewed private configuration loader. Supply production DB credentials, audit key, strict origin/RP ID, `APP_ENV=production`, `AUTH_MODE=passkey` and Turnstile secrets. The private configuration file returns a PHP associative array; permissions should restrict it to the hosting account.
- Import schema using a migration owner; create a separate application DB user with the grants from `docker/init-db.sh`. Hosting may restrict GRANT; request least privilege from the provider and document unavoidable deviations. Never give the runtime root privileges.
- Enforce HTTPS at the hosting server, redirect HTTP, validate certificate renewal, keep secure cookies and CSP. Verify Apache `.htaccess` support; translate rules if nginx is used. HSTS applies to the host, so coordinate it with other sub-sites.
- Turnstile must be configured for the hostname. Review cross-border/privacy implications and accessibility; do not send learner details to CAPTCHA services. Missing/invalid verification fails closed.
- Test first on an isolated HTTPS staging hostname with its own RP ID and DB. Passkeys are origin-bound: production users must enrol for the production RP policy.
- Deploy the approved artifact using verified host keys and a least-privilege deployment account; use a maintenance window or atomic release mechanism appropriate to the host. Retain exact SHA/hash, approvals, backup, transfer log and smoke results.
- Separate uploader from approver. Configure live release approval in protected environments or a trusted deployment service; that real deployment integration is intentionally not supplied as an unsafe generic shared-hosting overwrite script.

## 10. Periodic operation
See TEST_PLAN.md for before/live/after scheduling. Use either the Jenkins monitor or `scripts/cron.example`, not both by accident. Configure job-failure notifications in your organisation's approved channel; the starter records failures but does not send email or messages. Audit log export, production backup scheduling, security patching, access reviews, incident response and provider disposal must have named owners.

`disposal.py` lists expired candidates only. Thirty days is an example policy, not an ISO-prescribed duration. Legal holds override disposal. A different authorised custodian executes deletion through the storage provider and retains evidence of replica/snapshot expiry or cryptographic erasure. `rm`/`shred` alone cannot prove cloud/SSD sanitisation.
