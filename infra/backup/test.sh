#!/bin/bash
# Backs up, drops and restores scratch databases with the backup image, on a PostgreSQL and an
# S3 server of its own. Usage: infra/backup/test.sh <image> [<part> ...]
# The parts (restore, keep, loop, s3; default all) run side by side, each with its own databases
# and backup container.
set -euo pipefail
export MSYS_NO_PATHCONV=1 # Git Bash on Windows

image=$1
id=shopper-backup-test-$$
parts=${*:2}; parts=${parts:-restore keep loop s3}
root=$(cd "$(dirname "$0")/../.." && { pwd -W 2>/dev/null || pwd; })
work=$(mktemp -d)
cleanup() {
    docker rm -fv $id-db $id-server $(printf "$id-%s " $parts) >/dev/null 2>&1
    docker network rm $id >/dev/null 2>&1
    rm -rf "$work"
}
trap cleanup EXIT

fail() { echo "FAILED ($part): $1"; [ ! -s "$work/$part.log" ] || tail -20 "$work/$part.log"; exit 1; }
sql() { docker exec -i $id-db psql -XAtq -v ON_ERROR_STOP=1 -U postgres -d "$1" -c "$2"; }
in_backup() { docker exec "$@" >"$work/$part.log" 2>&1; }
refused() { # refused <what> <text the log must have> <docker exec arguments>
    local what=$1 text=$2; shift 2
    local code=0; in_backup "$@" || code=$?
    [ $code = 1 ] || fail "$what: exit $code, not 1"
    grep -q "ERROR.*$text" "$work/$part.log" || fail "$what: no logged error"
}
files() { docker exec $box sh -c "cd /backups/$1 && ls | grep '\.dump\(\.gpg\)\?\$'"; }
newest() { files "$1/daily" | tail -1; }
start() { # start <command>: the backup container of this part
    docker run -d --name $box --network $id -e PGHOST=$id-db -e PGUSER=postgres -e PGPASSWORD=scratch \
        -e PGDATABASE=$main "$image" "$@" >/dev/null
}

# Rows of every table, by a way of its own, not the one in backup.sh.
rows() {
    sql "$1" "SELECT table_schema, table_name, (xpath('/row/c/text()', query_to_xml(format(
        'SELECT count(*) AS c FROM %I.%I', table_schema, table_name), false, true, '')))[1]
        FROM information_schema.tables WHERE table_type = 'BASE TABLE'
        AND table_schema NOT IN ('pg_catalog', 'information_schema') ORDER BY 1, 2"
}
# Tables, policies, triggers and grants.
schema() { docker exec $id-db pg_dump -s -U postgres "$1" | grep -v '^\\\(un\)\?restrict'; }

part_restore() {
    start sleep infinity
    refused "check without a backup" "$main" $box backup.sh check

    # Both databases are backed up while a shop keeps adding rows.
    docker exec $id-db sh -c "for n in \$(seq 200); do echo \"INSERT INTO tenant_data.customers
        (tenant_id, code, name_en, name_bn) SELECT id, 'L-\$n', 'x', 'x' FROM platform.tenants
        WHERE subdomain = 'backupshop'; SELECT pg_sleep(0.02);\"; done | psql -q -o /dev/null -U postgres $main" &
    local seller=$! db last
    in_backup $box backup.sh || fail "backup"
    grep -q "WARNING.*BACKUP_PASSPHRASE" "$work/$part.log" || fail "no warning about unencrypted dumps"
    wait $seller
    in_backup $box backup.sh check || fail "check after a backup"
    in_backup $box restore-check.sh || fail "restore-check"
    for db in $main $shop; do
        grep -q "$db: ok" "$work/$part.log" || fail "$db was not checked"
        [ "$(files $db/daily | wc -l)" = 1 ] || fail "$db: one daily copy"
        [ "$(files $db/weekly | wc -l)" = 1 ] || fail "$db: one weekly copy"
    done

    # Dropped databases come back with the same rows, policies and grants.
    in_backup $box backup.sh || fail "second backup"
    for db in $main $shop; do
        rows $db >"$work/rows"; schema $db >"$work/schema"
        grep -q '^tenant_data|products|[1-9]' "$work/rows" || fail "$db has no rows to compare"
        sql postgres "DROP DATABASE $db"
        # The command in docs/DEPLOY.md
        in_backup $box sh -c "pg_restore --exit-on-error --clean --if-exists --create -d postgres /backups/$db/daily/$(newest $db)" \
            || fail "$db: restore"
        rows $db | diff "$work/rows" - || fail "$db: rows differ"
        schema $db | diff "$work/schema" - || fail "$db: schema differs"
    done
    in_backup $box sh -c "pg_restore --exit-on-error --clean --if-exists --create -d postgres /backups/$shop/daily/$(newest $shop)" \
        || fail "restore over a database that is still there"

    # restore-check finds a wrong count and a damaged file.
    last=/backups/$shop/daily/$(newest $shop)
    docker exec $box sh -c "cp $last /tmp/good; cp ${last%.dump}.counts /tmp/counts
        sed -i 's/^\(tenant_data.products|\).*/\11/' ${last%.dump}.counts"
    refused "wrong count" "$shop" $box restore-check.sh $shop
    docker exec $box sh -c "cp /tmp/counts ${last%.dump}.counts; head -c 60000 /tmp/good >$last"
    refused "damaged file" "$shop" $box restore-check.sh $shop
    [ "$(sql postgres "SELECT count(*) FROM pg_database WHERE datname LIKE 'restore_check%'")" = 0 ] \
        || fail "a throwaway database was left behind"

    # With a passphrase the dumps are encrypted here too, and a plain one is still read.
    local secret="-e BACKUP_PASSPHRASE=scratch-passphrase"
    in_backup $secret $box restore-check.sh $main || fail "restore-check of a plain dump with a passphrase set"
    sleep 1 # a new name
    in_backup $secret $box backup.sh || fail "encrypted backup"
    last=$(newest $shop)
    [[ $last = *.dump.gpg ]] || fail "the dump is not encrypted: $last"
    docker exec $box pg_restore --list /backups/$shop/daily/$last >/dev/null 2>&1 && fail "the dump opens without the passphrase"
    [ -z "$(docker exec $box sh -c "ls /backups/$shop/daily/*.partial 2>/dev/null")" ] || fail "a partial file was left"
    in_backup $secret $box backup.sh check || fail "check with an encrypted dump"
    in_backup $secret $box restore-check.sh $shop || fail "restore-check of an encrypted dump"
    grep -q "$shop: ok.*$last" "$work/$part.log" || fail "the encrypted dump was not the one checked"
    refused "no passphrase to restore" "$shop" $box restore-check.sh $shop
    rows $shop >"$work/rows"
    sql postgres "DROP DATABASE $shop"
    # The command in docs/DEPLOY.md
    in_backup $secret $box bash -c "set -o pipefail; backup.sh open /backups/$shop/daily/$last |
        pg_restore --exit-on-error --clean --if-exists --create -d postgres" || fail "restore of an encrypted dump"
    rows $shop | diff "$work/rows" - || fail "rows differ after an encrypted dump"
}

age() { # give the newest backup of the main database another age, in hours
    docker exec $box sh -c "cd /backups/$main/daily && now=\$(ls | grep dump | tail -1) &&
        mv \$now $main-\$(date -d @\$((\$(date +%s) - $1 * 3600 - 60)) +%Y%m%dT%H%M%S).dump"
}

part_keep() {
    start sleep infinity
    # 7 days and 4 weeks are kept.
    docker exec $box bash -c "mkdir -p /backups/$main/daily /backups/$main/weekly && cd /backups/$main &&
        for d in 01 02 03 04 05 06 07 08 09 10; do touch daily/$main-202611\${d}T020000.{dump,counts}; done &&
        for w in 40 41 42 43 44; do touch weekly/$main-2026-W\$w.{dump,counts}; done"
    in_backup $box backup.sh || fail "backup with old copies"
    [ "$(files $main/daily | wc -l)" = 7 ] || fail "7 daily copies"
    [ "$(files $main/daily | head -1)" = $main-20261105T020000.dump ] || fail "the oldest daily copies go first"
    [ "$(files $main/weekly | wc -l)" = 4 ] || fail "4 weekly copies"
    [ "$(files $main/weekly | head -1)" = $main-2026-W42.dump ] || fail "the oldest weekly copies go first"
    [ "$(docker exec $box sh -c "ls /backups/$main/* | grep -c counts")" = 11 ] || fail "counts go with their copy"

    # A backup older than 26 hours is an error.
    docker exec $box sh -c "rm /backups/$main/daily/$main-202611*"
    age 25
    in_backup $box backup.sh check || fail "25 hours is not too old"
    age 26
    refused "26 hours" "$main.*26 hours" $box backup.sh check

    # One lost database does not stop the others.
    sql $main "INSERT INTO platform.tenants (subdomain, display_name_en, display_name_bn, dedicated_database_name)
        VALUES ('aalost', 'x', 'x', 'aa_lost')"
    refused "lost database" aa_lost $box backup.sh
    [ "$(files $main/daily | wc -l)" = 2 ] || fail "the main database was skipped"
    refused "server away" "list of databases" -e PGHOST=nowhere $box backup.sh
}

part_loop() {
    local looped= zone
    start backup.sh loop
    for _ in $(seq 30); do docker exec $box backup.sh check >/dev/null 2>&1 && looped=1 && break; sleep 1; done
    [ -n "$looped" ] || { docker logs $box; fail "the loop made no backup"; }
    docker restart $box >/dev/null; sleep 3
    [ "$(files $main/daily | wc -l)" = 1 ] || fail "a restart made another copy"
    docker stop $box >/dev/null
    [ "$(docker inspect -f '{{.State.ExitCode}}' $box)" = 0 ] || fail "clean stop"

    # Yesterday's copy is there: nothing at midnight, a new one after 02:00.
    docker rm -fv $box >/dev/null; start sleep infinity
    at() { # a time zone in which it is now <hour> o'clock
        local east=$(($1 - 10#$(date -u +%H))); [ $east -ge -12 ] || east=$((east + 24)); echo "X$((-east))"
    }
    zone=$(at 0)
    in_backup -e TZ=$zone $box backup.sh || fail "backup"
    docker exec -e TZ=$zone $box sh -c "cd /backups/$main/daily &&
        mv *.dump $main-\$(date -d @\$((\$(date +%s) - 86400)) +%Y%m%d)T020000.dump"
    docker exec -e TZ=$zone $box timeout 4 backup.sh loop >/dev/null 2>&1 || true
    [ "$(files $main/daily | wc -l)" = 1 ] || fail "a backup before 02:00"
    docker exec -e TZ="$(at 3)" $box timeout 6 backup.sh loop >/dev/null 2>&1 || true
    [ "$(files $main/daily | wc -l)" = 2 ] || fail "no backup after 02:00"

    # A server that starts later than the loop is waited for, not tried again an hour later.
    docker exec $box sh -c "rm -r /backups/$main"
    docker exec -e PGHOST=late $box timeout 12 backup.sh loop >/dev/null 2>&1 &
    sleep 3
    docker exec -u root $box sh -c "echo \$(getent hosts $id-db | cut -d' ' -f1) late >>/etc/hosts"
    wait $! || true
    [ "$(files $main/daily | wc -l)" = 1 ] || fail "a server that starts late is not waited for"
}

s3_files() { docker exec $id-server sh -c 'cd /tmp/s3/shop-backups && find . -type f | sort'; }

part_s3() {
    local s3 last days
    start sleep infinity
    s3="-e BACKUP_S3_BUCKET=shop-backups -e BACKUP_S3_ENDPOINT=http://$id-server:9000 -e BACKUP_S3_ACCESS_KEY_ID=key"
    refused "no passphrase" BACKUP_PASSPHRASE $s3 -e BACKUP_S3_SECRET_ACCESS_KEY=secret $box backup.sh
    [ -z "$(s3_files)" ] || fail "a copy was sent without a passphrase"
    s3="$s3 -e BACKUP_PASSPHRASE=scratch-passphrase"
    refused "wrong S3 key" S3 $s3 -e BACKUP_S3_SECRET_ACCESS_KEY=wrong $box backup.sh
    s3="$s3 -e BACKUP_S3_SECRET_ACCESS_KEY=secret"
    refused "no S3 copy yet" S3 $s3 $box backup.sh check
    docker exec $id-server sh -c "mkdir -p /tmp/s3/shop-backups/$main/daily && cd /tmp/s3/shop-backups/$main/daily &&
        touch mine.txt && for d in 1 2 3 4 5 6 7 8; do touch $main-2026110\${d}T020000.dump.gpg; done"
    in_backup $s3 $box backup.sh || fail "S3 copy"
    in_backup $s3 $box backup.sh check || fail "check with an S3 copy"
    last=$(newest $main)
    s3_files >"$work/s3"
    [[ $last = *.dump.gpg ]] || fail "the local dump is not encrypted"
    grep -q "$main/daily/$last\$" "$work/s3" || fail "the newest copy is not on S3"
    grep -q "$shop/weekly/" "$work/s3" || fail "the weekly copies are not on S3"
    grep -v '\.gpg$' "$work/s3" | grep -v mine.txt && fail "a copy on S3 is not encrypted"
    grep -q mine.txt "$work/s3" || fail "a file of someone else was deleted"
    days=$(grep "$main/daily/.*dump" "$work/s3" | grep -o '20[0-9]*T' | sort -u | wc -l)
    [ "$days" = 7 ] || fail "S3 keeps $days days, not 7"
    docker exec $id-server cat "/tmp/s3/shop-backups/$main/daily/$last" >"$work/copy.gpg"
    [ "$(docker exec -i $box sh -c 'gpg --batch --pinentry-mode loopback --passphrase scratch-passphrase -d 2>/dev/null | sha256sum' <"$work/copy.gpg")" \
        = "$(docker exec -e BACKUP_PASSPHRASE=scratch-passphrase $box sh -c "backup.sh open /backups/$main/daily/$last | sha256sum")" ] || fail "the S3 copy does not decrypt to the backup"
    docker exec -i $box sh -c 'gpg --batch --pinentry-mode loopback --passphrase wrong -d >/dev/null 2>&1' <"$work/copy.gpg" \
        && fail "the S3 copy opens with a wrong passphrase"
    return 0
}

part=setup
docker network create $id >/dev/null
docker run -d --name $id-server --network $id "$image" sh -c \
    'mkdir -p /tmp/s3/shop-backups && exec rclone serve s3 --addr :9000 --auth-key key,secret /tmp/s3' >/dev/null
docker run -d --name $id-db --network $id -e POSTGRES_PASSWORD=scratch -e POSTGRES_DB=shopper_verify \
    -e SHOPPER_APP_PASSWORD=scratch -e SHOPPER_MIGRATE_PASSWORD=scratch \
    -v "$root/database/init:/docker-entrypoint-initdb.d:ro" \
    -v "$root/database/migrations:/migrations:ro" postgres:16-alpine >/dev/null
for _ in $(seq 90); do docker exec $id-db pg_isready -q -h localhost -U postgres && ready=1 && break; sleep 1; done
[ -n "${ready:-}" ] || { docker logs --tail 20 $id-db; fail "PostgreSQL did not start"; }

sql shopper_verify "INSERT INTO platform.tenants (subdomain, display_name_en, display_name_bn, status)
        VALUES ('backupshop', 'Backup shop', 'ব্যাকআপ শপ', 'active');
    INSERT INTO tenant_data.products (tenant_id, sku, name_en, name_bn, sell_price)
        SELECT t.id, 'B-' || n, 'Rice ' || n, 'চাল ' || n, n
        FROM platform.tenants t, generate_series(1, 500) n WHERE t.subdomain = 'backupshop'"
for part in $parts; do # each part gets a main database and a shop's own database
    sql postgres "CREATE DATABASE shopper_verify_$part TEMPLATE shopper_verify"
    sql postgres "CREATE DATABASE shopper_verify_${part}_shop TEMPLATE shopper_verify"
    sql shopper_verify_${part}_shop "DELETE FROM tenant_data.products WHERE sku > 'B-3'"
    sql shopper_verify_$part "UPDATE platform.tenants SET dedicated_database_name = 'shopper_verify_${part}_shop'
        WHERE subdomain = 'backupshop'"
done

jobs=
for part in $parts; do
    (trap - EXIT; box=$id-$part main=shopper_verify_$part shop=shopper_verify_${part}_shop
        part_$part; echo "$part: ok") &
    jobs+=" $!"
done
failed=0
for job in $jobs; do wait $job || failed=1; done
[ $failed = 0 ] || exit 1
echo "Backup and restore: ok"
