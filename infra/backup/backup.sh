#!/bin/bash
# Backs up the main database and every shop's own database. PGHOST, PGUSER, PGPASSWORD and
# PGDATABASE name the server and the main database. Settings: docs/DEPLOY.md, "Backup and restore".
#   backup.sh              back up everything now
#   backup.sh loop         every night after 02:00; a missed or failed one is tried again each hour
#   backup.sh check        exit 1 if a database has no backup from the last 26 hours
#   backup.sh counts <db>  the number of rows of each table
#   backup.sh open <file>  the plain dump of a .dump or .dump.gpg file, for pg_restore
#
# /backups/<db>/daily/<db>-<date>T<time>.dump, and weekly/<db>-<year>-W<week>.dump for the first
# backup of a week. With BACKUP_PASSPHRASE set they are encrypted and end in .dump.gpg.
# The .counts file beside each has the row counts from the same moment.
set -uo pipefail
umask 077

dir=${BACKUP_DIR:-/backups}
keep_daily=7
keep_weekly=4
max_age_hours=26

log() { echo "$(date '+%F %T') $*"; }
error() { log "ERROR: $*" >&2; }

databases() {
    psql -XAtq -v ON_ERROR_STOP=1 -c "SELECT current_database() UNION
        SELECT dedicated_database_name FROM platform.tenants
        WHERE dedicated_database_name IS NOT NULL ORDER BY 1"
}

# SQL that makes one count query per table.
count_queries="SELECT format('SELECT %L, count(*) FROM %I.%I', n.nspname || '.' || c.relname, n.nspname, c.relname)
    FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE c.relkind = 'r' AND n.nspname <> 'information_schema' AND n.nspname NOT LIKE 'pg\\_%'
    ORDER BY n.nspname, c.relname"

counts() {
    psql -XAtq -v ON_ERROR_STOP=1 -v count_queries="$count_queries" -d "$1" <<'SQL'
SET row_security = off;
:count_queries \gexec
SQL
}

newest() { # newest <db>: date and time of its newest backup, or nothing
    ls "$dir/$1/daily" 2>/dev/null | sed -n 's/.*-\([0-9]*T[0-9]*\)\.dump\(\.gpg\)\?$/\1/p' | sort | tail -1
}

due() {
    local last; last=$(newest "$1")
    [ -z "$last" ] || { [ "${last%T*}" != "$(date +%Y%m%d)" ] && [ "$(date +%H)" -ge 2 ]; }
}

encrypt() { # encrypt <file> <to>
    gpg --batch --yes --quiet --pinentry-mode loopback --passphrase-fd 3 --cipher-algo AES256 \
        --compress-algo none -o "$2" -c "$1" 3<<<"$BACKUP_PASSPHRASE"
}

open_dump() {
    case $1 in
        *.gpg)
            [ -n "${BACKUP_PASSPHRASE:-}" ] || { error "$1 is encrypted and BACKUP_PASSPHRASE is empty"; return 1; }
            gpg --batch --quiet --pinentry-mode loopback --passphrase-fd 3 -d "$1" 3<<<"$BACKUP_PASSPHRASE" ;;
        *) cat -- "$1" ;;
    esac
}

# Reads file names, prints those older than the newest <n> days or weeks.
expired() {
    sort -r | awk -v keep="$1" '{ key = $0; sub(/(T[0-9]+)?\..*$/, "", key) }
        !(key in seen) { seen[key]; n++ } n > keep'
}

dump() {
    local db=$1 day week daily weekly new ext=dump
    [[ $db =~ ^[A-Za-z0-9_][A-Za-z0-9_-]*$ ]] || { error "$db: this name cannot be a folder"; return 1; }
    read -r day week < <(date '+%Y%m%dT%H%M%S %G-W%V')
    daily=$dir/$db/daily weekly=$dir/$db/weekly
    new=$daily/$db-$day
    mkdir -p "$daily" "$weekly" && rm -f "$daily"/*.partial || return 1

    # The dump and the counts read one snapshot, so they agree while shops keep selling.
    DB=$db DUMP=$new.dump.partial psql -XAtq -v ON_ERROR_STOP=1 -v count_queries="$count_queries" \
        -v counts="$new.counts.partial" -d "$db" <<'SQL' || return 1
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL row_security = off;
SELECT pg_export_snapshot() AS snapshot \gset
\setenv SNAPSHOT :snapshot
\! pg_dump -Fc --snapshot="$SNAPSHOT" -f "$DUMP" -d "$DB" </dev/null
\if :SHELL_ERROR
DO $$ BEGIN RAISE 'pg_dump failed'; END $$;
\endif
\o :counts
:count_queries \gexec
\o
COMMIT;
SQL
    pg_restore --list "$new.dump.partial" >/dev/null && [ -s "$new.counts.partial" ] || return 1
    if [ -n "${BACKUP_PASSPHRASE:-}" ]; then
        ext=dump.gpg
        encrypt "$new.dump.partial" "$new.$ext.partial" && rm "$new.dump.partial" || return 1
    else
        log "WARNING: BACKUP_PASSPHRASE is empty; the dump of $db is stored unencrypted"
    fi
    # The dump's own name comes last: a backup that has it is complete.
    mv "$new.counts.partial" "$new.counts" && mv "$new.$ext.partial" "$new.$ext" || return 1
    if [ ! -e "$weekly/$db-$week.dump" ] && [ ! -e "$weekly/$db-$week.dump.gpg" ]; then
        ln -f "$new.counts" "$weekly/$db-$week.counts" && ln "$new.$ext" "$weekly/$db-$week.$ext" || return 1
    fi
    (cd "$daily" && ls | expired $keep_daily | xargs -r rm -f --) &&
        (cd "$weekly" && ls | expired $keep_weekly | xargs -r rm -f --) || return 1
    log "$db: backed up, $(du -h "$new.$ext" | cut -f1)"
}

# Sends the copies that S3 does not have yet, all encrypted, and keeps as many there as here.
offsite() {
    [ -n "${BACKUP_PASSPHRASE:-}" ] ||
        { error "S3: BACKUP_PASSPHRASE is empty; nothing is sent unencrypted"; return 1; }
    export RCLONE_CONFIG=/dev/null RCLONE_CONFIG_OFFSITE_TYPE=s3 RCLONE_CONFIG_OFFSITE_PROVIDER=Other \
        RCLONE_CONFIG_OFFSITE_ENDPOINT=${BACKUP_S3_ENDPOINT:-} \
        RCLONE_CONFIG_OFFSITE_REGION=${BACKUP_S3_REGION:-} \
        RCLONE_CONFIG_OFFSITE_ACCESS_KEY_ID=${BACKUP_S3_ACCESS_KEY_ID:-} \
        RCLONE_CONFIG_OFFSITE_SECRET_ACCESS_KEY=${BACKUP_S3_SECRET_ACCESS_KEY:-} \
        RCLONE_CONFIG_OFFSITE_NO_CHECK_BUCKET=true
    local remote=offsite:$BACKUP_S3_BUCKET have file keep folder db name encrypted=$dir/.offsite.gpg
    have=$(rclone lsf -R --files-only "$remote") || { error "S3: cannot list $BACKUP_S3_BUCKET"; return 1; }
    for file in "$dir"/*/{daily,weekly}/*.{counts,dump,dump.gpg}; do
        [ -e "$file" ] || continue
        name=${file#"$dir"/}
        name=${name%.gpg}.gpg
        grep -qxF "$name" <<<"$have" && continue
        { if [[ $file = *.gpg ]]; then rclone copyto "$file" "$remote/$name"
          else encrypt "$file" "$encrypted" && rclone copyto "$encrypted" "$remote/$name"; fi; } ||
            { error "S3: $name was not sent"; rm -f "$encrypted"; return 1; }
        have+=$'\n'$name
    done
    rm -f "$encrypted"
    for folder in "$dir"/*/{daily,weekly}; do
        [ -d "$folder" ] || continue
        folder=${folder#"$dir"/} db=${folder%/*} keep=$keep_daily
        [ "${folder#*/}" = daily ] || keep=$keep_weekly
        for name in $(sed -n "s|^$folder/\($db-2[^/]*\.gpg\)$|\1|p" <<<"$have" | expired $keep); do
            rclone deletefile "$remote/$folder/$name" || { error "S3: $name was not deleted"; return 1; }
        done
    done
    touch "$dir/.offsite-ok"
}

run() { # run now|due
    local list db failed=0
    list=$(databases) || { error "cannot read the list of databases"; return 1; }
    for db in $list; do
        [ "$1" = now ] || due "$db" || continue
        dump "$db" || { error "$db: backup failed, older copies are kept"; failed=1; }
    done
    [ -z "${BACKUP_S3_BUCKET:-}" ] || offsite || failed=1
    return $failed
}

# One run at a time: the loop and one by hand must not touch the same files.
locked() { (flock 9 && "$@") 9>"$dir/.lock"; }

check() {
    local list db last limit failed=0
    limit=$(date -d "@$(($(date +%s) - max_age_hours * 3600))" +%Y%m%dT%H%M%S)
    list=$(databases) || { error "cannot read the list of databases"; return 1; }
    for db in $list; do
        last=$(newest "$db")
        if [ -z "$last" ]; then
            error "$db: no backup"; failed=1
        elif [[ $last < $limit ]]; then
            error "$db: the newest backup ($last) is over $max_age_hours hours old"; failed=1
        fi
    done
    if [ -n "${BACKUP_S3_BUCKET:-}" ] &&
        [ -z "$(find "$dir/.offsite-ok" -mmin -$((max_age_hours * 60)) 2>/dev/null)" ]; then
        error "S3: no complete copy in the last $max_age_hours hours"; failed=1
    fi
    return $failed
}

case ${1:-now} in
    now) locked run now ;;
    check) check ;;
    counts) counts "$2" ;;
    open) open_dump "$2" ;;
    loop)
        trap 'exit 0' TERM INT
        while :; do
            # After a reboot, or on a new volume, PostgreSQL may need a few minutes.
            for _ in {1..60}; do pg_isready -q && break; sleep 5 & wait $!; done
            locked run due
            check
            sleep 3600 &
            wait $!
        done
        ;;
    *) error "unknown command: $1"; exit 2 ;;
esac
