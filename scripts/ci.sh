#!/usr/bin/env bash
set -euo pipefail
umask 077
export COMPOSE_FILE=compose.yaml:compose.lock.yaml
: "${COMPOSE_PROJECT_NAME:?Set unique amosci project name}"
[[ "$COMPOSE_PROJECT_NAME" =~ ^amosci[a-z0-9]+$ ]] || { echo 'Disposable CI project name required'; exit 1; }
mkdir -p reports
image() { python3 -c 'import json,sys; print(json.load(open("security/images.lock.json"))[sys.argv[1]])' "$1"; }
case "${1:-}" in
 preflight)
  for x in docker php composer python3 openssl; do command -v "$x"; done
  docker compose version
  [[ -f composer.lock && -f security/images.lock.json && -f compose.lock.yaml ]]
  python3 -c 'import json; x=json.load(open("security/images.lock.json")); assert all("@sha256:" in v for v in x.values())'
  [[ ! -e .env ]] || { echo 'Use a clean CI workspace'; exit 1; }
  python3 scripts/init-env.py
  python3 - <<'CONF'
from pathlib import Path
p=Path('.env');s=p.read_text().replace('AUTH_MODE=passkey','AUTH_MODE=lab_password').replace('APP_ORIGIN=http://localhost:8080','APP_ORIGIN=http://app').replace('RP_ID=localhost','RP_ID=app');p.write_text(s)
CONF
  composer install --no-interaction --prefer-dist
  python3 -m venv .venv
  .venv/bin/pip install -r tests/requirements.txt
  ;;
 unit)
  find src public scripts tests deploy -type f -name '*.php' -print0 | xargs -0 -n1 php -l > reports/php-lint.txt
  php -d xdebug.mode=coverage vendor/bin/phpunit --log-junit reports/phpunit.xml --coverage-clover reports/coverage.xml
  [[ -s reports/coverage.xml ]] || { echo 'Install Xdebug or PCOV; coverage is mandatory'; exit 1; }
  python3 scripts/check-files.py > reports/filesystem.txt
  ;;
 build)
  docker compose --profile test up -d --build --wait
  docker image inspect "amos-lms:${IMAGE_TAG:-lab}" --format '{{.Id}}' > reports/container-image-id.txt
  docker compose exec -T -e SEED_PASSWORD app php scripts/seed.php
  docker compose exec -T app php tests/integration.php > reports/integration.txt
  ;;
 functional)
  .venv/bin/pytest tests/test_http.py --junitxml=reports/http.xml
  .venv/bin/pytest tests/test_ui.py --junitxml=reports/ui.xml
  ;;
 passkey)
  python3 - <<'CONF'
from pathlib import Path
p=Path('.env');p.write_text(p.read_text().replace('AUTH_MODE=lab_password','AUTH_MODE=passkey'))
CONF
  docker compose up -d --no-deps --force-recreate --wait app
  .venv/bin/pytest tests/test_webauthn_protocol.py --junitxml=reports/webauthn-protocol.xml
  .venv/bin/pytest tests/test_passkey.py --junitxml=reports/passkey.xml
  ;;
 sast)
  composer audit --locked --format=json > reports/composer-audit.json
  docker run --rm -v "$PWD:/src" -w /src "$(image semgrep)" semgrep scan --config security/semgrep.yml --error --json --output reports/semgrep.json src public
  docker run --rm -v "$PWD:/src" "$(image trivy)" fs --scanners vuln,secret --skip-files /src/.env --skip-dirs /src/backups,/src/.venv,/src/reports --severity HIGH,CRITICAL --exit-code 1 --format json --output /src/reports/trivy-fs.json /src
  docker save "amos-lms:${IMAGE_TAG:-lab}" -o reports/image.tar
  docker run --rm -v "$PWD/reports:/out" "$(image trivy)" image --input /out/image.tar --severity HIGH,CRITICAL --exit-code 1 --format json --output /out/trivy-image.json
  rm reports/image.tar
  ;;
 dast)
  # Active scan, lab-only. Non-zero warnings/failures block the pipeline; no blanket suppression.
  chmod 777 reports
  docker run --rm --network "${COMPOSE_PROJECT_NAME}_lab" -v "$PWD/reports:/zap/wrk:rw" "$(image zap)" zap-full-scan.py -t http://app/Cn7000_lms/ -m 2 -r zap.html -J zap.json
  ;;
 load|stress)
  stress=0; [[ "$1" == stress ]] && stress=1
  docker run --rm --user "$(id -u):$(id -g)" --network "${COMPOSE_PROJECT_NAME}_lab" -e STRESS="$stress" -v "$PWD:/work" "$(image k6)" run --summary-export "/work/reports/$1.json" /work/tests/load.js
  ;;
 restore)
  scripts/backup-restore.sh
  ;;
 evidence)
  # Do not archive .env, passwords, raw DB dumps, backup keys, browser profiles or image tarballs.
  rm -f reports/image.tar
  python3 scripts/evidence.py
  ;;
 cleanup)
  docker compose --profile test --profile restore down --volumes --remove-orphans
  rm -f .env
  ;;
 *) echo 'preflight|unit|build|functional|passkey|sast|dast|load|stress|restore|evidence|cleanup';exit 2;;
esac
