#!/usr/bin/env bash
set -euo pipefail
umask 077
mkdir -p releases reports
sha=$(git rev-parse HEAD)
[[ "$sha" =~ ^[a-f0-9]{40}$ ]]
dest="releases/$sha"
[[ ! -e "$dest" ]] || { echo 'Release already exists'; exit 1; }
mkdir "$dest"
# Package the exact built image filesystem, with production-only Composer dependencies.
container=$(docker create "amos-lms:${IMAGE_TAG:-lab}")
trap 'docker rm "$container" >/dev/null' EXIT
docker cp "$container:/var/www/amos/." "$dest/"
rm -rf "$dest/tests"
tar -czf "releases/$sha.tar.gz" -C "$dest" .
sha256sum "releases/$sha.tar.gz" > "reports/release.sha256"
printf '{"commit":"%s","mode":"simulation","logical_target":"https://quizquestapp.com/Cn7000_lms","external_upload":false}\n' "$sha" > reports/deployment.json
# Atomic local promotion; no SFTP, SSH or HTTP writes to the real domain.
if [[ -L releases/current ]]; then readlink releases/current > reports/previous-release.txt; fi
ln -s "$sha" releases/current.new
mv -Tf releases/current.new releases/current
