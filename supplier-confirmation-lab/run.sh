#!/bin/bash
# Local lab only. Requires an installed Odoo Community 19 source tree, PostgreSQL 16 and Python. See README.md for the trust boundary.
set -euo pipefail
umask 077
modules=purchase_stock
if [[ $# -eq 1 && ${1:-} == --forecast ]]; then
    modules=purchase_stock,mrp
elif [[ $# -ne 0 ]]; then
    echo "Usage: bash supplier-confirmation-lab/run.sh [--forecast]" >&2
    exit 2
fi
cd "$(dirname "$0")"
: "${ODOO:?absolute path to Odoo 19 source}" "${PYTHON:?absolute Python path with Odoo dependencies}"
[[ "$ODOO" == /* && "$PYTHON" == /* && -f "$ODOO/odoo-bin" ]]
export PATH=/usr/bin:/bin
: "${PG_BIN:?absolute path to trusted PostgreSQL 16 binaries}"
[[ $EUID != 0 && "$PG_BIN" == /* && -x "$PYTHON" ]]
for cmd in initdb pg_ctl createdb psql; do
    [[ -x "$PG_BIN/$cmd" && "$("$PG_BIN/$cmd" --version)" == *" 16."* ]]
done
[[ $(git -C "$ODOO" rev-parse HEAD) == 8cbf39884b28b9f362c815fbfba4ff26229cde2f ]]
[[ -z $(git -C "$ODOO" status --porcelain --untracked-files=normal) ]]
src=$PWD
skill="$src/../skills/odoo-supplier-confirmation"
[[ -f "$skill/check.py" && -f "$skill/review.py" && -d "$skill/messages" ]]
lab=$(mktemp -d /tmp/inboxlab.XXXXXXXX)
echo "Local lab $lab"
mkdir "$lab/home" "$lab/socket" "$lab/run"
export HOME="$lab/home" PGHOST="$lab/socket" PGPORT=55539 PGUSER=emble_lab PGDATABASE=emble_inbox
unset PGSERVICE PGSERVICEFILE PGOPTIONS PGPASSWORD PGHOSTADDR PGPASSFILE ODOO_RC
"$PG_BIN/initdb" -D "$lab/db" --no-instructions --username="$PGUSER" --locale=C --encoding=UTF8 --auth-local=trust --auth-host=reject > "$lab/init.log"
"$PG_BIN/pg_ctl" -D "$lab/db" -l "$lab/server.log" -o "-c listen_addresses='' -k $PGHOST -p $PGPORT" start
trap '"$PG_BIN/pg_ctl" -D "$lab/db" -m fast stop' EXIT
"$PG_BIN/createdb" -h "$PGHOST" -T template0 "$PGDATABASE"
run_odoo() {
    local command=$1
    shift
    "$PYTHON" -B "$ODOO/odoo-bin" "$command" -c /dev/null --no-http --max-cron-threads=0 \
      -r "$PGUSER" --db_host="$PGHOST" --db_port="$PGPORT" --addons-path="$ODOO/addons" \
      --data-dir="$lab/files" -d "$PGDATABASE" "$@"
}
cd "$lab/run"
run_odoo server -i "$modules" --without-demo --stop-after-init > "$lab/modules.log" 2>&1
cp -R "$skill/messages" .
cp "$skill/review.py" .
run_odoo shell < "$src/pilot.py" > "$lab/replay.log" 2>&1
"$PG_BIN/psql" -X -v ON_ERROR_STOP=1 --csv -f "$src/verify.sql" > lines.csv
"$PYTHON" -B "$skill/check.py" .
if [[ $modules == purchase_stock,mrp ]]; then
    run_odoo shell < "$src/forecast/experiment.py" > "$lab/forecast.log" 2>&1
    "$PYTHON" -B "$src/forecast/check.py" forecast.csv
fi
echo "Inspect $lab/run. PostgreSQL stops when this command exits."
