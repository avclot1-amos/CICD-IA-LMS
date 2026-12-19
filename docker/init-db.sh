#!/bin/sh
set -eu
# Values are generated as hex by init-env.py. Reject unsafe SQL interpolation.
case "$DB_PASSWORD" in *[!a-f0-9]*|'') exit 1;; esac
mysql -uroot -p"$MYSQL_ROOT_PASSWORD" lms < /schema.sql
mysql -uroot -p"$MYSQL_ROOT_PASSWORD" <<SQL
CREATE USER 'lms_app'@'%' IDENTIFIED BY '$DB_PASSWORD';
GRANT SELECT, INSERT, UPDATE ON lms.users TO 'lms_app'@'%';
GRANT SELECT, INSERT, UPDATE ON lms.credentials TO 'lms_app'@'%';
GRANT SELECT, INSERT, UPDATE ON lms.enrolments TO 'lms_app'@'%';
GRANT SELECT, INSERT, UPDATE ON lms.findings TO 'lms_app'@'%';
GRANT SELECT, INSERT ON lms.audit_events TO 'lms_app'@'%';
GRANT SELECT, INSERT, UPDATE ON lms.rate_limits TO 'lms_app'@'%';
SQL
