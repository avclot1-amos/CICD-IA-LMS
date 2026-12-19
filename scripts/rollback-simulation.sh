#!/usr/bin/env bash
set -euo pipefail
sha=${1:?Supply reviewed previous SHA}
[[ "$sha" =~ ^[a-f0-9]{40}$ && -d "releases/$sha" ]]
ln -s "$sha" releases/current.rollback
mv -Tf releases/current.rollback releases/current
printf 'Local simulation pointer rolled back to %s\n' "$sha"
