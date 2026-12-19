# GitHub → protected approval → Hostinger deployment

Target repository: https://github.com/avclot1-amos/CICD-IA-LMS
Target application: https://quizquestapp.com/Cn7000_lms/
Prepared: 19 December 2026. Source package only: no GitHub push or live deployment has been performed.

## 1. What runs where

GitHub-hosted Ubuntu runners run Docker, PHP lint/unit, MySQL integration, HTTP/regression, Selenium desktop/mobile/passkey tests, Semgrep, Trivy, ZAP, load/stress and isolated backup restoration. SonarQube runs on your separately configured reachable service. Shared hosting runs only PHP/MySQL and the deployment CLI. Do not install Jenkins, Docker or scanners on shared hosting.

`CI` runs for pull requests and main. `Deploy Hostinger` is manually started on main; it reruns the complete suite, compares the approved performance baseline, requires the Sonar gate, then waits for production approval. It packages the exact tested application from the built image, transfers over pinned-host-key SSH, runs host preflight, backs up, switches code and verifies HTTPS health. Failed smoke restores the prior code pointer. `Rollback Hostinger` switches to a retained, verified release after fresh backup and approval. Neither path restores or migrates live databases.

## 2. Prepare your repository

Unzip locally. Work inside `amos-lms`. Do not upload the ZIP as the only repository file: GitHub must see `.github/workflows` at repository root. If the target repository already has code, clone it and copy this package into a feature branch; preserve existing changes and review differences. Do not force-push or replace unrelated files.

For an existing repository:

```bash
git clone https://github.com/avclot1-amos/CICD-IA-LMS.git
cd CICD-IA-LMS
git switch -c feature/github-hostinger-deployment
# Copy the extracted amos-lms CONTENTS here, including .github and .gitignore.
# Remove obsolete .gitlab-ci.yml/.gitlab only after reviewing existing usage.
```

On a trusted Docker workstation, run `python3 scripts/lock-images.py`. Review/scan the selected tags and generated digest locks; commit `security/images.lock.json` and `compose.lock.yaml`. CI intentionally fails when these locks are missing. Never bypass a vulnerability gate just to get an initial green result. Review the supplied dependency versions before adoption.

```bash
git add .
git diff --cached --stat
git diff --cached --check
git status --short
# Inspect staged files for secrets before committing.
git commit -m "Add reviewed GitHub deployment and hosting rollback"
git push -u origin feature/github-hostinger-deployment
```

Open a pull request. Replace `.github/CODEOWNERS` placeholder teams with real independent reviewers. Configure main branch rules: require PR, independent approval, dismiss stale approvals, require Code Owner approval, resolve conversations, require the actual `quality` check shown by the first run, block force pushes/deletion and restrict bypass. CODEOWNERS alone does not enforce approval. Test these rules with a failed PR and record evidence.

## 3. Baseline and release services

Run CI on an approved baseline SHA. Retain complete results, hardware/workload, tool versions and failures. Review `load.json`; set repository Actions secret `APPROVED_LOAD_BASELINE_JSON` to its complete JSON. The comparison rejects p95 above one second or a rise over 20%; these are proposed lab thresholds, not ISO requirements. Changes to baseline require independent change approval. The workload measures the health endpoint, not full learner capacity.

Configure SonarQube project from `sonar-project.properties`, quality gate and reachable HTTPS service. Set repository secret `SONAR_TOKEN` and repository variable `SONAR_HOST_URL`. A missing configuration or failed gate blocks release. Dependency locks, CI results and Sonar are not preapproved in this ZIP.

## 4. Configure the production approval boundary

Repository Settings → Environments → `production`: add independent required reviewers; enable Prevent self-review; allow protected branches only; protect main; restrict administrator bypass where supported. The workflow additionally checks these settings through GitHub API and fails closed if absent/inaccessible. Required-reviewer availability depends on repository visibility and GitHub plan. Confirm current support before adoption; do not make private data public to obtain a feature. Use a suitable plan or separately governed deployment service if unsupported. This package does not implement that alternative service.

Environment variables:

| Name | Value |
|---|---|
| HOSTING_SSH_HOST | Actual SSH server from hPanel |
| HOSTING_SSH_PORT | Actual SSH port from hPanel |
| HOSTING_SSH_USER | Hosting account/deployment user |
| HOSTING_PRIVATE_ROOT | Absolute private sibling directory, e.g. `/home/ACCOUNT/domains/quizquestapp.com/amos-lms-private` |

Environment secrets:

| Name | Value |
|---|---|
| HOSTING_SSH_KEY | Dedicated SSH private key; install matching public key on hosting |
| HOSTING_KNOWN_HOSTS | Verified known_hosts record for that hostname and port |

Verify the server fingerprint using the hosting provider/control panel or another trusted channel. `ssh-keyscan` output alone is not authentication. Never paste private keys, DB passwords or backup keys into chat, Git, screenshots or issue bodies. Use a dedicated restricted hosting account where possible; shared-hosting keys may otherwise access sibling sites, which is an explicit residual risk.

The workflow token needs read access to environment metadata; a 403/404 stops release. Diagnose permissions/plan/repository settings instead of removing the check. Reviewers must examine the commit, CI evidence, Sonar result, backup/restore readiness and intended host before approval. GitHub's reviewer gate requires one of the configured reviewers, not every reviewer. Add an external control if your policy needs two approvals. Prevent-self-review excludes the run initiator; organisational policy must also exclude the code author.

## 5. Provision hosting without touching the existing LMS

Confirm hosting supports SSH, Python 3.8+, PHP CLI and web PHP 8.3+, PDO MySQL/OpenSSL/mbstring/curl, OpenSSL CLI, mysqldump, symlinks and PHP running as the hosting account. CLI `php` must select the correct version. PHP source/dependencies remain private; only `public/` is served. Ensure parent directories permit static-file traversal without exposing private contents. Configure HTTPS and the existing `.htaccess` security headers. Test symlinks in a non-live location first. If the plan lacks these features, this deployment method is not compatible; use a supported hosting plan rather than copying secrets into the web root.

Get the exact account paths from hPanel. Upload `deploy/host_release.py` into a temporary PRIVATE directory using your authenticated SSH/SFTP client. On the host, replacing all placeholders:

```bash
python3 /PRIVATE_TEMP/host_release.py init \
  --root /home/ACCOUNT/domains/quizquestapp.com/amos-lms-private \
  --public-path /home/ACCOUNT/domains/quizquestapp.com/public_html/Cn7000_lms \
  --database ACCOUNT_LMS_DATABASE
```

This creates private folders and a random backup key, not a live symlink. Copy `deploy/config.production.example.php` to `PRIVATE_ROOT/shared/config.php`; enter real credentials privately. Keep APP_ENV=production, AUTH_MODE=passkey, APP_ORIGIN=https://quizquestapp.com, BASE_PATH=/Cn7000_lms and RP_ID=quizquestapp.com. Generate AUDIT_KEY with `openssl rand -hex 32`. Register hostname with Turnstile, set both keys and review privacy/accessibility. Set mode 0600 on private files. Runtime DB user should have only the grants required in `docker/init-db.sh`, adapted by your hosting DBA.

Copy `deploy/db-backup.example.cnf` to `PRIVATE_ROOT/shared/db-backup.cnf` (0600). Use a separate backup account able to read/dump the intended DB, with matching hostname and sufficient privileges. Database name is fixed in hosting.json and cross-checked against the app configuration. Keep `shared/backup.pass` in a separately controlled recovery vault; losing it makes encrypted backups unusable. Do not store that key beside exported backups.

For a NEW isolated database only, have the DBA review/import `database/schema.sql` using a migration account. Do not import it over an existing LMS database. Existing database compatibility must be reviewed against every table/column, constraints and data semantics; preflight only checks expected columns, not migration safety. No migration is supplied for unrelated previous LMS versions.

Before initial preflight, create named synthetic users using a private operator copy of this repository with runtime Composer dependencies installed. Point AMOS_PRIVATE_CONFIG at the private config. No stock production password is supplied:

```bash
export AMOS_PRIVATE_CONFIG=/ABSOLUTE_PRIVATE_ROOT/shared/config.php
read -rs -p 'New account password (16+ characters): ' account_password
printf '%s' "$account_password" | php scripts/create-hosted-user.php auditor@example.test auditor Audit
unset account_password
php scripts/enrol-token.php auditor@example.test
```

Treat the token as secret and hand it to the identified user privately. Repeat for authorised roles with individual passwords. Passkey enrolment requires password plus the short-lived administrative token; no password-only production fallback. Existing synthetic seed script intentionally refuses production. This is an administrative training simulation, not an accredited BCLS/AED curriculum.

## 6. First cutover of an existing /Cn7000_lms

The deployer refuses an existing normal directory or unrelated symlink. This protects your present LMS from accidental replacement. Inventory its code/configuration, actual DB, uploaded files, scheduled jobs, identities and sessions. Obtain a provider backup plus a separately verified isolated restore. Record RPO/RTO, approval and a maintenance window. Do not assume the new portal uses the same database schema.

Use a non-live staging host to rehearse the configuration separately (the supplied deployment transport deliberately allowlists only the intended production URL; a staging adaptation needs its own reviewed configuration). During the approved window, an administrator moves the OLD public folder into a private legacy preservation location outside public_html, preserving all old configuration/files and database. Record the exact reversal procedure. Do not delete it. The deployer does not do that move for you.

Then run Actions → Deploy Hostinger → Run workflow → main. After quality/release gates, review production approval. The workflow runs plan then deploy against the SAME artifact. Plan stages files and checks DB/configuration without changing the live pointer; deployment performs backup and switch. If the old folder remains, the deploy stops before live changes. For an optional standalone plan use `deploy/ssh_deploy.py plan --sha FULL_SHA --archive path/to/release.tar.gz` with the same protected credentials and retained tested artifact. A SHA already staged is immutable: a different rebuilt artifact at that SHA is refused. Promote the same artifact or make a new reviewed commit; never replace the receipt to bypass this check.

Successful layout:

- public_html/Cn7000_lms → PRIVATE_ROOT/current/public
- PRIVATE_ROOT/current → releases/FULL_COMMIT_SHA
- shared/config.php, db-backup.cnf and backup.pass remain private
- backups/TIMESTAMP-SHA-RANDOM and logs hold deployment evidence

Post-deployment checks verify TLS, no redirects, health/database access, matching commit, homepage and CSS. Complete a human password/passkey login, CSRF-protected workflow, role-boundary and mobile check using synthetic accounts before accepting release. Full browser tests run in the lab; the production smoke is deliberately limited. Existing protected-directory deployments can supply private 0600 `shared/smoke-basic.json` with username/password for the fixed HTTPS checks. Never disable directory protection merely to make a check pass.

If first cutover fails with no previous managed release, the deployer removes only its newly created links. An administrator must restore the preserved OLD folder at the recorded path; it cannot infer that legacy path. Later failures revert the managed code pointer automatically. Symlink atomicity does not guarantee zero downtime, session continuity or opcode-cache behaviour: test the provider configuration.

## 7. Rollback, restore, retention and evidence

Actions → Rollback Hostinger → full retained commit SHA → independent approval. It verifies release hashes, takes a new encrypted backup, switches code and smoke-tests. Database records are NOT rolled back. Never use this for incompatible schema changes. No automatic migrations are implemented.

Each deployment snapshot contains encrypted DB and private settings/previous code, HMAC sidecars and a receipt. DB decryption/readback checks readability; it is NOT an isolated restore exercise. The CI restore stage tests the synthetic lab backup path separately. Before accepting hosting recovery, copy a real synthetic hosting backup to an isolated machine, verify its HMAC with `python3 deploy/verify_backup.py BACKUP --key-file PRIVATE_KEY`, then decrypt using OpenSSL AES-256-CBC, PBKDF2, 200000 iterations and the matching key. Import into a NEW isolated MySQL database with a DBA account, using a config that cannot reach production. Compare table counts, audit continuity and representative LMS operations, measure RPO/RTO, record independent approval, then securely dispose of the temporary recovery environment. Do not run an automated restore command against the live DB.

Backups are authenticated encrypt-then-MAC and depend on separately safeguarded keys. Code manifests help detect changes; they are not an independent signature against a fully compromised hosting account. Export receipts/manifests to a separate access-controlled, immutable evidence store. Preserve approval identity, commit, CI run, baseline, findings, CAPA/retest, host receipt and restore result. No legal hold or immutable remote store is provisioned automatically.

No live backup/release deletion is automated. Approve a retention schedule (for example 30 daily / 12 monthly snapshots) against business/legal needs, legal holds, quota and recovery tests. Before deletion independently verify that retained releases/backups cover recovery requirements, record scope/approver, and obtain provider evidence for replicated storage expiry. ISO does not prescribe that example duration. Original `scripts/disposal.py` is a dry-run inventory, not production deletion.

## 8. Periodic non-disruptive monitoring

After acceptance, set repository variable ENABLE_PRODUCTION_MONITOR=true. Scheduled workflow runs at minutes 17 and 47 UTC each hour and makes three read-only requests. GitHub schedule timing may drift. It has no hosting credentials and cannot pass a protected-directory authentication wall; leave disabled in that case and run a separately approved authenticated monitor. Do not store passwords in URL parameters. Configure GitHub failure notifications; this package does not send messages automatically.

Run active ZAP, load/stress, destructive negative cases and restore drills only in isolated CI/staging. Schedule dependency updates, account/access reviews and backup/restore exercises through approved change control. Do not schedule stress tests against shared hosting. Keep only one monitor schedule (GitHub or optional Jenkins/cron) to avoid duplicate load.

## 9. Audit interpretation and limits

Deployment evidence supports ISO/IEC 27001:2022 A.8.9 configuration, A.8.13 backup, A.8.15 logging, A.8.16 monitoring, A.8.25 secure development, A.8.29 security testing, A.8.31 environment separation and A.8.32 change management, plus A.5.3 segregation of duties. Map each to your risk treatment/SoA, named owner, criterion, evidence and effectiveness review. ISO 19011 guides audit practice; neither pipeline success nor a green dashboard certifies compliance. Existing ISO/IEC 42001 and Cyber Trust Mark mappings remain illustrative, not automatic UK legal compliance. Singapore Cyber Trust Mark is not a UK statutory certification. Have your compliance owner review applicable jurisdiction and licensed standards.

## References

- https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments
- https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments
- https://www.hostinger.com/support/1583245-how-to-connect-to-a-hosting-plan-via-ssh-in-hostinger/
- https://www.hostinger.com/support/1583694-how-to-create-a-symlink-at-hostinger/
- Existing security/standards sources: SOURCES.md.
