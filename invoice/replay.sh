#!/bin/bash
# Local Odoo 19, PostgreSQL 16. All records are fictional.
set -eu
umask 077
cd "$(dirname "$0")/.."
: "${ODOO:?Absolute Odoo 19 Community source path}"
: "${PYTHON:?Absolute Python path with Odoo dependencies}"
case "$ODOO:$PYTHON" in /*:/*) ;; *) exit 2;; esac
for cmd in initdb pg_ctl createdb psql; do command -v "$cmd" >/dev/null; done
root="$PWD"
base=$(mktemp -d /tmp/bill-check.XXXXXXXX)
echo "Disposable lab and output directory $base"
mkdir "$base/socket" "$base/home" "$base/run"
export HOME="$base/home" PGHOST="$base/socket" PGPORT=55446 PGUSER=emble_lab PGDATABASE=emble_stock_copy
unset PGSERVICE PGSERVICEFILE PGOPTIONS PGPASSWORD PGHOSTADDR PGPASSFILE ODOO_RC
initdb -D "$base/db" --username=emble_lab --locale=C --encoding=UTF8 --auth-local=trust --auth-host=reject > "$base/init.log"
pg_ctl -D "$base/db" -l "$base/server.log" -o "-c listen_addresses='' -k $PGHOST -p $PGPORT" start
trap 'pg_ctl -D "$base/db" -m fast stop' EXIT
createdb -h "$PGHOST" -T template0 "$PGDATABASE"
run_odoo() {
    local command=$1
    shift
    "$PYTHON" -B "$ODOO/odoo-bin" "$command" -c /dev/null --no-http --max-cron-threads=0 \
      -r "$PGUSER" --db_host="$PGHOST" --db_port="$PGPORT" --addons-path="$ODOO/addons" \
      --data-dir="$base/files" -d "$PGDATABASE" "$@"
}
cp events.csv observations.jsonl "$base/run/"
cd "$base/run"
run_odoo server -i purchase_stock --without-demo=all --stop-after-init > "$base/modules.log" 2>&1
run_odoo shell < "$root/start.py" > "$base/replay.log" 2>&1
psql -X -v ON_ERROR_STOP=1 -d "$PGDATABASE" -A -F , --pset footer=off -f "$root/readback.sql" > final.csv
"$PYTHON" -B "$root/compare.py" "$base/run"
run_odoo server -i l10n_us --without-demo=all --stop-after-init > "$base/chart.log" 2>&1
cp "$root"/invoice/{drafts,attempts}.sql .
run_odoo shell < "$root/invoice/experiment.py" > "$base/invoice.log" 2>&1
psql -X -v ON_ERROR_STOP=1 -d "$PGDATABASE" -A -F , --pset footer=off -f "$root/readback.sql" > after.csv
cmp final.csv after.csv
"$PYTHON" -B "$root/invoice/check.py" "$base/run"
