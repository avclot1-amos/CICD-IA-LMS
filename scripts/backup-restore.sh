#!/usr/bin/env bash
set -euo pipefail
umask 077
mkdir -p backups reports
backup="backups/lms-$(date -u +%Y%m%dT%H%M%SZ)-$(openssl rand -hex 4).sql.enc"
: "${BACKUP_KEY_FILE:?Provide protected file containing backup encryption passphrase}"
[[ -f "$BACKUP_KEY_FILE" ]]
# Disposable local Compose lab only; never connect restore drills to the source DB.
docker compose exec -T db sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysqldump -uroot --single-transaction --skip-comments --order-by-primary --hex-blob --set-gtid-purged=OFF lms' | openssl enc -aes-256-cbc -salt -pbkdf2 -iter 200000 -pass "file:$BACKUP_KEY_FILE" -out "$backup"
# Encrypt-then-MAC: verify integrity BEFORE attempting decryption.
python3 scripts/backup-mac.py seal "$backup" "$BACKUP_KEY_FILE"
docker compose --profile restore up -d --wait restoredb
python3 scripts/backup-mac.py verify "$backup" "$BACKUP_KEY_FILE"
start=$(date +%s)
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass "file:$BACKUP_KEY_FILE" -in "$backup" | docker compose exec -T restoredb sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot lms_restore'
# Quiescent test lab: byte-for-byte logical dump comparison checks every row and schema.
docker compose exec -T restoredb sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysqldump -uroot --single-transaction --skip-comments --order-by-primary --hex-blob --set-gtid-purged=OFF lms_restore' | sha256sum > reports/restore.sha256
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass "file:$BACKUP_KEY_FILE" -in "$backup" | sha256sum > reports/source.sha256
cmp reports/source.sha256 reports/restore.sha256
elapsed=$(( $(date +%s)-start ))
printf '{"status":"pass","logical_dump_match":true,"restore_seconds":%s,"scope":"isolated synthetic database"}\n' "$elapsed" > reports/restore.json
[[ "$elapsed" -le 300 ]]
docker compose stop restoredb
