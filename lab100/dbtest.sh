#!/bin/bash
set -euo pipefail
export PATH="${PG_BIN:-/tmp/pqmigrate-pg100/usr/lib/postgresql/18/bin}:$PATH"
export PGHOST="$(mktemp -d /tmp/pqmigrate-db.XXXXXXXX)"
export PGUSER=pqtest PGDATABASE=postgres
run=()
if [ "$(id -u)" = 0 ]; then
  chown nobody "$PGHOST"
  run=(runuser -u nobody --)
fi
"${run[@]}" initdb -U pqtest --no-locale -E UTF8 --auth-local=trust --auth-host=reject -D "$PGHOST/db" >/dev/null
"${run[@]}" pg_ctl -D "$PGHOST/db" -o "-k $PGHOST -c listen_addresses=''" -l "$PGHOST/server.log" -w start
trap '"${run[@]}" pg_ctl -D "$PGHOST/db" -m fast -w stop' EXIT
"${LAB_PY:-/tmp/pqmigrate-d90-env/bin/python}" -m lab100.dbcheck
